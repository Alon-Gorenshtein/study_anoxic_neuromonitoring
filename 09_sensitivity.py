import pandas as pd, numpy as np, json
from statsmodels.stats.proportion import proportion_confint
ROOT="."
d=pd.read_parquet(f"{ROOT}/output/intermediate/analysis.parquet").copy()
def wci(k,n): lo,hi=proportion_confint(k,n,method='wilson'); return [round(100*lo,1),round(100*hi,1)]
def rate(sub):
    n=len(sub); k=int(sub.has_any.sum())
    return {'n':n,'any':k,'any_pct':round(100*k/n,1) if n else None,'any_ci':wci(k,n) if n else None}

sens={}
sens['primary_index_icu']=rate(d)
sens['anoxic_specific_dx']=rate(d[d.anoxic_specific==1])
sens['los_ge_24h']=rate(d[d.los>=1.0])
sens['icu_survivors']=rate(d[d.hospital_expire_flag==0])
sens['neuro_unit']=rate(d[d.neuro_unit==True])
sens['non_neuro_unit']=rate(d[d.neuro_unit==False])
# by era
era={}
for e,sub in d.assign(era=d.anchor_year_group.astype(str).str.strip()).groupby('era'):
    era[e]=rate(sub)
sens['by_era']=era
# monitored rate among died-in-ICU vs survived (descriptive of the competing-death effect)
d['deathtime']=pd.to_datetime(d['deathtime']); d['outtime']=pd.to_datetime(d['outtime'])
d['died_icu']=((d['hospital_expire_flag']==1)&(d['deathtime'].notna())&(d['deathtime']<=d['outtime'])).fillna(False)
sens['died_in_icu']=rate(d[d.died_icu])
sens['not_died_in_icu']=rate(d[~d.died_icu])

res=json.load(open(f"{ROOT}/output/results_digest.json")); res['sensitivity']=sens
json.dump(res, open(f"{ROOT}/output/results_digest.json","w"), indent=2)
s='SENS || primary %.1f%% (n%d) || anoxic-spec %.1f%% || LOSge24h %.1f%% || survivors %.1f%% || neuro %.1f%% vs nonneuro %.1f%% || died-ICU %.1f%% vs not %.1f%%'%(
 sens['primary_index_icu']['any_pct'],sens['primary_index_icu']['n'],
 sens['anoxic_specific_dx']['any_pct'],sens['los_ge_24h']['any_pct'],sens['icu_survivors']['any_pct'],
 sens['neuro_unit']['any_pct'],sens['non_neuro_unit']['any_pct'],
 sens['died_in_icu']['any_pct'],sens['not_died_in_icu']['any_pct'])
open('/tmp/t9.txt','w').write(s)
print(s)
