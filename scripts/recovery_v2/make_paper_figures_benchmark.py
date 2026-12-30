"""Figures added for the benchmark version of the IEEE manuscript (2026-12-30). Read-only on all results.

1. fig_leaf_sequence.pdf     one leaf before its first counted lesion object: aligned images, masks, lesion-class pixels
2. fig_quantum_circuit.pdf   the baseline four-qubit circuit and the entangler variants (gate order from quantum_surv_b.circuit)
3. fig_quantum_vs_classical.pdf and 4. fig_reliability_3day.pdf  same source CSV as before, codes replaced by plain names

Same graphics rules as make_paper_figures_ieee.py: vector PDF, exact final width, Arial 8 pt, panel labels in Times New Roman.
Usage: python scripts/recovery_v2/make_paper_figures_benchmark.py [output directory]
"""
from pathlib import Path
import sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "paper/ieee_latex/figures"
PAGE_W = 0.98 * 505.12177 / 72.27
BLUE, ORANGE, AQUA, GREY, INK = "#257de0", "#f47230", "#00b894", "#9c9c9c", "#333333"
plt.rcParams.update({
    "font.family": "Arial", "font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
    "pdf.fonttype": 42, "ps.fonttype": 42, "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6, "text.color": INK, "axes.labelcolor": INK,
    "xtick.color": INK, "ytick.color": INK, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "axes.edgecolor": INK,
})
PANEL = dict(fontfamily="Times New Roman", fontsize=8, ha="center", va="top")

# ------------------------------------------------------------------ 1. leaf sequence
# Illustrative leaf, chosen by eye among leaves with >= 5 images before the event whose largest lesion-class component stays below the 1,000 px filter
LEAF = "ESWW0070145_3"; SHOW = ["20230526_17", "20230530_14", "20230531_18"]; CROPS = ["20230526_17", "20230529_14", "20230530_14", "20230531_18"]
REG = ROOT / "data/raw/longitudinal/eth_739194/processed/reg" / LEAF
PAL = {0: "#ffffff", 42: "#c9e2ba", 85: "#d62728", 127: "#7b5bd6", 212: "#141414", 255: "#e69f00"}
obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv", parse_dates=["timestamp"])
g = obs[obs.leaf_UID == LEAF].sort_values("timestamp")
ev = g[g.n_lesion > 0].iloc[0]; pre = g[g.timestamp < ev.timestamp].copy()
stem = {f[:11]: f[:-4] for f in pre.file_id}
mask = {d: np.array(Image.open(REG / "mask_aligned/piecewise" / (s + ".png"))) for d, s in stem.items()}
photo = {d: Image.open(REG / "result/piecewise" / (stem[d] + ".JPG")) for d in set(SHOW + CROPS)}
def largest(m):
    n = np.bincount(ndimage.label(m == 85)[0].ravel())[1:]; return int(n.max()) if len(n) else 0


pre["les"] = [largest(mask[f[:11]]) for f in pre.file_id]; assert pre.les.max() < 1000
lab, _ = ndimage.label(mask[SHOW[-1]] == 85); big = np.bincount(lab.ravel())[1:].argmax() + 1
cy, cx = ndimage.center_of_mass(lab == big)  # largest lesion-class patch in the last image before the event
print(pre[["timestamp", "n_lesion", "les"]].to_string()); print("event:", ev.timestamp, "objects:", ev.n_lesion, "| largest patch", int((lab == big).sum()), "px at", cx, cy)

