import gzip, csv, pandas as pd, numpy as np
BASE="/path/to/mimic-iv-3.1"
OUT="./output/intermediate"

# 1) qualifying hospitalizations by ICD (cardiac arrest / anoxic brain injury)
def qualifies(code, ver):
    c=code.strip().strip('"').upper()
    if ver=='9':  return c=='4275' or c=='3481'
    if ver=='10': return c.startswith('I46') or c=='G931'
    return False

qual_hadm=set(); anoxic_specific=set()  # G931/3481 = anoxic brain damage subgroup
with gzip.open(f"{BASE}/hosp/diagnoses_icd.csv.gz","rt") as f:
    for r in csv.DictReader(f):
        c=r['icd_code'].strip().strip('"').upper(); v=r['icd_version']
        if qualifies(r['icd_code'], v):
            qual_hadm.add(r['hadm_id'])
            if c in ('G931','3481'): anoxic_specific.add(r['hadm_id'])
print("qualifying hadm:", len(qual_hadm), "| anoxic-specific:", len(anoxic_specific))

pat=pd.read_csv(f"{BASE}/hosp/patients.csv.gz",
    usecols=['subject_id','gender','anchor_age','anchor_year_group','dod'])
adm=pd.read_csv(f"{BASE}/hosp/admissions.csv.gz",
    usecols=['subject_id','hadm_id','admittime','dischtime','deathtime',
             'hospital_expire_flag','discharge_location','race','insurance','admission_type'])
icu=pd.read_csv(f"{BASE}/icu/icustays.csv.gz",
    usecols=['subject_id','hadm_id','stay_id','first_careunit','last_careunit','intime','outtime','los'])

qh={str(h) for h in qual_hadm}
icu=icu[icu['hadm_id'].astype(str).isin(qh)].copy()
icu['intime']=pd.to_datetime(icu['intime']); icu['outtime']=pd.to_datetime(icu['outtime'])
icu=icu.sort_values('intime').groupby('hadm_id', as_index=False).first()  # index ICU stay per hadm

df=(icu.merge(pat,on='subject_id',how='left')
        .merge(adm,on=['subject_id','hadm_id'],how='left'))
df=df[df['anchor_age']>=18].copy()
df['neuro_unit']=df['first_careunit'].str.contains('Neuro', case=False, na=False)
df['anoxic_specific']=df['hadm_id'].astype(str).isin({str(h) for h in anoxic_specific}).astype(int)
df['admittime']=pd.to_datetime(df['admittime'])
df.to_parquet(f"{OUT}/cohort.parquet", index=False)

print("[VALIDATE]")
print("index ICU stays (adult):", len(df))
print("unique subjects:", df['subject_id'].nunique())
print("anoxic-specific stays:", int(df['anoxic_specific'].sum()))
print("in-hosp mortality %:", round(100*df['hospital_expire_flag'].mean(),1))
print("neuro first-unit %:", round(100*df['neuro_unit'].mean(),1))
print("median age:", float(df['anchor_age'].median()), "| female %:", round(100*(df['gender']=='F').mean(),1))
print("era groups:", df['anchor_year_group'].value_counts().to_dict())
print("top care units:", df['first_careunit'].value_counts().head(8).to_dict())
assert df['stay_id'].is_unique, "stay_id not unique"
