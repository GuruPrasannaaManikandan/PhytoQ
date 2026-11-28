"""Generate Phase 4 publication-quality architecture and experimental evaluation plots."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.data.config import PHASE4_RESULTS_DIR, PROJECT_ROOT


def draw_architecture_diagram(fig_dir: Path) -> None:
    fig, ax = plt.subplots(figsize=(13.8, 6.6), dpi=220)
    ax.set_xlim(0, 13.8)
    ax.set_ylim(0, 6.6)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc="#f1f5f9", ec="#334155", tc="#0f172a", title_y_off=0.18, body_y_frac=0.40):
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.12", fc=fc, ec=ec, lw=1.4)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - title_y_off, title, ha="center", va="top", fontsize=9.2, fontweight="bold", color=tc)
        ax.text(x + w / 2, y + h * body_y_frac, body, ha="center", va="center", fontsize=7.6, color="#334155", linespacing=1.28)

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=1.4, color="#475569"))

    ax.text(6.9, 6.38, "PHYTOQ PHASE 4: HYBRID QUANTUM-CLASSICAL MULTIMODAL ARCHITECTURE", ha="center", va="top", fontsize=11.5, fontweight="bold", color="#0f172a")
    ax.text(6.9, 6.07, "Track A: ETH Zurich Pre-Lesion Wheat (Zero Mask-ID Leakage, Plot-Disjoint Splits)   |   Track B: Isolated IoT Benchmarks", ha="center", va="top", fontsize=8.5, color="#475569")

    # Inputs column
    box(0.3, 4.40, 2.75, 1.25, "Causal Meteorology", "336h x 11ch (ETH + KLO)\nStrict: hours_before_t0 < 0\nTrain-only Robust/Std Scale", fc="#e0f2fe", ec="#0284c7")
    box(0.3, 2.85, 2.75, 1.25, "Longitudinal Leaf RGB", "Causal seq K <= 4 frames (t <= t0)\n(96x384) Aspect-Preserving\nOptional S4 Mark Suppression", fc="#dcfce7", ec="#16a34a")
    box(0.3, 1.30, 2.75, 1.25, "Safe Observable Metadata", "trt, cultivar, DOY/Hour sin-cos\nobs_index, leaf_fg_pct\nNO mask/ID/post-hoc fields", fc="#fef3c7", ec="#d97706")

    # Encoders column
    box(3.65, 4.40, 2.45, 1.25, "WeatherSeq Encoder", "1D Conv Stem (4x, 2x)\nCausal GRU (d=48)\nTemporal Attn Pool -> zw", fc="#bae6fd", ec="#0369a1")
    box(3.65, 2.85, 2.45, 1.25, "VisualSeq Encoder", "ResNet-18 / LightLeafCNN\ndt-Aware GRU + Attn -> zv\nPlus latest-frame tok zv_t0", fc="#bbf7d0", ec="#15803d")
    box(3.65, 1.30, 2.45, 1.25, "Context Projector", "Linear + LayerNorm + GELU\n(d=48) -> zm", fc="#fde68a", ec="#b45309")

    # Token bottleneck + Matched E5 vs E6
    box(6.7, 2.65, 2.15, 1.85, "Bottleneck Tokens\n[4 tokens x d_bot]", "d_bot = 4 (or 6)\n[zw, zv_seq, zv_t0, zm]\nIdentical upstream\nbackbone for E5 & E6", fc="#f3e8ff", ec="#7e22ce", title_y_off=0.18, body_y_frac=0.35)
    box(9.45, 3.65, 4.05, 1.75, "E6: Quantum Variational Attention (VQC)", "Data-Reuploading QNode (4q / 6q, L=2)\nRX(pi*tanh) -> RY/RZ -> Ring CNOT\nPauliZ expvals -> Q/K/V Quantum Latent Attn", fc="#ede9fe", ec="#5b21b6")
    box(9.45, 1.55, 4.05, 1.75, "E5: Matched Classical Control", "Identical Token Bottleneck & Depth\nOrthogonal Residual Tanh Blocks -> Q/K/V\nParameter-Matched (<0.15% diff)", fc="#f1f5f9", ec="#475569")

    # Output + Track B
    box(3.65, 0.22, 9.85, 0.90, "Independent Censored Forecasting Heads & Stratified Eval", "H3, H5, H7 Binary BCE (Censored <NA> Masked)   |   Eval: S0 (1,628), S3a (1,398), S3b (670), sym0 (598), S3c (326), 2023->2024\nIsolated Track B IoT: AgriDataValue Real-Only Mildew (2020-2024) & Lecce 5-Sector 24h Soil Moisture Forecasting", fc="#fff1f2", ec="#be123c", title_y_off=0.14, body_y_frac=0.35)

    arrow(3.05, 5.02, 3.65, 5.02)
    arrow(3.05, 3.47, 3.65, 3.47)
    arrow(3.05, 1.92, 3.65, 1.92)
    arrow(6.10, 5.02, 6.70, 3.92)
    arrow(6.10, 3.47, 6.70, 3.57)
    arrow(6.10, 1.92, 6.70, 3.22)
    arrow(8.85, 3.85, 9.45, 4.45)
    arrow(8.85, 3.25, 9.45, 2.45)
    arrow(11.45, 1.55, 11.45, 1.16)

    fig.tight_layout()
    fig.savefig(fig_dir / "phase4_fig1_architecture.png", dpi=220)
    plt.close(fig)


def generate_all_phase4_figures(base: Path = PROJECT_ROOT) -> None:
    fig_dir = base / "docs/phase4/figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    draw_architecture_diagram(fig_dir)

    tab_path = PHASE4_RESULTS_DIR / "tabular_baselines_summary.csv"
    dl_path = PHASE4_RESULTS_DIR / "deep_and_quantum_summary.csv"
    if not (tab_path.exists() and dl_path.exists()):
        print("Skipping result plots; result CSVs not yet generated.")
        return

    tab = pd.read_csv(tab_path)
    dl = pd.read_csv(dl_path)

    # Combine primary test S0 across key representative models for Figure 2
    tab_s0 = tab[(tab["protocol"] == "primary_plot_grouped") & (tab["split"] == "test") & (tab["stratum"] == "S0")]
    dl_s0 = dl[(dl["protocol"] == "primary_plot_grouped") & (dl["split"] == "test") & (dl["stratum"] == "S0")]

    # Mean across seeds for E5 and E6
    dl_agg = (
        dl_s0.groupby(["horizon", "experiment"], as_index=False)[["pr_auc", "roc_auc", "brier", "ece", "pr_auc_ci95_lo", "pr_auc_ci95_hi"]]
        .mean()
    )

    key_rows = []
    # Pick best tabular per family
    for exp_key, label in (
        ("E0_prevalence_dummy", "E0 Dummy Rate"),
        ("E3_metadata", "E3 Metadata (LGBM)"),
        ("E1_weather", "E1 Weather (LGBM)"),
    ):
        sub = tab_s0[tab_s0["experiment"] == exp_key]
        if exp_key != "E0_prevalence_dummy":
            sub = sub[sub["model"] == "lgbm"]
        for _, r in sub.iterrows():
            key_rows.append({"horizon": r["horizon"], "label": label, "pr_auc": r["pr_auc"], "roc_auc": r["roc_auc"], "brier": r["brier"], "ece": r["ece"]})

    for exp_key, label in (
        ("E1_weather_gru_14d", "E1 Weather GRU (14d)"),
        ("E2_rgb_resnet_t0", "E2 RGB ResNet (t0)"),
        ("E2_rgb_resnet_seq4", "E2 RGB ResNet (Seq4)"),
        ("E4_multimodal_concat", "E4 Multimodal Concat"),
        ("E5_matched_cattn_4d", "E5 Classical Attn (4d, 3s)"),
        ("E6_quantum_attn_4q", "E6 Quantum Attn (4q, 3s)"),
    ):
        sub = dl_agg[dl_agg["experiment"] == exp_key]
        for _, r in sub.iterrows():
            key_rows.append({"horizon": r["horizon"], "label": label, "pr_auc": r["pr_auc"], "roc_auc": r["roc_auc"], "brier": r["brier"], "ece": r["ece"]})

    kdf = pd.DataFrame(key_rows)
    if len(kdf):
        labels_order = [
            "E0 Dummy Rate",
            "E3 Metadata (LGBM)",
            "E1 Weather (LGBM)",
            "E1 Weather GRU (14d)",
            "E2 RGB ResNet (t0)",
            "E2 RGB ResNet (Seq4)",
            "E4 Multimodal Concat",
            "E5 Classical Attn (4d, 3s)",
            "E6 Quantum Attn (4q, 3s)",
        ]
        horizons = ["H3", "H5", "H7"]
        fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.2), dpi=200)
        x = np.arange(len(labels_order))
        w = 0.25
        colors = ["#0284c7", "#0d9488", "#7c3aed"]
        for mi, (metric, title) in enumerate([("pr_auc", "Test PR-AUC (Primary Plot-Grouped S0)"), ("roc_auc", "Test ROC-AUC (Primary Plot-Grouped S0)")]):
            ax = axes[mi]
            for hi, h in enumerate(horizons):
                vals = []
                for lbl in labels_order:
                    m = kdf[(kdf["horizon"] == h) & (kdf["label"] == lbl)][metric]
                    vals.append(float(m.iloc[0]) if len(m) else np.nan)
                ax.bar(x + (hi - 1) * w, vals, width=w, label=h, color=colors[hi], alpha=0.9)
            ax.set_xticks(x)
            ax.set_xticklabels(labels_order, rotation=28, ha="right", fontsize=8)
            ax.set_ylim(0.0, 1.0)
            ax.set_ylabel(metric.upper())
            ax.set_title(title, fontsize=10, fontweight="bold")
            ax.grid(axis="y", alpha=0.25)
            ax.legend()
        plt.tight_layout()
        fig.savefig(fig_dir / "phase4_fig2_model_comparison.png", dpi=200)
        plt.close(fig)

    # Figure 3: Stratum sensitivity (S0, S3a, S3b, sym0, S3c) + Cross-year on H3 & H5
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.0), dpi=200)
    strata_order = ["S0", "S3a", "S3b", "sym0", "S3c"]
    models_plot = [
        ("E1_weather_gru_14d", "E1 Weather GRU", "#0284c7"),
        ("E2_rgb_resnet_seq4", "E2 RGB Seq4", "#16a34a"),
        ("E5_matched_cattn_4d", "E5 Classical Attn (4d)", "#475569"),
        ("E6_quantum_attn_4q", "E6 Quantum Attn (4q)", "#7c3aed"),
    ]
    for hi, h in enumerate(("H3", "H5")):
        ax = axes[hi]
        sub_h = dl[(dl["protocol"] == "primary_plot_grouped") & (dl["split"] == "test") & (dl["horizon"] == h)]
        for exp, lbl, col in models_plot:
            ys = []
            for st in strata_order:
                m = sub_h[(sub_h["experiment"] == exp) & (sub_h["stratum"] == st)]["pr_auc"]
                ys.append(float(m.mean()) if len(m) else np.nan)
            ax.plot(strata_order, ys, marker="o", lw=2.0, label=lbl, color=col)
        ax.set_title(f"{h} PR-AUC Across Mask-85 & Symptom Strata", fontsize=10, fontweight="bold")
        ax.set_ylabel("Test PR-AUC")
        ax.set_ylim(0.0, 0.95)
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8)
    plt.tight_layout()
    fig.savefig(fig_dir / "phase4_fig3_strata_sensitivity.png", dpi=200)
    plt.close(fig)

    # Figure 4: Calibration + Track B plots
    agri_p = PHASE4_RESULTS_DIR / "track_b_agridatavalue_results.csv"
    lecce_p = PHASE4_RESULTS_DIR / "track_b_lecce_results.csv"
    if agri_p.exists() and lecce_p.exists():
        agri = pd.read_csv(agri_p)
        lecce = pd.read_csv(lecce_p)
        fig, axes = plt.subplots(1, 2, figsize=(13.0, 4.8), dpi=200)

        # Left: AgriDataValue 3-day horizon PR-AUC across models
        ag3 = agri[(agri["horizon_d"] == 3) & (~agri["model"].str.startswith("COMPARE_"))]
        ag_piv = ag3.groupby(["target", "model"], as_index=False)["pr_auc"].mean()
        m_order = [m for m in ["dummy_rate", "logreg", "rf", "lgbm", "E5_ClassicalAttn_4d", "E6_QuantumAttn_4q"] if m in ag_piv["model"].unique()]
        xa = np.arange(len(m_order))
        for ti, tgt in enumerate(("down_mildew", "powdery_mildew")):
            vals = [float(ag_piv[(ag_piv["target"] == tgt) & (ag_piv["model"] == m)]["pr_auc"].iloc[0]) for m in m_order]
            axes[0].bar(xa + (ti - 0.5) * 0.35, vals, width=0.35, label=tgt)
        axes[0].set_xticks(xa)
        axes[0].set_xticklabels(m_order, rotation=24, ha="right", fontsize=8)
        axes[0].set_ylabel("Test PR-AUC")
        axes[0].set_title("Track B-1: AgriDataValue 3d Forecast (Chronological Test 2023-24)", fontsize=9.5, fontweight="bold")
        axes[0].grid(axis="y", alpha=0.25)
        axes[0].legend(fontsize=8)

        # Right: Lecce 24h Soil Moisture RMSE
        axes[1].bar(lecce["model"], lecce["rmse"], color=["#94a3b8", "#0284c7", "#16a34a", "#475569", "#7c3aed"][: len(lecce)])
        axes[1].set_ylabel("Test RMSE (% soil moisture)")
        axes[1].set_title("Track B-2: Lecce Multi-Sector 24h Soil Forecast RMSE", fontsize=9.5, fontweight="bold")
        axes[1].tick_params(axis="x", rotation=22, labelsize=8)
        axes[1].grid(axis="y", alpha=0.25)
        plt.tight_layout()
        fig.savefig(fig_dir / "phase4_fig4_track_b_results.png", dpi=200)
        plt.close(fig)

    print(f"Generated Phase 4 figures under {fig_dir}")


if __name__ == "__main__":
    generate_all_phase4_figures()
