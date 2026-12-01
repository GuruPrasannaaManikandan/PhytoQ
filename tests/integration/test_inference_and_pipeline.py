"""Automated tests for standalone inference bundles, anti-leakage inference guards,
classical serialization, and the unified end-to-end PhytoQ pipeline.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.data.config import PROJECT_ROOT
from src.inference.checkpoint_bundle import load_sklearn_bundle, load_torch_bundle
from src.inference.predict import predict_from_manifest_sample_ids, predict_track_a_sample
from src.pipeline import run_smoke_workflow


def test_phase4_deep_quantum_bundle_roundtrip_and_raw_inference():
    bundle_q = PROJECT_ROOT / "runs/phase4/bundles/primary_plot_grouped_H3_E6_quantum_attn_4q_s42.bundle.json"
    bundle_c = PROJECT_ROOT / "runs/phase4/bundles/primary_plot_grouped_H3_E5_matched_cattn_4d_s42.bundle.json"
    assert bundle_q.exists() and bundle_c.exists(), "Phase 4 inference bundles missing"

    loaded_q = load_torch_bundle(bundle_q, base=PROJECT_ROOT)
    assert loaded_q["model_class"] == "MultimodalTokenAttentionNet"
    assert loaded_q["metadata_encoder"] is not None
    assert "weather" in loaded_q["scalers"] and "rgb" in loaded_q["scalers"]

    manifest = pd.read_csv(
        PROJECT_ROOT / "data/processed/phase4/phase4_sample_manifest.csv",
        dtype={"label_H3": "Int64"},
    )
    te_sample = manifest[(manifest["split"] == "test") & manifest["label_H3"].notna()].iloc[0]
    df_out = predict_from_manifest_sample_ids(bundle_q, [str(te_sample["sample_id"])], base=PROJECT_ROOT)
    assert len(df_out) == 1
    p_inf = float(df_out.iloc[0]["probability"])
    assert 0.0 <= p_inf <= 1.0

    # Verify standalone raw inference matches saved Phase 4 prediction export within 1e-4
    preds_csv = PROJECT_ROOT / "data/processed/phase4/predictions/phase4_deep_quantum_predictions.csv"
    preds_df = pd.read_csv(preds_csv)
    ref = preds_df[
        (preds_df["sample_id"] == te_sample["sample_id"])
        & (preds_df["protocol"] == "primary_plot_grouped")
        & (preds_df["horizon"] == "H3")
        & (preds_df["experiment"] == "E6_quantum_attn_4q")
        & (preds_df["seed"] == 42)
    ]
    assert len(ref) == 1
    assert abs(p_inf - float(ref.iloc[0]["p_pred"])) < 1e-4


def test_inference_blocks_mask_image_and_future_dt():
    bundle_q = PROJECT_ROOT / "runs/phase4/bundles/primary_plot_grouped_H3_E6_quantum_attn_4q_s42.bundle.json"
    manifest = pd.read_csv(PROJECT_ROOT / "data/processed/phase4/phase4_sample_manifest.csv")
    row = manifest.iloc[0]
    meta_row = {
        "trt": row["trt"],
        "genotype_name": row["genotype_name"],
        "t0": row["t0"],
        "obs_index_in_seq": int(row["obs_index_in_seq"]),
        "leaf_foreground_pct": float(row["leaf_foreground_pct"]),
    }

    # Passing a segmentation mask path must raise ValueError
    with pytest.raises(ValueError, match="mask-like image path"):
        predict_track_a_sample(
            bundle_path=bundle_q,
            weather_csv_path=str(row["weather_14d_path"]),
            frame_image_paths=[str(row["mask_path"])],
            dt_days=[0.0],
            meta_row=meta_row,
            base=PROJECT_ROOT,
        )

    # Passing a future relative delta > 0 must raise ValueError
    with pytest.raises(ValueError, match="future delta"):
        predict_track_a_sample(
            bundle_path=bundle_q,
            weather_csv_path=str(row["weather_14d_path"]),
            frame_image_paths=[str(row["image_path"])],
            dt_days=[1.0],
            meta_row=meta_row,
            base=PROJECT_ROOT,
        )


def test_tabular_bundle_roundtrip():
    tab_bp = PROJECT_ROOT / "runs/phase4/tabular/primary_plot_grouped_H3_E1_weather__lgbm_s42.bundle.json"
    if tab_bp.exists():
        loaded = load_sklearn_bundle(tab_bp, base=PROJECT_ROOT)
        assert loaded["model_family"] == "lgbm"
        manifest = pd.read_csv(PROJECT_ROOT / "data/processed/phase4/phase4_sample_manifest.csv")
        sid = str(manifest[(manifest["split"] == "test") & manifest["label_H3"].notna()].iloc[0]["sample_id"])
        df_out = predict_from_manifest_sample_ids(tab_bp, [sid], base=PROJECT_ROOT)
        assert len(df_out) == 1 and 0.0 <= float(df_out.iloc[0]["probability"]) <= 1.0


def test_unified_pipeline_smoke_workflow():
    rep = run_smoke_workflow(base=PROJECT_ROOT)
    assert rep["status"] == "PASSED"
    assert rep["validation_passed"] is True
    assert "E6_quantum_4q" in rep["track_a_smoke_predictions"]
    assert len(rep["track_a_smoke_predictions"]["E6_quantum_4q"]) == 4
