"""Phase 4 automated tests for data integrity, anti-leakage, split isolation, and preprocessing."""

from pathlib import Path
import numpy as np
import pandas as pd
import pytest

from src.data.config import FORBIDDEN_FEATURE_COLS, PROJECT_ROOT
from src.data.image_loader import (
    assert_non_mask_path,
    load_processed_rgb,
    suppress_white_marks_constrained,
)
from src.data.metadata_features import MetadataEncoder
from src.data.sequence_builder import build_causal_sequence_index, pad_sequence_metadata
from src.data.weather_loader import TrainOnlyScaler, load_weather_window
from src.validation.integrity import assert_feature_allowlist, run_phase4_validation


def test_phase4_validation_passes():
    rep = run_phase4_validation(PROJECT_ROOT, verify_all_weather=False)
    assert rep["overall_passed"], f"Validation failed: {rep}"
    assert rep["total_samples"] == 1628
    assert rep["checks"]["split_disjointness"]["primary_plot_overlap"] == 0
    assert rep["checks"]["split_disjointness"]["cross_year_plot_overlap"] == 0


def test_mask_path_rejected_by_image_loader():
    with pytest.raises(ValueError, match="Runtime leakage guard"):
        assert_non_mask_path("data/processed/rgb/masks/ESWW0070020_1__20230525_172420.png")
    with pytest.raises(ValueError, match="Runtime leakage guard"):
        assert_non_mask_path("data/raw/longitudinal/eth_739194/processed/reg/a/mask_aligned/piecewise/x.png")


def test_feature_allowlist_blocks_leakage_columns():
    for col in ("first_lesion_timestamp", "days_until_first_lesion", "n85", "placl_at_t0", "label_H3"):
        assert col in FORBIDDEN_FEATURE_COLS
        with pytest.raises(AssertionError):
            assert_feature_allowlist(["meta_doy_sin", col])


def test_metadata_encoder_fit_train_only_and_allowlist():
    df = pd.read_csv(PROJECT_ROOT / "data/processed/phase4/phase4_sample_manifest.csv")
    tr = df[df["split"] == "train"]
    va = df[df["split"] == "validation"]
    enc = MetadataEncoder.fit(tr)
    assert_feature_allowlist(enc.feature_names)
    x_tr = enc.transform(tr)
    x_va = enc.transform(va)
    assert x_tr.shape == (len(tr), len(enc.feature_names))
    assert x_va.shape == (len(va), len(enc.feature_names))
    assert np.isfinite(x_tr).all() and np.isfinite(x_va).all()


def test_train_only_scaler_does_not_leak_val_mean():
    x_tr = np.array([[0.0, 10.0], [2.0, 20.0]], dtype=np.float32)
    x_va = np.array([[1000.0, 1000.0]], dtype=np.float32)
    scaler = TrainOnlyScaler.fit(x_tr)
    assert np.allclose(scaler.means, [1.0, 15.0])
    out_tr = scaler.transform(x_tr)
    assert np.allclose(out_tr.mean(axis=0), 0.0, atol=1e-5)
    out_va = scaler.transform(x_va)
    assert out_va[0, 0] == 10.0  # clipped at 10 std rather than pulled to val


def test_constrained_white_mark_suppression_preserves_leaf_and_center_glare():
    # Synthetic leaf slab: green background, bright central vein glare, bright compact edge dot
    img = np.zeros((100, 200, 3), dtype=np.uint8)
    img[10:90, 10:190] = [70, 110, 75]
    # Centerline glare strip (should NOT be masked because it is outside top/bottom 22% edge band)
    img[45:55, 20:180] = [235, 240, 235]
    # Edge ink dot at top edge band (y=12..16 -> rel 0.025..0.075)
    img[12:17, 50:55] = [245, 245, 245]
    out, n_supp = suppress_white_marks_constrained(img)
    assert n_supp > 0
    # Center strip intact
    assert (out[50, 100] == np.array([235, 240, 235])).all()
    # Edge dot filled smoothly with non-zero green median (not zeroed black!)
    assert out[14, 52, 1] > 90 and out[14, 52, 0] < 120


def test_causal_sequence_builder_and_real_rgb_shape():
    df = pd.read_csv(PROJECT_ROOT / "data/processed/phase4/phase4_sample_manifest.csv")
    seq_idx = build_causal_sequence_index(df, max_frames=4)
    row = df.iloc[2]
    item = seq_idx[row["sample_id"]]
    assert item.dt_hours_before_t0[-1] == 0.0
    assert all(dt <= 0.0 for dt in item.dt_hours_before_t0)
    paths, dt_days, mask = pad_sequence_metadata(item, max_frames=4)
    assert len(paths) == 4 and dt_days.shape == (4,) and mask.shape == (4,)
    chw = load_processed_rgb(row["image_path"], target_hw=(96, 384), suppress_marks=True)
    assert chw.shape == (3, 96, 384) and chw.dtype == np.float32
    assert 0.0 <= float(chw.min()) and float(chw.max()) <= 1.0
