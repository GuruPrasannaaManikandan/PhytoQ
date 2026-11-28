"""Rigorous forecasting metrics, calibration, cluster bootstrap CIs, and paired comparisons."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    f1_score,
    roc_auc_score,
)


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    """Expected Calibration Error with uniform bins on [0, 1]."""
    y_true = np.asarray(y_true, dtype=np.float64)
    y_prob = np.clip(np.asarray(y_prob, dtype=np.float64), 0.0, 1.0)
    if len(y_true) == 0:
        return float("nan")
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        if i == n_bins - 1:
            mask = (y_prob >= lo) & (y_prob <= hi)
        else:
            mask = (y_prob >= lo) & (y_prob < hi)
        cnt = int(mask.sum())
        if cnt > 0:
            acc = float(y_true[mask].mean())
            conf = float(y_prob[mask].mean())
            ece += (cnt / n) * abs(acc - conf)
    return float(ece)


def select_validation_threshold(y_val: np.ndarray, p_val: np.ndarray) -> float:
    """Tune binary decision threshold strictly on validation set (maximizing Youden-J + F1 tiebreak)."""
    y_val = np.asarray(y_val, dtype=int)
    p_val = np.asarray(p_val, dtype=np.float64)
    if len(np.unique(y_val)) < 2:
        return 0.5
    grid = np.linspace(0.10, 0.90, 81)
    best_th = 0.5
    best_score = -1.0
    for th in grid:
        pred = (p_val >= th).astype(int)
        bacc = balanced_accuracy_score(y_val, pred)
        f1 = f1_score(y_val, pred, zero_division=0)
        score = 0.5 * bacc + 0.5 * f1
        if score > best_score:
            best_score = score
            best_th = float(th)
    return best_th


def compute_binary_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.5,
    days_until_lesion: Optional[np.ndarray] = None,
) -> Dict[str, float]:
    """Compute full suite of discrimination, calibration, thresholded, and lead-time metrics."""
    y_true = np.asarray(y_true, dtype=int)
    y_prob = np.clip(np.asarray(y_prob, dtype=np.float64), 1e-7, 1.0 - 1e-7)
    n = int(len(y_true))
    n_pos = int((y_true == 1).sum())
    n_neg = int((y_true == 0).sum())
    base_rate = float(n_pos / n) if n > 0 else float("nan")

    out: Dict[str, float] = {
        "n": float(n),
        "n_pos": float(n_pos),
        "n_neg": float(n_neg),
        "base_rate": base_rate,
    }
    if n == 0 or n_pos == 0 or n_neg == 0:
        out.update({
            "pr_auc": float("nan"),
            "roc_auc": float("nan"),
            "brier": float(brier_score_loss(y_true, y_prob)) if n > 0 else float("nan"),
            "ece": compute_ece(y_true, y_prob),
            "bal_acc": float("nan"),
            "f1": float("nan"),
            "tp_median_lead_days": float("nan"),
            "tp_mean_lead_days": float("nan"),
        })
        return out

    pred = (y_prob >= threshold).astype(int)
    out.update({
        "pr_auc": float(average_precision_score(y_true, y_prob)),
        "roc_auc": float(roc_auc_score(y_true, y_prob)),
        "brier": float(brier_score_loss(y_true, y_prob)),
        "ece": compute_ece(y_true, y_prob),
        "bal_acc": float(balanced_accuracy_score(y_true, pred)),
        "f1": float(f1_score(y_true, pred, zero_division=0)),
        "threshold": float(threshold),
    })

    if days_until_lesion is not None:
        dt = np.asarray(days_until_lesion, dtype=np.float64)
        tp_mask = (y_true == 1) & (pred == 1) & np.isfinite(dt)
        if np.any(tp_mask):
            out["tp_median_lead_days"] = float(np.median(dt[tp_mask]))
            out["tp_mean_lead_days"] = float(np.mean(dt[tp_mask]))
        else:
            out["tp_median_lead_days"] = float("nan")
            out["tp_mean_lead_days"] = float("nan")

    return out


def cluster_bootstrap_ci(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    clusters: Optional[np.ndarray] = None,
    n_boot: int = 1000,
    seed: int = 42,
) -> Dict[str, Tuple[float, float]]:
    """Plot-cluster bootstrap 95% CIs for PR-AUC and ROC-AUC."""
    rng = np.random.default_rng(seed)
    y_true = np.asarray(y_true, dtype=int)
    y_prob = np.asarray(y_prob, dtype=np.float64)

    if len(y_true) == 0 or len(np.unique(y_true)) < 2:
        return {"pr_auc_ci95": (float("nan"), float("nan")), "roc_auc_ci95": (float("nan"), float("nan"))}

    if clusters is None:
        idx_groups = [np.array([i]) for i in range(len(y_true))]
    else:
        clusters = np.asarray(clusters)
        uniq = np.unique(clusters)
        idx_groups = [np.where(clusters == c)[0] for c in uniq]

    n_grp = len(idx_groups)
    pr_vals: List[float] = []
    roc_vals: List[float] = []
    for _ in range(n_boot):
        chosen = rng.integers(0, n_grp, size=n_grp)
        sel = np.concatenate([idx_groups[g] for g in chosen])
        yb = y_true[sel]
        if len(np.unique(yb)) < 2:
            continue
        pb = y_prob[sel]
        pr_vals.append(float(average_precision_score(yb, pb)))
        roc_vals.append(float(roc_auc_score(yb, pb)))

    if len(pr_vals) < 20:
        return {"pr_auc_ci95": (float("nan"), float("nan")), "roc_auc_ci95": (float("nan"), float("nan"))}

    return {
        "pr_auc_ci95": (float(np.percentile(pr_vals, 2.5)), float(np.percentile(pr_vals, 97.5))),
        "roc_auc_ci95": (float(np.percentile(roc_vals, 2.5)), float(np.percentile(roc_vals, 97.5))),
    }


def paired_cluster_bootstrap_test(
    y_true: np.ndarray,
    prob_a: np.ndarray,
    prob_b: np.ndarray,
    clusters: Optional[np.ndarray] = None,
    n_boot: int = 1000,
    seed: int = 42,
) -> Dict[str, float]:
    """Paired cluster bootstrap test for delta PR-AUC and delta ROC-AUC (`A - B`)."""
    rng = np.random.default_rng(seed)
    y_true = np.asarray(y_true, dtype=int)
    prob_a = np.asarray(prob_a, dtype=np.float64)
    prob_b = np.asarray(prob_b, dtype=np.float64)

    if len(np.unique(y_true)) < 2:
        return {"delta_pr_auc": float("nan"), "pr_p_value": float("nan"), "delta_roc_auc": float("nan"), "roc_p_value": float("nan")}

    obs_dpr = float(average_precision_score(y_true, prob_a) - average_precision_score(y_true, prob_b))
    obs_droc = float(roc_auc_score(y_true, prob_a) - roc_auc_score(y_true, prob_b))

    if clusters is None:
        idx_groups = [np.array([i]) for i in range(len(y_true))]
    else:
        clusters = np.asarray(clusters)
        uniq = np.unique(clusters)
        idx_groups = [np.where(clusters == c)[0] for c in uniq]
    n_grp = len(idx_groups)

    d_pr: List[float] = []
    d_roc: List[float] = []
    if clusters is None:
        n_obs = len(y_true)
        for _ in range(n_boot):
            sel = rng.integers(0, n_obs, size=n_obs)
            yb = y_true[sel]
            if len(np.unique(yb)) < 2:
                continue
            pa, pb = prob_a[sel], prob_b[sel]
            d_pr.append(float(average_precision_score(yb, pa) - average_precision_score(yb, pb)))
            d_roc.append(float(roc_auc_score(yb, pa) - roc_auc_score(yb, pb)))
    else:
        for _ in range(n_boot):
            chosen = rng.integers(0, n_grp, size=n_grp)
            sel = np.concatenate([idx_groups[g] for g in chosen])
            yb = y_true[sel]
            if len(np.unique(yb)) < 2:
                continue
            pa, pb = prob_a[sel], prob_b[sel]
            d_pr.append(float(average_precision_score(yb, pa) - average_precision_score(yb, pb)))
            d_roc.append(float(roc_auc_score(yb, pa) - roc_auc_score(yb, pb)))

    if len(d_pr) < 20:
        return {"delta_pr_auc": obs_dpr, "pr_p_value": float("nan"), "delta_roc_auc": obs_droc, "roc_p_value": float("nan")}

    d_pr_arr = np.asarray(d_pr)
    d_roc_arr = np.asarray(d_roc)
    # Two-sided bootstrap p-value relative to zero difference
    pr_p = float(2.0 * min(np.mean(d_pr_arr <= 0.0), np.mean(d_pr_arr >= 0.0)))
    roc_p = float(2.0 * min(np.mean(d_roc_arr <= 0.0), np.mean(d_roc_arr >= 0.0)))
    return {
        "delta_pr_auc": obs_dpr,
        "delta_pr_ci95_lo": float(np.percentile(d_pr_arr, 2.5)),
        "delta_pr_ci95_hi": float(np.percentile(d_pr_arr, 97.5)),
        "pr_p_value": min(1.0, pr_p),
        "delta_roc_auc": obs_droc,
        "delta_roc_ci95_lo": float(np.percentile(d_roc_arr, 2.5)),
        "delta_roc_ci95_hi": float(np.percentile(d_roc_arr, 97.5)),
        "roc_p_value": min(1.0, roc_p),
    }


def evaluate_all_strata(
    manifest_subset: pd.DataFrame,
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float,
    valid_mask: Optional[np.ndarray] = None,
) -> Dict[str, Dict[str, float]]:
    """Evaluate predictions across S0, S3a, S3b, sym0, S3c, subday_ge_05d, and years."""
    if valid_mask is None:
        valid_mask = np.ones(len(manifest_subset), dtype=bool)
    dt = pd.to_numeric(manifest_subset["days_until_first_lesion"], errors="coerce").to_numpy()
    clusters = manifest_subset["plot_UID"].to_numpy()

    slice_defs = {
        "S0": manifest_subset["in_S0"].to_numpy(dtype=bool),
        "S3a": manifest_subset["in_S3a"].to_numpy(dtype=bool),
        "S3b": manifest_subset["in_S3b"].to_numpy(dtype=bool),
        "sym0": manifest_subset["in_sym0"].to_numpy(dtype=bool),
        "S3c": manifest_subset["in_S3c"].to_numpy(dtype=bool),
        "dt_ge_05d": ~manifest_subset["is_subday_lt_05d"].to_numpy(dtype=bool),
        "year_2023": (manifest_subset["year"] == 2023).to_numpy(dtype=bool),
        "year_2024": (manifest_subset["year"] == 2024).to_numpy(dtype=bool),
    }

    results: Dict[str, Dict[str, float]] = {}
    for name, s_mask in slice_defs.items():
        m = valid_mask & s_mask
        metrics = compute_binary_metrics(
            y_true[m],
            y_prob[m],
            threshold=threshold,
            days_until_lesion=dt[m],
        )
        if name in ("S0", "S3a", "S3b", "sym0"):
            n_b = 400 if name == "S0" else 200
            cis = cluster_bootstrap_ci(y_true[m], y_prob[m], clusters=clusters[m], n_boot=n_b, seed=42)
            metrics["pr_auc_ci95_lo"] = cis["pr_auc_ci95"][0]
            metrics["pr_auc_ci95_hi"] = cis["pr_auc_ci95"][1]
            metrics["roc_auc_ci95_lo"] = cis["roc_auc_ci95"][0]
            metrics["roc_auc_ci95_hi"] = cis["roc_auc_ci95"][1]
        results[name] = metrics
    return results
