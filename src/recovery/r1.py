"""Work package R1: label rebuild, threshold sensitivity, confound baselines, discrete-time hazard model.

Uses only processed tables present in the repo (no images, weather or raw data).
Statistics reuse src/evaluation/metrics.py (plot-cluster bootstrap) with n_boot=2000.
"""

from __future__ import annotations

from typing import Callable, Dict, List

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.evaluation.metrics import cluster_bootstrap_ci, paired_cluster_bootstrap_test

HORIZONS = (3, 5, 7)
N_BOOT = 2000
SEED = 20261211

# ---------------------------------------------------------------- labels

THRESHOLDS: Dict[str, Callable[[pd.DataFrame], pd.Series]] = {
    "lesion_ge1": lambda o: o["n_lesion"] >= 1,  # current definition
    "lesion_ge2": lambda o: o["n_lesion"] >= 2,
    "pycnidia_ge1": lambda o: o["n_pycn"] >= 1,  # more STB-specific
}


def horizon_label(dt_event: float, dt_end: float, k: float) -> float:
    """Same rule as scripts/generate_labels.py::assign_horizon_label (positive in (t0, t0+k])."""
    if not np.isnan(dt_event):
        return 1.0 if dt_event <= k else 0.0
    return 0.0 if dt_end >= k else np.nan


def rebuild_labels(samples: pd.DataFrame, obs: pd.DataFrame, threshold: str) -> pd.DataFrame:
    """Recompute H3/H5/H7 for the existing sample set from the observation table."""
    obs = obs.copy()
    obs["ts"] = pd.to_datetime(obs["timestamp"])
    obs["event"] = THRESHOLDS[threshold](obs)
    first_evt = obs[obs["event"]].groupby("leaf_UID")["ts"].min()
    last_ts = obs.groupby("leaf_UID")["ts"].max()

    out = samples[["sample_id", "leaf_UID", "plot_UID", "t0"]].copy()
    t0 = pd.to_datetime(out["t0"])
    fe = out["leaf_UID"].map(first_evt)
    end = out["leaf_UID"].map(last_ts)
    dt_evt = ((fe - t0).dt.total_seconds() / 86400.0).to_numpy()
    dt_end = ((end - t0).dt.total_seconds() / 86400.0).to_numpy()
    out["dt_event"] = dt_evt
    out["event_before_or_at_t0"] = dt_evt <= 0
    for k in HORIZONS:
        out[f"label_H{k}"] = [horizon_label(a, b, k) for a, b in zip(dt_evt, dt_end)]
    out["threshold"] = threshold
    return out


# ---------------------------------------------------------------- confound baselines

FEATURE_SETS: Dict[str, Dict[str, List[str]]] = {
    "B1_date": {"num": ["day_of_year", "hour_of_day"], "cat": ["year"]},
    "B2_date_design": {"num": ["day_of_year", "hour_of_day"], "cat": ["year", "trt", "genotype_name"]},
    "B3_date_design_obsidx": {"num": ["day_of_year", "hour_of_day", "obs_index_in_seq"], "cat": ["year", "trt", "genotype_name"]},
    "B2F_date_design_foreground": {"num": ["day_of_year", "hour_of_day", "leaf_foreground_pct"], "cat": ["year", "trt", "genotype_name"]},
    "D1_design_only": {"num": [], "cat": ["trt", "genotype_name"]},
}


def make_model(fs: Dict[str, List[str]]) -> Pipeline:
    tr = []
    if fs["num"]:
        tr.append(("num", StandardScaler(), fs["num"]))
    if fs["cat"]:
        tr.append(("cat", OneHotEncoder(handle_unknown="ignore"), fs["cat"]))
    # Fixed C (no tuning) by design: these are reference baselines, not optimised models.
    return Pipeline([("pre", ColumnTransformer(tr)), ("clf", LogisticRegression(C=1.0, max_iter=2000))])


def fit_predict(fs_name: str, train: pd.DataFrame, test: pd.DataFrame, y_col: str) -> np.ndarray:
    if fs_name == "B0_base_rate":
        return np.full(len(test), train[y_col].mean())
    fs = FEATURE_SETS[fs_name]
    cols = fs["num"] + fs["cat"]
    m = make_model(fs)
    m.fit(train[cols], train[y_col].astype(int))
    return m.predict_proba(test[cols])[:, 1]


def score(y: np.ndarray, p: np.ndarray, groups: np.ndarray) -> Dict[str, float]:
    ci = cluster_bootstrap_ci(y, p, clusters=groups, n_boot=N_BOOT, seed=SEED)
    return {
        "n": len(y), "n_pos": int(y.sum()), "base_rate": float(y.mean()),
        "pr_auc": float(average_precision_score(y, p)), "roc_auc": float(roc_auc_score(y, p)),
        "brier": float(brier_score_loss(y, p)),
        "pr_lo": ci["pr_auc_ci95"][0], "pr_hi": ci["pr_auc_ci95"][1],
        "roc_lo": ci["roc_auc_ci95"][0], "roc_hi": ci["roc_auc_ci95"][1],
    }


def holm(pvals: List[float]) -> List[float]:
    p = np.asarray(pvals, dtype=float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * p[i])
        adj[i] = min(1.0, run)
    return adj.tolist()


def splits(df: pd.DataFrame, y_col: str, protocol: str):
    """Yield (name, train_idx, test_idx)."""
    if protocol == "plot_split":
        tr = df.index[df["split"].isin(["train", "validation"])]
        te = df.index[df["split"] == "test"]
        yield "fixed", tr, te
    elif protocol == "loyo":
        for y in (2023, 2024):
            yield f"test{y}", df.index[df["year"] != y], df.index[df["year"] == y]
    elif protocol == "grouped_cv":
        for rep in range(5):
            cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED + rep)
            for f, (a, b) in enumerate(cv.split(df, df[y_col].astype(int), df["plot_UID"])):
                yield f"r{rep}f{f}", df.index[a], df.index[b]


# ---------------------------------------------------------------- discrete-time hazard

def build_intervals(obs: pd.DataFrame, leaves: set, meta: pd.DataFrame, threshold: str = "lesion_ge1") -> pd.DataFrame:
    """One row per consecutive pre-event observation pair; event=1 if lesion first detected at the later image."""
    o = obs[obs["leaf_UID"].isin(leaves)].copy()
    o["ts"] = pd.to_datetime(o["timestamp"])
    o["event"] = THRESHOLDS[threshold](o)
    o = o.sort_values(["leaf_UID", "ts"])
    rows = []
    for uid, s in o.groupby("leaf_UID"):
        ts, ev = s["ts"].to_list(), s["event"].to_list()
        for i in range(len(s) - 1):
            if ev[i]:
                break
            gap = (ts[i + 1] - ts[i]).total_seconds() / 86400.0
            if gap <= 0:
                continue
            rows.append({"leaf_UID": uid, "plot_UID": s["plot_UID"].iloc[0], "year": ts[i].year,
                         "day_of_year": ts[i].dayofyear, "log_gap": np.log(gap), "event": int(ev[i + 1])})
    iv = pd.DataFrame(rows)
    return iv.merge(meta, on="leaf_UID", how="left")
