import gzip, csv, json, pandas as pd
BASE="/path/to/mimic-iv-3.1"
ROOT="."; OUT=f"{ROOT}/output/intermediate"
coh=pd.read_parquet(f"{OUT}/cohort.parquet"); coh_hadm={str(h) for h in coh['hadm_id']}

# Discover ALL EEG procedure codes from the dictionary (robust vs hardcoding):
#  ICD-9 89.14 (EEG), 89.19 (video/radio-telemetered EEG monitoring)
#  ICD-10-PCS: measurement/monitoring of CENTRAL NERVOUS ELECTRICAL ACTIVITY (EEG)
eeg_icd_codes={'8914','8919'}
with gzip.open(f"{BASE}/hosp/d_icd_procedures.csv.gz","rt") as f:
    for r in csv.DictReader(f):
        lab=r['long_title'].lower()
        if 'electroencephalographic' in lab or 'central nervous electrical activity' in lab:
            eeg_icd_codes.add(r['icd_code'].strip())

eeg_hadm=set()
with gzip.open(f"{BASE}/hosp/procedures_icd.csv.gz","rt") as f:
    for r in csv.DictReader(f):
        if r['icd_code'].strip().strip('"') in eeg_icd_codes and str(r['hadm_id']) in coh_hadm:
            eeg_hadm.add(str(r['hadm_id']))

# CPT/HCPCS EEG codes (completeness)
CPT={'95816','95819','95812','95813','95822','95955','95950','95951','95953','95956','95957'}
CPT|={str(x) for x in range(95700,95727)}
cpt_hadm=set()
with gzip.open(f"{BASE}/hosp/hcpcsevents.csv.gz","rt") as f:
    for r in csv.DictReader(f):
        code=str(r.get('hcpcs_cd','')).strip()
        if code in CPT and str(r['hadm_id']) in coh_hadm: cpt_hadm.add(str(r['hadm_id']))

eeg_other=eeg_hadm|cpt_hadm
pd.DataFrame({'hadm_id':sorted(eeg_other)}).to_parquet(f"{OUT}/eeg_icd_hadm.parquet", index=False)
out={'n_eeg_icd_codes_discovered':len(eeg_icd_codes),'eeg_icd_proc_hadm':len(eeg_hadm),
     'eeg_cpt_hadm':len(cpt_hadm),'eeg_other_total':len(eeg_other)}
open(f"{OUT}/_check02b.json","w").write(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
