import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np, pandas as pd, json
import matplotlib.patches as mpatches
from pathlib import Path
np.random.seed(20260531)
from lifelines import AalenJohansenFitter
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Helvetica','Arial','DejaVu Sans'],
 'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'ps.fonttype':42})
BLUE='#00468B'; GREY='#ADB6B6'; SALMON='#FDAF91'; LABEL='#2B2B2B'; MUTED='#6B7280'; TEAL='#1B9E9E'; NAVY='#1F2A44'; GREEN='#1B7340'
ROOT="."; FIG=Path(f"{ROOT}/output/figures")
r2=json.load(open(f"{ROOT}/output/revision2_digest.json")); st=json.load(open(f"{ROOT}/output/stats_digest.json"))
d=pd.read_parquet(f"{ROOT}/output/intermediate/analysis.parquet").copy(); d['stay_id']=d['stay_id'].astype(str)
clin=pd.read_parquet(f"{ROOT}/output/intermediate/clinical.parquet"); clin['stay_id']=clin['stay_id'].astype(str)
d=d.merge(clin,on='stay_id',how='left')
d['era']=d['anchor_year_group'].astype(str).str.strip(); d['pre2020']=(d['era']!='2020 - 2022').astype(int)
d['diag_eeg']=((d.has_ceeg==1)|(d.has_spot==1)|(d.eeg_icd==1)).astype(int)
d['comatose_proxy']=(((d.worst_gcs_24h<=8)|(d.sed_24h==1))).astype(int)
d['eeg_indicated']=((d.vent_24h==1)&(d.comatose_proxy==1)).astype(int)
def save(fig,name):
    fig.savefig(FIG/f"{name}.pdf",dpi=600,bbox_inches='tight',pad_inches=0.15)
    fig.savefig(FIG/f"{name}.png",dpi=600,bbox_inches='tight',pad_inches=0.15); plt.close(fig)

# ===== FIGURE 1 (rev): cascade — whole cohort -> indicated -> diag EEG / cEEG (pre-2020) =====
p=r2['pre2020']
fig,(ax1,ax2)=plt.subplots(1,2,figsize=(9.4,4.0),gridspec_kw={'width_ratios':[1,1.05]})
# Panel a: nested prevalence bars (diagnostic EEG) across populations
pops=[('All admissions\n(n=2417)',p['diag_eeg']['pct'],p['ceeg']['pct']),
      ('EEG-indicated\n(vent+comatose, n=1599)',p['indicated_diag_eeg']['pct'],p['indicated_ceeg']['pct']),
      ('TTM-treated\n(n=728)',r2['ttm_subgroup_pre2020']['diag_eeg']['pct'],r2['ttm_subgroup_pre2020']['ceeg']['pct']),
      ('Anoxic + indicated\n(n=612)',p['anoxic_indicated_diag_eeg']['pct'],None)]
ys=np.arange(len(pops))[::-1]
for y,(lab,diag,ceeg) in zip(ys,pops):
    ax1.barh(y,diag,color=BLUE,height=0.5,zorder=3)
    ax1.text(diag+1.2,y,f"{diag:.1f}%",va='center',fontsize=9,color=LABEL,fontweight='bold')
    if ceeg is not None:
        ax1.barh(y,ceeg,color=NAVY,height=0.5,zorder=4)
ax1.set_yticks(ys); ax1.set_yticklabels([p[0] for p in pops],fontsize=8.8)
ax1.set_xlim(0,55); ax1.set_xlabel('Received diagnostic EEG (%)',fontsize=10)
ax1.spines['bottom'].set_color('#9CA3AF'); ax1.spines['left'].set_visible(False); ax1.tick_params(axis='y',length=0)
ax1.text(-0.02,1.05,'a',transform=ax1.transAxes,fontsize=14,fontweight='bold',color=LABEL)
ax1.legend(handles=[mpatches.Patch(color=BLUE,label='Diagnostic EEG (routine + continuous)'),
                    mpatches.Patch(color=NAVY,label='Continuous EEG (subset)')],
           loc='upper center',fontsize=8,frameon=False,bbox_to_anchor=(0.5,-0.16),ncol=2)
# Panel b: modality among monitored (pre-2020 counts from analysis on pre2020)
sub=d[d.pre2020==1]
mix={'Routine EEG only':int(((sub.has_spot==1)&(sub.has_ceeg==0)&(sub.has_bis==0)&(sub.eeg_icd==0)).sum()),
     'Continuous EEG':int((sub.has_ceeg==1).sum()),
     'BIS only (sedation depth)':int(((sub.has_bis==1)&(sub.has_ceeg==0)&(sub.has_spot==0)&(sub.eeg_icd==0)).sum()),
     'Routine EEG + BIS':int(((sub.has_spot==1)&(sub.has_bis==1)).sum()),
     'EEG (ICD code only)':int(((sub.eeg_icd==1)&(sub.has_ceeg==0)&(sub.has_spot==0)&(sub.has_bis==0)).sum())}
items=sorted([(k,v) for k,v in mix.items() if v>0],key=lambda x:x[1])
yy=np.arange(len(items)); vals=[v for _,v in items]
cols=[NAVY if 'Continuous' in l else (TEAL if 'BIS' in l else BLUE) for l,_ in items]
ax2.barh(yy,vals,color=cols,edgecolor='white',height=0.66)
for y,v in zip(yy,vals): ax2.text(v+1,y,str(v),va='center',fontsize=8.6,color=LABEL)
ax2.set_yticks(yy); ax2.set_yticklabels([l for l,_ in items],fontsize=8.8)
ax2.set_xlim(0,max(vals)*1.2); ax2.set_xlabel('ICU admissions (n), pre-2020',fontsize=10)
ax2.spines['bottom'].set_color('#9CA3AF'); ax2.spines['left'].set_color('#9CA3AF')
ax2.text(-0.02,1.05,'b',transform=ax2.transAxes,fontsize=14,fontweight='bold',color=LABEL)
fig.tight_layout(w_pad=2.0); save(fig,'Figure1_prevalence_by_population')

