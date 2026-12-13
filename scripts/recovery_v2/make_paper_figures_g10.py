"""G10 copy of make_paper_figures.py (2026-12-13): identical data and plotting; only axis and title wording changed to the G10 outcome terminology. Manuscript figures for paper/PHYTOQ_MANUSCRIPT_DRAFT.md, drawn only from saved recovery_v2 outputs.
Writes paper/figures_recovery_v2/*.png and a source-data CSV per figure. Palette validated with the dataviz validator
(#257de0, #f47230, #00b894: CVD and normal-vision separation pass; contrast WARN -> every series is also labelled)."""
from pathlib import Path
import sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
OUT = ROOT / "paper/figures_recovery_v2"; OUT.mkdir(parents=True, exist_ok=True)
RV = ROOT / "runs/recovery_v2"
BLUE, ORANGE, AQUA, GREY, INK = "#257de0", "#f47230", "#00b894", "#9c9c9c", "#333333"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6",
                     "grid.linewidth": 0.6, "axes.axisbelow": True, "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})


def forest(ax, labels, d, lo, hi, sig, xlabel, band=0.03):
    y = np.arange(len(labels))[::-1]
    ax.axvspan(-band, band, color="#f0f0f0", zorder=0); ax.axvline(0, color="#555555", lw=1)
    for yi, di, l, h, s in zip(y, d, lo, hi, sig):
        c = BLUE if s else GREY
        ax.plot([l, h], [yi, yi], color=c, lw=2, solid_capstyle="round"); ax.plot(di, yi, "s" if s else "o", color=c, ms=6, mec="white", mew=1)
    ax.set_yticks(y); ax.set_yticklabels(labels); ax.set_xlabel(xlabel); ax.grid(axis="y", visible=False)


# Fig 1: onset timing by season (interval midpoints) with mean heading date
import run_stageC_models as C
from src.recovery_v2.survival import leaf_intervals
iv = leaf_intervals(C.obs, set(C.meta.leaf_UID)).merge(C.meta[["leaf_UID", "year", "hd"]], on="leaf_UID")
ev = iv[iv.event].assign(mid=lambda x: (x.L + x.R) / 2)
ev[["leaf_UID", "year", "L", "R", "mid", "hd"]].to_csv(OUT / "fig1_source_onset_intervals.csv", index=False)
fig, axs = plt.subplots(2, 1, figsize=(6.4, 4.2), sharex=True)
bins = np.arange(140, 192, 2)
for ax, (yr, col) in zip(axs, ((2023, BLUE), (2024, ORANGE))):
    e = ev[ev.year == yr]; hd = C.meta[C.meta.year == yr].hd
    ax.hist(e.mid, bins=bins, color=col, edgecolor="white", linewidth=1)
    ax.axvline(hd.mean(), color=INK, lw=1, ls="--"); ax.text(hd.mean() + 0.4, ax.get_ylim()[1] * 0.85, f"mean heading {hd.mean():.1f}", fontsize=8)
    ax.set_ylabel("Leaves"); ax.set_title(f"{yr}: {len(e)} events, {e.leaf_UID.nunique()} leaves; median event midpoint doy {e.mid.median():.1f}", fontsize=9, loc="left")
axs[1].set_xlabel("Day of year of first segmenter-counted lesion object (midpoint of event interval)")
fig.tight_layout(); fig.savefig(OUT / "fig1_onset_timing_by_season.png", dpi=200); plt.close(fig)

# Fig 2: Stage C primary contrasts
cc = pd.read_csv(RV / "stageC/stageC_comparisons.csv"); p = cc[cc.family == "primary"].copy()
p.to_csv(OUT / "fig2_source_primary_contrasts.csv", index=False)
fig, ax = plt.subplots(figsize=(6.4, 4.4))
forest(ax, p.contrast.str.replace(r"^\d+ ", "", regex=True), p.delta, p.ci_lo, p.ci_hi, p.p_holm < 0.05, "Δ held-out log-likelihood per leaf (nats); 95% plot-cluster bootstrap CI")
ax.set_title("Grouped CV, 460 leaves. Blue squares: Holm p < 0.05 under the plot bootstrap only\n(none under the corrected t-test). Grey band: ±0.03 nats equivalence margin", fontsize=8, loc="left")
fig.tight_layout(); fig.savefig(OUT / "fig2_primary_contrasts.png", dpi=200); plt.close(fig)

