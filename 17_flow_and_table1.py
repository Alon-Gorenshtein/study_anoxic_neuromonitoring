import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import pandas as pd, numpy as np, json
from pathlib import Path
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Helvetica','Arial','DejaVu Sans'],'pdf.fonttype':42,'ps.fonttype':42})
ROOT="."; FIG=Path(f"{ROOT}/output/figures")
BLUE='#00468B'; INK='#1F2A44'; MUT='#6B7280'; FILL='#EEF1F5'; BORD='#B5BDC8'

# ----- STROBE flow diagram -----
fig,ax=plt.subplots(figsize=(7.2,6.6)); ax.set_xlim(0,10); ax.set_ylim(0,12); ax.axis('off')
def box(x,y,w,h,lines,fc=FILL):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.02,rounding_size=0.12",
        fc=fc,ec=BORD,lw=1.1))
    ax.text(x+w/2,y+h/2,'\n'.join(lines),ha='center',va='center',fontsize=9,color=INK)
def arrow(x0,y0,x1,y1):
    ax.add_patch(FancyArrowPatch((x0,y0),(x1,y1),arrowstyle='-|>',mutation_scale=14,color=MUT,lw=1.1))
box(2.0,10.6,6,1.1,['MIMIC-IV v3.1 hospitalizations with a cardiac-arrest or','anoxic-brain-injury ICD code (ICD-9 427.5/348.1; ICD-10 I46.x/G93.1)','3308 qualifying hospitalizations'])
arrow(5,10.6,5,9.9)
box(2.0,8.8,6,1.0,['Index (first) ICU stay per hospitalization,','adults ≥18 years','2822 index ICU admissions (2748 patients)'])
arrow(5,8.8,5,8.1)
# split to primary cohort + sensitivity
box(0.4,6.6,4.7,1.3,['PRIMARY analytic cohort','Anchor-year bands 2008–2019','(intact ICU-module data capture)','n = 2417'],fc='#E3EDF7')
box(5.6,6.9,4.0,1.0,['Excluded from primary:','2020–2022 band (incomplete','ICU-module capture); n = 405'],fc='#FFF3E0')
arrow(5,8.1,2.75,7.9); arrow(5,8.1,7.4,7.9)
arrow(2.75,6.6,2.75,5.9)
# endpoints
box(0.4,4.4,4.7,1.3,['Primary endpoint: diagnostic EEG','(routine + continuous + ICD)','461/2417 = 19.1%','Continuous EEG: 122/2417 = 5.0%'])
arrow(2.75,4.4,2.75,3.7)
box(0.4,2.2,4.7,1.3,['EEG-indicated subgroup','(invasive ventilation + comatose','proxy within 24 h)','n = 1599; diagnostic EEG 26.3%'],fc='#E3EDF7')
# right column: secondary
box(5.6,4.4,4.0,1.3,['Secondary / contextual:','any EEG-derived signal incl. BIS','562/2417 = 23.3%','BIS = sedation-depth monitor'])
arrow(5,3.5,5,2.0)
box(2.6,0.5,4.8,1.1,['Clinically enriched subgroups:','TTM-treated 39.6%; anoxic + indicated 41.7%'],fc='#E3EDF7')
arrow(2.75,2.2,3.6,1.6); arrow(7.6,4.4,6.4,1.6)
ax.text(5,11.85,'',ha='center')
fig.savefig(FIG/'Figure2_flow.pdf',dpi=600,bbox_inches='tight',pad_inches=0.1)
fig.savefig(FIG/'Figure2_flow.png',dpi=600,bbox_inches='tight',pad_inches=0.1); plt.close(fig)

# ----- Table 1 (pre-2020 primary cohort; overall + EEG-indicated) -----
from scipy.stats import chi2_contingency, kruskal
d=pd.read_parquet(f"{ROOT}/output/intermediate/analysis.parquet").copy(); d['stay_id']=d['stay_id'].astype(str)
clin=pd.read_parquet(f"{ROOT}/output/intermediate/clinical.parquet"); clin['stay_id']=clin['stay_id'].astype(str)
d=d.merge(clin,on='stay_id',how='left')
d['era']=d['anchor_year_group'].astype(str).str.strip(); d=d[d['era']!='2020 - 2022'].copy()
d['comatose_proxy']=(((d.worst_gcs_24h<=8)|(d.sed_24h==1))).astype(int)
d['indicated']=((d.vent_24h==1)&(d.comatose_proxy==1)).astype(int)
d['female']=(d['gender']=='F').astype(int); d['neuro']=d['neuro_unit'].astype(int)
def medi(s): s=s.dropna(); return f"{s.median():.0f} ({s.quantile(.25):.0f}-{s.quantile(.75):.0f})"
def medd(s): s=s.dropna(); return f"{s.median():.1f} ({s.quantile(.25):.1f}-{s.quantile(.75):.1f})"
def npct(sub,col): k=int(sub[col].sum()); n=len(sub); return f"{k} ({100*k/n:.1f})"
def col(sub):
    return [str(len(sub)), medi(sub['anchor_age']), npct(sub,'female'), npct(sub,'neuro'),
            npct(sub,'vent_24h'), npct(sub,'sed_24h'), npct(sub,'nmb_24h'), npct(sub,'vaso_24h'),
            npct(sub,'ttm'), f"{int((sub['worst_gcs_24h']<=8).sum())} ({100*(sub['worst_gcs_24h']<=8).mean():.1f})",
            npct(sub,'hospital_expire_flag'), medd(sub['los'])]
labels=['No. of admissions','Age, median (IQR), y','Female sex, No. (%)','Neurological ICU, No. (%)',
        'Mechanical ventilation ≤24h, No. (%)','Continuous sedation ≤24h, No. (%)','Neuromuscular blockade ≤24h, No. (%)',
        'Vasopressors ≤24h, No. (%)','Targeted temperature management, No. (%)','Worst GCS ≤8 in 24h, No. (%)',
        'In-hospital death, No. (%)','ICU length of stay, median (IQR), d']
overall=col(d); indic=col(d[d.indicated==1])
t1=pd.DataFrame({'Characteristic':labels,'All admissions':overall,'EEG-indicated subgroup':indic})
t1.to_csv(f"{ROOT}/output/tables/table1.csv",index=False)
md='| '+' | '.join(t1.columns)+' |\n|'+'|'.join(['---']*3)+'|\n'
for _,r in t1.iterrows(): md+='| '+' | '.join(str(x) for x in r)+' |\n'
open(f"{ROOT}/output/tables/table1.md","w").write(md)
print("FLOW_AND_TABLE1_DONE"); print(md)
