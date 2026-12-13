"""IEEE-template figures for the PhytoQ paper (2026-12-13; docs 28R and 29).

Redraws the five G10 manuscript figures from their saved source data, without any change to data or encodings:
- the source CSVs in paper/figures_recovery_v2/ written by make_paper_figures_g10.py;
- for Fig. 1 only, the per-season mean heading date taken from the same Stage C metadata loader used by the G10 script.

Changes are presentation only, to meet the IEEE model paper's graphics rules (doc 29 section 3.11):
- vector PDF at the exact final width:
  - one column: 0.98 \\columnwidth = 237.82 pt;
  - page width: \\textwidth = 505.12 pt;
- Arial 8 pt with embedded TrueType fonts;
- no titles or captions inside the graphics (their text moves to the LaTeX captions);
- panel labels (a), (b), (c) centred below each panel in 8 pt Times New Roman;
- axis labels in words.

Legacy wording in Fig. 5 row labels ("onset") is aligned with the G10 outcome terminology ("event"). The data are unchanged.
make_paper_figures_g10.py and the G10 PNGs are left untouched. Output: paper/ieee_latex/figures/*.pdf.
"""
from pathlib import Path
import sys
import textwrap
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
SRC = ROOT / "paper/figures_recovery_v2"
OUT = ROOT / "paper/ieee_latex/figures"; OUT.mkdir(parents=True, exist_ok=True)

PT = 1 / 72.27                      # TeX point in inches
COL_W = 0.98 * 242.67355 * PT       # 0.98 \columnwidth (strictly below \columnwidth, so \Figure stays one column)
PAGE_W = 505.12177 * PT             # \textwidth
BLUE, ORANGE, AQUA, GREY, INK = "#257de0", "#f47230", "#00b894", "#9c9c9c", "#333333"
plt.rcParams.update({
    "font.family": "Arial", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "legend.fontsize": 8, "pdf.fonttype": 42, "ps.fonttype": 42,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6,
    "axes.axisbelow": True, "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
})
PANEL = dict(fontfamily="Times New Roman", fontsize=8, ha="center", va="top")
MINUS = "−"


def panel_label(fig, ax, text, dy=0.0):
    """Centre a panel label below the axes, including its tick labels and axis label."""
    fig.canvas.draw()
    bb = ax.get_tightbbox(fig.canvas.get_renderer()).transformed(fig.transFigure.inverted())
    pos = ax.get_position()
    fig.text((pos.x0 + pos.x1) / 2, bb.y0 - 0.01 - dy, text, **PANEL)


def forest(ax, labels, d, lo, hi, sig, xlabel, band=0.03):
    y = np.arange(len(labels))[::-1]
    if band:
        ax.axvspan(-band, band, color="#f0f0f0", zorder=0)
    ax.axvline(0, color="#555555", lw=0.8)
    for yi, di, l, h, s in zip(y, d, lo, hi, sig):
        c = BLUE if s else GREY
        ax.plot([l, h], [yi, yi], color=c, lw=1.6, solid_capstyle="round")
        ax.plot(di, yi, "s" if s else "o", color=c, ms=4.5, mec="white", mew=0.8)
    ax.set_yticks(y); ax.set_yticklabels(labels); ax.set_xlabel(xlabel); ax.grid(axis="y", visible=False)
    ax.set_ylim(-0.7, len(labels) - 0.3)


def save(fig, name):
    fig.savefig(OUT / name, format="pdf")
    plt.close(fig)


# Fig. 1: timing of the event by season (interval midpoints), with the mean plot heading date
import run_stageC_models as C  # same metadata source as make_paper_figures_g10.py
ev = pd.read_csv(SRC / "fig1_source_onset_intervals.csv")
fig, axs = plt.subplots(2, 1, figsize=(COL_W, 3.15), sharex=True)
bins = np.arange(140, 192, 2)
for ax, (yr, col) in zip(axs, ((2023, BLUE), (2024, ORANGE))):
    e = ev[ev.year == yr]; hd = C.meta[C.meta.year == yr].hd
    ax.hist(e.mid, bins=bins, color=col, edgecolor="white", linewidth=0.8)
    ax.axvline(hd.mean(), color=INK, lw=0.9, ls="--", label="Mean plot heading date")
    ax.set_ylabel("Number of leaves")
    ax.tick_params(labelbottom=True)
