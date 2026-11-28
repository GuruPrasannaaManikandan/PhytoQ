"""Phase 5 Part 9: Generate 12 publication-quality figures & machine-readable source CSVs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import pandas as pd

from src.data.config import PROJECT_ROOT

P5_RES = PROJECT_ROOT / "data/processed/phase5/results"
P4_RES = PROJECT_ROOT / "data/processed/phase4/results"
FIG_DIR = PROJECT_ROOT / "docs/phase5/figures"
SRC_DIR = PROJECT_ROOT / "data/processed/phase5/figure_source_data"


def _setup_style() -> None:
    plt.rcParams.update({
        "font.size": 9.5,
        "axes.titlesize": 10.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 9.5,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "legend.fontsize": 8.0,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.dpi": 220,
        "savefig.bbox": "tight",
    })


def gen_fig01_architecture() -> None:
    qml_df = pd.read_csv(P5_RES / "p5_qml_ablations.csv")
    specs = qml_df.groupby("config")[["use_quantum", "d_bot", "n_layers", "circuit_depth", "num_gates", "n_params", "peak_py_mb"]].first().reset_index()
    specs.to_csv(SRC_DIR / "fig01_architecture_specs.csv", index=False)

    fig, ax = plt.subplots(figsize=(11.5, 4.6))
    ax.axis("off")
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5)

    def box(x, y, w, h, text, fc="#f0fdfa", ec="#0f766e", fw="bold", fs=8.3):
        p = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.12", facecolor=fc, edgecolor=ec, linewidth=1.4)
        ax.add_patch(p)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight=fw, color="#0f172a")

    box(0.2, 3.4, 2.3, 1.05, "Causal Weather (t <= t0)\n336h x 11 ch (ETH+KLO)\nGRU Encoder (48d)", fc="#eff6ff", ec="#1d4ed8")
    box(0.2, 1.95, 2.3, 1.05, "Leaf RGB Seq (t <= t0)\n<=4 visits (96x384 / 128x512)\nResNet-18 + Temporal Attn", fc="#ecfdf5", ec="#047857", fs=7.8)
    box(0.2, 0.5, 2.3, 1.05, "Static Metadata (t0)\nCultivar, Treatment, Year\nAllowlist Safe (17-22d)", fc="#fefce8", ec="#a16207")

    box(3.2, 1.9, 1.95, 1.4, "4 Domain Tokens\n[Weather, RGB_seq,\nRGB_t0, Meta]\nBottleneck d_bot (4..32)", fc="#f8fafc", ec="#475569")
    for yy in (3.92, 2.47, 1.02):
        ax.annotate("", xy=(3.14, 2.6), xytext=(2.58, yy), arrowprops=dict(arrowstyle="->", lw=1.2, color="#475569"))

    box(5.75, 2.75, 2.55, 1.5, "Classical Matched Branch (E5)\nOrthogonal Linear + Tanh Residual\n68,507 params (4d) | 74.4k (16d)\n~4.2-16.9s train | 0 QNodes", fc="#e2e8f0", ec="#334155")
    box(5.75, 0.8, 2.55, 1.5, "Quantum VQC Branch (E6)\nRX Angle + RY/RZ + CNOT Ring\n4q/6q, L=1..3 (16-48 gates)\n86k-150k QNode evals | 31-65s", fc="#f5f3ff", ec="#6d28d9")
    ax.annotate("", xy=(5.68, 3.45), xytext=(5.2, 2.75), arrowprops=dict(arrowstyle="->", lw=1.3, color="#334155"))
    ax.annotate("", xy=(5.68, 1.55), xytext=(5.2, 2.45), arrowprops=dict(arrowstyle="->", lw=1.3, color="#6d28d9"))

    box(8.9, 1.85, 2.8, 1.5, "Forecasting & Rigor Tracks\n1. Track A: H3/H5/H7 STB Onset\n   Cohorts A/B/C/D1-D3 + Year-Gen\n2. External: Zenodo 22769969 (5-fold)\n3. Track B IoT: AgriDataValue & Lecce", fc="#fff1f2", ec="#be123c", fs=7.8)
    ax.annotate("", xy=(8.85, 2.75), xytext=(8.38, 3.45), arrowprops=dict(arrowstyle="->", lw=1.2, color="#334155"))
    ax.annotate("", xy=(8.85, 2.45), xytext=(8.38, 1.55), arrowprops=dict(arrowstyle="->", lw=1.2, color="#6d28d9"))

    ax.axvline(2.8, ymin=0.05, ymax=0.95, ls="--", color="#dc2626", lw=1.2)
    ax.text(2.8, 4.78, "STRICT CAUSAL BOUNDARY (t <= t0; no n85/lesion labels)", ha="center", va="bottom", fontsize=8.0, color="#dc2626", fontweight="bold")
    ax.set_title("PhytoQ Multimodal Longitudinal Architecture, Hybrid Classical/Quantum Fusion & Validation Design")
    fig.savefig(FIG_DIR / "p5_fig01_architecture_and_pipeline.png")
    plt.close(fig)


def gen_fig02_source_only() -> None:
    df = pd.read_csv(P5_RES.parent / "phase5_cohort_manifest.csv")
    picks = []
    for cname, mask in (
        ("Cohort_C2_Clean", df["cohort_C2_zero_damage"]),
        ("Cohort_D1_Sub500", df["cohort_D1_small_lt500"]),
        ("Cohort_D2_500_999", df["cohort_D2_incip_500_999"]),
        ("Cohort_D3_Margin1000", df["cohort_D3_margin_ge1000"]),
        ("Cohort_C1_RustNo85", df["cohort_B"] & (df["n_rust_at_t0"] >= 10)),
    ):
        sub = df[mask].head(1).copy()
        sub["panel_role"] = cname
        picks.append(sub[["panel_role", "sample_id", "year", "n85", "n85_max_cc", "n127", "n_rust_at_t0", "n_pycn_at_t0", "days_until_first_lesion"]])
    pd.concat(picks, ignore_index=True).to_csv(SRC_DIR / "fig02_strict_cohort_examples.csv", index=False)


def gen_fig03_funnel_and_intervals() -> None:
    with open(P5_RES / "p5_temporal_and_cohort_audit.json") as f:
        aud = json.load(f)
    df = pd.read_csv(P5_RES.parent / "phase5_cohort_manifest.csv")

    cohorts = ["cohort_A", "cohort_D", "cohort_D3_margin_ge1000", "cohort_D2_incip_500_999", "cohort_D1_small_lt500", "cohort_B", "cohort_C1_no_fungal"]
    labels = ["Cohort A\n(All S0)", "Cohort D\n(n85>0)", "D3\n(>=1000px)", "D2\n(500-999)", "D1\n(<500px)", "Cohort B\n(n85==0)", "Cohort C\n(Clean)"]
    rows = []
    for k, lbl in zip(cohorts, labels):
        c = aud["cohort_counts"][k]
        rows.append({
            "cohort": lbl.replace("\n", " "), "N": c["N"], "H3_rate": c["H3_rate"] * 100,
            "H5_rate": c["H5_pos"] / c["H5_valid"] * 100, "H7_rate": c["H7_pos"] / c["H7_valid"] * 100,
            "median_dt_days": c["median_dt_lesion"],
        })
    sdf = pd.DataFrame(rows)
    sdf.to_csv(SRC_DIR / "fig03_cohort_funnel_source.csv", index=False)

    # First-lesion final-zero gap distribution
    gaps = df.groupby("leaf_UID")["days_until_first_lesion"].min().dropna() * 24.0
    gaps.to_frame("final_zero_to_first_lesion_hours").to_csv(SRC_DIR / "fig03_leaf_gap_hours.csv")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.3))
    x = np.arange(len(sdf))
    w = 0.25
    ax1.bar(x - w, sdf["H3_rate"], width=w, label="H3 (<=3d)", color="#0f766e")
    ax1.bar(x, sdf["H5_rate"], width=w, label="H5 (<=5d)", color="#0284c7")
    ax1.bar(x + w, sdf["H7_rate"], width=w, label="H7 (<=7d)", color="#7c3aed")
    for i, r in sdf.iterrows():
        ax1.text(i, max(r["H3_rate"], r["H5_rate"], r["H7_rate"]) + 2, f"N={int(r['N'])}", ha="center", fontsize=7.5, color="#334155")
    ax1.set_xticks(x)
    ax1.set_xticklabels(["A\n(All S0)", "D\n(n85>0)", "D3\n>=1k", "D2\n500-999", "D1\n<500", "B\n0px", "C\nClean"], fontsize=7.6)
    ax1.set_ylabel("Positive Emergence Rate (%)")
    ax1.set_ylim(0, 108)
    ax1.set_title("(a) SympAtique Strict Cohort Counts & Emergence Rates")
    ax1.legend(frameon=False, loc="upper right")
    fig.subplots_adjust(wspace=0.25)

    ax2.hist(gaps.values, bins=24, color="#0d9488", edgecolor="white", alpha=0.88)
    q = aud["last_pre_lesion_to_first_lesion_hours_quantiles"]
    ax2.axvline(q["median"], color="#dc2626", ls="--", lw=1.6, label=f"Median: {q['median']:.1f}h ({q['median']/24:.2f}d)")
    ax2.axvline(q["p90"], color="#b45309", ls=":", lw=1.6, label=f"p90: {q['p90']:.1f}h ({q['p90']/24:.2f}d)")
    ax2.set_xlabel("Gap From Final n_lesion==0 Frame to First n_lesion>0 Frame (Hours)")
    ax2.set_ylabel("Tracked Leaves (N = 256 uncensored)")
    ax2.set_title("(b) Interval-Censoring Discretization Width Across Leaves")
    ax2.legend(frameon=False)
    fig.savefig(FIG_DIR / "p5_fig03_cohort_funnel_and_intervals.png")
    plt.close(fig)


def gen_fig04_main_benchmarks() -> None:
    dq = pd.read_csv(P4_RES / "deep_and_quantum_summary.csv")
    tb = pd.read_csv(P4_RES / "tabular_baselines_summary.csv")
    dq_s0 = dq[(dq["stratum"] == "S0") & (dq["split"] == "test")].copy()
    tb_s0 = tb[(tb["stratum"] == "S0") & (tb["split"] == "test")].copy()

    picks = [
        ("E0 Dummy", tb_s0[tb_s0["experiment"] == "E0_prevalence_dummy"]),
        ("E1 Weather LogReg", tb_s0[(tb_s0["experiment"] == "E1_weather") & (tb_s0["model"] == "logreg")]),
        ("E1 Weather GRU", dq_s0[dq_s0["experiment"] == "E1_weather_gru_14d"]),
        ("E2 RGB Seq4", dq_s0[dq_s0["experiment"] == "E2_rgb_resnet_seq4"]),
        ("E3 Meta LogReg", tb_s0[(tb_s0["experiment"] == "E3_metadata") & (tb_s0["model"] == "logreg")]),
        ("E4 Concat", dq_s0[dq_s0["experiment"] == "E4_multimodal_concat"]),
        ("E5 ClassicalAttn", dq_s0[dq_s0["experiment"] == "E5_matched_cattn_4d"]),
        ("E6 QuantumAttn", dq_s0[dq_s0["experiment"] == "E6_quantum_attn_4q"]),
    ]
    rows = []
    for label, sub in picks:
        if len(sub) == 0:
            continue
        g = sub.groupby(["protocol", "horizon"])[["pr_auc", "pr_auc_ci95_lo", "pr_auc_ci95_hi", "roc_auc"]].mean().reset_index()
        g["label"] = label
        rows.append(g)
    bdf = pd.concat(rows, ignore_index=True)
    bdf.to_csv(SRC_DIR / "fig04_main_model_benchmark.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.4), sharey=True)
    order = [p[0] for p in picks]
    colors = ["#94a3b8", "#60a5fa", "#2563eb", "#10b981", "#f59e0b", "#64748b", "#334155", "#7c3aed"]
    for ax, proto, title in zip(axes, ("primary_plot_grouped", "year_generalization"), ("(a) Primary Plot-Grouped Test (2023+2024)", "(b) Out-of-Year Generalization (2023 -> 2024)")):
        sub = bdf[bdf["protocol"] == proto]
        x = np.arange(3)
        w = 0.095
        for idx, (lbl, col) in enumerate(zip(order, colors)):
            s2 = sub[sub["label"] == lbl].set_index("horizon").reindex(["H3", "H5", "H7"])
            vals = s2["pr_auc"].to_numpy()
            ax.bar(x + (idx - 3.5) * w, vals, width=w, label=lbl, color=col)
        ax.set_xticks(x)
        ax.set_xticklabels(["H3 (<=3d)", "H5 (<=5d)", "H7 (<=7d)"])
        ax.set_title(title)
        ax.set_ylim(0, 1.04)
    axes[0].set_ylabel("PR-AUC (Full S0 Test)")
    axes[1].legend(frameon=False, ncol=2, loc="lower right")
    fig.savefig(FIG_DIR / "p5_fig04_main_model_benchmark_cis.png")
    plt.close(fig)


def gen_fig05_strict_cohorts() -> None:
    s1 = pd.read_csv(P5_RES / "p5_str01_saved_model_cohorts.csv")
    cv = pd.read_csv(P5_RES / "p5_str02_03_strict_retrained_cv.csv")
    cv.to_csv(SRC_DIR / "fig05_strict_cv_source.csv", index=False)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))
    # Panel a: Year-gen saved model slice PR-AUC (Cohort A vs B vs C1 vs D2) at H5
    sub1 = s1[(s1["protocol"] == "year_generalization") & (s1["horizon"] == "H5") & (s1["cohort"].isin(["Cohort_A", "Cohort_B", "Cohort_C1", "Cohort_D2"]))]
    piv1 = sub1.groupby(["cohort", "experiment"])["pr_auc"].mean().unstack()
    cols = ["E1_weather_gru_14d", "E2_rgb_resnet_seq4", "E4_concat", "E5_matched_cattn_4d", "E6_quantum_attn_4q"]
    piv1 = piv1.reindex(index=["Cohort_D2", "Cohort_A", "Cohort_B", "Cohort_C1"])[cols]
    piv1.to_csv(SRC_DIR / "fig05_yeargen_h5_strata.csv")

    x = np.arange(len(piv1))
    w = 0.15
    pal = ["#2563eb", "#10b981", "#64748b", "#334155", "#7c3aed"]
    for i, (c, col) in enumerate(zip(cols, pal)):
        ax1.bar(x + (i - 2) * w, piv1[c].to_numpy(), width=w, label=c.replace("_matched_cattn_4d", "").replace("_quantum_attn_4q", "").replace("_gru_14d", "").replace("_resnet_seq4", ""), color=col)
    ax1.set_xticks(x)
    ax1.set_xticklabels(["D2\n(500-999)", "A\n(Full)", "B\n(n85==0)", "C1\n(Clean)"])
    ax1.set_ylim(0, 1.08)
    ax1.set_ylabel("PR-AUC (Out-of-Year 2024, H5)")
    ax1.set_title("(a) Year-Gen Saved Models Across Lesion Purity Strata")
    ax1.legend(frameon=False, loc="lower left", fontsize=7.5)

    # Panel b: Retrained 5-fold CV inside Cohort_B, Cohort_C_strict, Cohort_B_strict_target (H3 & H5)
    models = ["dummy_rate", "E1_weather_logreg", "E2_rgb_resnet_seq4", "E5_matched_cattn_4d", "E6_quantum_attn_4q"]
    mlbls = ["Dummy", "E1 Weather LR", "E2 RGB Seq4", "E5 CAttn", "E6 QAttn"]
    csets = [("P5-STR-02", "Cohort_B", "H3"), ("P5-STR-02", "Cohort_C_strict", "H3"), ("P5-STR-03", "Cohort_B_strict_target", "H3"), ("P5-STR-02", "Cohort_B", "H5")]
    clbls = ["B (n85==0)\nH3", "C (Clean)\nH3", "B (Strict Target)\nH3", "B (n85==0)\nH5"]
    x2 = np.arange(len(csets))
    for i, (m, ml, col) in enumerate(zip(models, mlbls, ["#94a3b8", "#2563eb", "#10b981", "#334155", "#7c3aed"])):
        vals = []
        for pid, ch, hr in csets:
            row = cv[(cv["p5_id"] == pid) & (cv["cohort"] == ch) & (cv["horizon"] == hr) & (cv["model"] == m)]
            vals.append(float(row["pr_auc"].iloc[0]) if len(row) else np.nan)
        ax2.bar(x2 + (i - 2) * w, vals, width=w, label=ml, color=col)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(clbls)
    ax2.set_ylim(0, 0.85)
    ax2.set_ylabel("5-Fold Plot-Grouped OOF PR-AUC")
    ax2.set_title("(b) Models Retrained Strictly Inside Zero-85 / Clean Cohorts")
    ax2.legend(frameon=False, loc="upper left", fontsize=7.5)
    fig.savefig(FIG_DIR / "p5_fig05_strict_lesion_free_cv.png")
    plt.close(fig)


def gen_fig06_shift_and_cal() -> None:
    sh = pd.read_csv(P5_RES / "p5_gen01_year_distribution_shift.csv").sort_values("ks_stat", ascending=True)
    cal = pd.read_csv(P5_RES / "p5_gen01_calibration_recheck.csv")
    sh.to_csv(SRC_DIR / "fig06_year_shift_source.csv", index=False)
    cal.to_csv(SRC_DIR / "fig06_calibration_source.csv", index=False)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.5))
    ax1.barh(sh["feature"], sh["ks_stat"], color="#0284c7", alpha=0.88)
    for y_i, v in enumerate(sh["ks_stat"]):
        ax1.text(v + 0.015, y_i, f"{v:.3f}", va="center", fontsize=7.5)
    ax1.set_xlim(0, 1.12)
    ax1.set_xlabel("Two-Sample KS Statistic (2023 vs 2024)")
    ax1.set_title("(a) Inter-Annual Covariate & Acquisition Drift")

    sub_p = cal[cal["protocol"] == "primary_plot_grouped"].copy()
    sub_p["lbl"] = sub_p["horizon"] + "\n" + sub_p["experiment"].str.replace("_matched_cattn_4d", "").str.replace("_quantum_attn_4q", "")
    x = np.arange(len(sub_p))
    ax2.bar(x - 0.18, sub_p["raw_ece"], width=0.35, label="Raw ECE", color="#f97316")
    ax2.bar(x + 0.18, sub_p["platt_ece"], width=0.35, label="Val-Platt ECE", color="#0d9488")
    ax2.set_xticks(x)
    ax2.set_xticklabels(sub_p["lbl"])
    ax2.set_ylabel("Expected Calibration Error (ECE)")
    ax2.set_title("(b) Primary Test ECE Before vs After Validation Platt Scaling")
    ax2.legend(frameon=False)
    fig.savefig(FIG_DIR / "p5_fig06_year_shift_and_calibration.png")
    plt.close(fig)


def gen_fig07_robustness() -> None:
    g2 = pd.read_csv(P5_RES / "p5_gen02_window_and_noise.csv")
    g3 = pd.read_csv(P5_RES / "p5_gen03_image_geometry.csv")
    g2.to_csv(SRC_DIR / "fig07_window_noise_source.csv", index=False)
    g3.to_csv(SRC_DIR / "fig07_image_geometry_source.csv", index=False)

    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.1))
    # (a) Window 72h / 168h / 336h
    win = g2[g2["p5_id"] == "P5-GEN-02-window"].groupby(["horizon", "window_h"])["pr_auc"].agg(["mean", "std"]).reset_index()
    for hr, col in (("H3", "#0f766e"), ("H5", "#2563eb")):
        s = win[win["horizon"] == hr]
        axes[0].errorbar(s["window_h"], s["mean"], yerr=s["std"], marker="o", lw=2, capsize=4, label=hr, color=col)
    axes[0].set_xticks([72, 168, 336])
    axes[0].set_xticklabels(["3d (72h)", "7d (168h)", "14d (336h)"])
    axes[0].set_ylabel("WeatherGRU PR-AUC (Mean±SD)")
    axes[0].set_title("(a) Meteorological Window Length")
    axes[0].legend(frameon=False)

    # (b) Gaussian weather noise on H3
    ns = g2[(g2["p5_id"] == "P5-GEN-02-noise") & (g2["horizon"] == "H3")]
    for m, col in (("E1_weather_gru_14d", "#2563eb"), ("E5_matched_cattn_4d", "#334155"), ("E6_quantum_attn_4q", "#7c3aed")):
        s = ns[ns["model"] == m].sort_values("noise_sigma")
        axes[1].plot(s["noise_sigma"], s["pr_auc"], marker="s", lw=2, label=m.split("_")[0], color=col)
    axes[1].set_xlabel("Weather Gaussian Noise Sigma (SD)")
    axes[1].set_ylabel("H3 Primary Test PR-AUC")
    axes[1].set_title("(b) Weather Sensor Noise Resilience")
    axes[1].legend(frameon=False)

    # (c) Image Geometry Seq4 on H3 (Cohort A vs B)
    s3 = g3[(g3["horizon"] == "H3") & (g3["use_seq"] == True)].groupby(["cohort", "geometry"])["pr_auc"].mean().unstack()
    geoms = ["96x384_aspect_1to4", "128x512_aspect_1to4_hd", "224x224_squashed_1to1"]
    glbls = ["96x384\n(1:4)", "128x512\n(1:4 HD)", "224x224\n(Squash)"]
    x3 = np.arange(3)
    axes[2].bar(x3 - 0.17, [s3.loc["Cohort_A", g] for g in geoms], width=0.33, label="Cohort A", color="#0f766e")
    axes[2].bar(x3 + 0.17, [s3.loc["Cohort_B", g] for g in geoms], width=0.33, label="Cohort B (n85=0)", color="#f59e0b")
    axes[2].set_xticks(x3)
    axes[2].set_xticklabels(glbls)
    axes[2].set_ylabel("ResNet-18 Seq4 H3 PR-AUC")
    axes[2].set_title("(c) Resolution & Aspect-Ratio Sensitivity")
    axes[2].legend(frameon=False)
    fig.savefig(FIG_DIR / "p5_fig07_robustness_window_noise_geom.png")
    plt.close(fig)


def gen_fig08_qml_ablations() -> None:
    df = pd.read_csv(P5_RES / "p5_qml_ablations.csv")
    df.to_csv(SRC_DIR / "fig08_qml_ablations_source.csv", index=False)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.6))
    ca = df[df["cohort"] == "Cohort_A"].groupby(["horizon", "config"])[["pr_auc", "train_secs", "use_quantum"]].agg(["mean", "std"]).reset_index()
    order = [
        "E5_cattn_4d", "E5_cattn_6d", "E5_wide_cattn_16d", "E5_wide_cattn_32d",
        "E6_qattn_4q_L1", "E6_qattn_4q_L2_ring_reup", "E6_qattn_4q_L3",
        "E6_qattn_4q_linear", "E6_qattn_4q_noent", "E6_qattn_4q_noreupload", "E6_qattn_6q_L2_ring_reup",
    ]
    short = ["C4d", "C6d", "C16d", "C32d", "Q4 L1", "Q4 L2", "Q4 L3", "Q4 lin", "Q4 noent", "Q4 noreup", "Q6 L2"]
    x = np.arange(len(order))
    for i, (hr, off, col) in enumerate((("H3", -0.18, "#0284c7"), ("H5", +0.18, "#7c3aed"))):
        sub = ca[ca["horizon"] == hr].set_index("config").reindex(order)
        ax1.bar(x + off, sub[("pr_auc", "mean")], yerr=sub[("pr_auc", "std")], width=0.35, capsize=3, label=hr, color=col, alpha=0.88)
    ax1.set_xticks(x)
    ax1.set_xticklabels(short, rotation=30, ha="right", fontsize=8)
    ax1.set_ylabel("Cohort A PR-AUC (Mean±SD)")
    ax1.set_title("(a) Classical Width vs VQC Depth, Entanglement & Re-uploading")
    ax1.legend(frameon=False)

    h5 = ca[ca["horizon"] == "H5"].set_index("config").reindex(order)
    offsets = {
        "C4d": (1.0, 0.0025), "C32d": (1.0, -0.0045), "C16d": (1.0, -0.001),
        "Q4 L1": (-2.5, 0.0035), "Q4 lin": (1.2, 0.003), "Q4 noreup": (1.2, -0.0045),
        "Q4 L3": (1.0, 0.002), "Q4 noent": (1.0, 0.001), "C6d": (-3.0, 0.004),
        "Q6 L2": (-4.5, -0.0045), "Q4 L2": (-5.0, 0.003),
    }
    for idx, c in enumerate(order):
        is_q = bool(h5.loc[c, ("use_quantum", "mean")] > 0.5)
        xx = float(h5.loc[c, ("train_secs", "mean")])
        yy = float(h5.loc[c, ("pr_auc", "mean")])
        dx, dy = offsets.get(short[idx], (0.8, 0.002))
        ax2.scatter(xx, yy, color="#7c3aed" if is_q else "#0f766e", s=70, alpha=0.9)
        ax2.text(xx + dx, yy + dy, short[idx], fontsize=7.5)
    ax2.set_xlim(0, 58)
    ax2.set_xlabel("Mean Training Wall-Clock Time per Seed (s)")
    ax2.set_ylabel("H5 Cohort A PR-AUC")
    ax2.set_title("(b) Accuracy vs. Simulation Compute Cost Pareto (H5)")
    fig.savefig(FIG_DIR / "p5_fig08_quantum_classical_ablations.png")
    plt.close(fig)


def gen_fig09_external_zenodo() -> None:
    zoof = pd.read_csv(P5_RES / "p5_ext01_zenodo_wheat_oof.csv")
    tb = pd.read_csv(P4_RES / "track_b_agridatavalue_results.csv")
    zoof.to_csv(SRC_DIR / "fig09_zenodo_oof_source.csv", index=False)
    tb.to_csv(SRC_DIR / "fig09_agridatavalue_source.csv", index=False)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.3))
    z_m = ["logreg", "lgbm", "rf", "E6_QuantumAttn_4q_mean3s", "E5_ClassicalAttn_4d_mean3s", "E6_QuantumAttn_4q_s2026"]
    z_l = ["LogReg\n(28d)", "LGBM", "RF", "E6 QAttn\n(Ens 3s)", "E5 CAttn\n(Ens 3s)", "E6 QAttn\n(Seed 2026)"]
    z_s = zoof.set_index("model").reindex(z_m)
    x1 = np.arange(len(z_m))
    ax1.bar(x1 - 0.18, z_s["pr_auc"], width=0.35, label="PR-AUC", color="#0f766e")
    ax1.bar(x1 + 0.18, z_s["roc_auc"], width=0.35, label="ROC-AUC", color="#2563eb")
    ax1.set_xticks(x1)
    ax1.set_xticklabels(z_l, fontsize=8)
    ax1.set_ylim(0.7, 1.03)
    ax1.set_ylabel("5-Fold Spatial OOF Metric")
    ax1.set_title("(a) External Longitudinal Wheat (Zenodo 22769969, N=240)")
    ax1.legend(frameon=False)

    dm = tb[tb["target"] == "down_mildew"]
    piv_t = dm.groupby(["horizon_d", "model"])["pr_auc"].mean().unstack()
    cols_t = ["logreg", "lgbm", "E5_ClassicalAttn_4d", "E6_QuantumAttn_4q"]
    x2 = np.arange(3)
    w = 0.18
    for i, (m, col) in enumerate(zip(cols_t, ["#60a5fa", "#10b981", "#334155", "#7c3aed"])):
        ax2.bar(x2 + (i - 1.5) * w, [piv_t.loc[h, m] for h in (1, 3, 7)], width=w, label=m.replace("_4d", "").replace("_4q", ""), color=col)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(["1d Lead", "3d Lead", "7d Lead"])
    ax2.set_ylabel("PR-AUC (2023-2024 Isolated Test)")
    ax2.set_title("(b) Track B IoT: AgriDataValue Downy Mildew")
    ax2.legend(frameon=False, fontsize=7.8)
    fig.savefig(FIG_DIR / "p5_fig09_external_zenodo_and_track_b.png")
    plt.close(fig)


def gen_fig10_interpretability() -> None:
    gc = pd.read_csv(P5_RES / "p5_int01_gradcam_cohort_stats.csv")
    ts = pd.read_csv(P5_RES / "p5_int01_weather_temporal_saliency.csv")
    pm = pd.read_csv(P5_RES / "p5_int01_weather_perm_importance.csv")
    gc.to_csv(SRC_DIR / "fig10_gradcam_source.csv", index=False)
    pm.to_csv(SRC_DIR / "fig10_weather_perm_source.csv", index=False)

    gc["cohort"] = np.where(gc["n85"] == 0, "B\n0px", np.where(gc["n85"] < 500, "D1\n<500", np.where(gc["n85"] < 1000, "D2\n500-999", "D3\n>=1000")))
    g_cam = gc.groupby("cohort")[["cam_mean_leaf", "cam_mean_bg", "cam_mean_on_85"]].mean().reindex(["B\n0px", "D1\n<500", "D2\n500-999", "D3\n>=1000"])

    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.2))
    x1 = np.arange(4)
    axes[0].bar(x1 - 0.25, g_cam["cam_mean_leaf"], width=0.25, label="Leaf (>0)", color="#10b981")
    axes[0].bar(x1, g_cam["cam_mean_bg"], width=0.25, label="Background (0)", color="#94a3b8")
    axes[0].bar(x1 + 0.25, g_cam["cam_mean_on_85"].fillna(0), width=0.25, label="Mask==85", color="#dc2626")
    axes[0].set_xticks(x1)
    axes[0].set_xticklabels(g_cam.index, fontsize=7.8)
    axes[0].set_ylabel("Mean Normalized Grad-CAM")
    axes[0].set_title("(a) LightLeafCNN Attribution (N=71 Frames)")
    axes[0].legend(frameon=False, fontsize=7.5)

    for hr, col in (("H3", "#0f766e"), ("H5", "#2563eb"), ("H7", "#7c3aed")):
        s = ts[ts["horizon"] == hr].sort_values("hours_before_t0")
        smooth = s["mean_abs_grad"].rolling(12, center=True, min_periods=1).mean()
        axes[1].plot(s["hours_before_t0"], smooth, lw=1.8, label=hr, color=col)
    axes[1].axvline(-72, color="#64748b", ls=":", lw=1)
    axes[1].axvline(-168, color="#64748b", ls=":", lw=1)
    axes[1].set_xlabel("Hours Relative to Observation t0")
    axes[1].set_ylabel("12h-Smoothed |d logit / d x_t|")
    axes[1].set_title("(b) WeatherGRU Temporal Saliency (336h)")
    axes[1].legend(frameon=False, loc="lower left")

    pm3 = pm[(pm["horizon"] == "H3") & (pm["group"] != "Missing Flags")].sort_values("mean_pr_drop", ascending=True)
    axes[2].barh(pm3["group"], pm3["mean_pr_drop"], xerr=pm3["std_pr_drop"], color="#0284c7", capsize=3)
    axes[2].axvline(0, color="#334155", lw=0.8)
    axes[2].set_xlabel("H3 PR-AUC Drop on Permutation (10x)")
    axes[2].set_title("(c) Weather Channel Importance (H3)")
    fig.subplots_adjust(wspace=0.52)
    fig.savefig(FIG_DIR / "p5_fig10_gradcam_and_weather_saliency.png")
    plt.close(fig)


def gen_fig11_modality_drop() -> None:
    md = pd.read_csv(P5_RES / "p5_int01_modality_drop.csv")
    at = pd.read_csv(P5_RES / "p5_int01_attention_diagnostics.csv")
    md.to_csv(SRC_DIR / "fig11_modality_drop_source.csv", index=False)
    at.to_csv(SRC_DIR / "fig11_attention_diag_source.csv", index=False)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.3))
    sub = md[(md["horizon"] == "H3") & (md["cohort"] == "Cohort_A")]
    piv = sub.pivot(index="ablation", columns="model", values="pr_auc").reindex(["Full_Multimodal", "Drop_Weather", "Drop_Metadata", "Drop_RGB"])
    x1 = np.arange(4)
    w = 0.25
    for i, (m, col) in enumerate((("E4_concat", "#64748b"), ("E5_matched_cattn_4d", "#0f766e"), ("E6_quantum_attn_4q", "#7c3aed"))):
        ax1.bar(x1 + (i - 1) * w, piv[m], width=w, label=m.split("_")[0], color=col)
    ax1.set_xticks(x1)
    ax1.set_xticklabels(["Full", "Drop\nWeather", "Drop\nMeta", "Drop\nRGB"])
    ax1.set_ylim(0.4, 0.7)
    ax1.set_ylabel("H3 Cohort A PR-AUC")
    ax1.set_title("(a) Test-Time Modality-Drop Sensitivity")
    ax1.legend(frameon=False)

    sub_at = at[at["horizon"].isin(["H3", "H5", "H7"])].copy()
    sub_at["lbl"] = sub_at["horizon"] + " " + sub_at["model"].str.split("_").str[0]
    x2 = np.arange(len(sub_at))
    bottom = np.zeros(len(sub_at))
    for col_n, c_lbl, col in (
        ("attn_to_weather", "Weather", "#2563eb"),
        ("attn_to_rgb_seq", "RGB Seq", "#10b981"),
        ("attn_to_rgb_t0", "RGB t0", "#059669"),
        ("attn_to_meta", "Metadata", "#f59e0b"),
    ):
        vals = sub_at[col_n].to_numpy()
        ax2.bar(x2, vals, bottom=bottom, label=c_lbl, color=col, width=0.55)
        bottom += vals
    ax2.set_xticks(x2)
    ax2.set_xticklabels(sub_at["lbl"], rotation=20)
    ax2.set_ylim(0, 1.15)
    ax2.set_ylabel("Mean Attention Mass (Entropy ~1.384 vs ln4=1.386)")
    ax2.set_title("(b) Near-Uniform Multimodal Token Attention Routing")
    ax2.legend(frameon=False, ncol=4, loc="upper center")
    fig.savefig(FIG_DIR / "p5_fig11_modality_drop_and_attention.png")
    plt.close(fig)


def gen_fig12_subgroups() -> None:
    sg = pd.read_csv(P5_RES / "p5_gen04_subgroups.csv")
    sg.to_csv(SRC_DIR / "fig12_subgroups_source.csv", index=False)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4))
    ob = sg[(sg["subgroup_col"] == "obs_bucket") & (sg["horizon"] == "H5") & (sg["protocol"] == "year_generalization")].pivot(index="subgroup_val", columns="experiment", values="pr_auc").reindex(["obs_0", "obs_1_2", "obs_ge3"])
    x1 = np.arange(3)
    w = 0.19
    for i, (m, col) in enumerate((("E1_weather_gru_14d", "#2563eb"), ("E2_rgb_resnet_seq4", "#10b981"), ("E5_matched_cattn_4d", "#334155"), ("E6_quantum_attn_4q", "#7c3aed"))):
        ax1.bar(x1 + (i - 1.5) * w, ob[m], width=w, label=m.split("_")[0], color=col)
    ax1.set_xticks(x1)
    ax1.set_xticklabels(["obs_0 (1st Visit)", "obs_1..2", "obs >= 3"])
    ax1.set_ylabel("Out-of-Year 2024 H5 PR-AUC")
    ax1.set_title("(a) Cold-Start vs. Tracked Leaf Visit History")
    ax1.legend(frameon=False)

    cv = sg[(sg["subgroup_col"] == "genotype_name") & (sg["horizon"] == "H5") & (sg["protocol"] == "year_generalization") & (sg["n"] >= 30) & (sg["n_pos"] < sg["n"])].pivot(index="subgroup_val", columns="experiment", values="pr_auc")
    x2 = np.arange(len(cv))
    for i, (m, col) in enumerate((("E1_weather_gru_14d", "#2563eb"), ("E2_rgb_resnet_seq4", "#10b981"), ("E5_matched_cattn_4d", "#334155"), ("E6_quantum_attn_4q", "#7c3aed"))):
        ax2.bar(x2 + (i - 1.5) * w, cv[m], width=w, label=m.split("_")[0], color=col)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(cv.index, rotation=20, ha="right")
    ax2.set_ylim(0.55, 1.12)
    ax2.set_ylabel("Out-of-Year 2024 H5 PR-AUC")
    ax2.set_title("(b) Cultivar Generalization Across 2024 Test Plots")
    ax2.legend(frameon=False, ncol=4, loc="upper center")
    fig.savefig(FIG_DIR / "p5_fig12_subgroup_and_failure_modes.png")
    plt.close(fig)


def generate_all() -> None:
    _setup_style()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    SRC_DIR.mkdir(parents=True, exist_ok=True)
    gen_fig01_architecture()
    gen_fig02_source_only()
    gen_fig03_funnel_and_intervals()
    gen_fig04_main_benchmarks()
    gen_fig05_strict_cohorts()
    gen_fig06_shift_and_cal()
    gen_fig07_robustness()
    gen_fig08_qml_ablations()
    gen_fig09_external_zenodo()
    gen_fig10_interpretability()
    gen_fig11_modality_drop()
    gen_fig12_subgroups()
    print(f"Generated all 12 figures in {FIG_DIR} and CSVs in {SRC_DIR}")


if __name__ == "__main__":
    generate_all()
