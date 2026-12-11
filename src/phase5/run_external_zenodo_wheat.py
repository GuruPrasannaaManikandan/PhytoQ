"""Phase 5 Part 6 Experiment (P5-EXT-01): External Longitudinal Wheat Stripe Rust Validation.

Uses Zenodo 10.5281/zenodo.22769969 (`Plant_Phenomics_Data_and_Models.zip`) longitudinal
cohort (`N = 240` spatial tiles across `5` pre-defined spatial GroupKFold splits, `718`
early-date pre-threshold observations at DAI 20, 26, 27 predicting `DAI >= 33` status).
All normalization (`TrainOnlyScaler`) is fitted strictly inside each training fold.
"""

from __future__ import annotations

import json
import time
import zipfile
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.metrics import average_precision_score
from torch.utils.data import DataLoader, TensorDataset

from src.data.config import PROJECT_ROOT
from src.data.weather_loader import TrainOnlyScaler
from src.evaluation.metrics import compute_binary_metrics, paired_cluster_bootstrap_test, select_validation_threshold
from src.models.classical_tabular import fit_tabular_model
from src.models.deep_models import TrackBSequenceAttentionNet
from src.models.quantum_layers import count_trainable_params
from src.training.run_deep_and_quantum import set_seed

ZENODO_ZIP = PROJECT_ROOT / "data/raw/longitudinal/zenodo_22769969/Plant_Phenomics_Data_and_Models.zip"
PHASE5_RESULTS_DIR = PROJECT_ROOT / "data/processed/phase5/results"

ZENODO_SEQ_FEATURES = [
    "TIR_mean",
    "Blue444_mean",
    "NDVI",
    "NDRE",
    "GNDVI",
    "SAVI",
    "PSRI",
    "NPCI",
    "ExG",
]


def load_zenodo_longitudinal(base: Path = PROJECT_ROOT) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, List[str], pd.DataFrame]:
    zpath = base / "data/raw/longitudinal/zenodo_22769969/Plant_Phenomics_Data_and_Models.zip"
    with zipfile.ZipFile(zpath) as zf:
        with zf.open("Plant_Phenomics_Data_and_Models/longitudinal/longitudinal_cohort.csv") as f:
            cohort = pd.read_csv(f)
        with zf.open("Plant_Phenomics_Data_and_Models/longitudinal/longitudinal_source_rows.csv") as f:
            src_rows = pd.read_csv(f)
        with zf.open("Plant_Phenomics_Data_and_Models/longitudinal/longitudinal_fold_assignments.csv") as f:
            folds = pd.read_csv(f)

    meta = cohort.merge(folds[["tile_group_id", "fold"]], on="tile_group_id", how="inner").sort_values("tile_group_id").reset_index(drop=True)
    src_rows = src_rows.sort_values(["tile_group_id", "DAI"])

    # Build causal 3-step trajectory tensors (N=240, T=3, F=10 incl. normalized DAI)
    n = len(meta)
    seq_arr = np.zeros((n, 3, len(ZENODO_SEQ_FEATURES) + 1), dtype=np.float32)
    tab_rows: List[np.ndarray] = []

    tab_names = (
        [f"{c}_mean" for c in ZENODO_SEQ_FEATURES]
        + [f"{c}_last" for c in ZENODO_SEQ_FEATURES]
        + [f"{c}_delta" for c in ZENODO_SEQ_FEATURES]
        + ["n_early_obs"]
    )

    grp_map = {int(tid): g for tid, g in src_rows.groupby("tile_group_id")}
    for i, r in meta.iterrows():
        tid = int(r["tile_group_id"])
        g = grp_map[tid].sort_values("DAI")
        vals = g[ZENODO_SEQ_FEATURES].to_numpy(dtype=np.float32)
        dais = (g["DAI"].to_numpy(dtype=np.float32) - 20.0) / 10.0  # [0.0, 0.6, 0.7]
        step = np.concatenate([vals, dais[:, None]], axis=1)
        k = len(step)
        pad = 3 - k
        if pad > 0:
            seq_arr[i, :pad] = step[0:1]
        seq_arr[i, pad:] = step

        v_mean = vals.mean(axis=0)
        v_last = vals[-1]
        v_delta = vals[-1] - vals[0]
        tab_rows.append(
            np.concatenate([v_mean, v_last, v_delta, np.array([float(k)], dtype=np.float32)]).astype(np.float32)
        )

    tab_arr = np.stack(tab_rows, axis=0)
    y = meta["future_threshold_status"].to_numpy(dtype=np.int64)
    fold_ids = meta["fold"].to_numpy(dtype=int)
    return seq_arr, tab_arr, y, fold_ids, tab_names, meta


