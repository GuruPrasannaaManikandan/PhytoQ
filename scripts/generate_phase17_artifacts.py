"""Generate Phase 17 publication-quality figures (paper/FIGURES/) and tables (paper/TABLES/)
strictly from verified Phase 16 outputs under runs/final_phase16/.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd


def main() -> None:
    fig_dir = Path("paper/FIGURES")
    tab_dir = Path("paper/TABLES")
    fig_dir.mkdir(parents=True, exist_ok=True)
    tab_dir.mkdir(parents=True, exist_ok=True)

    # Copy & curate publication tables
    shutil.copy("docs/phase16/FINAL_RESULTS_TABLES.csv", tab_dir / "table01_main_results_summary.csv")
    shutil.copy("runs/final_phase16/baselines/tabular_primary_s0_test.csv", tab_dir / "table02_classical_baselines.csv")
    qml_p_raw = pd.read_csv("runs/final_phase16/quantum_classical/qml_paired_comparisons.csv")
    # Add Holm-Bonferroni and Benjamini-Hochberg FDR adjusted p-values across all 12 comparisons
    def _holm(p):
        m = len(p); order = np.argsort(p); adj = np.empty(m); rmax = 0.0
        for r, idx in enumerate(order):
            rmax = max(rmax, (m - r) * p[idx]); adj[idx] = min(1.0, rmax)
        return adj
    def _bh(p):
        m = len(p); order = np.argsort(p); adj = np.empty(m); rmin = 1.0
        for r in range(m - 1, -1, -1):
            idx = order[r]; rmin = min(rmin, (m / (r + 1)) * p[idx]); adj[idx] = min(1.0, rmin)
        return adj
    qml_p_raw["pr_p_holm"] = _holm(qml_p_raw["pr_p_value"].to_numpy())
    qml_p_raw["pr_p_bh_fdr"] = _bh(qml_p_raw["pr_p_value"].to_numpy())
    qml_p_raw["roc_p_holm"] = _holm(qml_p_raw["roc_p_value"].to_numpy())
    qml_p_raw["roc_p_bh_fdr"] = _bh(qml_p_raw["roc_p_value"].to_numpy())
    qml_p_raw.to_csv(tab_dir / "table03_qml_paired_comparisons.csv", index=False)
    shutil.copy("runs/final_phase16/multimodal_fusion/modality_drop_ablations.csv", tab_dir / "table04_modality_drop_ablations.csv")
    shutil.copy("runs/final_phase16/cross_year_validation/year_gen_s0_test.csv", tab_dir / "table05_cross_year_generalization.csv")
    shutil.copy("runs/final_phase16/cross_year_validation/zenodo_external_oof.csv", tab_dir / "table06_zenodo_external_oof.csv")
    shutil.copy("runs/final_phase16/horizon_experiments/strict_cv_h3_h5_h7.csv", tab_dir / "table07_strict_cohort_cv.csv")

    dq = pd.read_csv("runs/final_phase16/deep_learning/deep_quantum_primary_s0_test.csv")
    qml_p = pd.read_csv("runs/final_phase16/quantum_classical/qml_paired_comparisons.csv")
    yr = pd.read_csv("runs/final_phase16/cross_year_validation/year_gen_s0_test.csv")
    md = pd.read_csv("runs/final_phase16/multimodal_fusion/modality_drop_ablations.csv")
    gc = pd.read_csv("data/processed/phase5/results/p5_int01_gradcam_cohort_stats.csv")
    att = pd.read_csv("data/processed/phase5/results/p5_int01_attention_diagnostics.csv")

    # Fig 1: Software-Only Architecture Overview
    fig, ax = plt.subplots(figsize=(11, 4.2), dpi=220)
    ax.axis("off")
    boxes = [
        (0.02, 0.58, 0.22, 0.28, "#e8f4f8", "RGB Leaf Sequences\n(ETH SympAtique)\nt <= t0 (96x384)"),
        (0.02, 0.14, 0.22, 0.28, "#eef7e8", "Meteorology\n(MeteoSwiss KLO)\nt < t0 (336h causal)"),
        (0.30, 0.36, 0.22, 0.32, "#fef5e7", "Encoders + Train-Only\nScaling & Metadata\n(ResNet18 / GRU)"),
        (0.58, 0.36, 0.20, 0.32, "#f4ecf7", "Multimodal Fusion\nConcat / Classical Attn\nvs. VQC (default.qubit)"),
        (0.83, 0.36, 0.15, 0.32, "#fdebd0", "Pre-Lesion\nEmergence\nH3 / H5 / H7"),
    ]
    for x, y, w, h, fc, txt in boxes:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", facecolor=fc, edgecolor="#333", linewidth=1.2))
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=8.5, fontweight="bold")
    for x0, y0, x1, y1 in [(0.25, 0.72, 0.29, 0.56), (0.25, 0.28, 0.29, 0.46), (0.53, 0.52, 0.57, 0.52), (0.79, 0.52, 0.82, 0.52)]:
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="->", lw=1.5, color="#333"))
    ax.set_title("PhytoQ Software-Only Multimodal Temporal Forecasting Architecture", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(fig_dir / "fig01_architecture_overview.png", dpi=220)
    plt.close(fig)

    # Fig 2: Main Model Benchmark Across H3 / H5 / H7
    exps = ["E1_weather_gru_14d", "E2_rgb_resnet_t0", "E2_rgb_resnet_seq4", "E4_multimodal_concat", "E5_matched_cattn_4d", "E6_quantum_attn_4q"]
    labels = ["WeatherGRU", "ResNet-t0", "ResNet-Seq4", "MM-Concat", "CAttn-4d", "QAttn-4q"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), dpi=220)
    x = np.arange(len(exps))
    w = 0.25
    for ax_i, (metric, title) in enumerate([("pr_auc", "PR-AUC (AUPRC) by Horizon"), ("roc_auc", "ROC-AUC by Horizon")]):
        ax = axes[ax_i]
        for hi, h in enumerate(["H3", "H5", "H7"]):
            sub = dq[dq["horizon"] == h].groupby("experiment")[metric].mean()
            vals = [float(sub.get(e, np.nan)) for e in exps]
            ax.bar(x + (hi - 1) * w, vals, width=w, label=h)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=20, ha="right", fontsize=8.5)
        ax.set_ylim(0.3, 1.0)
        if metric == "pr_auc":
            for prev, col, lbl in [(0.3739, "#1f77b4", "H3 prev (0.37)"), (0.6186, "#ff7f0e", "H5 prev (0.62)"), (0.7821, "#2ca02c", "H7 prev (0.78)")]:
                ax.axhline(prev, color=col, linestyle=":", lw=1.0, alpha=0.75, label=lbl)
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.grid(axis="y", alpha=0.3)
        ax.legend(fontsize=7.5, ncol=2)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig02_model_benchmark_horizons.png", dpi=220)
    plt.close(fig)

    # Fig 3: Quantum vs Classical Paired Delta & Runtime Overhead
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2), dpi=220)
    sub_q = qml_p.head(6)
    y_pos = np.arange(len(sub_q))
    axes[0].errorbar(
        sub_q["delta_pr_auc"], y_pos,
        xerr=[sub_q["delta_pr_auc"] - sub_q["delta_pr_ci95_lo"], sub_q["delta_pr_ci95_hi"] - sub_q["delta_pr_auc"]],
        fmt="o", color="#5b2c6f", capsize=4,
    )
    axes[0].axvline(0.0, color="#c0392b", linestyle="--", lw=1.2)
    axes[0].set_yticks(y_pos)
    axes[0].set_yticklabels([f"{r['model_A']} vs\n{r['model_B']}" for _, r in sub_q.iterrows()], fontsize=7.5)
    axes[0].set_xlabel("Delta PR-AUC (95% Plot-Cluster Bootstrap CI)")
    axes[0].set_title("H3 Paired Quantum vs. Classical Comparison", fontsize=10, fontweight="bold")
    axes[0].grid(axis="x", alpha=0.3)

    rt = dq[dq["experiment"].isin(["E5_matched_cattn_4d", "E6_quantum_attn_4q", "E5_matched_cattn_6d", "E6_quantum_attn_6q"])].groupby("experiment")["train_secs"].mean()
    rt_keys = ["E5_matched_cattn_4d", "E6_quantum_attn_4q", "E5_matched_cattn_6d", "E6_quantum_attn_6q"]
    axes[1].bar(["CAttn-4d", "QAttn-4q", "CAttn-6d", "QAttn-6q"], [float(rt.get(k, 0.0)) for k in rt_keys], color=["#2e86c1", "#8e44ad", "#2e86c1", "#8e44ad"])
    axes[1].set_ylabel("Mean Training Time (s)")
    axes[1].set_title("Simulation Training Cost (CPU default.qubit)", fontsize=10, fontweight="bold")
    axes[1].grid(axis="y", alpha=0.3)
    fig.tight_layout()
    old_fig3 = fig_dir / "fig03_quantum_vs_classical_equivalence.png"
    if old_fig3.exists():
        old_fig3.unlink()
    fig.savefig(fig_dir / "fig03_quantum_vs_classical_comparison.png", dpi=220)
    plt.close(fig)

    # Fig 4: Cross-Year & Modality Drop
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2), dpi=220)
    yr_h3 = yr[yr["horizon"] == "H3"].groupby("experiment")[["pr_auc", "roc_auc"]].mean()
    yr_exps = ["E1_weather_gru_14d", "E2_rgb_resnet_t0", "E4_multimodal_concat", "E5_matched_cattn_4d", "E6_quantum_attn_4q"]
    x_y = np.arange(len(yr_exps))
    axes[0].bar(x_y - 0.18, [float(yr_h3.loc[e, "pr_auc"]) for e in yr_exps], width=0.36, label="PR-AUC")
    axes[0].bar(x_y + 0.18, [float(yr_h3.loc[e, "roc_auc"]) for e in yr_exps], width=0.36, label="ROC-AUC")
    axes[0].set_xticks(x_y)
    axes[0].set_xticklabels(["WeatherGRU", "ResNet-t0", "MM-Concat", "CAttn-4d", "QAttn-4q"], rotation=20, ha="right", fontsize=8)
    axes[0].set_ylim(0.4, 0.9)
    axes[0].set_title("2023->2024 Cross-Year Generalization (H3)", fontsize=10, fontweight="bold")
    axes[0].legend()
    axes[0].grid(axis="y", alpha=0.3)

    ab_order = ["Full_Multimodal", "Drop_Weather", "Drop_RGB", "Drop_Metadata"]
    md_h3 = md[(md["horizon"] == "H3") & (md["cohort"] == "Cohort_B")].copy()
    x_ab = np.arange(len(ab_order))
    w_ab = 0.25
    for mi, (m_name, m_lbl, col) in enumerate([
        ("E4_concat", "MM-Concat", "#1f618d"),
        ("E5_matched_cattn_4d", "CAttn-4d", "#2e86c1"),
        ("E6_quantum_attn_4q", "QAttn-4q", "#8e44ad"),
    ]):
        sub_m = md_h3[md_h3["model"] == m_name].set_index("ablation")
        vals_m = [float(sub_m.loc[a, "pr_auc"]) for a in ab_order]
        axes[1].bar(x_ab + (mi - 1) * w_ab, vals_m, width=w_ab, label=m_lbl, color=col)
    axes[1].axhline(0.2206, color="#c0392b", linestyle=":", lw=1.0, label="Base rate (0.221)")
    axes[1].set_xticks(x_ab)
    axes[1].set_xticklabels(ab_order, rotation=15, ha="right", fontsize=8)
    axes[1].set_ylim(0.15, 0.72)
    axes[1].set_ylabel("PR-AUC")
    axes[1].set_title("Cohort B (n=68, 15 pos) Modality-Drop (H3)", fontsize=10, fontweight="bold")
    axes[1].legend(fontsize=7.5)
    axes[1].grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig04_cross_year_and_modality_drop.png", dpi=220)
    plt.close(fig)

    # Fig 5: Interpretability Limitations Audit
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.0), dpi=220)
    axes[0].boxplot([gc["cam_mean_leaf"].dropna(), gc["cam_mean_bg"].dropna()], tick_labels=["Leaf Region", "Background/Padding"])
    axes[0].set_ylabel("Mean Grad-CAM Activation")
    axes[0].set_title("Grad-CAM Leaf vs. Background Activation (N=71)", fontsize=10, fontweight="bold")
    axes[0].grid(axis="y", alpha=0.3)

    att_h3 = att[att["horizon"] == "H3"]
    streams = ["attn_to_weather", "attn_to_rgb_seq", "attn_to_rgb_t0", "attn_to_meta"]
    x_s = np.arange(len(streams))
    for idx, (_, r) in enumerate(att_h3.iterrows()):
        axes[1].bar(x_s + (idx - 0.5) * 0.35, [r[s] for s in streams], width=0.35, label=r["model"])
    axes[1].axhline(0.25, color="#c0392b", linestyle="--", lw=1.0, label="Uniform (0.25)")
    axes[1].set_xticks(x_s)
    axes[1].set_xticklabels(["Weather", "RGB-Seq", "RGB-t0", "Meta"], fontsize=8.5)
    axes[1].set_ylim(0.0, 0.4)
    axes[1].set_title("H3 Attention Weights (Near-Uniform Entropy ~1.384)", fontsize=10, fontweight="bold")
    axes[1].legend(fontsize=8)
    axes[1].grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig05_interpretability_audit.png", dpi=220)
    plt.close(fig)
    print("Generated 5 publication figures and 7 tables under paper/")


if __name__ == "__main__":
    main()
