import pandas as pd, numpy as np, json
ROOT="."; OUT=f"{ROOT}/output/intermediate"
c=pd.read_parquet(f"{OUT}/cohort.parquet"); c['stay_id']=c['stay_id'].astype(str)
proc=pd.read_parquet(f"{OUT}/proc_events.parquet"); proc['stay_id']=proc['stay_id'].astype(str)
bis=pd.read_parquet(f"{OUT}/bis_events.parquet"); bis['stay_id']=bis['stay_id'].astype(str)
ctx=pd.read_parquet(f"{OUT}/context.parquet"); ctx['stay_id']=ctx['stay_id'].astype(str)

ceeg=proc[proc.itemid=='229614']; spot=proc[proc.itemid=='221223']
def first_start(d): return d.groupby('stay_id')['starttime'].min()
ceeg_first=first_start(ceeg); spot_first=first_start(spot)
ceeg_dur=(ceeg.assign(dur=(ceeg.endtime-ceeg.starttime).dt.total_seconds()/3600)
              .groupby('stay_id')['dur'].sum())
bis_ok=bis.dropna(subset=['valuenum']); bis_ok=bis_ok[(bis_ok.valuenum>0)&(bis_ok.valuenum<=100)]
bis_first=bis_ok.groupby('stay_id')['charttime'].min()

c['has_ceeg']=c.stay_id.isin(ceeg.stay_id).astype(int)
c['has_spot']=c.stay_id.isin(spot.stay_id).astype(int)
c['has_bis'] =c.stay_id.isin(bis_ok.stay_id).astype(int)
# ICU-timestamped EEG-based monitoring (supports timing/duration/modality)
c['any_icu'] =((c.has_ceeg+c.has_spot+c.has_bis)>0).astype(int)
# EEG documented only via hospital ICD procedure / CPT codes (no usable ICU timestamp)
c['hadm_id']=c['hadm_id'].astype(str)
eeg_icd=pd.read_parquet(f"{OUT}/eeg_icd_hadm.parquet"); eeg_icd['hadm_id']=eeg_icd['hadm_id'].astype(str)
c['eeg_icd']=c['hadm_id'].isin(set(eeg_icd['hadm_id'])).astype(int)
# PRIMARY outcome: ANY documented objective EEG-based brain monitoring from ANY source
c['has_any']=((c.any_icu==1)|(c.eeg_icd==1)).astype(int)
c['n_modalities']=c.has_ceeg+c.has_spot+c.has_bis
c['ceeg_dur_h']=c.stay_id.map(ceeg_dur)
for name,ser in [('ceeg',ceeg_first),('spot',spot_first),('bis',bis_first)]:
    c[f'{name}_lat_h']=(c.stay_id.map(ser)-c['intime']).dt.total_seconds()/3600
c['any_first_h']=c[['ceeg_lat_h','spot_lat_h','bis_lat_h']].min(axis=1)
c=c.merge(ctx,on='stay_id',how='left')
for col in ['sed','nmb','vaso','vent']: c[col]=c[col].fillna(0).astype(int)

def mix(r):
    parts=[m for m,f in [('cEEG',r.has_ceeg),('spotEEG',r.has_spot),('BIS',r.has_bis)] if f]
    if parts: return '+'.join(parts)
    if r.eeg_icd: return 'EEG_ICDonly'
    return 'none'
c['modality_mix']=c.apply(mix, axis=1)
c.to_parquet(f"{OUT}/analysis.parquet", index=False)

s={'n':int(len(c)),'any_pct':round(100*c.has_any.mean(),1),'none_pct':round(100*(1-c.has_any.mean()),1),
   'any_icu':int(c.any_icu.sum()),'any_icu_pct':round(100*c.any_icu.mean(),1),
   'eeg_icd':int(c.eeg_icd.sum()),'icd_only_new':int(((c.any_icu==0)&(c.eeg_icd==1)).sum()),
   'has_ceeg':int(c.has_ceeg.sum()),'has_spot':int(c.has_spot.sum()),'has_bis':int(c.has_bis.sum()),
   'modality_mix':c.modality_mix.value_counts().to_dict(),
   'median_any_lat_monitored_h':round(float(c.loc[c.has_any==1,'any_first_h'].median()),1),
   'neg_latencies':int((c['any_first_h']<0).sum()),
   'ceeg_dur_median_h':round(float(c['ceeg_dur_h'].median(skipna=True)),1),
   'sed_pct':round(100*c.sed.mean(),1),'vent_pct':round(100*c.vent.mean(),1),
   'nmb_pct':round(100*c.nmb.mean(),1),'vaso_pct':round(100*c.vaso.mean(),1)}
open(f"{OUT}/_check04.json","w").write(json.dumps(s,indent=2))
print(json.dumps(s,indent=2))
