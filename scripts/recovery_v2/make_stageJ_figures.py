"""Figures for Stages H-J (POST HOC). Every value is read from saved analysis outputs; nothing is typed by hand.

fig_stageJ_synthetic.pdf : (a) oracle regret per synthetic mechanism and head (base cells, mean and 95% t-CI over 10
                           replicates); (b) regret against training-sample size for three mechanisms.
fig_stageJ_mechanics.pdf : (a) distillation: R^2 of a classical Fourier surrogate fitted to the trained baseline circuit,
                           against the number of training inputs (real data, 50 fits); (b) gradient variance at random
                           initialisation against qubit count, by depth; (c) held-out log-likelihood change under noise and
                           finite shots applied to the exactly trained circuit (real data, additive mode).
Palette: validated categorical slots 1-5 (dataviz reference palette), markers as secondary encoding; sequential blue ramp
steps 250/400/550/700 for ordinal depth, direct labels.
"""
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]; RV = ROOT / "runs/recovery_v2"; FIG = ROOT / "paper/ieee_latex/figures"
C = {"lin": "#257de0", "trig": "#f47230", "trig_full": "#00b894", "trig_rp24": "#f2a600", "q1": "#ee7fac"}
MK = {"lin": "o", "trig": "s", "trig_full": "D", "trig_rp24": "^", "q1": "v"}
LBL = {"lin": "Linear", "trig": "Trigonometric", "trig_full": "Full Fourier", "trig_rp24": "Fourier, 24 params", "q1": "Baseline circuit"}
TXT, TXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 7.5, "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2,
                     "ytick.color": TXT2, "axes.linewidth": 0.6, "lines.linewidth": 1.4, "legend.frameon": False, "pdf.fonttype": 42})


def _ax(a):
    a.grid(axis="y", color=GRID, lw=0.5); a.set_axisbelow(True)
    for s in ("top", "right"): a.spines[s].set_visible(False)


def synthetic():
    S = pd.read_csv(RV / "stageJ/analysis/synthetic_summary.csv")
    fig, axs = plt.subplots(1, 3, figsize=(7.16, 2.5), gridspec_kw=dict(width_ratios=[1.7, 1, 1]))
    a, b, c = axs
    mechs = ["linear", "additive", "pair_sparse", "pair_dense", "high_sparse", "high_dense", "teacher"]
    names = ["Linear", "Additive", "Pairs,\nsparse", "Pairs,\ndense", "Higher,\nsparse", "Higher,\ndense", "Circuit\nteacher"]
    off = np.linspace(-0.28, 0.28, 5)
    for j, h in enumerate(C):
        d = S[(S["head"] == h) & S.cell.str.endswith("__base")].set_index("mech").reindex(mechs)
        a.errorbar(np.arange(len(mechs)) + off[j], d.regret_mean, yerr=d.regret_ci_half, fmt=MK[h], ms=4, color=C[h], ecolor=C[h], elinewidth=0.8,
                   capsize=0, label=LBL[h], mec="white", mew=0.5)
    a.set_xticks(range(len(mechs))); a.set_xticklabels(names, fontsize=6.6); a.set_ylabel("Regret vs oracle (nats per leaf)"); a.set_ylim(bottom=0)
    a.set_title("(a) Mechanism, 460 training leaves", loc="left", fontsize=7.5, color=TXT); _ax(a)
    for ax, m, ttl in ((b, "teacher", "(b) Circuit teacher"), (c, "pair_sparse", "(c) Sparse pairs")):
        for h in C:
            pts = []
            for cell, n in ((f"{m}__N150", 150), (f"{m}__base", 460), (f"{m}__N1000", 1000)):
                r = S[(S.cell == cell) & (S["head"] == h)]
                if len(r): pts.append((n, float(r.regret_mean.iloc[0]), float(r.regret_ci_half.iloc[0])))
            if len(pts) == 3:
                x, y, e = map(np.array, zip(*pts))
                ax.plot(x, y, marker=MK[h], ms=3.5, color=C[h], mec="white", mew=0.4); ax.fill_between(x, y - e, y + e, color=C[h], alpha=0.12, lw=0)
        ax.set_xscale("log"); ax.minorticks_off(); ax.set_xticks([150, 460, 1000]); ax.set_xticklabels(["150", "460", "1,000"])
        ax.set_xlabel("Training leaves"); ax.set_ylim(bottom=0); ax.set_title(ttl, loc="left", fontsize=7.5, color=TXT); _ax(ax)
    b.set_ylabel("Regret (nats per leaf)")
    hs, ls = a.get_legend_handles_labels()
    fig.legend(hs, ls, ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.04), fontsize=6.8, handletextpad=0.3, columnspacing=1.0)
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(FIG / "fig_stageJ_synthetic.pdf", bbox_inches="tight"); plt.close(fig)


