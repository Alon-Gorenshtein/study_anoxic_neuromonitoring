import gzip, csv, subprocess, pandas as pd, numpy as np
BASE="/path/to/mimic-iv-3.1"
ROOT="."; OUT=f"{ROOT}/output/intermediate"
cohort=pd.read_parquet(f"{OUT}/cohort.parquet")
stays={str(s) for s in cohort['stay_id']}

# procedureevents: cEEG 229614 (spans), spot EEG 221223 (point markers)
proc=[]
with gzip.open(f"{BASE}/icu/procedureevents.csv.gz","rt") as f:
    rd=csv.reader(f); h=next(rd)
    si=h.index('stay_id'); st=h.index('starttime'); et=h.index('endtime'); it=h.index('itemid')
    for row in rd:
        if row[it] in ('229614','221223') and row[si] in stays:
            proc.append((row[si], row[it], row[st], row[et]))
proc=pd.DataFrame(proc, columns=['stay_id','itemid','starttime','endtime'])
proc['starttime']=pd.to_datetime(proc['starttime']); proc['endtime']=pd.to_datetime(proc['endtime'])

# BIS 228444 via chartevents (positional parse; early cols are comma-free; BIS value numeric)
bis=[]
p=subprocess.Popen(f"gzcat '{BASE}/icu/chartevents.csv.gz'", shell=True, stdout=subprocess.PIPE, text=True)
for line in p.stdout:
    parts=line.split(',')
    if len(parts)>9 and parts[6]=='228444' and parts[2] in stays:
        bis.append((parts[2], parts[4], parts[8]))
p.wait()
bis=pd.DataFrame(bis, columns=['stay_id','charttime','valuenum'])
bis['charttime']=pd.to_datetime(bis['charttime'], errors='coerce')
bis['valuenum']=pd.to_numeric(bis['valuenum'], errors='coerce')

proc.to_parquet(f"{OUT}/proc_events.parquet", index=False)
bis.to_parquet(f"{OUT}/bis_events.parquet", index=False)

import json
s={'cohort_ceeg_stays':int(proc[proc.itemid=='229614'].stay_id.nunique()),
   'cohort_spot_stays':int(proc[proc.itemid=='221223'].stay_id.nunique()),
   'cohort_bis_stays':int(bis.dropna(subset=['valuenum']).stay_id.nunique()),
   'bis_readings':int(bis['valuenum'].notna().sum()),
   'ceeg_events':int((proc.itemid=='229614').sum()),
   'spot_events':int((proc.itemid=='221223').sum())}
open(f"{OUT}/_check02.json","w").write(json.dumps(s,indent=2))
print("[VALIDATE]"); print(json.dumps(s,indent=2))