hpx, wpx = mask[SHOW[0]].shape; assert all(m.shape == (hpx, wpx) for m in mask.values()); print('image size', wpx, hpx)
H = 3.0; fig = plt.figure(figsize=(PAGE_W, H))
x0, wim, gap, vg = 0.061, 0.464, 0.011, 0.018; hrow = wim * PAGE_W * hpx / wpx / H; ytop = 0.945
fig.text(x0 + wim / 2, 0.957, "Aligned image", ha="center", va="bottom"); fig.text(x0 + wim + gap + wim / 2, 0.957, "Segmentation mask", ha="center", va="bottom")
day = lambda d: str(int(d[6:8])) + " May"
for i, d in enumerate(SHOW):
    y = ytop - (i + 1) * hrow - i * vg; m = mask[d]; rgb = np.zeros(m.shape + (3,), np.uint8)
    for k, c in PAL.items():
        rgb[m == k] = [int(c[j:j + 2], 16) for j in (1, 3, 5)]
    for j, a in enumerate((photo[d], Image.fromarray(rgb))):
        ax = fig.add_axes([x0 + j * (wim + gap), y, wim, hrow]); ax.imshow(np.asarray(a.resize((1700, round(1700 * hpx / wpx)), Image.LANCZOS)), aspect="auto", extent=(0, wpx, hpx, 0))
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(True); sp.set_linewidth(0.4); sp.set_color("#bbbbbb")
        ax.add_patch(Circle((cx, cy), 0.019 * wpx, fill=False, ec="white" if j == 0 else INK, lw=0.8))
    fig.text(x0 - 0.007, y + hrow / 2, day(d), ha="right", va="center")
yb = ytop - 3 * hrow - 2 * vg
lx, ly = x0 + 0.225, yb - 0.040
for c, t, w in [(PAL[42], "Healthy leaf", 0.115), (PAL[85], "Lesion", 0.0)]:
    fig.patches.append(Rectangle((lx + 0.53, ly - 0.013), 0.014, 0.028, transform=fig.transFigure, fc=c, ec="#888888", lw=0.4))
    fig.text(lx + 0.551, ly, t, va="center"); lx += w
fig.text(x0 + wim / 2, yb - 0.022, "(a)", **PANEL)
bot, top = 0.20, yb - 0.09
ax = fig.add_axes([x0 + 0.040, bot, 0.395, top - bot])
ax.axvspan(pre.timestamp.iloc[-1], ev.timestamp, color="#f8d3bf", lw=0); ax.axvline(ev.timestamp, color=ORANGE, lw=1.4)
ax.plot(pre.timestamp, pre.les, "-o", color=BLUE, ms=4, lw=1.2, mec="white", mew=0.6, clip_on=False, zorder=5)
ax.axhline(1000, color=INK, lw=0.7, ls="--"); ax.text(pd.Timestamp(2023, 5, 26, 6), 960, "Size filter", ha="left", va="top")
ax.set_ylabel("Largest patch\n(pixels)"); ax.set_ylim(0, 1500); ax.set_yticks([0, 500, 1000]); ax.set_yticklabels(["0", "500", "1,000"])
ax.set_xticks([pd.Timestamp(2023, 5, d) for d in (26, 27, 28, 29, 30, 31)] + [pd.Timestamp(2023, 6, 1)]); ax.set_xticklabels(["26 May", "27", "28", "29", "30", "31", "1 Jun"])
ax.set_xlim(pd.Timestamp(2023, 5, 25, 20), ev.timestamp + pd.Timedelta(hours=8)); ax.set_xlabel("Date (2023)", labelpad=1.5)
ax.annotate("First counted lesion object", xy=(ev.timestamp, 1300), xytext=(-122, 0), textcoords="offset points", ha="center", va="center",
            arrowprops=dict(arrowstyle="->", lw=0.6, color=INK, shrinkB=1))
fig.text(x0 + 0.032 + 0.20, 0.052, "(b)", **PANEL)
r = 130; wc = 0.108; hc = wc * PAGE_W / H; xc0 = x0 + wim + gap
for i, d in enumerate(CROPS):
    ax = fig.add_axes([xc0 + i * (wc + 0.0117), bot + 0.0, wc, hc])
    ax.imshow(np.asarray(photo[d].crop((int(cx - r), int(cy - r), int(cx + r), int(cy + r)))), interpolation="lanczos"); ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True); sp.set_linewidth(0.4); sp.set_color("#bbbbbb")
    ax.set_xlabel(day(d), labelpad=2)
