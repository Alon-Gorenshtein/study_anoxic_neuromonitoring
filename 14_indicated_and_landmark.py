"""Build (a) worst GCS in first 24h + TTM/cooling flag, (b) first-24h landmarked organ-support
exposures (started within 24h of ICU intime, i.e. a baseline window before most monitoring).
Outputs clinical.parquet merged keys for the EEG-indicated subgroup and the landmarked model."""
import gzip, csv, subprocess, json, pandas as pd, numpy as np
from datetime import datetime
BASE="/path/to/mimic-iv-3.1"
ROOT="."; OUT=f"{ROOT}/output/intermediate"
coh=pd.read_parquet(f"{OUT}/cohort.parquet").copy()
coh['stay_id']=coh['stay_id'].astype(str); coh['intime']=pd.to_datetime(coh['intime'])
intime={r.stay_id:r.intime for r in coh.itertuples()}
stays=set(intime)

def parse(t):
    try: return datetime.fromisoformat(t)
    except: return None

# ---- chartevents pass: GCS components (220739 eye,223900 verbal,223901 motor) + cooling (224106) within 24h ----
GCS={'220739':'eye','223900':'verbal','223901':'motor'}
gcs_vals={s:{'eye':[], 'verbal':[], 'motor':[]} for s in stays}
cooling=set()
COOL={'224106','225052','227627','227632','227634'}
p=subprocess.Popen(f"gzcat '{BASE}/icu/chartevents.csv.gz'", shell=True, stdout=subprocess.PIPE, text=True)
for line in p.stdout:
    parts=line.split(',')
    if len(parts)<10: continue
    stay=parts[2]; item=parts[6]
    if stay not in stays: continue
    if item in GCS or item in COOL:
        ct=parse(parts[4]); it0=intime[stay]
        if ct is None: continue
        dh=(ct-it0).total_seconds()/3600
        if -2<=dh<=24:
            if item in COOL: cooling.add(stay)
            elif item in GCS:
                try: gcs_vals[stay][GCS[item]].append(float(parts[8]))
                except: pass
p.wait()

def worst_total(d):
    if not (d['eye'] and d['verbal'] and d['motor']): return np.nan
    return min(d['eye'])+min(d['verbal'])+min(d['motor'])  # worst (lowest) of each component
rows=[]
for s in stays:
    wg=worst_total(gcs_vals[s])
    rows.append({'stay_id':s,'worst_gcs_24h':wg,'ttm':int(s in cooling)})
clin=pd.DataFrame(rows)

# ---- inputevents pass: earliest start of sed/nmb/vaso within 24h ----
SED={'221385','221668','221712','221744','225942','222168','225150','229420','225156','227460'}
NMB={'221555','222062','229233'}
VASO={'221906','221289','222315','221749','221662','229617'}
first={s:{'sed':None,'nmb':None,'vaso':None} for s in stays}
with gzip.open(f"{BASE}/icu/inputevents.csv.gz","rt") as f:
    rd=csv.reader(f); h=next(rd); si=h.index('stay_id'); st=h.index('starttime'); it=h.index('itemid')
    for row in rd:
        s=row[si]
        if s not in stays: continue
        i=row[it]; cat='sed' if i in SED else 'nmb' if i in NMB else 'vaso' if i in VASO else None
        if not cat: continue
        ts=parse(row[st])
        if ts and (first[s][cat] is None or ts<first[s][cat]): first[s][cat]=ts
# vent from procedureevents
vent_first={s:None for s in stays}
with gzip.open(f"{BASE}/icu/procedureevents.csv.gz","rt") as f:
    rd=csv.reader(f); h=next(rd); si=h.index('stay_id'); st=h.index('starttime'); it=h.index('itemid')
    for row in rd:
        s=row[si]
        if s in stays and row[it] in ('225792','225794'):
            ts=parse(row[st])
            if ts and (vent_first[s] is None or ts<vent_first[s]): vent_first[s]=ts
def within24(s,cat):
    ts=first[s][cat] if cat!='vent' else vent_first[s]
    if ts is None: return 0
    return int((ts-intime[s]).total_seconds()/3600 <= 24)
for cat in ['sed','nmb','vaso']:
    clin[f'{cat}_24h']=clin['stay_id'].map(lambda s: within24(s,cat))
clin['vent_24h']=clin['stay_id'].map(lambda s: within24(s,'vent'))
clin.to_parquet(f"{OUT}/clinical.parquet", index=False)

s={'n':int(len(clin)),'gcs_available':int(clin['worst_gcs_24h'].notna().sum()),
   'gcs_le8':int((clin['worst_gcs_24h']<=8).sum()),'ttm':int(clin['ttm'].sum()),
   'vent24':int(clin['vent_24h'].sum()),'sed24':int(clin['sed_24h'].sum()),
   'nmb24':int(clin['nmb_24h'].sum()),'vaso24':int(clin['vaso_24h'].sum())}
open(f"{OUT}/_check14.json","w").write(json.dumps(s,indent=2))
print(json.dumps(s,indent=2))
