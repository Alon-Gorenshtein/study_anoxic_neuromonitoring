"""Reviewer-2 sensitivity (judgment call #2): ICU-bounded competing-risks timing.

The primary competing-risks analysis (06_timing_competing_risks.py, 19_eligibility_trend_stratified.py)
defines DEATH as death anywhere in the hospitalization (hospital_expire_flag), placed at the ICU
length-of-stay time. That captures the full opportunity to monitor but counts step-down decedents
(patients who survive the index ICU stay and die later on the ward) as a competing DEATH event at the
moment of ICU discharge.

This sensitivity re-estimates the cumulative incidence with an ICU-BOUNDED death definition: only deaths
occurring at or before ICU discharge (deathtime <= outtime) are competing DEATH events; step-down
decedents are reclassified as live ICU discharge (the other competing event that equally ends the
opportunity to monitor within the index ICU stay). The diagnostic-EEG / continuous-EEG (monitoring)
incidence is identical by construction; only the partition of the competing column shifts from death to
discharge. If the monitoring curve and its relation to death are unchanged in substance, the conclusion
(low utilization is not explained by early mortality) is robust to the death-window choice.

Primary cohort = pre-2020 bands. Aalen-Johansen seeded for reproducibility.
Emits output/revision4_digest.json.
"""
import pandas as pd, numpy as np, json
np.random.seed(20260602)
from lifelines import AalenJohansenFitter

ROOT = "."
OUT = f"{ROOT}/output/intermediate"

d = pd.read_parquet(f"{OUT}/analysis.parquet").copy(); d['stay_id'] = d['stay_id'].astype(str)
clin = pd.read_parquet(f"{OUT}/clinical.parquet"); clin['stay_id'] = clin['stay_id'].astype(str)
d = d.merge(clin, on='stay_id', how='left')
for c in ['intime', 'outtime', 'deathtime']:
    d[c] = pd.to_datetime(d[c])
d['era'] = d['anchor_year_group'].astype(str).str.strip()
d['los_h'] = d['los'] * 24.0
d['ttd_h'] = (d['deathtime'] - d['intime']).dt.total_seconds() / 3600.0  # NaN if survived
d['diag_eeg'] = ((d.has_ceeg == 1) | (d.has_spot == 1) | (d.eeg_icd == 1)).astype(int)
for c in ['vent_24h', 'sed_24h']:
    d[c] = d[c].fillna(0).astype(int)
d['comatose_proxy'] = (((d.worst_gcs_24h <= 8) | (d.sed_24h == 1))).astype(int)
d['eeg_indicated'] = ((d.vent_24h == 1) & (d.comatose_proxy == 1)).astype(int)
d['diag_lat_h'] = d[['ceeg_lat_h', 'spot_lat_h']].min(axis=1)
p = d[d.era != '2020 - 2022'].copy()

GRID = [6, 12, 24, 48, 72]
GRACE = 0.5  # hours tolerance for deathtime vs outtime alignment

# In-ICU death = hospital death whose recorded death time is at or before ICU discharge (within grace),
# OR a hospital death with no usable death time (conservatively treated as in-ICU, matching the
# hospital-wide handling at the ICU outtime). Step-down decedent = hospital death after ICU discharge.
def classify_death_window(df):
    is_death = df['hospital_expire_flag'] == 1
    after_icu = is_death & df['ttd_h'].notna() & (df['ttd_h'] > df['los_h'] + GRACE)
    in_icu = is_death & ~after_icu
    return in_icu, after_icu

def cif(df, monitor_col, lat_col, death_def):
    """death_def in {'hospital','icu'}. Returns event counts + CIF grid for monitoring & death."""
    df = df.copy(); df['t'] = df[lat_col].clip(lower=0)
    in_icu, after_icu = classify_death_window(df)
    def code(r):
        if r[monitor_col] == 1 and pd.notna(r['t']) and r['t'] <= r['los_h']:
            return (r['t'], 1)  # monitoring
        if death_def == 'hospital':
            if r['hospital_expire_flag'] == 1:
                return (max(r['los_h'], 0.01), 2)  # death (hospital-wide)
            return (max(r['los_h'], 0.01), 3)      # live discharge
        else:  # icu-bounded
            if r['_in_icu_death']:
                return (max(r['los_h'], 0.01), 2)  # death in ICU
            return (max(r['los_h'], 0.01), 3)      # live ICU discharge (incl step-down decedents)
    df['_in_icu_death'] = in_icu
    te = df.apply(code, axis=1, result_type='expand'); df['T'] = te[0]; df['E'] = te[1].astype(int)
    df = df[df['T'].notna() & (df['T'] >= 0)]
    out = {'n': int(len(df)),
           'event_counts': {'monitoring': int((df.E == 1).sum()),
                            'death': int((df.E == 2).sum()),
                            'discharge': int((df.E == 3).sum())}}
    for ev, name in [(1, 'monitor'), (2, 'death')]:
        a = AalenJohansenFitter(); a.fit(df['T'], df['E'], event_of_interest=ev)
        cd = a.cumulative_density_; col = cd.columns[0]
        for hr in GRID:
            s = cd[cd.index <= hr]
            out[f'cif_{name}_{hr}h'] = round(100 * float(s[col].iloc[-1]), 1) if len(s) else 0.0
    return out

R = {'note': 'reviewer-2 sensitivity #2: ICU-bounded vs hospital-wide death window in competing-risks timing',
     'primary_cohort_n': int(len(p)),
     'grace_hours_outtime_alignment': GRACE}

# Death-window accounting (primary cohort, overall)
in_icu, after_icu = classify_death_window(p)
R['death_accounting'] = {
    'hospital_deaths': int((p.hospital_expire_flag == 1).sum()),
    'in_icu_deaths': int(in_icu.sum()),
    'post_icu_stepdown_deaths': int(after_icu.sum()),
    'pct_deaths_post_icu': round(100 * after_icu.sum() / max((p.hospital_expire_flag == 1).sum(), 1), 1),
    'deaths_missing_deathtime': int(((p.hospital_expire_flag == 1) & (p.deathtime.isna())).sum()),
}

# Overall + key subgroups, both death definitions, diagnostic EEG and continuous EEG
strata = {'overall': p,
          'vent_comatose': p[p.eeg_indicated == 1],
          'anoxic': p[p.anoxic_specific == 1]}
for endpoint_name, mcol, lcol in [('diag_eeg', 'diag_eeg', 'diag_lat_h'),
                                   ('ceeg', 'has_ceeg', 'ceeg_lat_h')]:
    R[endpoint_name] = {}
    for sname, sub in strata.items():
        R[endpoint_name][sname] = {
            'hospital_wide_death': cif(sub, mcol, lcol, 'hospital'),
            'icu_bounded_death': cif(sub, mcol, lcol, 'icu'),
        }

json.dump(R, open(f"{ROOT}/output/revision4_digest.json", "w"), indent=2)
print(json.dumps(R, indent=2))
print("REV4_DONE")