axs[0].legend(frameon=False, loc="upper right")
axs[1].set_xlabel("Day of year (midpoint of the event interval)")
fig.tight_layout(h_pad=2.2, rect=(0, 0.05, 1, 1))
panel_label(fig, axs[0], "(a)"); panel_label(fig, axs[1], "(b)")
save(fig, "fig_event_timing.pdf")

# Fig. 2: registered primary contrasts (Stage C)
p = pd.read_csv(SRC / "fig2_source_primary_contrasts.csv")
labels = p.contrast.str.replace(r"^\d+ ", "", regex=True).str.replace("-", MINUS, regex=False)
fig, ax = plt.subplots(figsize=(COL_W, 3.1))
forest(ax, labels, p.delta, p.ci_lo, p.ci_hi, p.p_holm < 0.05, "Difference in held-out log-likelihood\nper leaf (nats)")
fig.tight_layout()
save(fig, "fig_primary_contrasts.pdf")

# Fig. 3: simulated circuits vs linear and trigonometric heads (grouped CV, additive mode, post-hoc B = 20,000)
q = pd.read_csv(SRC / "fig3_source_quantum_vs_classical.csv")
fig, axs = plt.subplots(1, 2, figsize=(PAGE_W, 2.35), sharey=True)
for ax, b in zip(axs, ("lin", "trig")):
    g = q[q.B == b]
    forest(ax, g.A, g.delta, g.ci_lo, g.ci_hi, g.p_holm < 0.05, "Difference in held-out log-likelihood per leaf (nats)")
fig.tight_layout(rect=(0, 0.07, 1, 1), w_pad=2.0)
panel_label(fig, axs[0], "(a)"); panel_label(fig, axs[1], "(b)")
save(fig, "fig_quantum_vs_classical.pdf")

# Fig. 5 (G10 numbering): reliability of predicted 3-day risk (Stage D)
rel = pd.read_csv(SRC / "fig4_source_reliability.csv")
NM = {"cal": "Calendar only", "R": "Calendar + RGB", "DR": "Calendar + RGB + design"}
COL = {"cal": BLUE, "R": ORANGE, "DR": AQUA}; MK = {"cal": "o", "R": "s", "DR": "^"}
fig, axs = plt.subplots(1, 3, figsize=(PAGE_W, 2.45), sharey=True)
for ax, prot in zip(axs, ("grouped_cv", "loyo_2324", "loyo_2423")):
    ax.plot([0, 1], [0, 1], color=GREY, lw=0.8, ls="--")
    for cs in ("cal", "R", "DR"):
        g = rel[(rel.covset == cs) & (rel.protocol == prot) & (rel.horizon == 3)]
        ax.plot(g.mean_pred, g.obs_rate, color=COL[cs], marker=MK[cs], ms=4.5, lw=1.4, mec="white", mew=0.8, label=NM[cs])
    ax.set_xlabel("Mean predicted 3-day risk"); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_aspect("equal")
axs[0].set_ylabel("Observed 3-day event rate")
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, loc="upper center", ncol=3, handlelength=1.8)
fig.tight_layout(rect=(0, 0.07, 1, 0.92), w_pad=1.5)
for ax, t in zip(axs, ("(a)", "(b)", "(c)")):
    panel_label(fig, ax, t)
save(fig, "fig_reliability_3day.pdf")

# Fig. 4 (G10 numbering: Fig. 5): within-season sensitivity analyses (Stage D)
w = pd.read_csv(SRC / "fig5_source_sensitivity.csv")
WORDING = {  # G10 outcome terminology for legacy row descriptions; data unchanged
    "persistence: exclude contradicted onsets": "contradicted event excluded",
    "onset dated at right end R": "event dated at first counted image",
    "onset dated at midpoint": "event dated at interval midpoint",
    "R + genotype": "genotype added to both models",
    "thinning: every second interior image dropped": "every second interior image dropped",
    "treatment 0FI1 only": "main treatment only",
}
desc = w.description.replace(WORDING)
lab = [f"{s} " + "\n".join(textwrap.wrap(d, 24)) for s, d in zip(w.sens, desc)]
fig, ax = plt.subplots(figsize=(COL_W, 3.7))
forest(ax, lab, w.delta_R_cal, w.ci_lo, w.ci_hi, w.ci_lo > 0, f"Difference in held-out log-likelihood\nper leaf, RGB {MINUS} calendar (nats)", band=0)
fig.tight_layout()
save(fig, "fig_sensitivity.pdf")

print("written:", sorted(x.name for x in OUT.glob("*.pdf")))
