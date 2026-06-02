"""Revision-3 analyses addressing the pre-submission "brutal verdict" review.

Adds the clinically persuasive sensitivity analyses a harsh reviewer would demand:
  A. Alive-and-in-ICU-at-landmark eligibility (still at risk at 12/24/48 h).
  B. Exclude early deaths (within 6/12/24 h of ICU admission).
  C. Stratified competing-risks cumulative incidence (TTM / ventilated-comatose / anoxic).
  D. Calendar trend 2008-2019 (Cochran-Armitage + ordinal logistic).

Primary endpoint = DIAGNOSTIC EEG (routine + cEEG + EEG ICD/CPT, excl BIS).
Primary cohort = PRE-2020 bands (ICU-module capture intact). Aalen-Johansen seeded.
Emits output/revision3_digest.json and output/intermediate/strat_cif.json (curves for Figure 5)."""
import pandas as pd, numpy as np, json
np.random.seed(20260601)
from scipy.stats import norm
import statsmodels.formula.api as smf
from statsmodels.stats.proportion import proportion_confint
from lifelines import AalenJohansenFitter

ROOT = "."
OUT = f"{ROOT}/output/intermediate"

d = pd.read_parquet(f"{OUT}/analysis.parquet").copy(); d['stay_id'] = d['stay_id'].astype(str)
clin = pd.read_parquet(f"{OUT}/clinical.parquet"); clin['stay_id'] = clin['stay_id'].astype(str)
d = d.merge(clin, on='stay_id', how='left')

for c in ['intime', 'outtime', 'deathtime']:
    d[c] = pd.to_datetime(d[c])
d['era'] = d['anchor_year_group'].astype(str).str.strip()
d['pre2020'] = (d['era'] != '2020 - 2022').astype(int)
d['los_h'] = d['los'] * 24.0
d['ttd_h'] = (d['deathtime'] - d['intime']).dt.total_seconds() / 3600.0  # NaN if survived

# endpoints
d['diag_eeg'] = ((d.has_ceeg == 1) | (d.has_spot == 1) | (d.eeg_icd == 1)).astype(int)
for c in ['vent_24h', 'sed_24h', 'nmb_24h', 'vaso_24h', 'ttm']:
    d[c] = d[c].fillna(0).astype(int)
d['comatose_proxy'] = (((d.worst_gcs_24h <= 8) | (d.sed_24h == 1))).astype(int)
d['eeg_indicated'] = ((d.vent_24h == 1) & (d.comatose_proxy == 1)).astype(int)
d['gcs_le8'] = (d.worst_gcs_24h <= 8).astype(int)
d['diag_lat_h'] = d[['ceeg_lat_h', 'spot_lat_h']].min(axis=1)

def wci(k, n):
    if n == 0:
        return None
    lo, hi = proportion_confint(k, n, method='wilson')
    return [round(100 * lo, 1), round(100 * hi, 1)]

def rate(sub, col):
    n = len(sub); k = int(sub[col].sum())
    return {'n': n, 'k': k, 'pct': round(100 * k / n, 1) if n else None, 'ci': wci(k, n)}

p = d[d.pre2020 == 1].copy()  # primary analytic cohort
R = {'note': 'verdict revision-3: eligibility-conditioned + early-death-excluded + stratified CR + calendar trend',
     'primary_cohort_n': int(len(p))}

# ---------------------------------------------------------------------------
# A. Alive-and-in-ICU-at-landmark eligibility (verdict #1)
# Denominator at landmark t = still in ICU at t (los_h >= t); such patients are
# by definition alive at t. Reports diagnostic-EEG / cEEG EVER received among the
# opportunity-rich denominator -> directly counters "they died before EEG could happen."
# ---------------------------------------------------------------------------
A = {}
for t in [12, 24, 48]:
    at_risk = p[p.los_h >= t]
    blk = {'denominator_in_icu_at_t': int(len(at_risk)),
           'diag_eeg': rate(at_risk, 'diag_eeg'),
           'ceeg': rate(at_risk, 'has_ceeg'),
           'indicated_n': int((at_risk.eeg_indicated == 1).sum()),
           'indicated_diag_eeg': rate(at_risk[at_risk.eeg_indicated == 1], 'diag_eeg'),
           'gcsle8_n': int((at_risk.gcs_le8 == 1).sum()),
           'gcsle8_diag_eeg': rate(at_risk[at_risk.gcs_le8 == 1], 'diag_eeg')}
    A[f'{t}h'] = blk
R['alive_in_icu_at_landmark'] = A

# ---------------------------------------------------------------------------
# B. Exclude early deaths (verdict #2)
# Exclude stays that died within c hours of ICU admission; recompute receipt.
# Survivors (deathtime NaN) are retained. ttd_h <= c (incl rare negative) = early death.
# ---------------------------------------------------------------------------
B = {}
for c in [6, 12, 24]:
    early = p['ttd_h'].notna() & (p['ttd_h'] <= c)
    keep = p[~early]
    B[f'excl_death_le_{c}h'] = {
        'n_excluded': int(early.sum()),
        'n_remaining': int(len(keep)),
        'diag_eeg': rate(keep, 'diag_eeg'),
        'ceeg': rate(keep, 'has_ceeg'),
        'indicated_n': int((keep.eeg_indicated == 1).sum()),
        'indicated_diag_eeg': rate(keep[keep.eeg_indicated == 1], 'diag_eeg')}
