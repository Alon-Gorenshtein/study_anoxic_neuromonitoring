import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.lines as mlines
import numpy as np, pandas as pd, json
from pathlib import Path
from lifelines import AalenJohansenFitter

plt.rcParams.update({
    'font.family':'sans-serif','font.sans-serif':['Helvetica','Helvetica Neue','Arial','DejaVu Sans'],
    'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':True,
    'pdf.fonttype':42,'ps.fonttype':42,
})
BLUE='#00468B'; GREY='#ADB6B6'; SALMON='#FDAF91'; LABEL='#2B2B2B'; MUTED='#6B7280'
TEAL='#1B9E9E'; NAVY='#1F2A44'
ROOT="."
FIG=Path(f"{ROOT}/output/figures"); FIG.mkdir(parents=True, exist_ok=True)
res=json.load(open(f"{ROOT}/output/results_digest.json")); stx=json.load(open(f"{ROOT}/output/stats_digest.json"))
d=pd.read_parquet(f"{ROOT}/output/intermediate/analysis.parquet")

def save(fig,name):
    fig.savefig(FIG/f"{name}.pdf", dpi=600, bbox_inches='tight', pad_inches=0.15)
    fig.savefig(FIG/f"{name}.png", dpi=600, bbox_inches='tight', pad_inches=0.15)
    plt.close(fig)

# ============ FIGURE 1: the monitoring gap + modality mix ============
ce=res['census']
fig,(ax1,ax2)=plt.subplots(1,2,figsize=(9.2,4.0),gridspec_kw={'width_ratios':[1,1.25]})
# Panel a: stacked horizontal bar none vs any
none_pct=ce['none_pct']; any_pct=ce['any_pct']
ax1.barh([0], [none_pct], color=GREY, edgecolor='white')
ax1.barh([0], [any_pct], left=[none_pct], color=BLUE, edgecolor='white')
ax1.set_xlim(0,100); ax1.set_ylim(-0.6,0.6); ax1.set_yticks([])
ax1.spines['left'].set_visible(False)
ax1.set_xlabel('Patients (%)', fontsize=10.5)
ax1.text(none_pct/2, 0, f"No objective\nbrain monitoring\n{none_pct:.1f}%", ha='center', va='center',
         color='white', fontsize=11, fontweight='bold')
ax1.text(none_pct+any_pct/2, 0.0, f"Any\n{any_pct:.1f}%", ha='center', va='center', color='white', fontsize=10, fontweight='bold')
ax1.text(0,0.78, 'a', transform=ax1.transAxes, fontsize=14, fontweight='bold', color=LABEL)
ax1.text(0.5,-0.32, f"n = {ce['n']:,} post–cardiac-arrest / anoxic-coma ICU stays",
         transform=ax1.transAxes, ha='center', fontsize=8.5, color=MUTED)
for s in ['top','right']: ax1.spines[s].set_visible(False)
ax1.spines['bottom'].set_color('#9CA3AF')

# Panel b: modality mix bar (exclude 'none')
mix=ce['modality_mix']; order=['spotEEG','BIS','cEEG','EEG_ICDonly','spotEEG+BIS','cEEG+BIS','cEEG+spotEEG','cEEG+spotEEG+BIS']
labels_map={'spotEEG':'Routine EEG only','BIS':'BIS only','cEEG':'Continuous EEG only',
            'EEG_ICDonly':'EEG (ICD-coded only)',
            'spotEEG+BIS':'Routine EEG + BIS','cEEG+BIS':'cEEG + BIS','cEEG+spotEEG':'cEEG + routine EEG',
            'cEEG+spotEEG+BIS':'All three'}
items=[(labels_map[k], mix.get(k,0)) for k in order if mix.get(k,0)>0]
items=sorted(items, key=lambda x:x[1])
ys=np.arange(len(items)); vals=[v for _,v in items]; labs=[l for l,_ in items]
cols=[BLUE if 'cEEG' in l or 'three' in l else (TEAL if 'BIS' in l else GREY) for l in labs]
ax2.barh(ys, vals, color=cols, edgecolor='white', height=0.66)
for y,v in zip(ys,vals):
    ax2.text(v+max(vals)*0.015, y, f"{v} ({100*v/ce['n']:.1f}%)", va='center', fontsize=8.6, color=LABEL)
ax2.set_yticks(ys); ax2.set_yticklabels(labs, fontsize=9.2)
ax2.set_xlim(0, max(vals)*1.22); ax2.set_xlabel('ICU stays (n)', fontsize=10.5)
ax2.text(-0.02,1.04, 'b', transform=ax2.transAxes, fontsize=14, fontweight='bold', color=LABEL)
ax2.spines['bottom'].set_color('#9CA3AF'); ax2.spines['left'].set_color('#9CA3AF')
ax2.set_title('')
fig.tight_layout(w_pad=2.5)
save(fig,'Figure1_monitoring_gap')

