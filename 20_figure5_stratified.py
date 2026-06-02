"""Figure 5: stratified competing-risks cumulative incidence of diagnostic EEG vs in-hospital
death in the clinically persuasive subgroups (TTM-treated, ventilated-comatose, anoxic-injury).
Shows that in these enriched groups EEG opportunity clearly exists (monitoring incidence runs
at or above death), yet diagnostic-EEG incidence still plateaus below ~40%. Reads strat_cif.json."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np, json
from pathlib import Path
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Helvetica', 'Arial', 'DejaVu Sans'],
                     'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False,
                     'pdf.fonttype': 42, 'ps.fonttype': 42})
BLUE = '#00468B'; GREY = '#ADB6B6'; NAVY = '#1F2A44'; LABEL = '#2B2B2B'; MUTED = '#6B7280'
ROOT = "."; FIG = Path(f"{ROOT}/output/figures")
S = json.load(open(f"{ROOT}/output/intermediate/strat_cif.json"))

panels = [('ttm', 'Targeted temperature management'),
          ('vent_comatose', 'Ventilated + comatose'),
          ('anoxic', 'Anoxic-injury diagnosis')]
XMAX = 120
fig, axes = plt.subplots(1, 3, figsize=(11.0, 3.9), sharey=True)
for ax, (key, title) in zip(axes, panels):
    s = S[key]; t = np.array(s['curve_t'])
    mon = np.array(s['monitor']); dea = np.array(s['death'])
    keep = t <= XMAX
    ax.plot(t[keep], mon[keep], color=BLUE, lw=2.3, label='Diagnostic EEG', zorder=3)
    ax.plot(t[keep], dea[keep], color=NAVY, lw=2.3, label='In-hospital death', zorder=3)
    # end-of-line labels, de-collided
    em, ed = mon[keep][-1], dea[keep][-1]
    pos = sorted([('EEG', em, BLUE), ('Death', ed, NAVY)], key=lambda e: e[1])
    p = [list(x) for x in pos]
    if p[1][1] - p[0][1] < 3.0:
        p[1][1] = p[0][1] + 3.0
    for _, vraw, col in [(pos[0][0], pos[0][1], pos[0][2]), (pos[1][0], pos[1][1], pos[1][2])]:
        yy = next(q[1] for q in p if q[2] == col)
        ax.text(XMAX + 2, yy, f"{vraw:.0f}%", color=col, fontsize=9, va='center', fontweight='bold')
    ax.set_xlim(0, XMAX + 14); ax.set_ylim(0, 45); ax.set_xticks([0, 24, 48, 72, 96, 120])
    ax.set_xlabel('Hours since ICU admission', fontsize=9.6)
    ax.grid(axis='y', color='#F3F4F6', lw=0.6, zorder=0)
    ax.spines['bottom'].set_color('#9CA3AF'); ax.spines['left'].set_color('#9CA3AF')
    ax.set_title(f"{title}\n(n={s['n']})", fontsize=10, color=LABEL, pad=8)
axes[0].set_ylabel('Cumulative incidence (%)', fontsize=10)
axes[0].legend(loc='upper left', fontsize=9, frameon=False)
fig.tight_layout(w_pad=2.4)
fig.savefig(FIG / 'Figure5_stratified_cif.pdf', dpi=600, bbox_inches='tight', pad_inches=0.15)
fig.savefig(FIG / 'Figure5_stratified_cif.png', dpi=600, bbox_inches='tight', pad_inches=0.15)
plt.close(fig)
print("FIG5_DONE")
