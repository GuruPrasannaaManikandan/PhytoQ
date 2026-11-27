"""
Longitudinal Sequence & Pre-Symptomatic Feasibility Statistics Script
Project: Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction

Computes exact measured statistics from ETH 739194 (data_leaf.rds, data_lesions.rds)
and downloaded multimodal datasets without synthetic generation or label fabrication.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadr


def analyze_eth_longitudinal(base: Path) -> dict:
    res_path = base / "data/raw/longitudinal/eth_739194/processed/res/dataset_2023"
    meta_path = base / "data/raw/metadata/eth_739194"

    leaf = pyreadr.read_r(str(res_path / "data_leaf.rds"))[None]
    lesions = pyreadr.read_r(str(res_path / "data_lesions.rds"))[None]
    exp = pd.read_csv(meta_path / "experimental_design.csv")
    weather = pd.read_csv(meta_path / "weather_covariates.csv")
    weather["timestamp"] = pd.to_datetime(weather["timestamp"], format="mixed")

    leaf["timestamp"] = pd.to_datetime(leaf["timestamp"])
    leaf["year"] = leaf["timestamp"].dt.year
    leaf = leaf.sort_values(["leaf_UID", "timestamp"]).merge(
        exp[["plot_UID", "trt", "genotype_name"]], on="plot_UID", how="left"
    )

    seq_rows = []
    intervals_h = []
    for uid, sub in leaf.groupby("leaf_UID"):
        n_obs = len(sub)
        dur_days = (sub["timestamp"].max() - sub["timestamp"].min()).total_seconds() / 86400.0
        diffs = sub["timestamp"].diff().dt.total_seconds().dropna() / 3600.0
        intervals_h.extend(diffs.tolist())

        t0 = sub.iloc[0]
        # Symptom definitions (measured mask outputs, NOT ground-truth molecular infection)
        has_les = sub["n_lesion"] > 0
        has_any_sym = (sub["n_lesion"] > 0) | (sub["n_rust"] > 0) | (sub["n_pycn"] > 0)
        has_placl_1pct = sub["placl"] >= 0.01

        pre_les_frames = int((~has_les).sum()) if has_les.any() else n_obs
        if has_les.any():
            first_les_ts = sub.loc[has_les, "timestamp"].iloc[0]
            pre_les_frames = int((sub["timestamp"] < first_les_ts).sum())
            pre_les_days = (first_les_ts - t0["timestamp"]).total_seconds() / 86400.0
        else:
            first_les_ts = pd.NaT
            pre_les_days = dur_days

        if has_any_sym.any():
            first_sym_ts = sub.loc[has_any_sym, "timestamp"].iloc[0]
            pre_sym_frames = int((sub["timestamp"] < first_sym_ts).sum())
        else:
            pre_sym_frames = n_obs

        seq_rows.append({
            "leaf_UID": uid,
            "plot_UID": t0["plot_UID"],
            "year": int(t0["year"]),
            "trt": t0["trt"],
            "genotype": t0["genotype_name"],
            "n_obs": n_obs,
            "dur_days": dur_days,
            "start_ts": t0["timestamp"],
            "end_ts": sub["timestamp"].max(),
            "starts_zero_lesion": bool(t0["n_lesion"] == 0),
            "starts_zero_all_sym": bool(t0["n_lesion"] == 0 and t0["n_rust"] == 0 and t0["n_pycn"] == 0),
            "ever_lesion": bool(has_les.any()),
            "ever_any_sym": bool(has_any_sym.any()),
            "ever_placl_1pct": bool(has_placl_1pct.any()),
            "pre_les_frames": pre_les_frames,
            "pre_sym_frames": pre_sym_frames,
            "pre_les_days": pre_les_days,
            "max_lesion": int(sub["n_lesion"].max()),
            "max_rust": int(sub["n_rust"].max()),
            "max_pycn": int(sub["n_pycn"].max()),
            "max_placl": float(sub["placl"].max()),
            "max_damaged_f": float(sub["la_damaged_f"].max()),
        })

    sdf = pd.DataFrame(seq_rows)
    out_meta = base / "data/processed/metadata"
    sdf.to_csv(out_meta / "eth_739194_sequence_summary.csv", index=False)

    # Check weather coverage per sequence (7-day and 14-day lookback before start_ts)
    w_min, w_max = weather["timestamp"].min(), weather["timestamp"].max()
    cov_7d = int((sdf["start_ts"] - pd.Timedelta(days=7) >= w_min).sum())
    cov_14d = int((sdf["start_ts"] - pd.Timedelta(days=14) >= w_min).sum())

    # Check if weather has any gaps during sequence windows
    intervals_arr = np.array(intervals_h)

    summary = {
        "leaf_observations_total": int(len(leaf)),
        "lesion_observations_total": int(len(lesions)),
        "unique_lesions_tracked": int(lesions["lesion_UID"].nunique()),
        "unique_sequences_leaf_UID": int(len(sdf)),
        "unique_plots_plot_UID": int(sdf["plot_UID"].nunique()),
        "sequences_by_year": {str(k): int(v) for k, v in sdf["year"].value_counts().items()},
        "sequences_by_treatment": {str(k): int(v) for k, v in sdf["trt"].value_counts().items()},
        "obs_per_sequence": {
            "mean": round(float(sdf["n_obs"].mean()), 2),
            "std": round(float(sdf["n_obs"].std()), 2),
            "median": float(sdf["n_obs"].median()),
            "min": int(sdf["n_obs"].min()),
            "max": int(sdf["n_obs"].max()),
        },
        "sequence_duration_days": {
            "mean": round(float(sdf["dur_days"].mean()), 2),
            "std": round(float(sdf["dur_days"].std()), 2),
            "median": round(float(sdf["dur_days"].median()), 2),
            "min": round(float(sdf["dur_days"].min()), 2),
            "max": round(float(sdf["dur_days"].max()), 2),
        },
        "inter_frame_interval_hours": {
            "mean": round(float(intervals_arr.mean()), 2),
            "std": round(float(intervals_arr.std()), 2),
            "median": round(float(np.median(intervals_arr)), 2),
            "p95": round(float(np.percentile(intervals_arr, 95)), 2),
        },
        "pre_symptomatic_indicators": {
            "starts_zero_lesion": int(sdf["starts_zero_lesion"].sum()),
            "starts_zero_all_sym_lesion_rust_pycn": int(sdf["starts_zero_all_sym"].sum()),
            "starts_zero_lesion_and_develops_lesion": int((sdf["starts_zero_lesion"] & sdf["ever_lesion"]).sum()),
            "starts_zero_all_and_develops_any_sym": int((sdf["starts_zero_all_sym"] & sdf["ever_any_sym"]).sum()),
            "pre_lesion_ge_3_frames_and_develops": int((sdf["starts_zero_lesion"] & sdf["ever_lesion"] & (sdf["pre_les_frames"] >= 3)).sum()),
            "pre_lesion_ge_5_frames_and_develops": int((sdf["starts_zero_lesion"] & sdf["ever_lesion"] & (sdf["pre_les_frames"] >= 5)).sum()),
            "pre_sym_all_ge_3_frames_and_develops": int((sdf["starts_zero_all_sym"] & sdf["ever_any_sym"] & (sdf["pre_sym_frames"] >= 3)).sum()),
            "remains_zero_lesion_throughout": int((~sdf["ever_lesion"]).sum()),
            "remains_zero_all_sym_throughout": int((~sdf["ever_any_sym"]).sum()),
            "remains_placl_lt_1pct_throughout": int((~sdf["ever_placl_1pct"]).sum()),
        },
        "weather_lookback_coverage": {
            "onsite_weather_min": str(w_min),
            "onsite_weather_max": str(w_max),
            "sequences_with_full_7d_pre_history": cov_7d,
            "sequences_with_full_14d_pre_history": cov_14d,
        },
    }
    return summary


def main():
    base = Path(__file__).resolve().parent.parent
    stats = {"eth_739194_longitudinal": analyze_eth_longitudinal(base)}
    out_p = base / "data/processed/metadata/dataset_statistics_summary.json"
    out_p.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