fig.text(xc0 + wim / 2, 0.052, "(c)", **PANEL)
fig.savefig(OUT / "fig_leaf_sequence.pdf", dpi=450); plt.close(fig)

# ------------------------------------------------------------------ 2. circuit
W, HH = PAGE_W, 2.0
fig = plt.figure(figsize=(W, HH)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, HH); ax.axis("off")
ys = [1.62, 1.27, 0.92, 0.57]; bw, bh = 0.40, 0.24


def gate(x, y, t, fc, w=bw):
    ax.add_patch(Rectangle((x - w / 2, y - bh / 2), w, bh, fc=fc, ec=INK, lw=0.6, zorder=3)); ax.text(x, y - 0.005, t, ha="center", va="center", zorder=4, fontsize=8)


def cnot(x, c, t):
    ax.plot([x, x], [ys[c], ys[t]], color=INK, lw=0.8, zorder=2); ax.add_patch(Circle((x, ys[c]), 0.028, fc=INK, ec=INK, zorder=4))
    ax.add_patch(Circle((x, ys[t]), 0.06, fc="white", ec=INK, lw=0.8, zorder=4))
    ax.plot([x - 0.06, x + 0.06], [ys[t]] * 2, color=INK, lw=0.8, zorder=5); ax.plot([x, x], [ys[t] - 0.06, ys[t] + 0.06], color=INK, lw=0.8, zorder=5)


ENC, ROT = "#dbe9fb", "#fde3d5"
xs = 0.40; xe = 4.62
for q, y in enumerate(ys):
    ax.plot([xs - 0.12, xe], [y, y], color=INK, lw=0.6, zorder=1); ax.text(xs - 0.16, y, r"$|0\rangle$", ha="right", va="center")
x = 0.62
for l in (1, 2):
    left = x - 0.26
    for q, y in enumerate(ys):
        gate(x, y, rf"$R_X(a_{q+1})$", ENC, 0.44)
        gate(x + 0.45, y, r"$R_Y$", ROT, 0.28)
        if l == 1:
            gate(x + 0.78, y, r"$R_Z$", ROT, 0.28)
    xc = x + (1.05 if l == 1 else 0.72)
    for k, (c, t) in enumerate([(0, 1), (1, 2), (2, 3), (3, 0)]):
        cnot(xc + 0.165 * k, c, t)
    right = xc + 0.165 * 3 + 0.10
    ax.add_patch(FancyBboxPatch((left, 0.38), right - left, 1.43, boxstyle="round,pad=0,rounding_size=0.05", fc="none", ec=GREY, lw=0.7, ls=(0, (3, 2))))
    ax.text((left + right) / 2, 1.90, f"Layer {l}", ha="center", va="center")
    x = right + 0.33
xm = 4.27
for q, y in enumerate(ys):
    gate(xm, y, rf"$\langle Z_{q+1}\rangle$", "white", 0.36)
ax.text(2.35, 0.20, "(a)", **{**PANEL, "va": "center"})
for y in ys:
    ax.plot([xm + 0.185, xe + 0.05], [y, y], color="white", lw=2, zorder=2)
# entanglers
x = 4.86
for name, pairs in (("Ring", [(0, 1), (1, 2), (2, 3), (3, 0)]), ("Chain", [(0, 1), (1, 2), (2, 3)]), ("None", [])):
    w = {"Ring": 0.66, "Chain": 0.50, "None": 0.40}[name]
    for y in ys:
        ax.plot([x, x + w], [y, y], color=INK, lw=0.6, zorder=1)
    for k, (c, t) in enumerate(pairs):
        cnot(x + 0.10 + 0.15 * k, c, t)
    ax.text(x + w / 2, 1.90, name, ha="center", va="center"); x += w + 0.13