def _train_seq_model(
    x_seq_tr: np.ndarray,
    y_tr: np.ndarray,
    x_seq_va: np.ndarray,
    y_va: np.ndarray,
    x_seq_te: np.ndarray,
    use_quantum: bool,
    seed: int = 42,
    epochs: int = 36,
) -> tuple[np.ndarray, np.ndarray, int, float]:
    set_seed(seed)
    pos = max(1, int((y_tr == 1).sum()))
    neg = max(1, int((y_tr == 0).sum()))
    crit = nn.BCEWithLogitsLoss(pos_weight=torch.tensor([neg / pos], dtype=torch.float32))
    mod = TrackBSequenceAttentionNet(
        in_channels=x_seq_tr.shape[-1],
        seq_len=3,
        d_bot=4,
        n_layers=2,
        use_quantum=use_quantum,
        dropout=0.2,
        token_stride=1,
    )
    opt = torch.optim.AdamW(mod.parameters(), lr=2e-3, weight_decay=5e-4)
    # Seeded shuffling: E5 and E6 with the same seed see the same batch order (audit fix Q8)
    dl = DataLoader(TensorDataset(torch.from_numpy(x_seq_tr), torch.from_numpy(y_tr)), batch_size=32, shuffle=True,
                    generator=torch.Generator().manual_seed(int(seed)))
    va_t, te_t = torch.from_numpy(x_seq_va), torch.from_numpy(x_seq_te)

    best_pr = -1.0
    best_state = {k: v.detach().cpu().clone() for k, v in mod.state_dict().items()}
    bad = 0
    t0 = time.perf_counter()
    for _ in range(epochs):
        mod.train()
        for xb, yb in dl:
            opt.zero_grad(set_to_none=True)
            loss = crit(mod(xb)[0], yb.float())
            loss.backward()
            torch.nn.utils.clip_grad_norm_(mod.parameters(), 2.0)
            opt.step()
        mod.eval()
        with torch.no_grad():
            p_va = torch.sigmoid(mod(va_t)[0]).numpy()
            pr = float(average_precision_score(y_va, p_va)) if len(np.unique(y_va)) > 1 else 0.0
        if pr > best_pr + 1e-5:
            best_pr = pr
            best_state = {k: v.detach().cpu().clone() for k, v in mod.state_dict().items()}
            bad = 0
        else:
            bad += 1
            if bad >= 9:
                break
    secs = time.perf_counter() - t0
    mod.load_state_dict(best_state)
    mod.eval()
    with torch.no_grad():
        p_va = torch.sigmoid(mod(va_t)[0]).numpy()
        p_te = torch.sigmoid(mod(te_t)[0]).numpy()
    return p_va, p_te, count_trainable_params(mod), round(secs, 3)


