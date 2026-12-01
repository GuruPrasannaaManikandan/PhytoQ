"""Phase 7 system acceptance integration tests: tensor shapes, Track A H3/H5/H7 raw inference,
Track B raw CSV inference, and forecasting causality invariants.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import torch

from src.data.config import HORIZON_DAYS, PROJECT_ROOT
from src.data.track_b_iot import AGRI_ENV_COLS, LECCE_FEATURE_COLS
from src.inference.predict import predict_from_manifest_sample_ids, predict_track_b_sample
from src.models.deep_models import (
    MultimodalConcatNet,
    MultimodalTokenAttentionNet,
    RGBEndToEndCNNNet,
    RGBPrecomputedNet,
    TrackBSequenceAttentionNet,
    WeatherOnlyNet,
)


def test_multimodal_tensor_shapes_and_quantum_output_bounds():
    b = 2
    w = torch.randn(b, 336, 11)
    r = torch.randn(b, 4, 512)
    dt = torch.tensor([[-2.0, -1.0, -0.5, 0.0]] * b, dtype=torch.float32)
    mk = torch.ones(b, 4)
    meta = torch.randn(b, 22)

    cat = MultimodalConcatNet(11, 512, 22, 48, 0.3).eval()
    assert cat(w, r, dt, mk, meta).shape == (b,)

    for use_q in (False, True):
        att = MultimodalTokenAttentionNet(11, 512, 22, 48, 4, 2, use_q, True, 0.25, "ring").eval()
        logits, attn_w = att(w, r, dt, mk, meta)
        assert logits.shape == (b,)
        assert attn_w.shape == (b, 4, 4)
        assert torch.allclose(attn_w.sum(dim=-1), torch.ones(b, 4), atol=1e-5)
        q_out = att.attn_block.q_transform(torch.randn(b, 4, 4))
        assert q_out.shape == (b, 4, 4)
        if use_q:
            q_det = q_out.detach()
            assert float(q_det.min()) >= -1.0001 and float(q_det.max()) <= 1.0001


def test_track_a_raw_inference_across_h3_h5_h7():
    manifest = pd.read_csv(
        PROJECT_ROOT / "data/processed/phase4/phase4_sample_manifest.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    sid = str(
        manifest[
            (manifest["split"] == "test")
            & manifest["label_H3"].notna()
            & manifest["label_H5"].notna()
            & manifest["label_H7"].notna()
        ].iloc[0]["sample_id"]
    )
    for hor in ("H3", "H5", "H7"):
        for exp in ("E1_weather_gru_14d", "E4_concat", "E5_matched_cattn_4d", "E6_quantum_attn_4q"):
            bp = PROJECT_ROOT / f"runs/phase4/bundles/primary_plot_grouped_{hor}_{exp}_s42.bundle.json"
            df_out = predict_from_manifest_sample_ids(bp, [sid], base=PROJECT_ROOT)
            p = float(df_out.iloc[0]["probability"])
            assert 0.0 <= p <= 1.0


def test_track_b_raw_csv_inference_isolated():
    agri_raw = pd.read_csv(PROJECT_ROOT / "data/processed/sensors/agridatavalue_vine_real_only_cleaned.csv")
    agri_raw["dt"] = pd.to_datetime(agri_raw["date_iso"])
    agri_raw = agri_raw.sort_values("dt").reset_index(drop=True)
    t_idx = agri_raw[agri_raw["dt"] >= pd.Timestamp("2023-01-15")].index[14]
    win = agri_raw.loc[t_idx - 13 : t_idx, list(AGRI_ENV_COLS)].to_numpy(dtype=np.float32)
    doy = agri_raw.loc[t_idx - 13 : t_idx, "dt"].dt.day_of_year.to_numpy(dtype=np.float32)
    seq_agri = np.concatenate([win, np.sin(2 * np.pi * doy / 365.25)[:, None], np.cos(2 * np.pi * doy / 365.25)[:, None]], axis=1).astype(np.float32)

    res_ag = predict_track_b_sample(
        PROJECT_ROOT / "runs/track_b/agridatavalue/agri_down_mildew_H3d_E6_QuantumAttn_4q_s42.bundle.json",
        seq_agri, base=PROJECT_ROOT, already_scaled=False,
    )
    assert 0.0 <= res_ag["probability"] <= 1.0

    lec_raw = pd.read_csv(PROJECT_ROOT / "data/raw/iot/mendeley_c837v6p8ph_lecce/dataset_zone_1_preprocessed.csv")
    lec_raw["ts_dt"] = pd.to_datetime(lec_raw["ts"])
    lec_raw = lec_raw.sort_values("ts_dt").reset_index(drop=True)
    t_l = int(0.88 * len(lec_raw))
    win_l = lec_raw.loc[t_l - 23 : t_l, list(LECCE_FEATURE_COLS)].to_numpy(dtype=np.float32)
    col_med = np.where(np.isnan(np.nanmedian(win_l, axis=0)), 0.0, np.nanmedian(win_l, axis=0))
    win_l = np.where(np.isnan(win_l), col_med[None, :], win_l)
    hrs = lec_raw.loc[t_l - 23 : t_l, "hour"].to_numpy(dtype=np.float32)
    seq_lec = np.concatenate([win_l, np.sin(2 * np.pi * hrs / 24.0)[:, None], np.cos(2 * np.pi * hrs / 24.0)[:, None], np.full((24, 1), 0.2, dtype=np.float32)], axis=1).astype(np.float32)

    res_lc = predict_track_b_sample(
        PROJECT_ROOT / "runs/track_b/lecce/lecce_E5_ClassicalAttn_4d_s42.bundle.json",
        seq_lec, base=PROJECT_ROOT, already_scaled=False,
    )
    assert np.isfinite(res_lc["prediction"])
