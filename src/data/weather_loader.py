"""Causal meteorological feature loader and train-only normalization for Track A."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd

from src.data.config import PROJECT_ROOT, WEATHER_CORE_VARS, WEATHER_MISSING_FLAGS


def load_weather_window(
    rel_path: str,
    base: Path = PROJECT_ROOT,
    expected_rows: int | None = 336,
    use_missing_flags: bool = True,
) -> Tuple[np.ndarray, np.ndarray]:
    """Load a causal hourly weather CSV and assert strict causality (`hours_before_t0 < 0`).

    Returns:
        values: float32 array of shape (T, C) where C=11 (9 vars + 2 flags) or 9.
        hours_before_t0: float32 array of shape (T,) strictly < 0.
    """
    csv_path = base / rel_path
    df = pd.read_csv(csv_path)
    if expected_rows is not None and len(df) != expected_rows:
        raise ValueError(f"Expected {expected_rows} weather rows in {csv_path}, got {len(df)}")

    hb = df["hours_before_t0"].to_numpy(dtype=np.float32)
    if not np.all(hb < 0.0):
        raise ValueError(f"Causal weather violation in {csv_path}: max(hours_before_t0)={hb.max()}")
    if not np.all(np.diff(hb) > 0.0):
        raise ValueError(f"Weather hours_before_t0 not strictly increasing in {csv_path}")

    cols = list(WEATHER_CORE_VARS) + (list(WEATHER_MISSING_FLAGS) if use_missing_flags else [])
    vals = df[cols].to_numpy(dtype=np.float32)
    return vals, hb


def extract_weather_summary_features(vals: np.ndarray) -> Tuple[np.ndarray, List[str]]:
    """Compute causal meteorological summary features from (T, 11) hourly array.

    Assumes rows are ordered chronologically ending at floor(t0_utc, 'h') - 1h.
    Expects >= 168 rows (uses last 24h, 72h, 168h, and full window if >= 336h).
    """
    t_len = vals.shape[0]
    eth_t = vals[:, 0]
    eth_rh = vals[:, 1]
    klo_t = vals[:, 2]
    klo_rh = vals[:, 3]
    klo_td = vals[:, 4]
    klo_pr = vals[:, 5]
    klo_rad = vals[:, 6]
    klo_pres = vals[:, 7]
    klo_wind = vals[:, 8]

    # Prefer on-site ETH canopy temp/RH, fallback to KLO when ETH has sporadic NaNs
    temp = np.where(np.isnan(eth_t), klo_t, eth_t)
    rh = np.where(np.isnan(eth_rh), klo_rh, eth_rh)
    vpd_proxy = temp - klo_td  # dew-point depression (deg C)

    windows: List[Tuple[str, int]] = [("24h", 24), ("72h", 72), ("7d", 168)]
    if t_len >= 336:
        windows.append(("14d", 336))

    feats: List[float] = []
    names: List[str] = []

    for wname, w in windows:
        sl = slice(max(0, t_len - w), t_len)
        tw = temp[sl]
        rhw = rh[sl]
        dpdw = vpd_proxy[sl]
        prw = klo_pr[sl]
        radw = klo_rad[sl]
        presw = klo_pres[sl]
        windw = klo_wind[sl]

        feats.extend([
            float(np.nanmean(tw)),
            float(np.nanstd(tw)),
            float(np.nanmin(tw)),
            float(np.nanmax(tw)),
            float(np.nanmean(rhw)),
            float(np.nanmax(rhw)),
            float(np.nanmean(rhw >= 85.0)),
            float(np.nanmean(rhw >= 90.0)),
            float(np.nanmean(dpdw)),
            float(np.nanmin(dpdw)),
            float(np.nanmean(dpdw <= 2.0)),
            float(np.nansum(prw)),
            float(np.nanmax(prw)),
            float(np.nanmean(prw > 0.1)),
            float(np.nanmean(radw)),
            float(np.nanmean(presw)),
            float(np.nanmean(windw)),
        ])
        names.extend([
            f"w_{wname}_temp_mean",
            f"w_{wname}_temp_std",
            f"w_{wname}_temp_min",
            f"w_{wname}_temp_max",
            f"w_{wname}_rh_mean",
            f"w_{wname}_rh_max",
            f"w_{wname}_rh_ge85_frac",
            f"w_{wname}_rh_ge90_frac",
            f"w_{wname}_dew_dep_mean",
            f"w_{wname}_dew_dep_min",
            f"w_{wname}_dew_dep_le2_frac",
            f"w_{wname}_precip_sum",
            f"w_{wname}_precip_max",
            f"w_{wname}_rain_hrs_frac",
            f"w_{wname}_solar_mean",
            f"w_{wname}_pressure_mean",
            f"w_{wname}_wind_mean",
        ])

    # Cross-window dynamics (recent 72h minus prior baseline 7d/14d) + pressure trend
    t_72 = float(np.nanmean(temp[-72:]))
    t_168 = float(np.nanmean(temp[-168:]))
    rh_72 = float(np.nanmean(rh[-72:]))
    rh_168 = float(np.nanmean(rh[-168:]))
    pres_trend = float(np.nanmean(klo_pres[-24:]) - np.nanmean(klo_pres[-min(t_len, 168):-24])) if t_len > 24 else 0.0
    eth_temp_miss = float(np.mean(np.isnan(eth_t)))
    eth_rh_miss = float(np.mean(np.isnan(eth_rh)))
    eth_klo_temp_bias = float(np.nanmean(eth_t - klo_t)) if np.any(~np.isnan(eth_t)) else 0.0

    # Interaction proxy: warm-humid favorable hours (15 <= T <= 25 C and RH >= 85%)
    fav_72 = float(np.nanmean((temp[-72:] >= 15.0) & (temp[-72:] <= 25.0) & (rh[-72:] >= 85.0)))
    fav_168 = float(np.nanmean((temp[-168:] >= 15.0) & (temp[-168:] <= 25.0) & (rh[-168:] >= 85.0)))

    feats.extend([
        t_72 - t_168,
        rh_72 - rh_168,
        pres_trend,
        eth_temp_miss,
        eth_rh_miss,
        eth_klo_temp_bias,
        fav_72,
        fav_168,
    ])
    names.extend([
        "w_delta_72h_vs_7d_temp",
        "w_delta_72h_vs_7d_rh",
        "w_pressure_24h_trend",
        "w_eth_temp_missing_frac",
        "w_eth_rh_missing_frac",
        "w_eth_klo_temp_offset",
        "w_favorable_15_25c_rh85_72h",
        "w_favorable_15_25c_rh85_7d",
    ])

    arr = np.asarray(feats, dtype=np.float32)
    return arr, names


@dataclass
class TrainOnlyScaler:
    """Median imputer + standard scaler fitted strictly on training-split arrays."""

    medians: np.ndarray
    means: np.ndarray
    stds: np.ndarray
    clip_std: float = 10.0

    @classmethod
    def fit(cls, x: np.ndarray, clip_std: float = 10.0) -> "TrainOnlyScaler":
        # Works for 2D (N, D) or 3D (N, T, C)
        flat = x.reshape(-1, x.shape[-1]).astype(np.float64)
        medians = np.nanmedian(flat, axis=0)
        medians = np.where(np.isnan(medians), 0.0, medians)
        imputed = np.where(np.isnan(flat), medians[None, :], flat)
        means = np.mean(imputed, axis=0)
        stds = np.std(imputed, axis=0)
        stds = np.where(stds < 1e-6, 1.0, stds)
        return cls(
            medians=medians.astype(np.float32),
            means=means.astype(np.float32),
            stds=stds.astype(np.float32),
            clip_std=clip_std,
        )

    def transform(self, x: np.ndarray) -> np.ndarray:
        shape = x.shape
        flat = x.reshape(-1, shape[-1]).astype(np.float32)
        nan_mask = np.isnan(flat)
        if np.any(nan_mask):
            flat = np.where(nan_mask, self.medians[None, :], flat)
        scaled = (flat - self.means[None, :]) / self.stds[None, :]
        if self.clip_std > 0:
            scaled = np.clip(scaled, -self.clip_std, self.clip_std)
        return scaled.reshape(shape).astype(np.float32)

    def to_dict(self) -> Dict[str, object]:
        return {
            "medians": self.medians.tolist(),
            "means": self.means.tolist(),
            "stds": self.stds.tolist(),
            "clip_std": self.clip_std,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, object]) -> "TrainOnlyScaler":
        return cls(
            medians=np.asarray(payload["medians"], dtype=np.float32),
            means=np.asarray(payload["means"], dtype=np.float32),
            stds=np.asarray(payload["stds"], dtype=np.float32),
            clip_std=float(payload["clip_std"]),
        )


def build_weather_summary_table(
    rel_paths: Sequence[str],
    base: Path = PROJECT_ROOT,
    expected_rows: int = 336,
) -> Tuple[np.ndarray, List[str]]:
    """Load and summarize all causal weather CSVs into an (N, D) float32 matrix."""
    rows: List[np.ndarray] = []
    feat_names: List[str] = []
    for p in rel_paths:
        vals, _ = load_weather_window(p, base=base, expected_rows=expected_rows)
        vec, names = extract_weather_summary_features(vals)
        if not feat_names:
            feat_names = names
        rows.append(vec)
    return np.stack(rows, axis=0), feat_names


def load_weather_sequence_tensor(
    rel_paths: Sequence[str],
    base: Path = PROJECT_ROOT,
    expected_rows: int = 336,
    window_hours: int | None = None,
    fill_eth_with_klo: bool = True,
) -> np.ndarray:
    """Load (N, T, C) causal weather sequences.

    If `fill_eth_with_klo` is True, missing `eth_temp_c`/`eth_rh_pct` hours are
    backfilled using KLO values while keeping `is_missing_eth_*` flags intact.
    """
    seqs: List[np.ndarray] = []
    for p in rel_paths:
        vals, _ = load_weather_window(p, base=base, expected_rows=expected_rows, use_missing_flags=True)
        if window_hours is not None:
            vals = vals[-window_hours:]
        if fill_eth_with_klo:
            vals = vals.copy()
            miss_t = np.isnan(vals[:, 0])
            miss_r = np.isnan(vals[:, 1])
            vals[miss_t, 0] = vals[miss_t, 2]
            vals[miss_r, 1] = vals[miss_r, 3]
        seqs.append(vals)
    return np.stack(seqs, axis=0)
