"""Overview figure for the benchmark manuscript (2026-12-30): data path, heads and survival likelihood.

Schematic only: no results are drawn. Same graphics rules as make_paper_figures_benchmark.py
(vector PDF, exact final width, Arial 8 pt).
Usage: python scripts/recovery_v2/make_fig_overview.py [output directory]
"""
from pathlib import Path
import sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "paper/ieee_latex/figures"
PAGE_W = 0.98 * 505.12177 / 72.27
BLUE, ORANGE, GREY, INK = "#257de0", "#f47230", "#9c9c9c", "#333333"
plt.rcParams.update({"font.family": "Arial", "font.size": 8, "pdf.fonttype": 42, "ps.fonttype": 42,
                     "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic", "text.color": INK})

W, H = PAGE_W, 1.40
fig = plt.figure(figsize=(W, H)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
FILL = {"data": "#f2f2f2", "q": "#e3eefc", "model": "#fdeee6"}


def box(x, y, w, h, text, kind="data", bold_first=True, ec=INK):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.05", fc=FILL[kind], ec=ec, lw=0.6))
    lines = text.split("\n")
    n = len(lines); step = 0.128; y0 = y + h / 2 + step * (n - 1) / 2
    for i, t in enumerate(lines):
        ax.text(x + w / 2, y0 - i * step, t, ha="center", va="center", fontweight="bold" if (i == 0 and bold_first) else "normal")
    return (x, y, w, h)


def arrow(p, q, rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=7, lw=0.7, color=INK,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))


# top row: data path
yt, ht = 0.86, 0.50
bw = 1.08; gap = (W - 0.06 - 5 * bw) / 4; xs = [0.03 + i * (bw + gap) for i in range(5)]
B1 = box(xs[0], yt, bw, ht, "Leaf images\ntagged leaf,\nnear-daily")
B2 = box(xs[1], yt, bw, ht, "Segmentation\nmask, 7 classes\n(aligned)")
B3 = box(xs[2], yt, bw, ht, "Color features\n$x$, 29 per image")
B4 = box(xs[3], yt, bw, ht, "Components\n$z$, first 4 PCs\n(training folds)")
B5 = box(xs[4], yt, bw, ht, "Head $g(z)$\ncircuit, or linear,\ntrigonometric, neural", kind="q", ec=BLUE)
for a, b in zip([B1, B2, B3, B4], [B2, B3, B4, B5]):
    arrow((a[0] + a[2], yt + ht / 2), (b[0], yt + ht / 2))

# bottom row (read right to left): covariate term -> hazard -> likelihood <- event
yb, hb = 0.08, 0.50
EV = box(xs[0], yb, bw, hb, "Event\nfirst counted lesion\nobject, time in $(L,R]$")
LL = box(xs[1], yb, bw, hb, "Likelihood\ninterval-censored,\nplot-grouped CV", kind="model", ec=ORANGE)
HZ = box(xs[2], yb, bw, hb, "Hazard\n$\\exp\\{s(u)+\\eta\\}$\nspline baseline $s(u)$", kind="model", ec=ORANGE)
ETA = box(xs[3], yb, xs[4] + bw - xs[3], hb, "Covariate term $\\eta$\ndesign covariates $d$\n+ linear color term ($\\kappa$) + head readout $w^{\\top}g$", kind="model", ec=ORANGE)
ym = (yt + yb + hb) / 2
arrow((B2[0] + 0.25, yt), (EV[0] + bw - 0.25, yb + hb))                              # mask -> event
arrow((EV[0] + bw, yb + hb / 2), (LL[0], yb + hb / 2))                                # event -> likelihood
arrow((HZ[0], yb + hb / 2), (LL[0] + bw, yb + hb / 2))                                # hazard -> likelihood
arrow((ETA[0], yb + hb / 2), (HZ[0] + bw, yb + hb / 2))                               # eta -> hazard
arrow((B5[0] + bw / 2, yt), (B5[0] + bw / 2, yb + hb))                                # head -> eta
xx = B3[0] + bw / 2; xe = ETA[0] + 0.35                                               # color x -> eta, routed between rows
ax.plot([xx, xx, xe], [yt, ym, ym], color=INK, lw=0.7); arrow((xe, ym), (xe, yb + hb))
ax.text((xx + xe) / 2, ym + 0.025, "linear color term $x^{\\top}\\delta$", ha="center", va="bottom", fontsize=7)

OUT.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT / "fig_overview.pdf"); plt.close(fig)
print("wrote", OUT / "fig_overview.pdf")
