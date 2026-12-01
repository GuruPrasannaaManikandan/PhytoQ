"""Stage 12: Pre-registered configurable statistical analysis framework.

Strictly enforces plot-level experimental units (avoiding leaf pseudoreplication)
and separates confirmatory pre-registered contrasts from exploratory covariates.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from scipy import stats


@dataclass(frozen=True)
class PreRegisteredAnalysisPlan:
    experimental_unit: str = "plot_id"
    observational_unit: str = "leaf_id"
    confirmatory_factors: tuple[str, ...] = ("cultivar_id", "treatment_id", "cultivar_x_treatment")
    blocking_factors: tuple[str, ...] = ("season_id", "block_id")
    exploratory_covariates: tuple[str, ...] = ("iot_soil_vwc_mean", "iot_lwd_hours", "wx_rain_sum", "rgb_green_frac")
    alpha: float = 0.05


def aggregate_to_experimental_unit(
    df_obs: pd.DataFrame,
    outcome_col: str,
    plan: PreRegisteredAnalysisPlan = PreRegisteredAnalysisPlan(),
) -> pd.DataFrame:
    """Aggregate leaf/frame-level observations to plot-level experimental units."""
    group_cols = ["season_id", "block_id", "plot_id", "cultivar_id", "treatment_id"]
    missing = [c for c in [*group_cols, outcome_col] if c not in df_obs.columns]
    if missing:
        raise ValueError(f"Missing required columns for plot aggregation: {missing}")
    agg = df_obs.groupby(group_cols, as_index=False).agg(
        outcome_mean=(outcome_col, "mean"),
        n_subsamples=(outcome_col, "count"),
    )
    return agg


def run_confirmatory_factorial_anova(
    df_plot: pd.DataFrame,
    outcome_col: str = "outcome_mean",
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """Run effect-coded Type-III partial F-tests at plot experimental-unit level."""
    cults = sorted(df_plot["cultivar_id"].unique().tolist())
    trts = sorted(df_plot["treatment_id"].unique().tolist())
    blks = sorted((df_plot["season_id"].astype(str) + "_" + df_plot["block_id"].astype(str)).unique().tolist())
    if len(cults) < 2 or len(trts) < 2:
        raise ValueError("Need >= 2 cultivars and >= 2 treatments for factorial ANOVA.")

    c_idx = df_plot["cultivar_id"].map({c: i for i, c in enumerate(cults)}).to_numpy()
    t_idx = df_plot["treatment_id"].map({t: i for i, t in enumerate(trts)}).to_numpy()
    b_idx = (df_plot["season_id"].astype(str) + "_" + df_plot["block_id"].astype(str)).map({b: i for i, b in enumerate(blks)}).to_numpy()

    C_eff = np.vstack([np.eye(len(cults) - 1), -np.ones((1, len(cults) - 1))])
    T_eff = np.vstack([np.eye(len(trts) - 1), -np.ones((1, len(trts) - 1))])
    c_mat = C_eff[c_idx]
    t_mat = T_eff[t_idx]
    int_mat = np.column_stack([c_mat[:, ci] * t_mat[:, ti] for ci in range(c_mat.shape[1]) for ti in range(t_mat.shape[1])])
    blk_cols = [(b_idx == i).astype(float) for i in range(1, len(blks))]

    y = df_plot[outcome_col].to_numpy(dtype=np.float64)
    X_full = np.column_stack([np.ones(len(y)), *blk_cols, c_mat, t_mat, int_mat])
    df2 = max(1, len(y) - int(np.linalg.matrix_rank(X_full)))
    b_f, _, _, _ = np.linalg.lstsq(X_full, y, rcond=None)
    rss_f = float(np.sum((y - X_full @ b_f) ** 2))

    def _test(X_red: np.ndarray, df1: int) -> Dict[str, Any]:
        b_r, _, _, _ = np.linalg.lstsq(X_red, y, rcond=None)
        rss_r = float(np.sum((y - X_red @ b_r) ** 2))
        f_val = ((rss_r - rss_f) / max(1, df1)) / max(1e-12, rss_f / df2)
        p_val = float(stats.f.sf(max(0.0, f_val), df1, df2))
        return {"df1": df1, "df2": df2, "F": round(f_val, 4), "p_value": round(p_val, 6), "significant": p_val < alpha}

    return {
        "n_experimental_units": len(y),
        "cultivar": _test(np.column_stack([np.ones(len(y)), *blk_cols, t_mat, int_mat]), len(cults) - 1),
        "treatment": _test(np.column_stack([np.ones(len(y)), *blk_cols, c_mat, int_mat]), len(trts) - 1),
        "cultivar_x_treatment": _test(np.column_stack([np.ones(len(y)), *blk_cols, c_mat, t_mat]), (len(cults) - 1) * (len(trts) - 1)),
    }
