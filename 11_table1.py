import pandas as pd, numpy as np, json
from scipy.stats import chi2_contingency, kruskal
ROOT="."
d=pd.read_parquet(f"{ROOT}/output/intermediate/analysis.parquet").copy()
d['female']=(d['gender']=='F').astype(int)
g=d['has_any']
def med(s):
    s=s.dropna(); return f"{s.median():.1f} ({s.quantile(.25):.1f}-{s.quantile(.75):.1f})"
def medage(s):
    s=s.dropna(); return f"{s.median():.0f} ({s.quantile(.25):.0f}-{s.quantile(.75):.0f})"
def pct(mask, sub=None):
    base=d if sub is None else d[sub]
    k=int(mask[base.index].sum()); n=len(base); return f"{k} ({100*k/n:.1f})"
def catp(col):
    t=pd.crosstab(d[col], g); chi2,p,_,_=chi2_contingency(t.values)
    n=t.values.sum(); r,k=t.values.shape; v=np.sqrt(chi2/(n*(min(r,k)-1)))
    return p,v
def contp(col):
    a=d.loc[g==0,col].dropna(); b=d.loc[g==1,col].dropna()
    H,p=kruskal(a,b); n=len(a)+len(b); e=(H-1)/(n-2); return p,e

rows=[]
def fmtp(p): return "<.001" if p<0.001 else f"{p:.3f}".lstrip('0')
# n
rows.append(["No. of admissions", f"{len(d)}", f"{(g==0).sum()}", f"{(g==1).sum()}", "", ""])
# age
rows.append(["Age, median (IQR), y", medage(d['anchor_age']), medage(d.loc[g==0,'anchor_age']), medage(d.loc[g==1,'anchor_age']), *(lambda pe:[fmtp(pe[0]), f"{pe[1]:.3f}".lstrip('0')])(contp('anchor_age'))])
# female
pe=catp('female'); rows.append(["Female sex, No. (%)", pct(d['female']==1), pct(d['female']==1,g==0), pct(d['female']==1,g==1), fmtp(pe[0]), f"{pe[1]:.3f}".lstrip('0')])
# neuro unit
d['neuro_int']=d['neuro_unit'].astype(int); pe=catp('neuro_int')
rows.append(["Neurological ICU, No. (%)", pct(d['neuro_int']==1), pct(d['neuro_int']==1,g==0), pct(d['neuro_int']==1,g==1), fmtp(pe[0]), f"{pe[1]:.3f}".lstrip('0')])
for col,lab in [('vent','Mechanical ventilation, No. (%)'),('sed','Continuous sedation, No. (%)'),
                ('nmb','Neuromuscular blockade, No. (%)'),('vaso','Vasopressors, No. (%)')]:
    pe=catp(col); rows.append([lab, pct(d[col]==1), pct(d[col]==1,g==0), pct(d[col]==1,g==1), fmtp(pe[0]), f"{pe[1]:.3f}".lstrip('0')])
pe=catp('hospital_expire_flag')
rows.append(["In-hospital death, No. (%)", pct(d['hospital_expire_flag']==1), pct(d['hospital_expire_flag']==1,g==0), pct(d['hospital_expire_flag']==1,g==1), fmtp(pe[0]), f"{pe[1]:.3f}".lstrip('0')])
pe=contp('los'); rows.append(["ICU length of stay, median (IQR), d", med(d['los']), med(d.loc[g==0,'los']), med(d.loc[g==1,'los']), fmtp(pe[0]), f"{pe[1]:.3f}".lstrip('0')])

t1=pd.DataFrame(rows, columns=['Characteristic','Overall','No monitoring','Any monitoring','P value','Effect size'])
t1.to_csv(f"{ROOT}/output/tables/table1.csv", index=False)
# markdown
md='| '+' | '.join(t1.columns)+' |\n|'+'|'.join(['---']*len(t1.columns))+'|\n'
for _,r in t1.iterrows(): md+='| '+' | '.join(str(x) for x in r)+' |\n'
open(f"{ROOT}/output/tables/table1.md","w").write(md)
print("TABLE1_DONE rows="+str(len(t1)))
