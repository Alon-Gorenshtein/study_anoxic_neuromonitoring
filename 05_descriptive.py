import pandas as pd, numpy as np, json
from statsmodels.stats.proportion import proportion_confint
from scipy.stats import chi2_contingency, kruskal
ROOT="."
d=pd.read_parquet(f"{ROOT}/output/intermediate/analysis.parquet")

def wilson(k,n):
    lo,hi=proportion_confint(k,n,method='wilson'); return [round(100*lo,1),round(100*hi,1)]
def cramers_v(t):
    chi2,p,_,_=chi2_contingency(t); n=t.sum().sum(); r,k=t.shape
    return float(np.sqrt(chi2/(n*(min(r,k)-1)))), float(p)
def eps2(groups):
    H,p=kruskal(*groups); n=sum(len(g) for g in groups); k=len(groups)
    return float((H-k+1)/(n-k)), float(p)

n=len(d); k=int(d.has_any.sum())
census={'n':n,'any':k,'any_pct':round(100*k/n,1),'any_ci':wilson(k,n),
        'none':n-k,'none_pct':round(100*(n-k)/n,1),'none_ci':wilson(n-k,n),
        'has_ceeg':int(d.has_ceeg.sum()),'has_ceeg_pct':round(100*d.has_ceeg.mean(),1),'has_ceeg_ci':wilson(int(d.has_ceeg.sum()),n),
        'has_spot':int(d.has_spot.sum()),'has_spot_pct':round(100*d.has_spot.mean(),1),'has_spot_ci':wilson(int(d.has_spot.sum()),n),
        'has_bis':int(d.has_bis.sum()),'has_bis_pct':round(100*d.has_bis.mean(),1),'has_bis_ci':wilson(int(d.has_bis.sum()),n),
        'modality_mix':d.modality_mix.value_counts().to_dict()}

table1={}
for col in ['neuro_unit','sed','nmb','vaso','vent','hospital_expire_flag','anoxic_specific']:
    t=pd.crosstab(d[col].astype(int), d.has_any)
    v,p=cramers_v(t.values)
    table1[col]={'cramers_v':round(v,3),'p':p,
                 'pct_monitored':round(100*d.loc[d[col].astype(bool),'has_any'].mean(),1),
                 'pct_unmonitored_group_has_any':None}
for col in ['anchor_age','los']:
    g0=d.loc[d.has_any==0,col].dropna(); g1=d.loc[d.has_any==1,col].dropna()
    e,p=eps2([g0.values,g1.values])
    table1[col]={'epsilon2':round(e,3),'p':p,
                 'median_monitored':round(float(g1.median()),1),'median_unmonitored':round(float(g0.median()),1)}

# descriptive cohort table
cohort_desc={'n':n,'median_age':float(d.anchor_age.median()),
    'age_iqr':[float(d.anchor_age.quantile(.25)),float(d.anchor_age.quantile(.75))],
    'female_pct':round(100*(d.gender=='F').mean(),1),
    'mortality_pct':round(100*d.hospital_expire_flag.mean(),1),
    'neuro_unit_pct':round(100*d.neuro_unit.mean(),1),
    'sed_pct':round(100*d.sed.mean(),1),'vent_pct':round(100*d.vent.mean(),1),
    'nmb_pct':round(100*d.nmb.mean(),1),'vaso_pct':round(100*d.vaso.mean(),1),
    'los_median':round(float(d.los.median()),1)}

# completeness: all EEG documentation sources checked (preempts 'did you miss EEG elsewhere?')
completeness={
  'any_combined':int(d.has_any.sum()),'any_combined_pct':round(100*d.has_any.mean(),1),'any_combined_ci':wilson(int(d.has_any.sum()),n),
  'any_icu_timestamped':int(d.any_icu.sum()),'any_icu_pct':round(100*d.any_icu.mean(),1),
  'eeg_icd_or_cpt':int(d.eeg_icd.sum()),'icd_only_new':int(((d.any_icu==0)&(d.eeg_icd==1)).sum()),
  'none_combined':int((d.has_any==0).sum()),'none_combined_pct':round(100*(d.has_any==0).mean(),1),
  'sources_checked':['icu_procedureevents_EEG_221223','icu_procedureevents_cEEG_229614',
                     'icu_chartevents_BIS_228444','hosp_procedures_icd_8914_8919_4A0x_4A1x','hosp_hcpcsevents_CPT_957xx_958xx']}
res={'cohort':cohort_desc,'census':census,'completeness':completeness,'table1':table1}
json.dump(res, open(f"{ROOT}/output/results_digest.json","w"), indent=2)
print(json.dumps(census, indent=2))
