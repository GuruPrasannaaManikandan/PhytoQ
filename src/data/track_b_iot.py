"""Strictly isolated Track B IoT forecasting data loaders (no Track A mixing).

Datasets covered:
1. AgriDataValue Grapevine Real-Only (1,511 daily rows, 2020-2024):
   Forecasts binary disease risk (`down_mildew`, `powdery_mildew`) within future window
   (t, t + horizon_days] using strictly causal environmental history [t - lookback + 1, t].
   Chronological block split: train=2020-2021, validation=2022, test=2023-2024 with embargo.
2. Lecce Multi-Sector Precision Irrigation IoT (5 zones, hourly real sensors):
   Forecasts continuous 24h soil moisture (`target_point_24h`, `target_mean_24h`) from causal
   W=24h/72h IoT + meteorological history with chronological block splits & 48h embargo gaps.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from src.data.config import PROJECT_ROOT
from src.data.weather_loader import TrainOnlyScaler

AGRIDATAVALUE_CSV = PROJECT_ROOT / "data/processed/sensors/agridatavalue_vine_real_only_cleaned.csv"
LECCE_DIR = PROJECT_ROOT / "data/raw/iot/mendeley_c837v6p8ph_lecce"

AGRI_ENV_COLS: Tuple[str, ...] = (
    "air_hum",
    "air_hum_min",
    "air_hum_max",
    "air_temp",
    "air_temp_min",
    "air_temp_max",
    "pluvm",
)

LECCE_FEATURE_COLS: Tuple[str, ...] = (
    "weather_temp",
    "weather_humidity",
    "weather_rain",
    "weather_pressure",
    "weather_wind_speed",
    "weather_radiation",
    "soil_temperature_0-7cm",
    "soil_temperature_7-18cm",
    "ec",
    "ph",
    "soil_moisture",
    "irrigation_duration_minutes",
    "water_vol_past_4h",
)


@dataclass
class TrackBSequenceBundle:
    x_seq_tr: np.ndarray
    x_tab_tr: np.ndarray
    y_tr: np.ndarray
    x_seq_va: np.ndarray
    x_tab_va: np.ndarray
    y_va: np.ndarray
    x_seq_te: np.ndarray
    x_tab_te: np.ndarray
    y_te: np.ndarray
    feature_names: List[str]
    seq_channel_names: List[str]
    split_dates: Dict[str, List[str]]
    seq_scaler: TrainOnlyScaler | None = None
    tab_scaler: TrainOnlyScaler | None = None


def load_agridatavalue_windows(
    base: Path = PROJECT_ROOT,
    target_col: str = "down_mildew",
    lookback_days: int = 14,
    horizon_days: int = 3,
    embargo_days: int = 14,
) -> TrackBSequenceBundle:
    """Build strictly causal sliding windows for real-only AgriDataValue grapevine disease risk."""
    if target_col not in ("down_mildew", "powdery_mildew"):
        raise ValueError(f"Unsupported AgriDataValue target: {target_col}")

    df = pd.read_csv(base / "data/processed/sensors/agridatavalue_vine_real_only_cleaned.csv")
    df["dt"] = pd.to_datetime(df["date_iso"])
    df = df.sort_values("dt").reset_index(drop=True)

    # Check consecutive days or compute gap indicators
    feats_raw = df[list(AGRI_ENV_COLS)].to_numpy(dtype=np.float32)
    targets_raw = df[target_col].to_numpy(dtype=np.int64)
    dts = df["dt"]

    seq_list: List[np.ndarray] = []
    tab_list: List[np.ndarray] = []
    y_list: List[int] = []
    split_list: List[str] = []
    origin_dates: List[str] = []

    tab_names: List[str] = []
    for w_name, w in [("3d", 3), ("7d", 7), ("14d", lookback_days)]:
        for c in AGRI_ENV_COLS:
            tab_names.extend([f"{w_name}_{c}_mean", f"{w_name}_{c}_max"])
    tab_names.extend(["doy_sin", "doy_cos"])

    for t in range(lookback_days - 1, len(df) - horizon_days):
        # Verify temporal contiguity across lookback+horizon so windows stay meaningful
        span_back = (dts.iloc[t] - dts.iloc[t - lookback_days + 1]).days
        span_fwd = (dts.iloc[t + horizon_days] - dts.iloc[t]).days
        if span_back > lookback_days + 2 or span_fwd > horizon_days + 2:
            continue

        yr = int(dts.iloc[t].year)
        t_date = dts.iloc[t]
        # Strict chronological boundaries with embargo buffer around Jan 1 boundaries
        if yr <= 2021:
            if t_date > pd.Timestamp("2021-12-31") - pd.Timedelta(days=embargo_days):
                continue
            sp = "train"
        elif yr == 2022:
            if t_date < pd.Timestamp("2022-01-01") + pd.Timedelta(days=embargo_days):
                continue
            if t_date > pd.Timestamp("2022-12-31") - pd.Timedelta(days=embargo_days):
                continue
            sp = "validation"
        else:
            if t_date < pd.Timestamp("2023-01-01") + pd.Timedelta(days=embargo_days):
                continue
            sp = "test"

        # Sequence window [t - lookback + 1, t] (strictly <= t)
        win = feats_raw[t - lookback_days + 1 : t + 1]
        # Add cyclical DOY channels per step
        win_dts = dts.iloc[t - lookback_days + 1 : t + 1].dt.day_of_year.to_numpy(dtype=np.float32)
        doy_s = np.sin(2.0 * np.pi * win_dts / 365.25)[:, None]
        doy_c = np.cos(2.0 * np.pi * win_dts / 365.25)[:, None]
        seq_step = np.concatenate([win, doy_s, doy_c], axis=1).astype(np.float32)

        tvec: List[float] = []
        for w in (3, 7, lookback_days):
            sub = win[-w:]
            tvec.extend(np.nanmean(sub, axis=0).tolist())
            tvec.extend(np.nanmax(sub, axis=0).tolist())
        tvec.extend([float(doy_s[-1, 0]), float(doy_c[-1, 0])])

        # Target: any positive outbreak day in (t, t + horizon_days]
        y_future = int(np.max(targets_raw[t + 1 : t + 1 + horizon_days]) > 0)

        seq_list.append(seq_step)
        tab_list.append(np.asarray(tvec, dtype=np.float32))
        y_list.append(y_future)
        split_list.append(sp)
        origin_dates.append(str(t_date.date()))

    x_seq = np.stack(seq_list, axis=0)
    x_tab = np.stack(tab_list, axis=0)
    y_arr = np.asarray(y_list, dtype=np.int64)
    sp_arr = np.asarray(split_list)

    tr_m = sp_arr == "train"
    va_m = sp_arr == "validation"
    te_m = sp_arr == "test"

    # Train-only scaling
    seq_scaler = TrainOnlyScaler.fit(x_seq[tr_m])
    tab_scaler = TrainOnlyScaler.fit(x_tab[tr_m])

    return TrackBSequenceBundle(
        x_seq_tr=seq_scaler.transform(x_seq[tr_m]),
        x_tab_tr=tab_scaler.transform(x_tab[tr_m]),
        y_tr=y_arr[tr_m],
        x_seq_va=seq_scaler.transform(x_seq[va_m]),
        x_tab_va=tab_scaler.transform(x_tab[va_m]),
        y_va=y_arr[va_m],
        x_seq_te=seq_scaler.transform(x_seq[te_m]),
        x_tab_te=tab_scaler.transform(x_tab[te_m]),
        y_te=y_arr[te_m],
        feature_names=tab_names,
        seq_channel_names=list(AGRI_ENV_COLS) + ["doy_sin", "doy_cos"],
        split_dates={
            "train": [origin_dates[i] for i in np.where(tr_m)[0]],
            "validation": [origin_dates[i] for i in np.where(va_m)[0]],
            "test": [origin_dates[i] for i in np.where(te_m)[0]],
        },
        seq_scaler=seq_scaler,
        tab_scaler=tab_scaler,
    )


def load_lecce_soil_windows(
    base: Path = PROJECT_ROOT,
    zone_ids: Tuple[int, ...] = (1, 2, 4, 5),
    target_col: str = "target_point_24h",
    lookback_hours: int = 24,
    embargo_rows: int = 48,
) -> TrackBSequenceBundle:
    """Build strictly chronological multi-sector Lecce real IoT soil-moisture forecast windows."""
    seq_tr, tab_tr, y_tr = [], [], []
    seq_va, tab_va, y_va = [], [], []
    seq_te, tab_te, y_te = [], [], []
    dates = {"train": [], "validation": [], "test": []}

    tab_names: List[str] = []
    for c in LECCE_FEATURE_COLS:
        tab_names.extend([f"{c}_last", f"{c}_mean24", f"{c}_delta24"])
    tab_names.extend(["zone_id_norm", "hour_sin", "hour_cos"])

    for zid in zone_ids:
        zpath = base / f"data/raw/iot/mendeley_c837v6p8ph_lecce/dataset_zone_{zid}_preprocessed.csv"
        df = pd.read_csv(zpath)
        df["ts_dt"] = pd.to_datetime(df["ts"])
        df = df.sort_values("ts_dt").reset_index(drop=True)

        # Clean finite targets & features
        raw_x = df[list(LECCE_FEATURE_COLS)].to_numpy(dtype=np.float32)
        raw_y = pd.to_numeric(df[target_col], errors="coerce").to_numpy(dtype=np.float32)
        hrs = df["hour"].to_numpy(dtype=np.float32)
        n = len(df)

        tr_end = int(0.70 * n)
        va_start = tr_end + embargo_rows
        va_end = int(0.85 * n)
        te_start = va_end + embargo_rows

        for t in range(lookback_hours - 1, n):
            if not np.isfinite(raw_y[t]):
                continue
            win = raw_x[t - lookback_hours + 1 : t + 1]
            if np.isnan(win).mean() > 0.25:
                continue
            # Local forward/median fill within past window only
            col_med = np.nanmedian(win, axis=0)
            col_med = np.where(np.isnan(col_med), 0.0, col_med)
            win = np.where(np.isnan(win), col_med[None, :], win)

            hr_w = hrs[t - lookback_hours + 1 : t + 1]
            hr_s = np.sin(2.0 * np.pi * hr_w / 24.0)[:, None]
            hr_c = np.cos(2.0 * np.pi * hr_w / 24.0)[:, None]
            z_ch = np.full((lookback_hours, 1), zid / 5.0, dtype=np.float32)
            seq_step = np.concatenate([win, hr_s, hr_c, z_ch], axis=1).astype(np.float32)

            tvec: List[float] = []
            for ci in range(len(LECCE_FEATURE_COLS)):
                col = win[:, ci]
                tvec.extend([float(col[-1]), float(np.mean(col)), float(col[-1] - col[0])])
            tvec.extend([float(zid / 5.0), float(hr_s[-1, 0]), float(hr_c[-1, 0])])
            tarr = np.asarray(tvec, dtype=np.float32)
            ts_str = str(df["ts_dt"].iloc[t])

            if t < tr_end - embargo_rows:
                seq_tr.append(seq_step); tab_tr.append(tarr); y_tr.append(float(raw_y[t])); dates["train"].append(ts_str)
            elif va_start + lookback_hours <= t < va_end - embargo_rows:
                seq_va.append(seq_step); tab_va.append(tarr); y_va.append(float(raw_y[t])); dates["validation"].append(ts_str)
            elif te_start + lookback_hours <= t < n:
                seq_te.append(seq_step); tab_te.append(tarr); y_te.append(float(raw_y[t])); dates["test"].append(ts_str)

    x_seq_tr = np.stack(seq_tr, axis=0)
    x_tab_tr = np.stack(tab_tr, axis=0)
    x_seq_va = np.stack(seq_va, axis=0)
    x_tab_va = np.stack(tab_va, axis=0)
    x_seq_te = np.stack(seq_te, axis=0)
    x_tab_te = np.stack(tab_te, axis=0)

    seq_scaler = TrainOnlyScaler.fit(x_seq_tr)
    tab_scaler = TrainOnlyScaler.fit(x_tab_tr)

    return TrackBSequenceBundle(
        x_seq_tr=seq_scaler.transform(x_seq_tr),
        x_tab_tr=tab_scaler.transform(x_tab_tr),
        y_tr=np.asarray(y_tr, dtype=np.float32),
        x_seq_va=seq_scaler.transform(x_seq_va),
        x_tab_va=tab_scaler.transform(x_tab_va),
        y_va=np.asarray(y_va, dtype=np.float32),
        x_seq_te=seq_scaler.transform(x_seq_te),
        x_tab_te=tab_scaler.transform(x_tab_te),
        y_te=np.asarray(y_te, dtype=np.float32),
        feature_names=tab_names,
        seq_channel_names=list(LECCE_FEATURE_COLS) + ["hour_sin", "hour_cos", "zone_id_norm"],
        split_dates=dates,
        seq_scaler=seq_scaler,
        tab_scaler=tab_scaler,
    )
