"""recovery_v2 cohort and labels.

Unit: a lesion-free imaging time t0 of a leaf that was lesion-free at its first image (the at-risk cohort).
Event: first image with segmenter n_lesion > 0, known only within (L, R] = (last lesion-free image, first lesion image].
Binary readout (same rule as v1/historical): Y=1 if R in (t0, t0+k]; Y=0 if the leaf is still lesion-free at an
image at or after t0+k (or R > t0+k); otherwise NaN (censored).
Label meaning: 0 = no segmenter-detected lesion by t0+k. It does NOT mean healthy, uninfected or pathogen-free.
"""
from __future__ import annotations
import numpy as np
import pandas as pd

HORIZONS = (3, 5, 7)


def binary_label(dt_R: float, dt_end: float, k: float) -> float:
    if not np.isnan(dt_R):
        return 1.0 if dt_R <= k else 0.0
    return 0.0 if dt_end >= k else np.nan


def interval_status(dt_L: float, dt_R: float, k: float) -> str:
    """Is the k-day label determined regardless of where in (L, R] the true onset lies?"""
    if np.isnan(dt_R):
        return "no_event"
    if dt_R <= k:
        return "certain_pos"
    if dt_L >= k:
        return "certain_neg"
    return "ambiguous"  # L < t0+k < R: true onset may fall either side of the horizon


def build_samples(obs: pd.DataFrame, event_col: str = "n_lesion") -> pd.DataFrame:
    o = obs.copy()
    o["ts"] = pd.to_datetime(o["timestamp"])
    o = o.sort_values(["leaf_UID", "ts"]).reset_index(drop=True)
    o["is_event"] = o[event_col] > 0
    rows = []
    for leaf, d in o.groupby("leaf_UID", sort=False):
        if d.is_event.iloc[0]:
            continue  # not at risk for first onset
        ev = d.is_event.to_numpy()
        t = d.ts.reset_index(drop=True)
        R = t[int(np.argmax(ev))] if ev.any() else pd.NaT
        L = t[int(np.argmax(ev)) - 1] if ev.any() else pd.NaT
        end = t.iloc[-1]
        pre = d[~d.is_event.cummax()]  # strictly before first event
        for j, (_, r) in enumerate(pre.iterrows()):
            t0 = r.ts
            day = lambda x: (x - t0).total_seconds() / 86400 if pd.notna(x) else np.nan
            rec = dict(leaf_UID=leaf, plot_UID=r.plot_UID, year=int(r.year), trt=r.trt, genotype_name=r.genotype_name,
                       t0=t0, doy=t0.dayofyear, hour=t0.hour + t0.minute / 60, file_id=r.file_id,
                       origin_index=j, n_pre_lesion_obs=len(pre),
                       dt_L=day(L), dt_R=day(R), dt_end=day(end), event=bool(ev.any()))
            for k in HORIZONS:
                rec[f"label_H{k}"] = binary_label(rec["dt_R"], rec["dt_end"], k)
                rec[f"interval_H{k}"] = interval_status(rec["dt_L"], rec["dt_R"], k)
            rows.append(rec)
    s = pd.DataFrame(rows)
    s["sample_id"] = s.leaf_UID + "_" + s.t0.dt.strftime("%Y%m%dT%H%M%S")
    return s
