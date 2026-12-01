"""Corrected block-adjusted RCBD Monte Carlo & analytical statistical power model.

Experimental unit: plot within (season x block).
Observational unit: plot-level mean across `n_leaves_per_plot=6` focal leaves with
explicit intraclass correlation (ICC), AR(1) spatial correlation within block,
missing plots (0% vs 10%), and true 2x2 cultivar x treatment interaction contrasts.

Historical Phase 11 results in `docs/phase11/POWER_SIMULATION_RESULTS.csv` are
preserved untouched; Phase 13 outputs write to `docs/phase13/PHASE13_POWER_SIMULATION_RESULTS.csv`.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy import stats


def _ols_contrast_pval(X: np.ndarray, y: np.ndarray, c_vec: np.ndarray) -> float:
    """Two-sided OLS t-test p-value for linear contrast c^T beta = 0."""
    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    resid = y - X @ beta
    df = max(1, len(y) - int(np.linalg.matrix_rank(X)))
    s2 = float((resid @ resid) / df)
    se = math.sqrt(max(1e-12, float(c_vec @ XtX_inv @ c_vec) * s2))
    t_stat = float(c_vec @ beta) / se
    return float(2.0 * stats.t.sf(abs(t_stat), df=df))


def analytical_rcbd_power(
    blocks: int,
    seasons: int,
    effect_size: float,
    sigma_eff: float,
    contrast_var_factor: float = 4.0,
    alpha: float = 0.05,
    missing_rate: float = 0.0,
) -> float:
    """Analytical non-central t power approximation for balanced/missing RCBD contrasts.

    For 3 cultivars per half-group x 1 treatment cell per block-season,
    n_cell = blocks * seasons * 3 * (1 - missing_rate).
    contrast_var_factor = 4.0 for a 2x2 interaction contrast (4 cells),
    or 2/3 for a main treatment contrast averaged over 6 cultivars (9 plots/trt/block).
    """
    n_cell = max(2.0, blocks * seasons * 3.0 * (1.0 - missing_rate))
    se = sigma_eff * math.sqrt(contrast_var_factor / n_cell)
    ncp = abs(effect_size) / max(1e-12, se)
    df = max(2, int(round(blocks * seasons * 18 * (1.0 - missing_rate) - blocks * seasons - 5)))
    t_crit = float(stats.t.ppf(1.0 - alpha / 2.0, df=df))
    return float(stats.nct.sf(t_crit, df=df, nc=ncp) + stats.nct.cdf(-t_crit, df=df, nc=ncp))


def simulate_power_suite(
    out_csv: Path | None = None,
    n_sim: int = 500,
    seed: int = 42,
) -> pd.DataFrame:
    """Run block+season-adjusted RCBD power suite with MC standard errors & analytical cross-check."""
    rng = np.random.default_rng(seed)
    rows: List[Dict[str, object]] = []
    alpha = 0.05
    n_leaves = 6
    rho_spatial = 0.30

    # 1. Block-Season-Adjusted Continuous Severity (3 vs 4 blocks, 1 vs 2 seasons, ICC, missing plots)
    for blocks in (3, 4):
        for seasons in (1, 2):
            for missing_rate in (0.0, 0.10):
                for icc in (0.30,):
                    # Plot residual variance component + leaf mean variance = 0.50^2 effective SD
                    sigma_total = 0.50 / math.sqrt(icc + (1.0 - icc) / n_leaves)
                    sigma_plot = sigma_total * math.sqrt(icc)
                    sigma_leaf_mean = sigma_total * math.sqrt((1.0 - icc) / n_leaves)
                    sigma_eff = math.sqrt(sigma_plot ** 2 + sigma_leaf_mean ** 2)  # ~0.50

                    for eff_trt in (0.25, 0.40, 0.60):
                        for eff_int in (0.0, 0.35, 0.50):
                            pvals_trt: List[float] = []
                            pvals_int: List[float] = []

                            for _ in range(n_sim):
                                season_eff = rng.normal(0.0, 0.25, size=seasons)
                                y_list, trt_list, cul_list, sb_list = [], [], [], []
                                for s in range(seasons):
                                    blk_eff = rng.normal(0.0, 0.20, size=blocks)
                                    for b in range(blocks):
                                        sp_grad = np.sin(np.linspace(0.0, math.pi, 18)) * 0.12
                                        ar_plot = np.zeros(18)
                                        ar_plot[0] = rng.normal(0.0, sigma_plot)
                                        innov = rng.normal(0.0, sigma_plot * math.sqrt(1.0 - rho_spatial ** 2), size=18)
                                        for k in range(1, 18):
                                            ar_plot[k] = rho_spatial * ar_plot[k - 1] + innov[k]
                                        leaf_noise = rng.normal(0.0, sigma_leaf_mean, size=18)

                                        idx = 0
                                        for c in range(6):
                                            for t in range(3):
                                                if rng.random() >= missing_rate:
                                                    inter = eff_int if (c >= 3 and t == 2) else 0.0
                                                    mu = season_eff[s] + blk_eff[b] + sp_grad[idx] + (t - 1) * (eff_trt * 0.5) + inter
                                                    y_list.append(mu + ar_plot[idx] + leaf_noise[idx])
                                                    trt_list.append(t)
                                                    cul_list.append(c)
                                                    sb_list.append(s * blocks + b)
                                                idx += 1

                                y = np.asarray(y_list, dtype=np.float64)
                                t_arr = np.asarray(trt_list)
                                c_arr = np.asarray(cul_list)
                                sb_arr = np.asarray(sb_list)
                                n_sb = seasons * blocks

                                cols = [np.ones(len(y))]
                                for sb_i in range(1, n_sb):
                                    cols.append((sb_arr == sb_i).astype(np.float64))
                                cult_hi = (c_arr >= 3).astype(np.float64)
                                t1 = (t_arr == 1).astype(np.float64)
                                t2 = (t_arr == 2).astype(np.float64)
                                cols.extend([cult_hi, t1, t2, cult_hi * t1, cult_hi * t2])
                                X = np.column_stack(cols)

                                # Main treatment contrast (t2 - t0) averaged across cultivars
                                c_trt = np.zeros(X.shape[1])
                                c_trt[-3] = 1.0
                                c_trt[-1] = 0.5
                                # True 2x2 cultivar x treatment interaction contrast
                                c_int = np.zeros(X.shape[1])
                                c_int[-1] = 1.0

                                pvals_trt.append(_ols_contrast_pval(X, y, c_trt))
                                pvals_int.append(_ols_contrast_pval(X, y, c_int))

                            pwr_trt = float(np.mean(np.asarray(pvals_trt) < alpha))
                            pwr_trt_holm = float(np.mean(np.asarray(pvals_trt) < (alpha / 3.0)))
                            pwr_int = float(np.mean(np.asarray(pvals_int) < alpha))
                            se_trt = math.sqrt(pwr_trt * (1.0 - pwr_trt) / n_sim)
                            se_int = math.sqrt(pwr_int * (1.0 - pwr_int) / n_sim)
                            ana_int = analytical_rcbd_power(
                                blocks, seasons, eff_int, sigma_eff, contrast_var_factor=4.0, alpha=alpha, missing_rate=missing_rate
                            )

                            rows.append({
                                "outcome_type": "BlockAdjusted_RCBD_PlotMean",
                                "blocks": blocks,
                                "seasons": seasons,
                                "plots_per_season": blocks * 18,
                                "missing_plot_rate": missing_rate,
                                "icc": icc,
                                "effect_trt_sd": eff_trt,
                                "effect_interaction_sd": eff_int,
                                "power_trt_unadj": round(pwr_trt, 4),
                                "power_trt_holm3": round(pwr_trt_holm, 4),
                                "mc_se_trt": round(se_trt, 4),
                                "power_interaction_2x2": round(pwr_int, 4),
                                "mc_se_interaction": round(se_int, 4),
                                "analytical_interaction_2x2": round(ana_int, 4),
                                "n_sim": n_sim,
                            })

    # 2. Block-Adjusted Interval-Censored Time-to-Infection (qPCR grid [0,2,4,7,10,14] dpi)
    bins = np.array([0.0, 2.0, 4.0, 7.0, 10.0, 14.0, 21.0])
    mids = np.array([1.0, 3.0, 5.5, 8.5, 12.0, 17.5, 21.0])
    for blocks in (3, 4):
        for seasons in (1, 2):
            for hr in (1.5, 2.0, 2.5):
                pvals_tte: List[float] = []
                for _ in range(n_sim):
                    y_m, t_m, sb_m = [], [], []
                    for s in range(seasons):
                        s_shift = rng.normal(0.0, 0.8)
                        for b in range(blocks):
                            b_shift = rng.normal(0.0, 0.6)
                            for c in range(6):
                                # Compare untreated (t=0) vs protected (t=2) across blocks & seasons
                                t0_lat = max(0.2, rng.exponential(scale=7.0) + s_shift + b_shift)
                                t2_lat = max(0.2, rng.exponential(scale=7.0 * hr) + s_shift + b_shift)
                                y_m.append(mids[min(len(mids) - 1, int(np.digitize(t0_lat, bins)))])
                                t_m.append(0.0)
                                sb_m.append(s * blocks + b)
                                y_m.append(mids[min(len(mids) - 1, int(np.digitize(t2_lat, bins)))])
                                t_m.append(1.0)
                                sb_m.append(s * blocks + b)
                    y_arr = np.asarray(y_m, dtype=np.float64)
                    t_arr = np.asarray(t_m, dtype=np.float64)
                    sb_arr = np.asarray(sb_m)
                    cols = [np.ones(len(y_arr))]
                    for sb_i in range(1, seasons * blocks):
                        cols.append((sb_arr == sb_i).astype(np.float64))
                    cols.append(t_arr)
                    X = np.column_stack(cols)
                    c_vec = np.zeros(X.shape[1])
                    c_vec[-1] = 1.0
                    pvals_tte.append(_ols_contrast_pval(X, y_arr, c_vec))

                pwr_u = float(np.mean(np.asarray(pvals_tte) < alpha))
                pwr_h = float(np.mean(np.asarray(pvals_tte) < (alpha / 3.0)))
                se_u = math.sqrt(pwr_u * (1.0 - pwr_u) / n_sim)
                rows.append({
                    "outcome_type": "BlockAdjusted_IntervalCensored_TTI",
                    "blocks": blocks,
                    "seasons": seasons,
                    "plots_per_season": blocks * 18,
                    "missing_plot_rate": 0.0,
                    "icc": np.nan,
                    "effect_trt_sd": hr,
                    "effect_interaction_sd": 0.0,
                    "power_trt_unadj": round(pwr_u, 4),
                    "power_trt_holm3": round(pwr_h, 4),
                    "mc_se_trt": round(se_u, 4),
                    "power_interaction_2x2": np.nan,
                    "mc_se_interaction": np.nan,
                    "analytical_interaction_2x2": np.nan,
                    "n_sim": n_sim,
                })

    df = pd.DataFrame(rows)
    if out_csv is not None:
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(out_csv, index=False)
    return df


if __name__ == "__main__":
    out_p = Path("docs/phase13/PHASE13_POWER_SIMULATION_RESULTS.csv")
    df_res = simulate_power_suite(out_csv=out_p, n_sim=500, seed=42)
    print(f"Saved {len(df_res)} corrected Monte Carlo power scenarios to {out_p}")
