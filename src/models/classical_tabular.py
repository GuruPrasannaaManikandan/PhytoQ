"""Classical tabular baselines (LogisticRegression, RandomForest, LightGBM) with val tuning."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score

from src.data.weather_loader import TrainOnlyScaler


@dataclass
class ClassicalFitResult:
    model_name: str
    best_params: Dict[str, Any]
    val_pr_auc: float
    p_train: np.ndarray
    p_val: np.ndarray
    p_test: np.ndarray
    estimator: Any
    scaler: TrainOnlyScaler | None
    feature_importance: List[Tuple[str, float]]


def _extract_importance(est: Any, feature_names: List[str]) -> List[Tuple[str, float]]:
    if hasattr(est, "coef_"):
        vals = np.abs(est.coef_[0])
    elif hasattr(est, "feature_importances_"):
        vals = np.asarray(est.feature_importances_, dtype=float)
    else:
        return []
    pairs = sorted(zip(feature_names, [float(v) for v in vals]), key=lambda x: x[1], reverse=True)
    return pairs[:20]


def fit_tabular_model(
    model_family: str,
    x_tr: np.ndarray,
    y_tr: np.ndarray,
    x_va: np.ndarray,
    y_va: np.ndarray,
    x_te: np.ndarray,
    feature_names: List[str],
    seed: int = 42,
) -> ClassicalFitResult:
    """Fit and tune a tabular classifier strictly using validation PR-AUC."""
    scaler = TrainOnlyScaler.fit(x_tr)
    x_tr_s = scaler.transform(x_tr)
    x_va_s = scaler.transform(x_va)
    x_te_s = scaler.transform(x_te)

    best_score = -1.0
    best_est = None
    best_params: Dict[str, Any] = {}

    if model_family == "logreg":
        for c_val in (0.01, 0.05, 0.1, 0.5, 1.0, 3.0):
            est = LogisticRegression(
                C=c_val,
                class_weight="balanced",
                max_iter=2000,
                random_state=seed,
            )
            est.fit(x_tr_s, y_tr)
            p_va = est.predict_proba(x_va_s)[:, 1]
            sc = float(average_precision_score(y_va, p_va))
            if sc > best_score:
                best_score = sc
                best_est = est
                best_params = {"C": c_val}

    elif model_family == "rf":
        for max_depth in (4, 6, None):
            for min_leaf in (4, 10):
                est = RandomForestClassifier(
                    n_estimators=200,
                    max_depth=max_depth,
                    min_samples_leaf=min_leaf,
                    class_weight="balanced_subsample",
                    random_state=seed,
                    n_jobs=1,
                )
                est.fit(x_tr_s, y_tr)
                p_va = est.predict_proba(x_va_s)[:, 1]
                sc = float(average_precision_score(y_va, p_va))
                if sc > best_score:
                    best_score = sc
                    best_est = est
                    best_params = {"max_depth": max_depth, "min_samples_leaf": min_leaf}

    elif model_family == "lgbm":
        pos = max(1, int((y_tr == 1).sum()))
        neg = max(1, int((y_tr == 0).sum()))
        spw = neg / pos
        for max_depth in (3, 5):
            for num_leaves in (7, 15):
                est = LGBMClassifier(
                    n_estimators=200,
                    learning_rate=0.04,
                    max_depth=max_depth,
                    num_leaves=num_leaves,
                    subsample=0.8,
                    colsample_bytree=0.8,
                    scale_pos_weight=spw,
                    random_state=seed,
                    verbose=-1,
                    n_jobs=1,
                )
                est.fit(x_tr_s, y_tr)
                p_va = est.predict_proba(x_va_s)[:, 1]
                sc = float(average_precision_score(y_va, p_va))
                if sc > best_score:
                    best_score = sc
                    best_est = est
                    best_params = {"max_depth": max_depth, "lr": 0.04, "num_leaves": num_leaves}
    else:
        raise ValueError(f"Unknown classical model_family: {model_family}")

    p_train = best_est.predict_proba(x_tr_s)[:, 1]
    p_val = best_est.predict_proba(x_va_s)[:, 1]
    p_test = best_est.predict_proba(x_te_s)[:, 1]

    return ClassicalFitResult(
        model_name=model_family,
        best_params=best_params,
        val_pr_auc=best_score,
        p_train=p_train,
        p_val=p_val,
        p_test=p_test,
        estimator=best_est,
        scaler=scaler,
        feature_importance=_extract_importance(best_est, feature_names),
    )
