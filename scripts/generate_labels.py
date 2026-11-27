"""
Future Visible Lesion Emergence Labeling Script (Work 02)
Project: Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Risk Forecasting

Generates separate binary horizon labels H3, H5, H7 with strict censoring handling:
  - Positive (1): first visible lesion occurs strictly within (t0, t0 + k days]
  - Negative (0): either first visible lesion occurs at > t0 + k days, OR no lesion occurs
    and the leaf was observed up to >= t0 + k days
  - Censored (NaN): no lesion was observed and sequence ends before t0 + k days
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def assign_horizon_label(has_les: bool, dt_les: float, dt_end: float, horizon_days: float) -> tuple[float, str]:
    if has_les:
        if dt_les <= 0:
            raise ValueError(f"Non-positive dt_les={dt_les} encountered in pre-lesion sample!")
        if dt_les <= horizon_days:
            return 1.0, "observed_positive"
        return 0.0, "observed_negative_future_lesion_after_horizon"
    else:
        if dt_end >= horizon_days:
            return 0.0, "observed_negative_no_lesion_full_followup"
        return np.nan, "censored_insufficient_followup"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args()

    base = args.project_dir
    df = pd.read_csv(base / "data/processed/metadata/samples_weather.csv")

    for k in [3, 5, 7]:
        labels = []
        statuses = []
        for _, r in df.iterrows():
            has_les = bool(r["has_future_lesion"])
            dt_les = float(r["days_until_first_lesion"]) if pd.notna(r["days_until_first_lesion"]) and str(r["days_until_first_lesion"]).strip() != "" else np.nan
            dt_end = float(r["days_until_seq_end"])
            lbl, st = assign_horizon_label(has_les, dt_les, dt_end, float(k))
            labels.append(lbl)
            statuses.append(st)
        # Store as nullable Int64 so NaN stays cleanly empty in CSV while valid labels are 0/1 ints
        df[f"label_H{k}"] = pd.Series(labels, dtype="Int64")
        df[f"censor_status_H{k}"] = statuses

    df.to_csv(base / "data/processed/metadata/samples_labeled.csv", index=False)

    for k in [3, 5, 7]:
        vc = df[f"label_H{k}"].value_counts(dropna=False).to_dict()
        cs = df[f"censor_status_H{k}"].value_counts().to_dict()
        print(f"H{k} distribution: {vc} | status: {cs}")


if __name__ == "__main__":
    main()
