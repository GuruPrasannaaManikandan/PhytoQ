"""End-to-end integration smoke test for PhytoQ Track A & Track B pipelines."""

from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, TensorDataset

from src.data.config import PROJECT_ROOT
from src.data.metadata_features import MetadataEncoder
from src.data.track_b_iot import load_agridatavalue_windows, load_lecce_soil_windows
from src.evaluation.metrics import compute_binary_metrics, select_validation_threshold
from src.models.deep_models import MultimodalTokenAttentionNet
from src.training.run_deep_and_quantum import _train_binary_model, set_seed


def test_track_a_mini_end_to_end_checkpoint_roundtrip(tmp_path: Path):
    set_seed(42)
    df = pd.read_csv(
        PROJECT_ROOT / "data/processed/phase4/phase4_sample_manifest.csv",
        dtype={"label_H3": "Int64"},
    )
    sub = df[df["label_H3"].notna()].head(48).reset_index(drop=True)
    tr_df = sub.iloc[:32]
    va_df = sub.iloc[32:40]
    te_df = sub.iloc[40:48]

    enc = MetadataEncoder.fit(tr_df)
    m_tr = enc.transform(tr_df)
    m_va = enc.transform(va_df)
    m_te = enc.transform(te_df)

    w_tr = torch.randn(32, 336, 11)
    w_va = torch.randn(8, 336, 11)
    w_te = torch.randn(8, 336, 11)
    r_tr = torch.randn(32, 4, 512)
    r_va = torch.randn(8, 4, 512)
    r_te = torch.randn(8, 4, 512)
    dt_tr = torch.zeros(32, 4)
    dt_va = torch.zeros(8, 4)
    dt_te = torch.zeros(8, 4)
    mk_tr = torch.ones(32, 4)
    mk_va = torch.ones(8, 4)
    mk_te = torch.ones(8, 4)

    y_tr = np.array([i % 2 for i in range(32)], dtype=np.int64)
    y_va = np.array([i % 2 for i in range(8)], dtype=np.int64)
    y_te = np.array([i % 2 for i in range(8)], dtype=np.int64)

    dl = DataLoader(
        TensorDataset(w_tr, r_tr, dt_tr, mk_tr, torch.from_numpy(m_tr), torch.from_numpy(y_tr)),
        batch_size=16,
        shuffle=True,
    )
    mod = MultimodalTokenAttentionNet(weather_channels=11, rgb_dim=512, meta_dim=m_tr.shape[1], d_bot=4, use_quantum=True)
    ckpt = tmp_path / "mini_qattn.pt"
    out = _train_binary_model(
        mod, dl,
        (w_va, r_va, dt_va, mk_va, torch.from_numpy(m_va)),
        (w_te, r_te, dt_te, mk_te, torch.from_numpy(m_te)),
        y_tr, y_va,
        lambda m, xs: m(xs[0], xs[1], xs[2], xs[3], xs[4])[0],
        epochs=2, patience=2, lr=1e-3, ckpt_path=ckpt,
    )
    assert ckpt.exists()
    assert out["p_test"].shape == (8,)
    assert np.isfinite(out["p_test"]).all()
    th = select_validation_threshold(y_va, out["p_val"])
    met = compute_binary_metrics(y_te, out["p_test"], threshold=th)
    assert np.isfinite(met["brier"])


def test_track_b_real_loaders_isolation_and_shapes():
    agri = load_agridatavalue_windows(target_col="down_mildew", lookback_days=14, horizon_days=3)
    assert agri.x_seq_tr.shape[1:] == (14, 9)
    assert len(set(agri.split_dates["train"]) & set(agri.split_dates["validation"])) == 0
    assert len(set(agri.split_dates["validation"]) & set(agri.split_dates["test"])) == 0
    assert agri.split_dates["train"][-1] < agri.split_dates["validation"][0]
    assert agri.split_dates["validation"][-1] < agri.split_dates["test"][0]

    lecce = load_lecce_soil_windows(zone_ids=(1,), target_col="target_point_24h", lookback_hours=24)
    assert lecce.x_seq_tr.shape[1:] == (24, 16)
    assert np.isfinite(lecce.x_seq_tr).all() and np.isfinite(lecce.y_tr).all()
