import pandas as pd, numpy as np, json
from statsmodels.stats.proportion import proportion_confint
ROOT="."; OUT=f"{ROOT}/output/intermediate"
proc=pd.read_parquet(f"{OUT}/proc_events.parquet"); proc['stay_id']=proc['stay_id'].astype(str)
spot=proc[proc.itemid=='221223'].sort_values(['stay_id','starttime'])
ceeg=proc[proc.itemid=='229614']

cnt=spot.groupby('stay_id').size()
gaps=[]
for s,g in spot.groupby('stay_id'):
    ts=np.sort(g['starttime'].values)
    if len(ts)>=2: gaps+=list(np.diff(ts).astype('timedelta64[m]').astype(float)/60.0)
spot_first=spot.groupby('stay_id')['starttime'].min(); ceeg_first=ceeg.groupby('stay_id')['starttime'].min()
both=set(spot_first.index)&set(ceeg_first.index)
strict=[(ceeg_first[s]-spot_first[s]).total_seconds()/3600 for s in both if spot_first[s]<ceeg_first[s]]

def wci(k,n): lo,hi=proportion_confint(k,n,method='wilson'); return [round(100*lo,1),round(100*hi,1)]
nspot=int(spot.stay_id.nunique())
workup={'spot_stays':nspot,
  'n_ge2_spot':int((cnt>=2).sum()),'pct_ge2_spot':round(100*(cnt>=2).mean(),1) if len(cnt) else 0.0,
  'pct_ge2_ci':wci(int((cnt>=2).sum()),nspot) if nspot else None,
  'max_spot':int(cnt.max()) if len(cnt) else 0,
  'n_interstudy_gaps':len(gaps),
  'gap_median_h':round(float(np.median(gaps)),1) if gaps else None,
  'gap_iqr_h':[round(float(np.percentile(gaps,25)),1),round(float(np.percentile(gaps,75)),1)] if gaps else None,
  'n_both_spot_ceeg':len(both),'n_spot_before_ceeg':len(strict),
  'escalation_latency_median_h':round(float(np.median(strict)),1) if strict else None}
res=json.load(open(f"{ROOT}/output/results_digest.json")); res['workup']=workup
json.dump(res, open(f"{ROOT}/output/results_digest.json","w"), indent=2)
s='WORKUP || spot_stays=%d ge2=%d (%.1f%%) max=%d || gaps n=%d med=%.1fh || both=%d spot_before_ceeg=%d esc_lat_med=%s'%(
 workup['spot_stays'],workup['n_ge2_spot'],workup['pct_ge2_spot'],workup['max_spot'],
 workup['n_interstudy_gaps'],workup['gap_median_h'] or -1,workup['n_both_spot_ceeg'],
 workup['n_spot_before_ceeg'],str(workup['escalation_latency_median_h']))
open('/tmp/t7.txt','w').write(s)
print(s)
