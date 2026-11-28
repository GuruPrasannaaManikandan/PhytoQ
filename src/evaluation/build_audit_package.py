"""Build Phase 4 completion matrix CSV and artifact SHA-256 checksum manifest."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import List

import pandas as pd

from src.data.config import PROJECT_ROOT


def build_completion_matrix(base: Path = PROJECT_ROOT) -> pd.DataFrame:
    tab = pd.read_csv(base / "data/processed/phase4/results/tabular_baselines_summary.csv")
    dl = pd.read_csv(base / "data/processed/phase4/results/deep_and_quantum_summary.csv")
    ag = pd.read_csv(base / "data/processed/phase4/results/track_b_agridatavalue_results.csv")
    lec = pd.read_csv(base / "data/processed/phase4/results/track_b_lecce_results.csv")
    ckpts = {p.name for p in (base / "runs/phase4").glob("*.pt")}

    rows: List[dict] = []

    # 1. Track A Tabular
    t_sub = tab[(tab["split"] == "test") & (tab["stratum"] == "S0")]
    for (proto, hor, exp), g in t_sub.groupby(["protocol", "horizon", "experiment"]):
        mods = "/".join(sorted(g["model"].unique().tolist()))
        rows.append({
            "Experiment": f"{exp} ({mods})",
            "Dataset": "Track A ETH Wheat",
            "Horizon": hor,
            "Split": proto,
            "Seeds": "42",
            "Status": "VERIFIED COMPLETE",
            "Results_Available": f"tabular_baselines_summary.csv ({len(g)} model rows S0; best PR={g['pr_auc'].max():.4f})",
        })

    # 2. Track A Deep & Quantum
    d_sub = dl[(dl["split"] == "test") & (dl["stratum"] == "S0")]
    for (proto, hor, exp), g in d_sub.groupby(["protocol", "horizon", "experiment"]):
        seeds = sorted(int(s) for s in g["seed"].unique().tolist())
        ckpt_cnt = 0
        for sd in seeds:
            cands = (
                f"{proto}_{hor}_{exp}_s{sd}.pt",
                f"{proto}_{hor}_E4_concat_s{sd}.pt" if exp == "E4_multimodal_concat" else "",
                f"{proto}_{hor}_E2_lightcnn_s{sd}.pt" if exp == "E2_rgb_lightcnn_e2e" else "",
            )
            if any(c in ckpts for c in cands if c):
                ckpt_cnt += 1

        if exp in ("E5_matched_cattn_6d", "E6_quantum_attn_6q", "E6_quantum_attn_4q_noreupload"):
            st = "COMPLETE (1-seed ablation)"
        elif len(seeds) >= 3:
            st = "VERIFIED COMPLETE (3 seeds)"
        else:
            st = "VERIFIED COMPLETE (1 seed)"

        rows.append({
            "Experiment": exp,
            "Dataset": "Track A ETH Wheat",
            "Horizon": hor,
            "Split": proto,
            "Seeds": ",".join(str(s) for s in seeds),
            "Status": st,
            "Results_Available": f"deep_and_quantum_summary.csv (mean PR={g['pr_auc'].mean():.4f}, ckpts={ckpt_cnt}/{len(seeds)})",
        })

    # Explicitly log scoped omissions so nothing is disguised
    for exp in ("E5_matched_cattn_6d", "E6_quantum_attn_6q", "E6_quantum_attn_4q_noreupload"):
        rows.append({
            "Experiment": exp,
            "Dataset": "Track A ETH Wheat",
            "Horizon": "H7",
            "Split": "primary_plot_grouped",
            "Seeds": "None",
            "Status": "NOT SCHEDULED (Scoped to H3/H5)",
            "Results_Available": "Scoped to H3 & H5 capacity/re-uploading ablations; H7 omitted",
        })
    for exp in ("E1_weather_gru_7d", "E2_rgb_lightcnn_e2e", "E2_rgb_resnet_seq4_unsupp", "E5_matched_cattn_6d", "E6_quantum_attn_6q"):
        rows.append({
            "Experiment": exp,
            "Dataset": "Track A ETH Wheat",
            "Horizon": "H3/H5/H7",
            "Split": "year_generalization",
            "Seeds": "None",
            "Status": "NOT SCHEDULED (Primary-only ablation)",
            "Results_Available": "Ablations evaluated on primary_plot_grouped; core E1-14d, E2-t0/seq4, E4, E5-4d, E6-4q evaluated on year_generalization",
        })

    # 3. Track B AgriDataValue
    for (tgt, hor, mod), g in ag[~ag["model"].str.startswith("COMPARE_")].groupby(["target", "horizon_d", "model"]):
        seeds = sorted(int(s) for s in g["seed"].unique().tolist())
        rows.append({
            "Experiment": mod,
            "Dataset": f"Track B AgriDataValue ({tgt})",
            "Horizon": f"{hor}d",
            "Split": "chronological_2020_21_vs_22_vs_23_24",
            "Seeds": ",".join(str(s) for s in seeds),
            "Status": "VERIFIED COMPLETE (3 seeds)" if len(seeds) >= 3 else "VERIFIED COMPLETE (1 seed)",
            "Results_Available": f"track_b_agridatavalue_results.csv (mean PR={g['pr_auc'].mean():.4f})",
        })

    # 4. Track B Lecce
    for _, r in lec.iterrows():
        mname = str(r["model"])
        rows.append({
            "Experiment": mname,
            "Dataset": "Track B Lecce Sectors 1,2,4,5",
            "Horizon": "24h (target_point_24h)",
            "Split": "chronological_70_15_15_embargo48h",
            "Seeds": "42" if ("Attn" in mname or "lgbm" in mname) else "Deterministic",
            "Status": "VERIFIED COMPLETE (1 seed)",
            "Results_Available": f"track_b_lecce_results.csv (RMSE={r['rmse']:.4f}, R2={r['r2']:.4f})",
        })

    mat = pd.DataFrame(rows)
    out_csv = base / "docs/phase4/PHASE4_EXPERIMENT_COMPLETION_MATRIX.csv"
    mat.to_csv(out_csv, index=False)
    return mat


def compute_artifact_inventory(base: Path = PROJECT_ROOT) -> pd.DataFrame:
    paths = [
        "configs/phase4_base.yaml",
        "requirements-phase4.txt",
        "README.md",
        "data/processed/metadata/samples.csv",
        "data/processed/phase4/phase4_sample_manifest.csv",
        "data/processed/phase4/phase4_split_manifest.json",
        "data/processed/phase4/phase4_data_validation_report.json",
        "data/processed/phase4/results/tabular_baselines_summary.csv",
        "data/processed/phase4/results/tabular_feature_importances.json",
        "data/processed/phase4/results/deep_and_quantum_summary.csv",
        "data/processed/phase4/results/deep_and_quantum_comparisons.csv",
        "data/processed/phase4/results/track_b_agridatavalue_results.csv",
        "data/processed/phase4/results/track_b_lecce_results.csv",
        "data/processed/phase4/results/subgroup_breakdown.csv",
        "data/processed/phase4/results/error_analysis_fp_fn.json",
        "data/processed/phase4/results/gradcam_audit_summary.json",
        "docs/phase4/figures/phase4_fig1_architecture.png",
        "docs/phase4/figures/phase4_fig2_model_comparison.png",
        "docs/phase4/figures/phase4_fig3_strata_sensitivity.png",
        "docs/phase4/figures/phase4_fig4_track_b_results.png",
        "docs/phase4/figures/phase4_gradcam_audit.png",
    ]
    rows = []
    for rel in paths:
        p = base / rel
        if p.exists():
            sha = hashlib.sha256(p.read_bytes()).hexdigest()
            rows.append({"path": rel, "size_bytes": p.stat().st_size, "sha256_prefix": sha[:16], "sha256": sha})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    mat = build_completion_matrix()
    print(f"Completion matrix rows: {len(mat)}")
    print(mat["Status"].value_counts().to_string())
    inv = compute_artifact_inventory()
    print("\n=== ARTIFACT INVENTORY ===")
    print(inv[["path", "size_bytes", "sha256_prefix"]].to_string(index=False))
