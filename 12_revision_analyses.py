"""Recompute every reviewer claim independently before trusting it. Emit revision_digest.json."""
import pandas as pd, numpy as np, json
np.random.seed(20260531)  # seed AalenJohansen jitter for reproducibility
import statsmodels.formula.api as smf
from statsmodels.stats.proportion import proportion_confint
from lifelines import AalenJohansenFitter
ROOT="."
d=pd.read_parquet(f"{ROOT}/output/intermediate/analysis.parquet").copy()
def wci(k,n): lo,hi=proportion_confint(k,n,method='wilson'); return [round(100*lo,1),round(100*hi,1)]
R={}

# ---- (A) Diagnostic-EEG (exclude BIS): routine + cEEG + ICD/CPT-only ----
d['diag_eeg']=((d.has_ceeg==1)|(d.has_spot==1)|(d.eeg_icd==1)).astype(int)
k=int(d.diag_eeg.sum()); n=len(d)
R['diagnostic_eeg']={'k':k,'n':n,'pct':round(100*k/n,1),'ci':wci(k,n)}
# BIS-only patients: among has_bis & not (ceeg/spot/icd), how many on NMB / vent
bis_only=d[(d.has_bis==1)&(d.has_ceeg==0)&(d.has_spot==0)&(d.eeg_icd==0)]
R['bis_only']={'n':int(len(bis_only)),'pct_nmb':round(100*bis_only.nmb.mean(),1),
               'pct_vent':round(100*bis_only.vent.mean(),1),'pct_sed':round(100*bis_only.sed.mean(),1)}

# ---- (B) Competing risks with death = hospital_expire_flag (death anywhere in hospital) ----
d['los_h']=d['los']*24.0; d['t_mon']=d['any_first_h'].clip(lower=0)
def code(r):
    if r.any_icu==1 and pd.notna(r.t_mon) and r.t_mon<=r.los_h: return (r.t_mon,1)
    if r.hospital_expire_flag==1: return (max(r.los_h,0.01),2)
    return (max(r.los_h,0.01),3)
te=d.apply(code,axis=1,result_type='expand'); d['T']=te[0]; d['E']=te[1].astype(int)
dd=d[d['T'].notna()&(d['T']>=0)]
cr={'event_counts':{'monitoring':int((dd.E==1).sum()),'death':int((dd.E==2).sum()),'discharge':int((dd.E==3).sum())}}
for ev,name in [(1,'monitoring'),(2,'death'),(3,'discharge')]:
    ajf=AalenJohansenFitter(); ajf.fit(dd['T'],dd['E'],event_of_interest=ev)
    cif=ajf.cumulative_density_; col=cif.columns[0]
    for hr in [6,12,24,48,72]:
        sub=cif[cif.index<=hr]; cr[f'cif_{name}_{hr}h']=round(100*float(sub[col].iloc[-1]),1) if len(sub) else 0.0
R['competing_risks_deathflag']=cr

# ---- (C) Full organ-support logistic ----
d['neuro_unit']=d['neuro_unit'].astype(int); d['female']=(d['gender']=='F').astype(int)
for c in ['vent','sed','nmb','vaso']: d[c]=d[c].fillna(0).astype(int)
d['age10']=d['anchor_age']/10.0; d['era']=d['anchor_year_group'].astype(str).str.strip().astype('category')
m=smf.logit("has_any ~ neuro_unit + age10 + female + vent + sed + nmb + vaso + C(era)", data=d).fit(disp=0)
ors=np.exp(m.params); ci=np.exp(m.conf_int())
R['full_model']={k:{'OR':round(float(ors[k]),3),'CI':[round(float(ci.loc[k,0]),3),round(float(ci.loc[k,1]),3)],'p':float(m.pvalues[k])}
                 for k in ['vent','nmb','sed','vaso','age10','neuro_unit','female']}
# collinearity
R['collinearity']={'vent_sed_phi':round(float(np.corrcoef(d.vent,d.sed)[0,1]),3),
                   'vent_vaso_phi':round(float(np.corrcoef(d.vent,d.vaso)[0,1]),3)}

# ---- (D) Off-support denominator and gradient ----
d['support']=((d.vent==1)|(d.sed==1)).astype(int)
off=d[d.support==0]; on=d[d.support==1]
R['off_support']={'n':int(len(off)),'pct_of_cohort':round(100*len(off)/n,1),'monitored_pct':round(100*off.has_any.mean(),1),
                  'frac_of_unmonitored':round(100*((d.has_any==0)&(d.support==0)).sum()/(d.has_any==0).sum(),1)}
R['on_support']={'n':int(len(on)),'monitored_pct':round(100*on.has_any.mean(),1)}
# gradient by support count
d['supportN']=d.vent+d.sed+d.nmb+d.vaso
R['support_gradient']={str(int(s)):round(100*g.has_any.mean(),1) for s,g in d.groupby('supportN')}

# ---- (E) Era prevalence + refit excluding 2020-2022 ----
era_prev={}
for e,sub in d.groupby(d.anchor_year_group.astype(str).str.strip()):
    kk=int(sub.has_any.sum()); nn=len(sub); era_prev[e]={'n':nn,'pct':round(100*kk/nn,1),'ci':wci(kk,nn)}
R['era_prevalence']=era_prev
d2=d[d.anchor_year_group.astype(str).str.strip()!='2020 - 2022']
m2=smf.logit("has_any ~ neuro_unit + age10 + female + vent", data=d2).fit(disp=0)
o2=np.exp(m2.params); c2=np.exp(m2.conf_int())
R['model_excl_2020_2022']={k:{'OR':round(float(o2[k]),3),'CI':[round(float(c2.loc[k,0]),3),round(float(c2.loc[k,1]),3)]}
                            for k in ['vent','age10','neuro_unit']}
R['model_excl_n']=int(m2.nobs)

# ---- (F) Phenotype split arrest-only vs anoxic-specific ----
arrest_only=d[d.anoxic_specific==0]; anox=d[d.anoxic_specific==1]
R['phenotype']={'arrest_only':{'n':int(len(arrest_only)),'monitored_pct':round(100*arrest_only.has_any.mean(),1),
                               'mortality_pct':round(100*arrest_only.hospital_expire_flag.mean(),1),'los_med':round(float(arrest_only.los.median()),2)},
                'anoxic_specific':{'n':int(len(anox)),'monitored_pct':round(100*anox.has_any.mean(),1),
                               'mortality_pct':round(100*anox.hospital_expire_flag.mean(),1),'los_med':round(float(anox.los.median()),2)}}
# anoxic + on-support (vent or sed)
anox_supp=anox[anox.support==1]
R['anoxic_on_support']={'n':int(len(anox_supp)),'monitored_pct':round(100*anox_supp.has_any.mean(),1)}

json.dump(R, open(f"{ROOT}/output/revision_digest.json","w"), indent=2)
print("REVISION_DIGEST_DONE")
