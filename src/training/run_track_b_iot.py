"""Track B isolated real-only IoT benchmark runner (AgriDataValue mildew + Lecce soil)."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from lightgbm import LGBMRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import average_precision_score, mean_absolute_error, r2_score, root_mean_squared_error
from torch.utils.data import DataLoader, TensorDataset

from src.data.config import PHASE4_RESULTS_DIR, PROJECT_ROOT
from src.data.track_b_iot import load_agridatavalue_windows, load_lecce_soil_windows
from src.evaluation.metrics import (
    compute_binary_metrics,
    paired_cluster_bootstrap_test,
    select_validation_threshold,
)
from src.models.classical_tabular import fit_tabular_model
from src.models.deep_models import TrackBSequenceAttentionNet
from src.models.quantum_layers import count_trainable_params
from src.training.run_deep_and_quantum import set_seed


def _train_track_b_binary(
    bundle,
    use_quantum: bool,
    d_bot: int = 4,
    seed: int = 42,
    epochs: int = 32,
    token_stride: int = 2,
) -> Dict[str, object]:
    set_seed(seed)
    pos = max(1, int((bundle.y_tr == 1).sum()))
    neg = max(1, int((bundle.y_tr == 0).sum()))
    pos_weight = torch.tensor([neg / pos], dtype=torch.float32)
    crit = nn.BCEWithLogitsLoss(pos_weight=pos_weight)

    mod = TrackBSequenceAttentionNet(
        in_channels=bundle.x_seq_tr.shape[-1],
        seq_len=bundle.x_seq_tr.shape[1],
        d_bot=d_bot,
        n_layers=2,
        use_quantum=use_quantum,
        dropout=0.2,
        token_stride=token_stride,
    )
    opt = torch.optim.AdamW(mod.parameters(), lr=1.5e-3, weight_decay=5e-4)
    # Seeded shuffling: E5 and E6 with the same seed see the same batch order (audit fix Q8)
    dl_tr = DataLoader(
        TensorDataset(torch.from_numpy(bundle.x_seq_tr), torch.from_numpy(bundle.y_tr)),
        batch_size=32,
        shuffle=True,
        generator=torch.Generator().manual_seed(int(seed)),
    )
    x_va_t = torch.from_numpy(bundle.x_seq_va)
    x_te_t = torch.from_numpy(bundle.x_seq_te)

    best_pr = -1.0
    best_state = {k: v.detach().cpu().clone() for k, v in mod.state_dict().items()}
    bad = 0
    t0 = time.perf_counter()
    for _ in range(epochs):
        mod.train()
        for xb, yb in dl_tr:
            opt.zero_grad(set_to_none=True)
            logits, _ = mod(xb)
            loss = crit(logits, yb.float())
            loss.backward()
            torch.nn.utils.clip_grad_norm_(mod.parameters(), 2.0)
            opt.step()

        mod.eval()
        with torch.no_grad():
            va_logits, _ = mod(x_va_t)
            p_va = torch.sigmoid(va_logits).numpy()
            pr = float(average_precision_score(bundle.y_va, p_va)) if len(np.unique(bundle.y_va)) > 1 else 0.0
        if pr > best_pr + 1e-5:
            best_pr = pr
            best_state = {k: v.detach().cpu().clone() for k, v in mod.state_dict().items()}
            bad = 0
        else:
            bad += 1
            if bad >= 8:
                break

    secs = time.perf_counter() - t0
    mod.load_state_dict(best_state)
    mod.eval()
    with torch.no_grad():
        p_va = torch.sigmoid(mod(x_va_t)[0]).numpy()
        p_te = torch.sigmoid(mod(x_te_t)[0]).numpy()
    return {
        "p_val": p_va,
        "p_test": p_te,
        "val_pr_auc": best_pr,
        "train_secs": round(secs, 3),
        "n_params": count_trainable_params(mod),
    }


def _train_track_b_regression(
    bundle,
    use_quantum: bool,
    d_bot: int = 4,
    seed: int = 42,
    epochs: int = 22,
    token_stride: int = 6,
) -> Dict[str, object]:
    set_seed(seed)
    mod = TrackBSequenceAttentionNet(
        in_channels=bundle.x_seq_tr.shape[-1],
        seq_len=bundle.x_seq_tr.shape[1],
        d_bot=d_bot,
        n_layers=2,
        use_quantum=use_quantum,
        dropout=0.15,
        token_stride=token_stride,
    )
    opt = torch.optim.AdamW(mod.parameters(), lr=2e-3, weight_decay=2e-4)
    crit = nn.SmoothL1Loss()

    y_mean = float(np.mean(bundle.y_tr))
    y_std = max(1e-3, float(np.std(bundle.y_tr)))
    y_tr_norm = (bundle.y_tr - y_mean) / y_std

    dl_tr = DataLoader(
        TensorDataset(torch.from_numpy(bundle.x_seq_tr), torch.from_numpy(y_tr_norm)),
        batch_size=512,
        shuffle=True,
        generator=torch.Generator().manual_seed(int(seed)),
    )
    x_va_t = torch.from_numpy(bundle.x_seq_va)
    x_te_t = torch.from_numpy(bundle.x_seq_te)

    best_rmse = 1e9
    best_state = {k: v.detach().cpu().clone() for k, v in mod.state_dict().items()}
    bad = 0
    t0 = time.perf_counter()
    for _ in range(epochs):
        mod.train()
        for xb, yb in dl_tr:
            opt.zero_grad(set_to_none=True)
            pred, _ = mod(xb)
            loss = crit(pred, yb)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(mod.parameters(), 2.0)
            opt.step()
        mod.eval()
        with torch.no_grad():
            pred_va = mod(x_va_t)[0].numpy() * y_std + y_mean
            rmse = float(root_mean_squared_error(bundle.y_va, pred_va))
        if rmse < best_rmse - 1e-4:
            best_rmse = rmse
            best_state = {k: v.detach().cpu().clone() for k, v in mod.state_dict().items()}
            bad = 0
        else:
            bad += 1
            if bad >= 6:
                break

    secs = time.perf_counter() - t0
    mod.load_state_dict(best_state)
    mod.eval()
    with torch.no_grad():
        pred_va = mod(x_va_t)[0].numpy() * y_std + y_mean
        pred_te = mod(x_te_t)[0].numpy() * y_std + y_mean
    return {
        "pred_val": pred_va,
        "pred_test": pred_te,
        "val_rmse": best_rmse,
        "train_secs": round(secs, 3),
        "n_params": count_trainable_params(mod),
    }


def run_track_b_experiments(base: Path = PROJECT_ROOT) -> None:
    PHASE4_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(min(8, torch.get_num_threads()))

    # Part 1: AgriDataValue Grapevine Real-Only Disease Risk
    cls_rows: List[dict] = []
    for target in ("down_mildew", "powdery_mildew"):
        for horizon in (1, 3, 7):
            print(f"[Track B-1] Running AgriDataValue {target} / H{horizon}...", flush=True)
            bundle = load_agridatavalue_windows(base=base, target_col=target, lookback_days=14, horizon_days=horizon)
            base_rate = float(bundle.y_tr.mean())
            dum = compute_binary_metrics(bundle.y_te, np.full(len(bundle.y_te), base_rate), threshold=0.5)
            cls_rows.append({"dataset": "AgriDataValue_real", "target": target, "horizon_d": horizon, "model": "dummy_rate", "seed": 42, **dum})

            for mf in ("logreg", "rf", "lgbm"):
                res = fit_tabular_model(
                    mf, bundle.x_tab_tr, bundle.y_tr, bundle.x_tab_va, bundle.y_va, bundle.x_tab_te,
                    bundle.feature_names, seed=42,
                )
                th = select_validation_threshold(bundle.y_va, res.p_val)
                met = compute_binary_metrics(bundle.y_te, res.p_test, threshold=th)
                cls_rows.append({"dataset": "AgriDataValue_real", "target": target, "horizon_d": horizon, "model": mf, "seed": 42, "val_pr_auc": res.val_pr_auc, **met})

            e5_preds, e6_preds = [], []
            for seed in (42, 1337, 2026):
                for mname, use_q in (("E5_ClassicalAttn_4d", False), ("E6_QuantumAttn_4q", True)):
                    out = _train_track_b_binary(bundle, use_quantum=use_q, d_bot=4, seed=seed, epochs=32)
                    th = select_validation_threshold(bundle.y_va, out["p_val"])
                    met = compute_binary_metrics(bundle.y_te, out["p_test"], threshold=th)
                    cls_rows.append({
                        "dataset": "AgriDataValue_real",
                        "target": target,
                        "horizon_d": horizon,
                        "model": mname,
                        "seed": seed,
                        "n_params": out["n_params"],
                        "train_secs": out["train_secs"],
                        "val_pr_auc": out["val_pr_auc"],
                        **met,
                    })
                    if use_q:
                        e6_preds.append(out["p_test"])
                    else:
                        e5_preds.append(out["p_test"])

            tst = paired_cluster_bootstrap_test(
                bundle.y_te, np.mean(e6_preds, axis=0), np.mean(e5_preds, axis=0), clusters=None, n_boot=800, seed=42
            )
            cls_rows.append({
                "dataset": "AgriDataValue_real",
                "target": target,
                "horizon_d": horizon,
                "model": "COMPARE_E6_vs_E5",
                "seed": -1,
                "pr_auc": tst["delta_pr_auc"],
                "roc_auc": tst["delta_roc_auc"],
                "pr_p_value": tst["pr_p_value"],
                "roc_p_value": tst["roc_p_value"],
            })

    cls_df = pd.DataFrame(cls_rows)
    cls_df.to_csv(PHASE4_RESULTS_DIR / "track_b_agridatavalue_results.csv", index=False)

    # Part 2: Lecce 5-Sector Real IoT 24h Soil Moisture Forecasting
    lecce = load_lecce_soil_windows(base=base, zone_ids=(1, 2, 4, 5), target_col="target_point_24h", lookback_hours=24, embargo_rows=48)
    reg_rows: List[dict] = []

    def _log_reg(name: str, y_pred: np.ndarray, extra: dict | None = None) -> None:
        row = {
            "dataset": "Lecce_sectors_1_2_4_5",
            "target": "target_point_24h",
            "model": name,
            "n_train": len(lecce.y_tr),
            "n_val": len(lecce.y_va),
            "n_test": len(lecce.y_te),
            "rmse": float(root_mean_squared_error(lecce.y_te, y_pred)),
            "mae": float(mean_absolute_error(lecce.y_te, y_pred)),
            "r2": float(r2_score(lecce.y_te, y_pred)),
        }
        if extra:
            row.update(extra)
        reg_rows.append(row)

    # Mean & Ridge & LightGBM baselines
    _log_reg("mean_baseline", np.full(len(lecce.y_te), float(np.mean(lecce.y_tr)), dtype=np.float32))
    ridge = Ridge(alpha=10.0).fit(lecce.x_tab_tr, lecce.y_tr)
    _log_reg("ridge", ridge.predict(lecce.x_tab_te))

    lgbm = LGBMRegressor(n_estimators=200, learning_rate=0.05, max_depth=5, subsample=0.8, random_state=42, verbose=-1, n_jobs=4)
    lgbm.fit(lecce.x_tab_tr, lecce.y_tr)
    _log_reg("lgbm", lgbm.predict(lecce.x_tab_te))

    for mname, use_q in (("E5_ClassicalAttn_4d", False), ("E6_QuantumAttn_4q", True)):
        print(f"[Track B-2] Running Lecce {mname}...", flush=True)
        out = _train_track_b_regression(lecce, use_quantum=use_q, d_bot=4, seed=42, epochs=16, token_stride=6)
        _log_reg(mname, out["pred_test"], {"n_params": out["n_params"], "train_secs": out["train_secs"], "val_rmse": out["val_rmse"]})

    reg_df = pd.DataFrame(reg_rows)
    reg_df.to_csv(PHASE4_RESULTS_DIR / "track_b_lecce_results.csv", index=False)
    print(f"Saved Track B results: AgriDataValue ({len(cls_df)} rows), Lecce ({len(reg_df)} rows)")


if __name__ == "__main__":
    run_track_b_experiments()