# ===== FIGURE 2 (rev): competing-risks, diagnostic EEG and cEEG separately (pre-2020) =====
dl=d[d.pre2020==1].copy(); dl['los_h']=dl['los']*24.0
dl['diag_lat_h']=dl[['ceeg_lat_h','spot_lat_h']].min(axis=1)
fig,axes=plt.subplots(1,2,figsize=(9.6,4.3),sharey=True)
def draw(ax,monitor_col,lat_col,title,panel):
    df=dl.copy(); df['t']=df[lat_col].clip(lower=0)
    def code(r):
        if r[monitor_col]==1 and pd.notna(r['t']) and r['t']<=r['los_h']: return (r['t'],1)
        if r['hospital_expire_flag']==1: return (max(r['los_h'],0.01),2)
        return (max(r['los_h'],0.01),3)
    te=df.apply(code,axis=1,result_type='expand'); df['T']=te[0]; df['E']=te[1].astype(int)
    df=df[df['T'].notna()&(df['T']>=0)]
    tg=np.linspace(0,72,289)
    ends=[]
    for ev,lab,col in [(1,'Monitoring initiated',BLUE),(2,'In-hospital death',NAVY),(3,'Discharged alive',GREY)]:
        a=AalenJohansenFitter(); a.fit(df['T'],df['E'],event_of_interest=ev); c=a.cumulative_density_; cc=c.columns[0]
        yv=[float(c[c.index<=t][cc].iloc[-1])*100 if (c.index<=t).any() else 0 for t in tg]
        ax.plot(tg,yv,color=col,lw=2.2,label=lab); ends.append({'val':yv[-1],'pos':yv[-1],'col':col})
    # de-collide label POSITIONS (keep true value text)
    ends.sort(key=lambda e:e['pos'])
    for i in range(1,len(ends)):
        if ends[i]['pos']-ends[i-1]['pos']<2.4: ends[i]['pos']=ends[i-1]['pos']+2.4
    for e in ends:
        ax.text(73,e['pos'],f"{e['val']:.0f}%",color=e['col'],fontsize=8.5,va='center',fontweight='bold')
    ax.set_xlim(0,80); ax.set_ylim(0,40); ax.set_xticks([0,24,48,72]); ax.set_xlabel('Hours since ICU admission',fontsize=10)
    ax.grid(axis='y',color='#F3F4F6',lw=0.6); ax.spines['bottom'].set_color('#9CA3AF'); ax.spines['left'].set_color('#9CA3AF')
    ax.text(-0.02,1.05,panel,transform=ax.transAxes,fontsize=14,fontweight='bold',color=LABEL)
    ax.set_title(title,fontsize=10.5,color=LABEL,pad=8)
draw(axes[0],'diag_eeg','diag_lat_h','Diagnostic EEG','a'); axes[0].set_ylabel('Cumulative incidence (%)',fontsize=10)
draw(axes[1],'has_ceeg','ceeg_lat_h','Continuous EEG','b')
axes[0].legend(loc='upper left',fontsize=8.5,frameon=False)
fig.tight_layout(w_pad=2.5); save(fig,'Figure3_competing_risks')

# ===== FIGURE 3 (rev): landmarked forest (pre-2020, diagnostic EEG) =====
m=r2['landmarked_model_pre2020_diagEEG']
terms=[('ttm','Targeted temperature management'),('vent_24h','Mechanical ventilation (≤24h)'),
       ('sed_24h','Continuous sedation (≤24h)'),('nmb_24h','Neuromuscular blockade (≤24h)'),
       ('vaso_24h','Vasopressors (≤24h)'),('age10','Age (per 10 years)'),('neuro_unit','Neuro-ICU (vs other)')]
rows=[(lab,m[k]['OR'],m[k]['CI'][0],m[k]['CI'][1],m[k]['p']) for k,lab in terms]
fig,ax=plt.subplots(figsize=(7.0,4.2)); ys=np.arange(len(rows))[::-1]
for y,(lab,orr,lo,hi,p) in zip(ys,rows):
    col=BLUE if lo>1 else (SALMON if hi<1 else GREY)
    ax.plot([lo,hi],[y,y],color=col,lw=2); ax.plot(orr,y,'o',color=col,ms=7,markeredgecolor='white',markeredgewidth=0.8)
    star='' if p>=.05 else ('***' if p<.001 else ('**' if p<.01 else '*'))
    ax.text(hi*1.07,y,f"{orr:.2f} ({lo:.2f}–{hi:.2f}){(' '+star) if star else ''}",va='center',fontsize=8.6,color=LABEL)
ax.axvline(1,color='#9CA3AF',ls='--',lw=0.8); ax.set_xscale('log'); ax.set_xlim(0.4,8)
ax.set_xticks([0.5,1,2,4,6]); ax.set_xticklabels(['0.5','1','2','4','6'])
ax.set_yticks(ys); ax.set_yticklabels([r[0] for r in rows],fontsize=9.2)
ax.set_xlabel('Adjusted odds ratio for diagnostic EEG, exposures within first 24 h (95% CI)',fontsize=9.6)
ax.spines['bottom'].set_color('#9CA3AF'); ax.spines['left'].set_visible(False); ax.tick_params(axis='y',length=0)
fig.tight_layout(); save(fig,'Figure4_landmarked_forest')
print("FIGS_REV2_DONE")
