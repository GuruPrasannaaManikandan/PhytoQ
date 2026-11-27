"""
Phase 2 Dataset Statistics Generator (Work 02)
Project: Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Risk Forecasting

Produces:
  - data/processed/statistics/class_distribution.csv
  - data/processed/statistics/sequence_distribution.csv
  - data/processed/statistics/weather_statistics.csv
  - data/processed/statistics/horizon_statistics.csv
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args()

    base = args.project_dir
    stat_dir = base / "data/processed/statistics"
    stat_dir.mkdir(parents=True, exist_ok=True)

    samples = pd.read_csv(
        base / "data/processed/metadata/samples.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    seq_meta = pd.read_csv(base / "data/processed/metadata/sequence_metadata.csv")
    sel_seq = seq_meta[seq_meta["selected"]].copy()
    align_df = pd.read_csv(base / "data/processed/metadata/weather_alignment.csv")

    # 1. Class distribution across splits and horizons
    cls_rows = []
    for sp in ["ALL", "train", "validation", "test"]:
        sub = samples if sp == "ALL" else samples[samples["split"] == sp]
        for k in [3, 5, 7]:
            col = f"label_H{k}"
            pos = int((sub[col] == 1).sum())
            neg = int((sub[col] == 0).sum())
            cens = int(sub[col].isna().sum())
            valid = pos + neg
            cls_rows.append({
                "split": sp,
                "horizon": f"H{k}",
                "positive": pos,
                "negative": neg,
                "censored": cens,
                "total_valid": valid,
                "positive_rate_pct": round(pos / max(valid, 1) * 100.0, 2),
            })
    pd.DataFrame(cls_rows).to_csv(stat_dir / "class_distribution.csv", index=False)

    # 2. Sequence distribution by year, treatment, genotype
    seq_rows = []
    for grp_col in ["year", "trt", "genotype_name"]:
        for val, sub in sel_seq.groupby(grp_col):
            s_samp = samples[samples["leaf_UID"].isin(sub["leaf_UID"])]
            seq_rows.append({
                "group_by": grp_col,
                "group_value": str(val),
                "n_sequences": int(len(sub)),
                "n_plots": int(sub["plot_UID"].nunique()),
                "n_pre_lesion_samples": int(len(s_samp)),
                "mean_n_obs": round(float(sub["n_obs"].mean()), 2),
                "mean_n_pre_lesion": round(float(sub["n_pre_lesion_obs"].mean()), 2),
                "mean_duration_days": round(float(sub["duration_days"].mean()), 2),
            })
    pd.DataFrame(seq_rows).to_csv(stat_dir / "sequence_distribution.csv", index=False)

    # 3. Weather statistics across aligned 14d windows
    w_samples = []
    for rel14 in samples["weather_14d_path"]:
        w_samples.append(pd.read_csv(base / rel14))
    w_all = pd.concat(w_samples, ignore_index=True)
    w_cols = [c for c in ["eth_temp_c", "eth_rh_pct", "klo_temp_c", "klo_rh_pct", "klo_dewpt_c", "klo_precip_mm", "klo_solar_wm2", "klo_pressure_hpa", "klo_wind_ms"] if c in w_all.columns]
    w_rows = []
    for c in w_cols:
        s = pd.to_numeric(w_all[c], errors="coerce")
        w_rows.append({
            "variable": c,
            "total_window_rows": int(len(s)),
            "missing_count": int(s.isna().sum()),
            "missing_pct": round(float(s.isna().mean() * 100.0), 4),
            "mean": round(float(s.mean()), 4),
            "std": round(float(s.std()), 4),
            "min": round(float(s.min()), 4),
            "p25": round(float(s.quantile(0.25)), 4),
            "median": round(float(s.median()), 4),
            "p75": round(float(s.quantile(0.75)), 4),
            "max": round(float(s.max()), 4),
        })
    pd.DataFrame(w_rows).to_csv(stat_dir / "weather_statistics.csv", index=False)

    # 4. Horizon & time-until-lesion statistics
    dt_les = pd.to_numeric(samples["days_until_first_lesion"], errors="coerce").dropna()
    h_rows = [
        {"metric": "days_until_first_lesion_count", "value": int(len(dt_les))},
        {"metric": "days_until_first_lesion_mean", "value": round(float(dt_les.mean()), 4)},
        {"metric": "days_until_first_lesion_std", "value": round(float(dt_les.std()), 4)},
        {"metric": "days_until_first_lesion_min", "value": round(float(dt_les.min()), 4)},
        {"metric": "days_until_first_lesion_median", "value": round(float(dt_les.median()), 4)},
        {"metric": "days_until_first_lesion_p75", "value": round(float(dt_les.quantile(0.75)), 4)},
        {"metric": "days_until_first_lesion_max", "value": round(float(dt_les.max()), 4)},
        {"metric": "weather_alignment_valid_7d_14d_count", "value": int(align_df["weather_valid"].sum())},
        {"metric": "weather_alignment_success_pct", "value": round(float(align_df["weather_valid"].mean() * 100.0), 2)},
    ]
    pd.DataFrame(h_rows).to_csv(stat_dir / "horizon_statistics.csv", index=False)
    print("Generated all 4 statistics CSVs in", stat_dir)


if __name__ == "__main__":
    main()
