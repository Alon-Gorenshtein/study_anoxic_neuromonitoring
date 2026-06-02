import pandas as pd, numpy as np, json
import statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests
ROOT="."
d=pd.read_parquet(f"{ROOT}/output/intermediate/analysis.parquet").copy()
d['neuro_unit']=d['neuro_unit'].astype(int); d['female']=(d['gender']=='F').astype(int)
for c in ['vent','sed','nmb','vaso']: d[c]=d[c].fillna(0).astype(int)
d['era']=d['anchor_year_group'].astype(str).str.strip().astype('category')
d['age10']=d['anchor_age']/10.0  # per-decade for interpretable OR

def fit(formula, data):
    m=smf.logit(formula, data=data).fit(disp=0)
    ors=np.exp(m.params); ci=np.exp(m.conf_int())
    return m,{k:{'OR':round(float(ors[k]),3),'CI':[round(float(ci.loc[k,0]),3),round(float(ci.loc[k,1]),3)],
                 'p':float(m.pvalues[k])} for k in m.params.index}

# PRIMARY model = full organ-support set (vent+sed+nmb+vaso). Reviewers showed the single-predictor
# vent OR was inflated by omitting collinear, captured support markers (NMB the strongest unadjusted).
m,model=fit("has_any ~ neuro_unit + age10 + female + vent + sed + nmb + vaso + C(era)", d)
# Parsimonious model (vent only) retained for transparency / comparison
_,model_vent_only=fit("has_any ~ neuro_unit + age10 + female + vent + C(era)", d)
# Robustness: exclude 2020-2022 (MIMIC ICU-module data-completeness artifact)
d_ex=d[d['era'].astype(str)!='2020 - 2022']
m_ex,model_excl=fit("has_any ~ neuro_unit + age10 + female + vent + sed + nmb + vaso", d_ex)
# collinearity
collin={'vent_sed_phi':round(float(np.corrcoef(d.vent,d.sed)[0,1]),3),
        'vent_vaso_phi':round(float(np.corrcoef(d.vent,d.vaso)[0,1]),3),
        'vent_nmb_phi':round(float(np.corrcoef(d.vent,d.nmb)[0,1]),3)}

res=json.load(open(f"{ROOT}/output/results_digest.json"))
pfam={}
for k,v in res.get('table1',{}).items():
    if isinstance(v,dict) and 'p' in v: pfam[f'table1.{k}']=v['p']
for k,v in model.items():
    if k!='Intercept': pfam[f'model.{k}']=v['p']
keys=list(pfam); pv=[pfam[k] for k in keys]
rej,padj,_,_=multipletests(pv, method='fdr_bh')
bh={keys[i]:{'p':pv[i],'p_adj':round(float(padj[i]),4),'sig_fdr05':bool(rej[i])} for i in range(len(keys))}
stats={'model_logit_any_monitoring':model,                # PRIMARY = full organ-support
       'model_vent_only':model_vent_only,                 # parsimonious comparison
       'model_excl_2020_2022':model_excl,'n_model_excl':int(m_ex.nobs),
       'collinearity':collin,'n_model':int(m.nobs),'bh_primary_family':bh}
json.dump(stats, open(f"{ROOT}/output/stats_digest.json","w"), indent=2)

s='FULL MODEL n=%d || vent=%.2f%s nmb=%.2f%s sed=%.2f%s vaso=%.2f || age10=%.2f neuro=%.2f%s || excl2020 vent=%.2f'%(
 int(m.nobs),model['vent']['OR'],model['vent']['CI'],model['nmb']['OR'],model['nmb']['CI'],
 model['sed']['OR'],model['sed']['CI'],model['vaso']['OR'],model['age10']['OR'],
 model['neuro_unit']['OR'],model['neuro_unit']['CI'],model_excl['vent']['OR'])
open('/tmp/t8.txt','w').write(s)
print(s)