def run_p5_ext_01_zenodo(base: Path = PROJECT_ROOT) -> pd.DataFrame:
    PHASE5_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    seq_arr, tab_arr, y, fold_ids, tab_names, meta = load_zenodo_longitudinal(base=base)

    oof_preds: Dict[str, np.ndarray] = {}
    for m in ("dummy_rate", "logreg", "rf", "lgbm"):
        oof_preds[m] = np.zeros(len(y), dtype=np.float64)
    for sd in (42, 1337, 2026):
        oof_preds[f"E5_ClassicalAttn_4d_s{sd}"] = np.zeros(len(y), dtype=np.float64)
        oof_preds[f"E6_QuantumAttn_4q_s{sd}"] = np.zeros(len(y), dtype=np.float64)

    fold_rows: List[dict] = []
    uniq_folds = sorted(np.unique(fold_ids).tolist())

    for f in uniq_folds:
        te_m = fold_ids == f
        # Next fold strictly as inner validation for early stopping / hyperparam selection (nested without touching te_m)
        va_f = uniq_folds[(uniq_folds.index(f) + 1) % len(uniq_folds)]
        va_m = fold_ids == va_f
        tr_m = (~te_m) & (~va_m)

        oof_preds["dummy_rate"][te_m] = float(y[tr_m].mean())
        for mf in ("logreg", "rf", "lgbm"):
            res = fit_tabular_model(mf, tab_arr[tr_m], y[tr_m], tab_arr[va_m], y[va_m], tab_arr[te_m], tab_names, seed=42)
            oof_preds[mf][te_m] = res.p_test

        sc = TrainOnlyScaler.fit(seq_arr[tr_m])
        s_tr, s_va, s_te = sc.transform(seq_arr[tr_m]), sc.transform(seq_arr[va_m]), sc.transform(seq_arr[te_m])

        for sd in (42, 1337, 2026):
            for tag, use_q in (("E5_ClassicalAttn_4d", False), ("E6_QuantumAttn_4q", True)):
                p_va, p_te, n_p, secs = _train_seq_model(s_tr, y[tr_m], s_va, y[va_m], s_te, use_quantum=use_q, seed=sd)
                oof_preds[f"{tag}_s{sd}"][te_m] = p_te
                th = select_validation_threshold(y[va_m], p_va)
                met = compute_binary_metrics(y[te_m], p_te, threshold=th)
                fold_rows.append({"fold": int(f), "model": tag, "seed": sd, "n_params": n_p, "train_secs": secs, **met})

    # Compute pooled out-of-fold metrics
    summary_rows: List[dict] = []
    e5_stack, e6_stack = [], []
    for key, preds in oof_preds.items():
        met = compute_binary_metrics(y, preds, threshold=0.5)
        summary_rows.append({"p5_id": "P5-EXT-01", "dataset": "Zenodo_22769969_WheatStripeRust", "scope": "5fold_OOF", "model": key, **met})
        if key.startswith("E5_"):
            e5_stack.append(preds)
        elif key.startswith("E6_"):
            e6_stack.append(preds)

    e5_mean = np.mean(e5_stack, axis=0)
    e6_mean = np.mean(e6_stack, axis=0)
    summary_rows.append({"p5_id": "P5-EXT-01", "dataset": "Zenodo_22769969_WheatStripeRust", "scope": "5fold_OOF", "model": "E5_ClassicalAttn_4d_mean3s", **compute_binary_metrics(y, e5_mean, threshold=0.5)})
    summary_rows.append({"p5_id": "P5-EXT-01", "dataset": "Zenodo_22769969_WheatStripeRust", "scope": "5fold_OOF", "model": "E6_QuantumAttn_4q_mean3s", **compute_binary_metrics(y, e6_mean, threshold=0.5)})

    tst_q = paired_cluster_bootstrap_test(y, e6_mean, e5_mean, clusters=None, n_boot=600, seed=42)
    tst_lg = paired_cluster_bootstrap_test(y, e6_mean, oof_preds["lgbm"], clusters=None, n_boot=600, seed=42)
    summary_rows.append({"p5_id": "P5-EXT-01", "dataset": "Zenodo_22769969_WheatStripeRust", "scope": "paired_test", "model": "COMPARE_E6_vs_E5", "pr_auc": tst_q["delta_pr_auc"], "roc_auc": tst_q["delta_roc_auc"], "pr_p_value": tst_q["pr_p_value"], "roc_p_value": tst_q["roc_p_value"]})
    summary_rows.append({"p5_id": "P5-EXT-01", "dataset": "Zenodo_22769969_WheatStripeRust", "scope": "paired_test", "model": "COMPARE_E6_vs_LGBM", "pr_auc": tst_lg["delta_pr_auc"], "roc_auc": tst_lg["delta_roc_auc"], "pr_p_value": tst_lg["pr_p_value"], "roc_p_value": tst_lg["roc_p_value"]})

    # Include published Zenodo reference benchmarks from fold_level_results.json for transparency
    out_df = pd.DataFrame(summary_rows)
    out_df.to_csv(PHASE5_RESULTS_DIR / "p5_ext01_zenodo_wheat_oof.csv", index=False)
    pd.DataFrame(fold_rows).to_csv(PHASE5_RESULTS_DIR / "p5_ext01_zenodo_wheat_folds.csv", index=False)
    print(f"Saved P5-EXT-01 results ({len(out_df)} OOF summary rows, {len(fold_rows)} fold rows)")
    return out_df


if __name__ == "__main__":
    run_p5_ext_01_zenodo()
