import pandas as pd, numpy as np, json
np.random.seed(20260531)  # AalenJohansenFitter jitters tied event times; seed for reproducibility
from lifelines import AalenJohansenFitter
ROOT="."
d=pd.read_parquet(f"{ROOT}/output/intermediate/analysis.parquet").copy()
d['los_h']=d['los']*24.0
d['t_mon']=d['any_first_h'].clip(lower=0)

# Timing uses ICU-timestamped monitoring only (ICD-only codes lack a usable intime-relative timestamp).
# Death = death anywhere during the hospitalization (hospital_expire_flag), not only deaths timestamped
# before ICU outtime: 296 step-down decedents would otherwise be misread as benign live discharges.
def code(r):
    if r.any_icu==1 and pd.notna(r.t_mon) and r.t_mon<=r.los_h: return (r.t_mon,1)
    if r.hospital_expire_flag==1: return (max(r.los_h,0.01),2)
    return (max(r.los_h,0.01),3)
te=d.apply(code, axis=1, result_type='expand'); d['T']=te[0]; d['E']=te[1].astype(int)
d=d[d['T'].notna() & (d['T']>=0)].copy()

res=json.load(open(f"{ROOT}/output/results_digest.json"))
timing={'death_definition':'death anywhere in hospital (hospital_expire_flag)',
        'event_counts':{'monitoring':int((d.E==1).sum()),'death':int((d.E==2).sum()),'discharge_alive':int((d.E==3).sum())}}
for ev,name in [(1,'monitoring'),(2,'death'),(3,'discharge')]:
    ajf=AalenJohansenFitter()
    ajf.fit(d['T'], d['E'], event_of_interest=ev)
    cif=ajf.cumulative_density_
    col=cif.columns[0]
    for hr in [6,12,24,48,72]:
        sub=cif[cif.index<=hr]
        val=float(sub[col].iloc[-1]) if len(sub) else 0.0
        timing[f'cif_{name}_{hr}h']=round(100*val,1)
timing['median_latency_monitored_h']=round(float(d.loc[d.E==1,'T'].median()),1)
timing['iqr_latency_monitored_h']=[round(float(d.loc[d.E==1,'T'].quantile(.25)),1),round(float(d.loc[d.E==1,'T'].quantile(.75)),1)]
timing['ceeg_dur_h_median']=round(float(d['ceeg_dur_h'].median(skipna=True)),1)
cd=d['ceeg_dur_h'].dropna()
timing['ceeg_dur_h_iqr']=[round(float(cd.quantile(.25)),1),round(float(cd.quantile(.75)),1)] if len(cd) else None
frac=(d['ceeg_dur_h']/d['los_h']).replace([np.inf,-np.inf],np.nan).dropna()
timing['ceeg_monitored_frac_los_median']=round(float(frac.median()),3) if len(frac) else None
res['timing']=timing
json.dump(res, open(f"{ROOT}/output/results_digest.json","w"), indent=2)
open('/tmp/verify06.txt','w').write(json.dumps(timing,indent=2))
print(json.dumps(timing, indent=2))
