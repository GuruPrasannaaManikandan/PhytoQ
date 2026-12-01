"""Train, verify, and serialize all Track B (AgriDataValue + Lecce) checkpoints, scalers,
training histories, and predictions under `runs/track_b/` without overwriting Phase 4 CSVs.
"""

from __future__ import annotations

import json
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
from src.evaluation.metrics import compute_binary_metrics, select_validation_threshold
from src.inference.checkpoint_bundle import (
    load_sklearn_bundle,
    load_torch_bundle,
    save_sklearn_bundle,
    save_torch_bundle,
)
from src.models.classical_tabular import fit_tabular_model
from src.models.deep_models import TrackBSequenceAttentionNet
from src.training.run_deep_and_quantum import set_seed


def _train_track_b_binary_with_hist(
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
    crit = nn.BCEWithLogitsLoss(pos_weight=torch.tensor([neg / pos], dtype=torch.float32))
    kwargs = {
        "in_channels": int(bundle.x_seq_tr.shape[-1]),
        "seq_len": int(bundle.x_seq_tr.shape[1]),
        "d_bot": d_bot,
        "n_layers": 2,
        "use_quantum": use_quantum,
        "dropout": 0.2,
        "token_stride": token_stride,
    }
    mod = TrackBSequenceAttentionNet(**kwargs)
    opt = torch.optim.AdamW(mod.parameters(), lr=1.5e-3, weight_decay=5e-4)
    dl_tr = DataLoader(TensorDataset(torch.from_numpy(bundle.x_seq_tr), torch.from_numpy(bundle.y_tr)), batch_size=32, shuffle=True)
    x_va_t = torch.from_numpy(bundle.x_seq_va)
    x_te_t = torch.from_numpy(bundle.x_seq_te)

    best_pr = -1.0
    best_state = {k: v.detach().cpu().clone() for k, v in mod.state_dict().items()}
    bad = 0
    history: List[Dict[str, float]] = []
    t0 = time.perf_counter()
    for ep in range(1, epochs + 1):
        mod.train()
        losses = []
        for xb, yb in dl_tr:
            opt.zero_grad(set_to_none=True)
            logits, _ = mod(xb)
            loss = crit(logits, yb.float())
            loss.backward()
            torch.nn.utils.clip_grad_norm_(mod.parameters(), 2.0)
            opt.step()
            losses.append(float(loss.item()))

        mod.eval()
        with torch.no_grad():
            va_logits, _ = mod(x_va_t)
            va_loss = float(crit(va_logits, torch.tensor(bundle.y_va, dtype=torch.float32)).item())
            p_va = torch.sigmoid(va_logits).numpy()
            pr = float(average_precision_score(bundle.y_va, p_va)) if len(np.unique(bundle.y_va)) > 1 else 0.0
        history.append({"epoch": ep, "tr_loss": float(np.mean(losses)), "va_loss": va_loss, "va_pr_auc": pr})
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
    return {"model": mod, "kwargs": kwargs, "p_val": p_va, "p_test": p_te, "val_pr_auc": best_pr, "train_secs": round(secs, 3), "history": history}


def _train_track_b_regression_with_hist(
    bundle,
    use_quantum: bool,
    d_bot: int = 4,
    seed: int = 42,
    epochs: int = 16,
    token_stride: int = 6,
) -> Dict[str, object]:
    set_seed(seed)
    kwargs = {
        "in_channels": int(bundle.x_seq_tr.shape[-1]),
        "seq_len": int(bundle.x_seq_tr.shape[1]),
        "d_bot": d_bot,
        "n_layers": 2,
        "use_quantum": use_quantum,
        "dropout": 0.15,
        "token_stride": token_stride,
    }
    mod = TrackBSequenceAttentionNet(**kwargs)
    opt = torch.optim.AdamW(mod.parameters(), lr=2e-3, weight_decay=2e-4)
    crit = nn.SmoothL1Loss()

    y_mean = float(np.mean(bundle.y_tr))
    y_std = max(1e-3, float(np.std(bundle.y_tr)))
    y_tr_norm = (bundle.y_tr - y_mean) / y_std

    dl_tr = DataLoader(TensorDataset(torch.from_numpy(bundle.x_seq_tr), torch.from_numpy(y_tr_norm)), batch_size=512, shuffle=True)
    x_va_t = torch.from_numpy(bundle.x_seq_va)
    x_te_t = torch.from_numpy(bundle.x_seq_te)

    best_rmse = 1e9
    best_state = {k: v.detach().cpu().clone() for k, v in mod.state_dict().items()}
    bad = 0
    history: List[Dict[str, float]] = []
    t0 = time.perf_counter()
    for ep in range(1, epochs + 1):
        mod.train()
        losses = []
        for xb, yb in dl_tr:
            opt.zero_grad(set_to_none=True)
            pred, _ = mod(xb)
            loss = crit(pred, yb)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(mod.parameters(), 2.0)
            opt.step()
            losses.append(float(loss.item()))
        mod.eval()
        with torch.no_grad():
            pred_va = mod(x_va_t)[0].numpy() * y_std + y_mean
            rmse = float(root_mean_squared_error(bundle.y_va, pred_va))
        history.append({"epoch": ep, "tr_loss": float(np.mean(losses)), "va_rmse": rmse})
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
        "model": mod, "kwargs": kwargs, "pred_val": pred_va, "pred_test": pred_te,
        "val_rmse": best_rmse, "y_mean": y_mean, "y_std": y_std, "train_secs": round(secs, 3), "history": history,
    }


