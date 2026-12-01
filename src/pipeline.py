"""Unified reproducible end-to-end pipeline entry point for the PhytoQ research system."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd

from src.data.config import PROJECT_ROOT
from src.data.track_b_iot import load_agridatavalue_windows, load_lecce_soil_windows
from src.inference.export_phase4_bundles import export_existing_phase4_bundles
from src.inference.export_tabular_bundles import export_tabular_bundles
from src.inference.predict import predict_from_manifest_sample_ids, predict_track_b_sample
from src.training.run_phase4_missing_ablations import run_missing_phase4_ablations
from src.training.run_track_b_bundles import export_track_b_bundles
from src.validation.integrity import run_phase4_validation


def run_smoke_workflow(base: Path = PROJECT_ROOT) -> Dict[str, object]:
    """Execute a fast (<20s) end-to-end validation + standalone inference smoke workflow."""
    t0 = time.perf_counter()
    # 1. Fast integrity check (skip full 3,256 CSV scan in smoke mode, check sample manifest & causal indices)
    val_rep = run_phase4_validation(base=base, verify_all_weather=False)
    assert val_rep["overall_passed"], f"Validation failed: {val_rep}"

    # 2. Load test samples and run standalone raw inference using Track A E5, E6 & Tabular LightGBM bundles
    manifest = pd.read_csv(base / "data/processed/phase4/phase4_sample_manifest.csv", dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"})
    test_ids = manifest[(manifest["split"] == "test") & manifest["label_H3"].notna()]["sample_id"].head(4).tolist()

    bundles = {
        "E6_quantum_4q": base / "runs/phase4/bundles/primary_plot_grouped_H3_E6_quantum_attn_4q_s42.bundle.json",
        "E5_classical_4d": base / "runs/phase4/bundles/primary_plot_grouped_H3_E5_matched_cattn_4d_s42.bundle.json",
        "E1_weather_lgbm": base / "runs/phase4/tabular/primary_plot_grouped_H3_E1_weather__lgbm_s42.bundle.json",
    }
    track_a_out = {}
    for name, bp in bundles.items():
        if bp.exists():
            df_p = predict_from_manifest_sample_ids(bp, test_ids, base=base)
            track_a_out[name] = df_p[["sample_id", "probability", "predicted_alert", "label_H3"]].to_dict("records")

    # 3. Track B smoke inference if bundles exist
    track_b_out = {}
    agri_bp = base / "runs/track_b/agridatavalue/agri_down_mildew_H3d_E6_QuantumAttn_4q_s42.bundle.json"
    if agri_bp.exists():
        agri = load_agridatavalue_windows(base=base, target_col="down_mildew", lookback_days=14, horizon_days=3)
        track_b_out["agridatavalue_E6"] = predict_track_b_sample(agri_bp, agri.x_seq_te[0:1], base=base, already_scaled=True)

    lecce_bp = base / "runs/track_b/lecce/lecce_E5_ClassicalAttn_4d_s42.bundle.json"
    if lecce_bp.exists():
        lecce = load_lecce_soil_windows(base=base, zone_ids=(1,), target_col="target_point_24h", lookback_hours=24)
        track_b_out["lecce_E5"] = predict_track_b_sample(lecce_bp, lecce.x_seq_te[0:1], base=base, already_scaled=True)

    elapsed = round(time.perf_counter() - t0, 2)
    report = {
        "status": "PASSED",
        "elapsed_secs": elapsed,
        "validation_passed": val_rep["overall_passed"],
        "track_a_smoke_predictions": track_a_out,
        "track_b_smoke_predictions": track_b_out,
    }
    smoke_out = base / "data/processed/phase4/predictions/smoke_workflow_report.json"
    smoke_out.parent.mkdir(parents=True, exist_ok=True)
    smoke_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="PhytoQ Unified End-to-End Pipeline")
    parser.add_argument(
        "--stage",
        choices=["validate", "bundles", "ablations", "track-b", "phase5-external", "phase5-robustness", "phase5-strict-cv", "phase5-qml", "smoke", "all"],
        default="smoke",
    )
    args = parser.parse_args()

    out = {}
    if args.stage in ("validate", "all"):
        rep = run_phase4_validation(verify_all_weather=True)
        out["validate"] = rep
        if not rep["overall_passed"]:
            raise SystemExit(1)

    if args.stage in ("bundles", "all"):
        out["deep_bundles"] = export_existing_phase4_bundles()
        out["tabular_bundles"] = export_tabular_bundles()

    if args.stage in ("ablations", "all"):
        out["ablations"] = run_missing_phase4_ablations()

    if args.stage in ("track-b", "all"):
        out["track_b"] = export_track_b_bundles()

    if args.stage in ("phase5-external", "all"):
        from src.phase5.export_phase5_artifacts import export_zenodo_artifacts
        out["phase5_external"] = export_zenodo_artifacts()

    if args.stage in ("phase5-robustness", "all"):
        from src.phase5.export_phase5_artifacts import export_robustness_artifacts
        out["phase5_robustness"] = export_robustness_artifacts()

    if args.stage in ("phase5-strict-cv", "all"):
        from src.phase5.export_phase5_artifacts import export_strict_cv_artifacts
        out["phase5_strict_cv"] = export_strict_cv_artifacts()

    if args.stage in ("phase5-qml", "all"):
        from src.phase5.export_phase5_artifacts import export_qml_ablation_artifacts
        out["phase5_qml"] = export_qml_ablation_artifacts()

    if args.stage in ("smoke", "all"):
        out["smoke"] = run_smoke_workflow()

    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()
