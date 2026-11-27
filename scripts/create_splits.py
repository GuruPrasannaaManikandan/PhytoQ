"""
Plot-Level Grouped Stratified Splitting Script (Work 02)
Project: Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Risk Forecasting

Enforces strict plot_UID grouping (zero plot or leaf overlap across train/validation/test)
while optimizing sample counts (~70/15/15) and H3/H5/H7 + year stratification.
Also evaluates a secondary year-based generalization split (2023 vs 2024).
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd


def assign_grouped_splits(df: pd.DataFrame, seed: int = 42) -> tuple[pd.DataFrame, dict]:
    plot_stats = []
    for pid, sub in df.groupby("plot_UID"):
        plot_stats.append({
            "plot_UID": pid,
            "n_samples": len(sub),
            "n_leaves": sub["leaf_UID"].nunique(),
            "year": int(sub["year"].mode().iloc[0]),
            "h3_pos": int((sub["label_H3"] == 1).sum()),
            "h3_valid": int(sub["label_H3"].notna().sum()),
            "h5_pos": int((sub["label_H5"] == 1).sum()),
            "h5_valid": int(sub["label_H5"].notna().sum()),
            "h7_pos": int((sub["label_H7"] == 1).sum()),
            "h7_valid": int(sub["label_H7"].notna().sum()),
        })
    p_df = pd.DataFrame(plot_stats)

    total_n = len(df)
    target_n = {"train": 0.70 * total_n, "validation": 0.15 * total_n, "test": 0.15 * total_n}
    target_fracs = {"train": 0.70, "validation": 0.15, "test": 0.15}
    global_h3 = df["label_H3"].mean()
    global_h5 = df["label_H5"].mean()
    global_h7 = df["label_H7"].mean()
    global_y24 = (df["year"] == 2024).mean()

    rng = np.random.default_rng(seed)
    best_score = float("inf")
    best_assign = None

    plots_idx = np.arange(len(p_df))
    for _ in range(5000):
        perm = rng.permutation(plots_idx)
        assign = {}
        counts = {"train": 0, "validation": 0, "test": 0}
        h3p = {"train": 0, "validation": 0, "test": 0}
        h3v = {"train": 0, "validation": 0, "test": 0}
        y24 = {"train": 0, "validation": 0, "test": 0}

        for i in perm:
            row = p_df.iloc[i]
            # Assign to split with highest normalized remaining capacity, modulated by H3 & year balance
            best_sp = None
            best_cost = float("inf")
            for sp in ["train", "validation", "test"]:
                new_n = counts[sp] + row["n_samples"]
                # Normalized fill ratio (1.0 = exact target reached, >1.0 = overfilled)
                fill_after = new_n / target_n[sp]
                overfill_pen = max(0.0, fill_after - 1.0) * 5.0
                new_h3 = (h3p[sp] + row["h3_pos"]) / max(h3v[sp] + row["h3_valid"], 1)
                h3_err = abs(new_h3 - global_h3)
                new_y24 = (y24[sp] + (row["n_samples"] if row["year"] == 2024 else 0)) / max(new_n, 1)
                y_err = abs(new_y24 - global_y24)
                cost = fill_after + overfill_pen + 1.2 * h3_err + 0.8 * y_err
                if cost < best_cost:
                    best_cost = cost
                    best_sp = sp
            assign[row["plot_UID"]] = best_sp
            counts[best_sp] += row["n_samples"]
            h3p[best_sp] += row["h3_pos"]
            h3v[best_sp] += row["h3_valid"]
            if row["year"] == 2024:
                y24[best_sp] += row["n_samples"]

        split_col = p_df["plot_UID"].map(assign)
        score = 0.0
        for sp in ["train", "validation", "test"]:
            sub_p = p_df[split_col == sp]
            n_sp = sub_p["n_samples"].sum()
            if n_sp == 0 or (sub_p["year"] == 2023).sum() == 0 or (sub_p["year"] == 2024).sum() == 0:
                score += 100.0
            score += 8.0 * abs((n_sp / total_n) - target_fracs[sp])
            score += 2.0 * abs((sub_p["h3_pos"].sum() / max(sub_p["h3_valid"].sum(), 1)) - global_h3)
            score += 1.5 * abs((sub_p["h5_pos"].sum() / max(sub_p["h5_valid"].sum(), 1)) - global_h5)
            score += 1.5 * abs((sub_p["h7_pos"].sum() / max(sub_p["h7_valid"].sum(), 1)) - global_h7)
            score += 1.0 * abs((sub_p[sub_p["year"] == 2024]["n_samples"].sum() / max(n_sp, 1)) - global_y24)

        if score < best_score:
            best_score = score
            best_assign = assign

    out_df = df.copy()
    out_df["split"] = out_df["plot_UID"].map(best_assign)

    summary = {}
    for sp in ["train", "validation", "test"]:
        sub = out_df[out_df["split"] == sp]
        summary[sp] = {
            "samples": int(len(sub)),
            "sample_pct": round(len(sub) / total_n * 100.0, 2),
            "plots": int(sub["plot_UID"].nunique()),
            "leaves": int(sub["leaf_UID"].nunique()),
            "years": {str(k): int(v) for k, v in sub["year"].value_counts().items()},
            "H3_pos": int((sub["label_H3"] == 1).sum()),
            "H3_neg": int((sub["label_H3"] == 0).sum()),
            "H3_cens": int(sub["label_H3"].isna().sum()),
            "H5_pos": int((sub["label_H5"] == 1).sum()),
            "H5_neg": int((sub["label_H5"] == 0).sum()),
            "H5_cens": int(sub["label_H5"].isna().sum()),
            "H7_pos": int((sub["label_H7"] == 1).sum()),
            "H7_neg": int((sub["label_H7"] == 0).sum()),
            "H7_cens": int(sub["label_H7"].isna().sum()),
        }
    return out_df, summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args()

    base = args.project_dir
    df = pd.read_csv(base / "data/processed/metadata/samples_images.csv", dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"})
    out_df, summary = assign_grouped_splits(df, seed=42)

    front_cols = [
        "sample_id", "leaf_UID", "plot_UID", "year", "t0", "first_lesion_timestamp",
        "days_until_first_lesion", "image_path", "mask_path",
        "label_H3", "label_H5", "label_H7",
        "weather_7d_path", "weather_14d_path", "split", "eligibility_status",
    ]
    other_cols = [c for c in out_df.columns if c not in front_cols]
    out_df = out_df[front_cols + other_cols]

    out_df.to_csv(base / "data/processed/metadata/samples.csv", index=False)

    splits_dir = base / "data/processed/splits"
    splits_dir.mkdir(parents=True, exist_ok=True)
    for sp in ["train", "validation", "test"]:
        out_df[out_df["split"] == sp].to_csv(splits_dir / f"{sp}.csv", index=False)

    y23 = out_df[out_df["year"] == 2023]
    y24 = out_df[out_df["year"] == 2024]
    year_summary = {
        "train_2023": {"samples": int(len(y23)), "plots": int(y23["plot_UID"].nunique()), "leaves": int(y23["leaf_UID"].nunique()), "H3_pos": int((y23["label_H3"]==1).sum()), "H3_neg": int((y23["label_H3"]==0).sum())},
        "test_2024": {"samples": int(len(y24)), "plots": int(y24["plot_UID"].nunique()), "leaves": int(y24["leaf_UID"].nunique()), "H3_pos": int((y24["label_H3"]==1).sum()), "H3_neg": int((y24["label_H3"]==0).sum())},
        "plot_overlap_2023_vs_2024": int(len(set(y23["plot_UID"]) & set(y24["plot_UID"]))),
    }

    (splits_dir / "split_summary.json").write_text(json.dumps({"primary_plot_grouped": summary, "year_generalization": year_summary}, indent=2), encoding="utf-8")
    print("Primary Plot-Grouped Split Summary:")
    print(json.dumps(summary, indent=2))
    print("Year-Based Split Summary:")
    print(json.dumps(year_summary, indent=2))


if __name__ == "__main__":
    main()
