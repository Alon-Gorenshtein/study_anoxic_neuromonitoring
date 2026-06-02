"""Revision-2 analyses addressing reviewer comments R1-R5. Emit revision2_digest.json.
Primary endpoint = DIAGNOSTIC EEG (routine+cEEG+ICD, excl BIS). cEEG reported separately.
Primary cohort era = PRE-2020 (ICU-module capture intact). EEG-indicated subgroup foregrounded.
Exposures landmarked to first 24h. Aalen-Johansen seeded."""
import pandas as pd, numpy as np, json
np.random.seed(20260531)
import statsmodels.formula.api as smf
from statsmodels.stats.proportion import proportion_confint
from lifelines import AalenJohansenFitter
ROOT="."; OUT=f"{ROOT}/output/intermediate"
d=pd.read_parquet(f"{OUT}/analysis.parquet").copy(); d['stay_id']=d['stay_id'].astype(str)
clin=pd.read_parquet(f"{OUT}/clinical.parquet"); clin['stay_id']=clin['stay_id'].astype(str)
d=d.merge(clin,on='stay_id',how='left')
d['era']=d['anchor_year_group'].astype(str).str.strip()
d['pre2020']=(d['era']!='2020 - 2022').astype(int)
# endpoints
d['diag_eeg']=((d.has_ceeg==1)|(d.has_spot==1)|(d.eeg_icd==1)).astype(int)
def wci(k,n): lo,hi=proportion_confint(k,n,method='wilson'); return [round(100*lo,1),round(100*hi,1)]
def rate(sub,col):
    n=len(sub); k=int(sub[col].sum());
    return {'n':n,'k':k,'pct':round(100*k/n,1) if n else None,'ci':wci(k,n) if n else None}
R={'note':'primary endpoint=diagnostic EEG (excl BIS); primary cohort=pre-2020'}

# ---- EEG-indicated subgroup: invasively-ventilated AND comatose proxy (worst GCS<=8 OR continuous sedation) in 24h ----
d['comatose_proxy']=(((d.worst_gcs_24h<=8) | (d.sed_24h==1))).astype(int)
d['eeg_indicated']=((d.vent_24h==1) & (d.comatose_proxy==1)).astype(int)
# also a stricter TTM-anchored indicated set
d['indicated_ttm']=((d.eeg_indicated==1)|(d.ttm==1)).astype(int)

for cohort_name, mask in [('all',d.index==d.index),('pre2020',d.pre2020==1)]:
    sub=d[mask]
    blk={}
    blk['n']=int(len(sub))
    blk['diag_eeg']=rate(sub,'diag_eeg')
    blk['any_signal']=rate(sub,'has_any')
    blk['ceeg']=rate(sub,'has_ceeg')
    # EEG-indicated subgroup within this cohort
    ind=sub[sub.eeg_indicated==1]
    blk['indicated_n']=int(len(ind))
    blk['indicated_diag_eeg']=rate(ind,'diag_eeg')
    blk['indicated_ceeg']=rate(ind,'has_ceeg')
    blk['indicated_any']=rate(ind,'has_any')
    # anoxic-injury + indicated
    ax=sub[(sub.anoxic_specific==1)&(sub.eeg_indicated==1)]
    blk['anoxic_indicated_n']=int(len(ax)); blk['anoxic_indicated_diag_eeg']=rate(ax,'diag_eeg')
    R[cohort_name]=blk

# ---- TTM subgroup (post-arrest coma marker), pre-2020 ----
p=d[d.pre2020==1]
R['ttm_subgroup_pre2020']={'n':int((p.ttm==1).sum()),'diag_eeg':rate(p[p.ttm==1],'diag_eeg'),'ceeg':rate(p[p.ttm==1],'has_ceeg')}
R['gcsle8_subgroup_pre2020']={'n':int((p.worst_gcs_24h<=8).sum()),'diag_eeg':rate(p[p.worst_gcs_24h<=8],'diag_eeg'),'ceeg':rate(p[p.worst_gcs_24h<=8],'has_ceeg')}

# ---- Landmarked logistic (pre-2020, diagnostic-EEG outcome, 24h exposures) ----
dl=d[d.pre2020==1].copy()
dl['neuro_unit']=dl['neuro_unit'].astype(int); dl['female']=(dl['gender']=='F').astype(int); dl['age10']=dl['anchor_age']/10.0
for c in ['vent_24h','sed_24h','nmb_24h','vaso_24h','ttm']: dl[c]=dl[c].fillna(0).astype(int)
m=smf.logit("diag_eeg ~ neuro_unit + age10 + female + vent_24h + sed_24h + nmb_24h + vaso_24h + ttm", data=dl).fit(disp=0)
ors=np.exp(m.params); ci=np.exp(m.conf_int())
R['landmarked_model_pre2020_diagEEG']={k:{'OR':round(float(ors[k]),3),'CI':[round(float(ci.loc[k,0]),3),round(float(ci.loc[k,1]),3)],'p':float(m.pvalues[k])}
   for k in ['vent_24h','sed_24h','nmb_24h','vaso_24h','ttm','age10','neuro_unit','female']}
R['landmarked_n']=int(m.nobs)

# ---- support gradient on diagnostic EEG, pre-2020 ----
dl['supportN']=dl.vent_24h+dl.sed_24h+dl.nmb_24h+dl.vaso_24h
R['support_gradient_pre2020_diagEEG']={str(int(s)):round(100*g.diag_eeg.mean(),1) for s,g in dl.groupby('supportN')}

# ---- competing-risks timing for DIAGNOSTIC EEG and cEEG separately (pre-2020, death-anywhere) ----
def cif_block(df, monitor_col, lat_col):
    df=df.copy(); df['los_h']=df['los']*24.0; df['t']=df[lat_col].clip(lower=0)
    def code(r):
        if r[monitor_col]==1 and pd.notna(r['t']) and r['t']<=r['los_h']: return (r['t'],1)
        if r['hospital_expire_flag']==1: return (max(r['los_h'],0.01),2)
        return (max(r['los_h'],0.01),3)
    te=df.apply(code,axis=1,result_type='expand'); df['T']=te[0]; df['E']=te[1].astype(int)
    df=df[df['T'].notna()&(df['T']>=0)]
    out={}
    for ev,name in [(1,'monitor'),(2,'death')]:
        a=AalenJohansenFitter(); a.fit(df['T'],df['E'],event_of_interest=ev); c=a.cumulative_density_; col=c.columns[0]
        for hr in [24,72]:
            s=c[c.index<=hr]; out[f'{name}_{hr}h']=round(100*float(s[col].iloc[-1]),1) if len(s) else 0.0
    return out
# diagnostic-eeg latency = min of ceeg/spot latency
dl['diag_lat_h']=dl[['ceeg_lat_h','spot_lat_h']].min(axis=1)
R['cif_diagEEG_pre2020']=cif_block(dl,'diag_eeg','diag_lat_h')
R['cif_cEEG_pre2020']=cif_block(dl,'has_ceeg','ceeg_lat_h')

json.dump(R, open(f"{ROOT}/output/revision2_digest.json","w"), indent=2)
print("REV2_DONE")
