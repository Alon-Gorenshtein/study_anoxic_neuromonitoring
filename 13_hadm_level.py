"""Hospitalization-level monitoring sensitivity: any monitoring in ANY ICU stay of the qualifying hadm
(vs the index-stay-only primary). Honest recomputation, not the reviewer's quoted figure."""
import gzip, csv, subprocess, json, pandas as pd
BASE="/path/to/mimic-iv-3.1"
ROOT="."; OUT=f"{ROOT}/output/intermediate"
coh=pd.read_parquet(f"{OUT}/cohort.parquet"); qual_hadm={str(h) for h in coh['hadm_id']}

# all ICU stays belonging to qualifying hadms (not just the index stay)
stay2hadm={}
with gzip.open(f"{BASE}/icu/icustays.csv.gz","rt") as f:
    rd=csv.DictReader(f)
    for r in rd:
        if str(r['hadm_id']) in qual_hadm: stay2hadm[str(r['stay_id'])]=str(r['hadm_id'])
allstays=set(stay2hadm)

# procedureevents EEG/cEEG across all those stays
mon_hadm=set()
with gzip.open(f"{BASE}/icu/procedureevents.csv.gz","rt") as f:
    rd=csv.reader(f); h=next(rd); si=h.index('stay_id'); it=h.index('itemid')
    for row in rd:
        if row[it] in ('229614','221223') and row[si] in allstays:
            mon_hadm.add(stay2hadm[row[si]])
# BIS across all those stays (chartevents pass)
p=subprocess.Popen(f"gzcat '{BASE}/icu/chartevents.csv.gz'", shell=True, stdout=subprocess.PIPE, text=True)
for line in p.stdout:
    parts=line.split(',')
    if len(parts)>9 and parts[6]=='228444' and parts[2] in allstays:
        try:
            v=float(parts[8])
            if 0<v<=100: mon_hadm.add(stay2hadm[parts[2]])
        except: pass
p.wait()
# add ICD/CPT hadm-level EEG (already hadm-level)
eeg_icd=pd.read_parquet(f"{OUT}/eeg_icd_hadm.parquet"); mon_hadm|={str(x) for x in eeg_icd['hadm_id']}

from statsmodels.stats.proportion import proportion_confint
n=len(qual_hadm); k=len(mon_hadm & qual_hadm)
lo,hi=proportion_confint(k,n,method='wilson')
# index-stay primary for comparison
idx_k=int(pd.read_parquet(f"{OUT}/analysis.parquet").has_any.sum())
out={'n_hadm':n,'monitored_hadm':k,'hadm_pct':round(100*k/n,1),'hadm_ci':[round(100*lo,1),round(100*hi,1)],
     'index_stay_monitored':idx_k,'index_stay_pct':round(100*idx_k/n,1),
     'extra_from_nonindex_stays':k-idx_k}
json.dump(out, open(f"{OUT}/_check13_hadm.json","w"), indent=2)
print(json.dumps(out,indent=2))
