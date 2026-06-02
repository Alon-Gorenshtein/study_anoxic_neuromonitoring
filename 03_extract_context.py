import gzip, csv, json, pandas as pd
BASE="/path/to/mimic-iv-3.1"
ROOT="."; OUT=f"{ROOT}/output/intermediate"
cohort=pd.read_parquet(f"{OUT}/cohort.parquet"); stays={str(s) for s in cohort['stay_id']}

SED={'221385','221668','221712','221744','225942','222168','225150','229420','225156','227460'}  # sedatives/analgesics
NMB={'221555','222062','229233'}  # cisatracurium, vecuronium, rocuronium (continuous)
VASO={'221906','221289','222315','221749','221662','229617'}  # norepi, epi, vasopressin, phenyleph, dopamine, epi.
VENT_PROC={'225792','225794'}  # invasive / non-invasive ventilation (procedureevents)

flags={s:{'sed':0,'nmb':0,'vaso':0,'vent':0} for s in stays}
with gzip.open(f"{BASE}/icu/inputevents.csv.gz","rt") as f:
    rd=csv.reader(f); h=next(rd); si=h.index('stay_id'); it=h.index('itemid')
    for row in rd:
        s=row[si]
        if s in flags:
            i=row[it]
            if i in SED: flags[s]['sed']=1
            elif i in NMB: flags[s]['nmb']=1
            elif i in VASO: flags[s]['vaso']=1
with gzip.open(f"{BASE}/icu/procedureevents.csv.gz","rt") as f:
    rd=csv.reader(f); h=next(rd); si=h.index('stay_id'); it=h.index('itemid')
    for row in rd:
        s=row[si]
        if s in flags and row[it] in VENT_PROC: flags[s]['vent']=1

ctx=pd.DataFrame([{'stay_id':k, **v} for k,v in flags.items()])
ctx.to_parquet(f"{OUT}/context.parquet", index=False)
s={c:round(100*ctx[c].mean(),1) for c in ['sed','nmb','vaso','vent']}
open(f"{OUT}/_check03.json","w").write(json.dumps(s,indent=2))
print("[VALIDATE]"); print(json.dumps(s,indent=2))