def export_track_b_bundles(base: Path = PROJECT_ROOT) -> Dict[str, object]:
    torch.set_num_threads(min(8, torch.get_num_threads()))
    tb_dir = base / "runs/track_b"
    agri_dir = tb_dir / "agridatavalue"
    lecce_dir = tb_dir / "lecce"
    agri_dir.mkdir(parents=True, exist_ok=True)
    lecce_dir.mkdir(parents=True, exist_ok=True)
    pred_dir = base / "data/processed/phase4/predictions"
    pred_dir.mkdir(parents=True, exist_ok=True)

    agri_preds: List[pd.DataFrame] = []
    hist_rows: List[dict] = []
    exported_agri = 0

    for target in ("down_mildew", "powdery_mildew"):
        for horizon in (1, 3, 7):
            bundle = load_agridatavalue_windows(base=base, target_col=target, lookback_days=14, horizon_days=horizon)
            for mf in ("logreg", "rf", "lgbm"):
                res = fit_tabular_model(mf, bundle.x_tab_tr, bundle.y_tr, bundle.x_tab_va, bundle.y_va, bundle.x_tab_te, bundle.feature_names, seed=42)
                th = select_validation_threshold(bundle.y_va, res.p_val)
                te_m = compute_binary_metrics(bundle.y_te, res.p_test, threshold=th)
                stem = f"agri_{target}_H{horizon}d_{mf}_s42"
                save_sklearn_bundle(
                    bundle_path=agri_dir / f"{stem}.bundle.json",
                    model_path=agri_dir / f"{stem}.joblib",
                    estimator=res.estimator,
                    model_family=mf,
                    feature_names=bundle.feature_names,
                    scaler=res.scaler,
                    val_threshold=th,
                    best_params=res.best_params,
                    extra_meta={"track": "track_b_agridatavalue", "target": target, "horizon_d": horizon, "seed": 42, "tab_scaler": bundle.tab_scaler.to_dict()},
                    eval_metrics={"test": te_m},
                    base=base,
                )
                agri_preds.append(pd.DataFrame({
                    "origin_date": bundle.split_dates["test"],
                    "target": target, "horizon_d": horizon, "model": mf, "seed": 42,
                    "y_true": bundle.y_te, "p_pred": res.p_test, "val_threshold": th,
                }))
                exported_agri += 1

            for seed in (42, 1337, 2026):
                for mname, use_q in (("E5_ClassicalAttn_4d", False), ("E6_QuantumAttn_4q", True)):
                    out = _train_track_b_binary_with_hist(bundle, use_quantum=use_q, d_bot=4, seed=seed, epochs=32)
                    th = select_validation_threshold(bundle.y_va, out["p_val"])
                    te_m = compute_binary_metrics(bundle.y_te, out["p_test"], threshold=th)
                    stem = f"agri_{target}_H{horizon}d_{mname}_s{seed}"
                    bpath = agri_dir / f"{stem}.bundle.json"
                    save_torch_bundle(
                        bundle_path=bpath,
                        weights_path=agri_dir / f"{stem}.pt",
                        model_class="TrackBSequenceAttentionNet",
                        model_kwargs=out["kwargs"],
                        model=out["model"],
                        scalers={"seq": bundle.seq_scaler},
                        val_threshold=th,
                        extra_meta={"track": "track_b_agridatavalue", "target": target, "horizon_d": horizon, "model": mname, "seed": seed, "channel_names": bundle.seq_channel_names},
                        history=out["history"],
                        eval_metrics={"test": te_m},
                        base=base,
                    )
                    loaded = load_torch_bundle(bpath, base=base)
                    with torch.no_grad():
                        p_reload = torch.sigmoid(loaded["model"](torch.from_numpy(bundle.x_seq_te))[0]).numpy()
                    assert np.allclose(p_reload, out["p_test"], atol=1e-6)
                    for hr in out["history"]:
                        hist_rows.append({"dataset": "AgriDataValue", "target": target, "horizon_d": horizon, "model": mname, "seed": seed, **hr})
                    agri_preds.append(pd.DataFrame({
                        "origin_date": bundle.split_dates["test"],
                        "target": target, "horizon_d": horizon, "model": mname, "seed": seed,
                        "y_true": bundle.y_te, "p_pred": out["p_test"], "val_threshold": th,
                    }))
                    exported_agri += 1
                    print(f"[Track B-1] {target} H{horizon}d {mname} s{seed}: PR={te_m['pr_auc']:.4f}", flush=True)

    pd.concat(agri_preds, ignore_index=True).to_csv(pred_dir / "track_b_agridatavalue_predictions.csv", index=False)

    # Part 2: Lecce 24h soil moisture
    lecce = load_lecce_soil_windows(base=base, zone_ids=(1, 2, 4, 5), target_col="target_point_24h", lookback_hours=24, embargo_rows=48)
    lecce_preds: List[pd.DataFrame] = []
    exported_lecce = 0

    ridge = Ridge(alpha=10.0).fit(lecce.x_tab_tr, lecce.y_tr)
    p_ridge = ridge.predict(lecce.x_tab_te)
    save_sklearn_bundle(
        bundle_path=lecce_dir / "lecce_ridge_s42.bundle.json",
        model_path=lecce_dir / "lecce_ridge_s42.joblib",
        estimator=ridge,
        model_family="ridge",
        feature_names=lecce.feature_names,
        scaler=lecce.tab_scaler,
        best_params={"alpha": 10.0},
        extra_meta={"track": "track_b_lecce", "target": "target_point_24h", "task_type": "regression"},
        eval_metrics={"rmse": float(root_mean_squared_error(lecce.y_te, p_ridge)), "r2": float(r2_score(lecce.y_te, p_ridge))},
        base=base,
    )
    lecce_preds.append(pd.DataFrame({"timestamp": lecce.split_dates["test"], "model": "ridge", "y_true": lecce.y_te, "y_pred": p_ridge}))
    exported_lecce += 1

    lgbm = LGBMRegressor(n_estimators=200, learning_rate=0.05, max_depth=5, subsample=0.8, random_state=42, verbose=-1, n_jobs=4)
    lgbm.fit(lecce.x_tab_tr, lecce.y_tr)
    p_lgbm = lgbm.predict(lecce.x_tab_te)
    save_sklearn_bundle(
        bundle_path=lecce_dir / "lecce_lgbm_s42.bundle.json",
        model_path=lecce_dir / "lecce_lgbm_s42.joblib",
        estimator=lgbm,
        model_family="lgbm_regressor",
        feature_names=lecce.feature_names,
        scaler=lecce.tab_scaler,
        best_params={"n_estimators": 200, "lr": 0.05, "max_depth": 5},
        extra_meta={"track": "track_b_lecce", "target": "target_point_24h", "task_type": "regression"},
        eval_metrics={"rmse": float(root_mean_squared_error(lecce.y_te, p_lgbm)), "r2": float(r2_score(lecce.y_te, p_lgbm))},
        base=base,
    )
    lecce_preds.append(pd.DataFrame({"timestamp": lecce.split_dates["test"], "model": "lgbm", "y_true": lecce.y_te, "y_pred": p_lgbm}))
    exported_lecce += 1

    for mname, use_q in (("E5_ClassicalAttn_4d", False), ("E6_QuantumAttn_4q", True)):
        out = _train_track_b_regression_with_hist(lecce, use_quantum=use_q, d_bot=4, seed=42, epochs=16, token_stride=6)
        rmse = float(root_mean_squared_error(lecce.y_te, out["pred_test"]))
        r2 = float(r2_score(lecce.y_te, out["pred_test"]))
        stem = f"lecce_{mname}_s42"
        bpath = lecce_dir / f"{stem}.bundle.json"
        save_torch_bundle(
            bundle_path=bpath,
            weights_path=lecce_dir / f"{stem}.pt",
            model_class="TrackBSequenceAttentionNet",
            model_kwargs=out["kwargs"],
            model=out["model"],
            scalers={"seq": lecce.seq_scaler},
            extra_meta={
                "track": "track_b_lecce", "target": "target_point_24h", "task_type": "regression",
                "y_mean": out["y_mean"], "y_std": out["y_std"], "channel_names": lecce.seq_channel_names,
            },
            history=out["history"],
            eval_metrics={"rmse": rmse, "mae": float(mean_absolute_error(lecce.y_te, out["pred_test"])), "r2": r2},
            base=base,
        )
        loaded = load_torch_bundle(bpath, base=base)
        with torch.no_grad():
            pred_reload = loaded["model"](torch.from_numpy(lecce.x_seq_te))[0].numpy() * out["y_std"] + out["y_mean"]
        assert np.allclose(pred_reload, out["pred_test"], atol=1e-5)
        for hr in out["history"]:
            hist_rows.append({"dataset": "Lecce", "target": "target_point_24h", "horizon_d": 1, "model": mname, "seed": 42, **hr})
        lecce_preds.append(pd.DataFrame({"timestamp": lecce.split_dates["test"], "model": mname, "y_true": lecce.y_te, "y_pred": out["pred_test"]}))
        exported_lecce += 1
        print(f"[Track B-2] Lecce {mname}: RMSE={rmse:.4f}, R2={r2:.4f}", flush=True)

    pd.concat(lecce_preds, ignore_index=True).to_csv(pred_dir / "track_b_lecce_predictions.csv", index=False)
    pd.DataFrame(hist_rows).to_csv(tb_dir / "track_b_training_histories.csv", index=False)
    rep = {"agri_bundles": exported_agri, "lecce_bundles": exported_lecce, "history_rows": len(hist_rows)}
    (tb_dir / "track_b_bundle_verification.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(json.dumps(rep, indent=2))
    return rep


if __name__ == "__main__":
    export_track_b_bundles()