# ============ FIGURE 2: competing-risks cumulative incidence ============
np.random.seed(20260531)  # match script 06 (AalenJohansen jitters tied times)
dd=d.copy(); dd['los_h']=dd['los']*24.0; dd['t_mon']=dd['any_first_h'].clip(lower=0)
def code(r):
    if r.any_icu==1 and pd.notna(r.t_mon) and r.t_mon<=r.los_h: return (r.t_mon,1)
    if r.hospital_expire_flag==1: return (max(r.los_h,0.01),2)  # death anywhere in hospital
    return (max(r.los_h,0.01),3)
te=dd.apply(code,axis=1,result_type='expand'); dd['T']=te[0]; dd['E']=te[1].astype(int)
dd=dd[dd['T'].notna()&(dd['T']>=0)]
fig,ax=plt.subplots(figsize=(6.2,4.4))
tgrid=np.linspace(0,72,289)
colmap=[(1,'Objective brain monitoring initiated',BLUE),(2,'In-hospital death',NAVY),(3,'Discharged alive from ICU',GREY)]
for ev,lab,col in colmap:
    ajf=AalenJohansenFitter()
    ajf.fit(dd['T'],dd['E'],event_of_interest=ev)
    cif=ajf.cumulative_density_; c=cif.columns[0]
    yv=[float(cif[cif.index<=t][c].iloc[-1])*100 if (cif.index<=t).any() else 0.0 for t in tgrid]
    ax.plot(tgrid,yv,color=col,lw=2.2,label=lab)
    ax.text(72.5, yv[-1], f"{yv[-1]:.0f}%", color=col, fontsize=9, va='center', fontweight='bold')
ax.set_xlim(0,78); ax.set_ylim(0,55); ax.set_xticks([0,12,24,48,72])
ax.set_xlabel('Hours since ICU admission', fontsize=10.5)
ax.set_ylabel('Cumulative incidence (%)', fontsize=10.5)
ax.grid(axis='y', color='#F3F4F6', lw=0.6, zorder=0)
ax.spines['bottom'].set_color('#9CA3AF'); ax.spines['left'].set_color('#9CA3AF')
ax.legend(loc='upper left', fontsize=9, frameon=False, bbox_to_anchor=(0.02,0.99))
save(fig,'Figure2_competing_risks')

# ============ FIGURE 3: adjusted associations (forest) — full organ-support model ============
m=stx['model_logit_any_monitoring']
terms=[('vent','Mechanical ventilation'),('nmb','Neuromuscular blockade'),
       ('sed','Continuous sedation'),('vaso','Vasopressors'),
       ('age10','Age (per 10 years)'),('neuro_unit','Neuro-ICU (vs other)'),('female','Female sex')]
rows=[(lab,m[k]['OR'],m[k]['CI'][0],m[k]['CI'][1],m[k]['p']) for k,lab in terms]
fig,ax=plt.subplots(figsize=(6.8,4.2))
ys=np.arange(len(rows))[::-1]
for y,(lab,orr,lo,hi,p) in zip(ys,rows):
    ax.plot([lo,hi],[y,y],color=BLUE,lw=2)
    ax.plot(orr,y,'o',color=BLUE,ms=7,markeredgecolor='white',markeredgewidth=0.8)
    star='' if p>=0.05 else ('***' if p<0.001 else ('**' if p<0.01 else '*'))
    ax.text(hi*1.06, y, f"{orr:.2f} ({lo:.2f}–{hi:.2f}){(' '+star) if star else ''}", va='center', fontsize=8.8, color=LABEL)
ax.axvline(1.0, color='#9CA3AF', ls='--', lw=0.8)
ax.set_xscale('log'); ax.set_xlim(0.2, 30)
ax.set_xticks([0.5,1,2,5,10,20]); ax.set_xticklabels(['0.5','1','2','5','10','20'])
ax.set_yticks(ys); ax.set_yticklabels([r[0] for r in rows], fontsize=9.6)
ax.set_xlabel('Adjusted odds ratio for receipt of any objective monitoring (95% CI)', fontsize=9.8)
ax.spines['bottom'].set_color('#9CA3AF'); ax.spines['left'].set_visible(False)
ax.tick_params(axis='y', length=0)
ax.text(-0.02,1.06,'',transform=ax.transAxes)
fig.tight_layout()
save(fig,'Figure3_adjusted_associations')

print("FIGURES_DONE", [p.name for p in sorted(FIG.glob('*.png'))])
