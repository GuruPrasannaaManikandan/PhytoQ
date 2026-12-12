"""recovery_v2 weather features: same sources, causal window and summaries as the historical pipeline
(scripts/align_weather.py + src/data/weather_loader.py), computed in memory for any sample table.
All plots share one weather record per hour (single on-site ETH logger + MeteoSwiss KLO): weather varies only by time.
"""
from __future__ import annotations
import importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
from src.data.weather_loader import WEATHER_CORE_VARS, extract_weather_summary_features

ROOT = Path(__file__).resolve().parents[2]


def _sources():
    spec = importlib.util.spec_from_file_location("align_weather", ROOT / "scripts/align_weather.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m.load_weather_sources(ROOT)


def weather_summary(t0_local: pd.Series, hours: int = 336) -> tuple[np.ndarray, list[str]]:
    w = _sources()
    rows, names = [], None
    for t0 in pd.to_datetime(t0_local):
        t0_utc = t0 - pd.Timedelta(hours=1)  # same convention as scripts/construct_samples.py L75
        end = t0_utc.floor("h") - pd.Timedelta(hours=1)
        win = w.loc[end - pd.Timedelta(hours=hours - 1):end, list(WEATHER_CORE_VARS)].to_numpy(np.float32)
        v, names = extract_weather_summary_features(win)
        rows.append(v)
    return np.stack(rows), names