def mechanics():
    Q = pd.concat([pd.read_csv(f) for f in sorted((RV / "stageJ/approx").glob("q1_function_*.csv"))])
    G = pd.read_csv(RV / "stageJ/expressivity/gradient_variance_v2.csv"); G = G[~G.tf]
    SW = pd.read_csv(RV / "stageI/analysis/noise_shot_sweep.csv"); SW = SW[SW["mode"] == "add"]
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(7.16, 2.3))
    ns = [25, 50, 100, 200, 400, 800]
    # each surrogate from where it is determined (more training inputs than features); minimum-norm least squares below that is not shown
    for kind, col, mk, nm, nmin in (("trig", C["trig"], "s", "Separable (16)", 100), ("trig_pair", C["trig_rp24"], "^", "Pairs (112)", 800), ("trig_full", C["trig_full"], "D", "Full (624)", 25)):
        nn = [n for n in ns if n >= nmin]; med = [Q[f"distill_{kind}_n{n}"].median() for n in nn]
        a.plot(nn, med, marker=mk, ms=3.5, color=col, mec="white", mew=0.4, label=nm)
        if kind == "trig_full":
            a.fill_between(nn, [Q[f"distill_{kind}_n{n}"].quantile(0.25) for n in nn], [Q[f"distill_{kind}_n{n}"].quantile(0.75) for n in nn], color=col, alpha=0.15, lw=0)
    a.set_xscale("log"); a.set_xticks(ns); a.set_xticklabels([str(n) for n in ns]); a.set_ylim(-0.2, 1.05); a.set_xlabel("Training inputs used")
    a.set_ylabel("Held-out $R^2$ of the circuit output"); a.legend(fontsize=6.5, loc="lower right"); a.set_title("(a) Classical surrogate", loc="left", fontsize=7.5); _ax(a)
    ramp = {1: "#84b9f3", 2: "#338ced", 4: "#1b64be", 8: "#0e3d7e"}
    for L, col in ramp.items():
        d = G[G.L == L].sort_values("n")
        if len(d):
            b.plot(d.n, d.var_mean, marker="o", ms=3, color=col, mec="white", mew=0.4, label=f"{L} layer{'s' if L > 1 else ''}")
    b.set_yscale("log"); b.set_xlabel("Qubits"); b.set_ylabel("Var$[\\partial\\mathcal{L}/\\partial\\theta]$"); b.set_xticks([2, 4, 6, 8, 10]); b.legend(fontsize=6.3, loc="lower left")
    b.set_title("(b) Gradient variance", loc="left", fontsize=7.5); _ax(b)
    for ch, col, mk, nm in (("depolarizing", C["lin"], "o", "Depolarizing $p_2$"), ("amplitude_damping", C["trig"], "s", "Amplitude damping"), ("readout", C["trig_full"], "D", "Readout flip")):
        d = SW[SW.channel == ch].sort_values("level")
        c.errorbar(d.level, d.delta_vs_exact, yerr=[d.delta_vs_exact - d.ci_lo, d.ci_hi - d.delta_vs_exact], fmt="-" + mk, ms=3, color=col, elinewidth=0.7, mec="white", mew=0.4, label=nm)
    c.axhline(0, color=TXT2, lw=0.6); c.set_xscale("log"); c.set_xlabel("Noise level at test"); c.set_ylabel("$\\Delta$ held-out log-lik. (nats/leaf)")
    c.legend(fontsize=6.3, loc="upper left"); c.set_title("(c) Noise on the trained circuit", loc="left", fontsize=7.5); _ax(c)
    fig.tight_layout(); fig.savefig(FIG / "fig_stageJ_mechanics.pdf", bbox_inches="tight"); plt.close(fig)


def equivalence():
    """Regenerates fig_quantum_vs_classical.pdf (Experiment IV, additive mode) from the stored Stage B B = 20,000 comparisons,
    as make_paper_figures_benchmark.py did, but with the interval the equivalence rule uses: thick bar = 90% CI (judged
    against the +-0.03 band), thin line = 95% CI; filled square = Holm p < 0.05 under the plot bootstrap."""
    NAMES = {"q1": "Baseline", "q2_L1": "Single layer", "q3_noreup": "No re-uploading", "q4_none": "No entanglement", "q4_chain": "Chain entanglement",
             "q_zz": "ZZ readout", "q_frozen": "Frozen angles"}
    Q = pd.read_csv(RV / "stageB/sensitivity_B20000/stageB_comparisons_B20000.csv")
    Q = Q[(Q.family == "primary") & (Q.protocol == "grouped_cv") & (Q.mode_A == "add") & Q.A.isin(NAMES)]
    PAGE_W = 0.98 * 505.12177 / 72.27; BLUE = "#257de0"
    fig, axs = plt.subplots(1, 2, figsize=(PAGE_W, 2.0), sharey=True, sharex=True)
    for ax, bh in zip(axs, ("lin", "trig")):
        d = Q[Q.B == bh].set_index("A").loc[list(NAMES)]; y = np.arange(len(d))[::-1]
        ax.axvspan(-0.03, 0.03, color="#eeeeee", zorder=0); ax.axvline(0, color="#555555", lw=0.8)
        for yi, (a, r) in zip(y, d.iterrows()):
            sig = r.p_holm < 0.05; c = BLUE if sig else "#777777"
            ax.plot([r.ci_lo, r.ci_hi], [yi, yi], color=c, lw=0.8, solid_capstyle="round")
            ax.plot([r.ci90_lo, r.ci90_hi], [yi, yi], color=c, lw=2.6, solid_capstyle="round")
            ax.plot(r.delta, yi, "s" if sig else "o", color=c, ms=4.5, mec="white", mew=0.7)
        ax.set_yticks(y); ax.set_yticklabels([NAMES[a] for a in d.index]); ax.set_ylim(-0.6, len(d) - 0.4); ax.set_xlim(-0.075, 0.05)
        ax.set_xlabel("Difference in held-out log-likelihood per leaf (nats)"); _ax(ax); ax.grid(False)
    fig.subplots_adjust(left=0.165, right=0.992, top=0.98, bottom=0.27, wspace=0.07)
    for ax, t in zip(axs, ("(a)", "(b)")):
        q = ax.get_position(); fig.text((q.x0 + q.x1) / 2, 0.075, t, fontfamily="Liberation Serif", fontsize=8, ha="center", va="top")
    fig.savefig(FIG / "fig_quantum_vs_classical.pdf"); plt.close(fig)


if __name__ == "__main__":
    import sys
    for f in (sys.argv[1:] or ["synthetic", "mechanics"]): globals()[f]()
    print("figures written")