R['exclude_early_deaths'] = B

# ---------------------------------------------------------------------------
# C. Stratified competing-risks cumulative incidence (verdict #3)
# CIF of diagnostic EEG and in-hospital death, by clinically persuasive subgroup.
# ---------------------------------------------------------------------------
GRID = [6, 12, 24, 48, 72]
CURVE_T = list(np.arange(0, 168.5, 0.5))  # 0-168 h for the figure

def cif_curves(df, monitor_col, lat_col):
    df = df.copy(); df['los_h2'] = df['los'] * 24.0; df['t'] = df[lat_col].clip(lower=0)
    def code(r):
        if r[monitor_col] == 1 and pd.notna(r['t']) and r['t'] <= r['los_h2']:
            return (r['t'], 1)
        if r['hospital_expire_flag'] == 1:
            return (max(r['los_h2'], 0.01), 2)
        return (max(r['los_h2'], 0.01), 3)
    te = df.apply(code, axis=1, result_type='expand'); df['T'] = te[0]; df['E'] = te[1].astype(int)
    df = df[df['T'].notna() & (df['T'] >= 0)]
    res = {'n': int(len(df)), 'grid': {}, 'curve_t': CURVE_T, 'curve': {}}
    for ev, name in [(1, 'monitor'), (2, 'death')]:
        a = AalenJohansenFitter()
        a.fit(df['T'], df['E'], event_of_interest=ev)
        cd = a.cumulative_density_; col = cd.columns[0]
        # grid points
        for hr in GRID:
            s = cd[cd.index <= hr]
            res['grid'][f'{name}_{hr}h'] = round(100 * float(s[col].iloc[-1]), 1) if len(s) else 0.0
        # dense curve for plotting (step: last value at or before each grid time)
        vals = []
        idx = cd.index.values; cv = cd[col].values
        for tt in CURVE_T:
            mask = idx <= tt
            vals.append(round(100 * float(cv[mask][-1]), 2) if mask.any() else 0.0)
        res['curve'][name] = vals
    return res

strata = {
    'overall': p,
    'ttm': p[p.ttm == 1],
    'vent_comatose': p[p.eeg_indicated == 1],
    'anoxic': p[p.anoxic_specific == 1],
    'gcs_le8': p[p.gcs_le8 == 1],
}
C = {}
strat_cif = {}
for name, sub in strata.items():
    cc = cif_curves(sub, 'diag_eeg', 'diag_lat_h')
    C[name] = {'n': cc['n'], **cc['grid']}
    strat_cif[name] = {'n': cc['n'], 'curve_t': cc['curve_t'], 'monitor': cc['curve']['monitor'], 'death': cc['curve']['death']}
R['stratified_cif_diagEEG'] = C
json.dump(strat_cif, open(f"{OUT}/strat_cif.json", "w"))

# ---------------------------------------------------------------------------
# D. Calendar trend 2008-2019 (verdict #4): Cochran-Armitage + ordinal logistic
# ---------------------------------------------------------------------------
bands = ['2008 - 2010', '2011 - 2013', '2014 - 2016', '2017 - 2019']
scores = {b: i for i, b in enumerate(bands)}
pt = p[p.era.isin(bands)].copy()
per_band = {}
nvec, rvec, dvec = [], [], []
for b in bands:
    g = pt[pt.era == b]
    n = len(g); k = int(g.diag_eeg.sum())
    per_band[b] = {'n': n, 'k': k, 'pct': round(100 * k / n, 1), 'ci': wci(k, n)}
    nvec.append(n); rvec.append(k); dvec.append(scores[b])
nvec = np.array(nvec, float); rvec = np.array(rvec, float); dvec = np.array(dvec, float)
N = nvec.sum(); Rtot = rvec.sum(); pbar = Rtot / N
S = (rvec * dvec).sum(); T1 = (nvec * dvec).sum(); T2 = (nvec * dvec ** 2).sum()
U = S - pbar * T1
Var = pbar * (1 - pbar) * (T2 - T1 ** 2 / N)
z = U / np.sqrt(Var)
ca_p = 2 * (1 - norm.cdf(abs(z)))
# ordinal logistic: per-band-step OR
pt['band_ord'] = pt.era.map(scores)
mt = smf.logit("diag_eeg ~ band_ord", data=pt).fit(disp=0)
or_step = float(np.exp(mt.params['band_ord']))
ci_step = np.exp(mt.conf_int().loc['band_ord'])
R['calendar_trend_2008_2019'] = {
    'per_band': per_band,
    'cochran_armitage_z': round(float(z), 3),
    'cochran_armitage_p': float(ca_p),
    'per_band_step_OR': round(or_step, 3),
    'per_band_step_OR_CI': [round(float(ci_step[0]), 3), round(float(ci_step[1]), 3)],
    'per_band_step_p': float(mt.pvalues['band_ord']),
    'abs_increase_first_to_last_pct': round(per_band[bands[-1]]['pct'] - per_band[bands[0]]['pct'], 1),
}

json.dump(R, open(f"{ROOT}/output/revision3_digest.json", "w"), indent=2)
print(json.dumps({k: R[k] for k in ['alive_in_icu_at_landmark', 'exclude_early_deaths',
                                     'stratified_cif_diagEEG', 'calendar_trend_2008_2019']}, indent=2))
print("REV3_DONE")