ax.text((4.86 + x - 0.13) / 2, 0.20, "(b)", **{**PANEL, "va": "center"})
fig.savefig(OUT / "fig_quantum_circuit.pdf"); plt.close(fig)

# ------------------------------------------------------------------ 3. circuits vs classical heads
NAMES = {"q1": "Baseline", "q2_L1": "Single layer", "q3_noreup": "No re-uploading", "q4_none": "No entanglement", "q4_chain": "Chain entanglement",
         "q_zz": "ZZ readout", "q_frozen": "Frozen angles"}
q = pd.read_csv(ROOT / "paper/figures_recovery_v2/fig3_source_quantum_vs_classical.csv")
fig, axs = plt.subplots(1, 2, figsize=(PAGE_W, 2.0), sharey=True, sharex=True)
for ax, b in zip(axs, ("lin", "trig")):
    d = q[q.B == b]; y = np.arange(len(d))[::-1]
    ax.axvspan(-0.03, 0.03, color="#eeeeee", zorder=0); ax.axvline(0, color="#555555", lw=0.8)
    for yi, (_, r) in zip(y, d.iterrows()):
        s = r.p_holm < 0.05; c = BLUE if s else "#777777"
        ax.plot([r.ci_lo, r.ci_hi], [yi, yi], color=c, lw=1.5, solid_capstyle="round"); ax.plot(r.delta, yi, "s" if s else "o", color=c, ms=4.5, mec="white", mew=0.7)
    ax.set_yticks(y); ax.set_yticklabels([NAMES[a] for a in d.A]); ax.set_ylim(-0.6, len(d) - 0.4); ax.set_xlim(-0.075, 0.05)
    ax.set_xlabel("Difference in held-out log-likelihood per leaf (nats)")
fig.subplots_adjust(left=0.165, right=0.992, top=0.98, bottom=0.27, wspace=0.07)
for ax, t in zip(axs, ("(a)", "(b)")):
    p = ax.get_position(); fig.text((p.x0 + p.x1) / 2, 0.075, t, **PANEL)
fig.savefig(OUT / "fig_quantum_vs_classical.pdf"); plt.close(fig)
# ------------------------------------------------------------------ 4. reliability of the 3-day risk (same source CSV, plain names)
rel = pd.read_csv(ROOT / "paper/figures_recovery_v2/fig4_source_reliability.csv")
STY = {"cal": ("Calendar", BLUE, "o"), "R": ("Calendar + color", ORANGE, "s"), "DR": ("Calendar + color + design", AQUA, "^")}
fig, axs = plt.subplots(1, 3, figsize=(PAGE_W, 2.45), sharey=True)
for ax, prot in zip(axs, ("grouped_cv", "loyo_2324", "loyo_2423")):
    ax.grid(color="#e6e6e6", lw=0.6); ax.set_axisbelow(True); ax.plot([0, 1], [0, 1], color=GREY, lw=0.8, ls="--")
    for cs, (n, c, mk) in STY.items():
        d = rel[(rel.covset == cs) & (rel.protocol == prot) & (rel.horizon == 3)]
        ax.plot(d.mean_pred, d.obs_rate, color=c, marker=mk, ms=4.5, lw=1.4, mec="white", mew=0.8, label=n)
    ax.set_xlabel("Mean predicted 3-day risk"); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_aspect("equal")
axs[0].set_ylabel("Observed 3-day event rate"); h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, loc="upper center", ncol=3, handlelength=1.8); fig.subplots_adjust(left=0.07, right=0.985, top=0.90, bottom=0.235, wspace=0.08)
for ax, t in zip(axs, ("(a)", "(b)", "(c)")):
    p = ax.get_position(); fig.text((p.x0 + p.x1) / 2, 0.065, t, **PANEL)
fig.savefig(OUT / "fig_reliability_3day.pdf"); plt.close(fig)
print("written to", OUT)
