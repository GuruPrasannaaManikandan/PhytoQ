"""
Real-Data Visualization Script (Work 02)
Project: Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Risk Forecasting

Generates 7 publication-grade figures strictly from observed data:
  1. disease_emergence_timeline.png
  2. days_until_lesion_dist.png
  3. sequence_length_dist.png
  4. class_distributions.png
  5. weather_distributions.png
  6. sample_rgb_masks_qc.png
  7. sample_14d_weather_sequences.png
"""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args()

    base = args.project_dir
    fig_dir = base / "data/processed/statistics/figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    samples = pd.read_csv(
        base / "data/processed/metadata/samples.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    seq_meta = pd.read_csv(base / "data/processed/metadata/sequence_metadata.csv")
    sel_seq = seq_meta[seq_meta["selected"]].copy()
    cls_dist = pd.read_csv(base / "data/processed/statistics/class_distribution.csv")

    # 1. Disease emergence timeline (sample trajectories across relative days)
    fig, ax = plt.subplots(figsize=(10, 5.5))
    picks_seq = sel_seq[sel_seq["has_future_lesion"]].sort_values("n_pre_lesion_obs", ascending=False).head(25)
    for idx, (_, sr) in enumerate(picks_seq.iterrows()):
        uid = sr["leaf_UID"]
        sub = samples[samples["leaf_UID"] == uid].sort_values("t0")
        t_start = pd.to_datetime(sr["start_timestamp"])
        t_les = pd.to_datetime(sr["first_lesion_timestamp"])
        t_end = pd.to_datetime(sr["end_timestamp"])
        pre_days = [(pd.to_datetime(t) - t_start).total_seconds() / 86400.0 for t in sub["t0"]]
        les_day = (t_les - t_start).total_seconds() / 86400.0
        end_day = (t_end - t_start).total_seconds() / 86400.0
        ax.plot([0, end_day], [idx, idx], color="#cccccc", lw=1.2, zorder=1)
        ax.scatter(pre_days, [idx] * len(pre_days), color="#2ca02c", s=22, zorder=2, label="Pre-lesion origin (t0)" if idx == 0 else "")
        ax.scatter([les_day], [idx], color="#d62728", marker="X", s=45, zorder=3, label="First detected lesion" if idx == 0 else "")
    ax.set_yticks(range(len(picks_seq)))
    ax.set_yticklabels(picks_seq["leaf_UID"], fontsize=7)
    ax.set_xlabel("Days Since First Sequence Observation")
    ax.set_title("Disease Emergence Timeline (Top 25 Selected Sequences)")
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(fig_dir / "disease_emergence_timeline.png", dpi=150)
    plt.close(fig)

    # 2. Distribution of days until first visible lesion
    dt_les = pd.to_numeric(samples["days_until_first_lesion"], errors="coerce").dropna()
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.hist(dt_les, bins=24, color="#1f77b4", edgecolor="white", alpha=0.88)
    for k, col in [(3, "#d62728"), (5, "#ff7f0e"), (7, "#9467bd")]:
        ax.axvline(k, color=col, linestyle="--", lw=1.8, label=f"H{k} cutoff ({k}d)")
    ax.set_xlabel("Days Until First Visible Lesion (first_lesion_timestamp - t0)")
    ax.set_ylabel("Number of Pre-Lesion Prediction Origins")
    ax.set_title(f"Distribution of Time Until First Visible Lesion (N={len(dt_les)} origins)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / "days_until_lesion_dist.png", dpi=150)
    plt.close(fig)

    # 3. Distribution of eligible sequence lengths
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    axes[0].hist(sel_seq["n_obs"], bins=range(1, 20), color="#2ca02c", edgecolor="white", align="left")
    axes[0].set_title("Total Observations per Selected Sequence")
    axes[0].set_xlabel("Observations (n_obs)")
    axes[0].set_ylabel("Sequences")
    axes[1].hist(sel_seq["n_pre_lesion_obs"], bins=range(1, 18), color="#17becf", edgecolor="white", align="left")
    axes[1].set_title("Pre-Lesion Observations per Selected Sequence")
    axes[1].set_xlabel("Pre-Lesion Observations (n_pre)")
    axes[1].set_ylabel("Sequences")
    fig.tight_layout()
    fig.savefig(fig_dir / "sequence_length_dist.png", dpi=150)
    plt.close(fig)

    # 4. H3 / H5 / H7 class distributions across splits
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), sharey=True)
    splits_order = ["train", "validation", "test"]
    for idx, h in enumerate(["H3", "H5", "H7"]):
        sub = cls_dist[(cls_dist["horizon"] == h) & (cls_dist["split"].isin(splits_order))].set_index("split").loc[splits_order]
        x = np.arange(len(splits_order))
        axes[idx].bar(x - 0.2, sub["positive"], width=0.25, label="Positive (1)", color="#d62728")
        axes[idx].bar(x + 0.05, sub["negative"], width=0.25, label="Negative (0)", color="#2ca02c")
        axes[idx].bar(x + 0.30, sub["censored"], width=0.20, label="Censored", color="#7f7f7f")
        axes[idx].set_xticks(x)
        axes[idx].set_xticklabels(splits_order)
        axes[idx].set_title(f"{h} Class Distribution")
        if idx == 0:
            axes[idx].set_ylabel("Sample Count")
        axes[idx].legend(fontsize=8)
    fig.suptitle("Horizon Class Distributions by Plot-Grouped Split", fontweight="bold")
    fig.tight_layout()
    fig.savefig(fig_dir / "class_distributions.png", dpi=150)
    plt.close(fig)

    # 5. Weather feature distributions (ETH on-site temp & RH across 14d windows)
    w_list = [pd.read_csv(base / p, usecols=["eth_temp_c", "eth_rh_pct", "klo_precip_mm", "klo_solar_wm2"]) for p in samples["weather_14d_path"].iloc[::3]]
    w_cat = pd.concat(w_list, ignore_index=True)
    fig, axes = plt.subplots(2, 2, figsize=(11, 7))
    axes[0, 0].hist(w_cat["eth_temp_c"].dropna(), bins=35, color="#ff7f0e", edgecolor="white")
    axes[0, 0].set_title("ETH On-Site Canopy Temperature (°C)")
    axes[0, 1].hist(w_cat["eth_rh_pct"].dropna(), bins=35, color="#1f77b4", edgecolor="white")
    axes[0, 1].set_title("ETH On-Site Relative Humidity (%)")
    axes[1, 0].hist(w_cat["klo_solar_wm2"].dropna(), bins=35, color="#bcbd22", edgecolor="white")
    axes[1, 0].set_title("MeteoSwiss KLO Global Solar Radiation (W/m²)")
    axes[1, 1].hist(w_cat["klo_precip_mm"][w_cat["klo_precip_mm"] > 0].dropna(), bins=30, color="#17becf", edgecolor="white")
    axes[1, 1].set_title("MeteoSwiss KLO Non-Zero Hourly Precipitation (mm)")
    fig.tight_layout()
    fig.savefig(fig_dir / "weather_distributions.png", dpi=150)
    plt.close(fig)

    # 6. Example RGB observations with corresponding masks (real pre-lesion samples)
    picks_img = pd.concat([
        samples[samples["label_H3"] == 1].head(2),
        samples[samples["label_H3"] == 0].head(2),
    ])
    fig, axes = plt.subplots(len(picks_img), 2, figsize=(12, 2.3 * len(picks_img)))
    for i, (_, r) in enumerate(picks_img.iterrows()):
        im = Image.open(base / r["image_path"]).convert("RGB")
        mk = Image.open(base / r["mask_path"])
        im.thumbnail((720, 220))
        mk.thumbnail((720, 220))
        axes[i, 0].imshow(im)
        axes[i, 0].set_title(f"{r['sample_id']} | split={r['split']} | H3={r['label_H3']}, H5={r['label_H5']}, H7={r['label_H7']}", fontsize=8)
        axes[i, 1].imshow(mk, cmap="viridis", vmin=0, vmax=255)
        axes[i, 1].set_title(f"Mask (dt_les={r['days_until_first_lesion']}d, n_rust={r['n_rust_at_t0']}, n_pycn={r['n_pycn_at_t0']})", fontsize=8)
        axes[i, 0].axis("off"); axes[i, 1].axis("off")
    fig.suptitle("Example Pre-Lesion Processed RGB Leaves and Masks", fontweight="bold")
    fig.tight_layout()
    fig.savefig(fig_dir / "sample_rgb_masks_qc.png", dpi=150)
    plt.close(fig)

    # 7. Example 14-day weather sequences (2023 vs 2024)
    p23 = samples[samples["year"] == 2023].iloc[0]
    p24 = samples[samples["year"] == 2024].iloc[0]
    fig, axes = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
    for ax, r, title in [(axes[0], p23, f"2023 Sample: {p23['sample_id']}"), (axes[1], p24, f"2024 Sample: {p24['sample_id']}")]:
        w14 = pd.read_csv(base / r["weather_14d_path"])
        ax2 = ax.twinx()
        ax.plot(w14["hours_before_t0"], w14["eth_temp_c"], color="#d62728", label="Temp (°C)")
        ax2.plot(w14["hours_before_t0"], w14["eth_rh_pct"], color="#1f77b4", alpha=0.75, label="RH (%)")
        ax.axvline(0, color="black", linestyle=":", lw=1.2)
        ax.set_ylabel("Temp (°C)", color="#d62728")
        ax2.set_ylabel("RH (%)", color="#1f77b4")
        ax.set_title(title, fontsize=9)
    axes[1].set_xlabel("Hours Relative to Observation Time t0 (Strictly < 0)")
    fig.suptitle("Example Causal 14-Day (336-Hour) Weather Sequences", fontweight="bold")
    fig.tight_layout()
    fig.savefig(fig_dir / "sample_14d_weather_sequences.png", dpi=150)
    plt.close(fig)

    print("Generated 7 real-data visualizations in", fig_dir)


if __name__ == "__main__":
    main()