# Fig 3: quantum circuits vs linear head (grouped CV, add mode, B = 20,000 sensitivity)
qb = pd.read_csv(RV / "stageB/sensitivity_B20000/stageB_comparisons_B20000.csv")
q = qb[(qb.family == "primary") & (qb.protocol == "grouped_cv") & (qb.mode_A == "add") & (qb.B.isin(["lin", "trig"]))].copy()
q.to_csv(OUT / "fig3_source_quantum_vs_classical.csv", index=False)
fig, axs = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
for ax, b, ttl in zip(axs, ("lin", "trig"), ("Circuit − linear head", "Circuit − classical trigonometric head")):
    g = q[q.B == b]
    forest(ax, g.A, g.delta, g.ci_lo, g.ci_hi, g.p_holm < 0.05, "Δ log-likelihood per leaf (nats)")
    ax.set_title(ttl, fontsize=9, loc="left")
fig.suptitle("Simulated 4-qubit circuits, grouped CV, additive head (B = 20,000; blue = Holm p < 0.05)", fontsize=8, x=0.01, ha="left")
fig.tight_layout(); fig.savefig(OUT / "fig3_quantum_vs_classical.png", dpi=200); plt.close(fig)

# Fig 4: reliability (Stage D)
rel = pd.read_csv(RV / "stageD/D5_reliability_bins.csv"); rel.to_csv(OUT / "fig4_source_reliability.csv", index=False)
fig, axs = plt.subplots(1, 3, figsize=(10, 3.5), sharey=True)
NM = {"cal": "Calendar only", "R": "Calendar + RGB", "DR": "Calendar + RGB + design"}; COL = {"cal": BLUE, "R": ORANGE, "DR": AQUA}; MK = {"cal": "o", "R": "s", "DR": "^"}
for ax, prot, ttl in zip(axs, ("grouped_cv", "loyo_2324", "loyo_2423"), ("Within season (grouped CV)", "Train 2023 → test 2024", "Train 2024 → test 2023")):
    ax.plot([0, 1], [0, 1], color=GREY, lw=1, ls="--")
    for cs in ("cal", "R", "DR"):
        g = rel[(rel.covset == cs) & (rel.protocol == prot) & (rel.horizon == 3)]
        ax.plot(g.mean_pred, g.obs_rate, color=COL[cs], marker=MK[cs], ms=6, lw=2, mec="white", mew=1, label=NM[cs])
    ax.set_title(ttl, fontsize=9, loc="left"); ax.set_xlabel("Mean predicted 3-day risk"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
axs[0].set_ylabel("Observed 3-day event rate (certain labels)"); axs[0].legend(frameon=False, loc="lower right", fontsize=8)
fig.tight_layout(); fig.savefig(OUT / "fig4_reliability_H3.png", dpi=200); plt.close(fig)

# Fig 5: sensitivity analyses (Stage D), within season
se = pd.read_csv(RV / "stageD/D6_sensitivity.csv"); w = se[se.protocol == "grouped_cv"].copy(); w.to_csv(OUT / "fig5_source_sensitivity.csv", index=False)
fig, ax = plt.subplots(figsize=(6.4, 4.4))
w["label"] = w.sens + "  " + w.description.replace({"R + genotype": "genotype added to both models"})
forest(ax, w.label, w.delta_R_cal, w.ci_lo, w.ci_hi, w.ci_lo > 0, "Δ log-likelihood per leaf, RGB − calendar (nats)", band=0)
ax.set_title("Within season (grouped CV); 95% plot bootstrap CI. Blue: CI excludes 0", fontsize=8, loc="right")
fig.tight_layout(); fig.savefig(OUT / "fig5_sensitivity_RGB_gain.png", dpi=200); plt.close(fig)
print("figures written:", sorted(x.name for x in OUT.glob("*.png")))
