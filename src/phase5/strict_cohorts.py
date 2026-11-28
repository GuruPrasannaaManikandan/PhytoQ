"""Phase 5 Part 2 & Part 3: Strict lesion-free cohort definitions, SymptomTracker rules & temporal audit."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
from scipy import ndimage

from src.data.config import PROJECT_ROOT

PHASE5_DATA_DIR = PROJECT_ROOT / "data/processed/phase5"
PHASE5_RESULTS_DIR = PHASE5_DATA_DIR / "results"
PHASE5_FIG_DIR = PROJECT_ROOT / "docs/phase5/figures"


def _replicate_symptom_tracker_lesion_filter(mask_arr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Reproduce SymptomTracker.py L176-232 morphology & size gates on mask == 85 (without kpts polygon).

    Returns:
      raw85: boolean mask where pixel == 85
      kept1000: boolean mask surviving <500 filter + dilate(2)->erode(3)->dilate(1) + <1000 filter
    """
    raw85 = mask_arr == 85
    if not np.any(raw85):
        return raw85, np.zeros_like(raw85, dtype=bool)

    struct = np.ones((3, 3), dtype=int)
    lbl1, _ = ndimage.label(raw85, structure=struct)
    sz1 = np.bincount(lbl1.ravel())
    keep1 = sz1 >= 500
    keep1[0] = False
    f = keep1[lbl1]

    # Exact morphology sequence from SymptomTracker.py L180-184
    f = ndimage.binary_dilation(f, structure=struct, iterations=2)
    f = ndimage.binary_erosion(f, structure=struct, iterations=2)
    f = ndimage.binary_erosion(f, structure=struct, iterations=1)
    f = ndimage.binary_dilation(f, structure=struct, iterations=1)

    lbl2, _ = ndimage.label(f, structure=struct)
    sz2 = np.bincount(lbl2.ravel())
    keep2 = sz2 >= 1000
    keep2[0] = False
    kept = keep2[lbl2]
    return raw85, kept


def build_strict_cohorts_and_temporal_audit(base: Path = PROJECT_ROOT) -> pd.DataFrame:
    """Create Phase 5 cohort manifest and compute temporal interval / target sensitivity statistics."""
    PHASE5_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    PHASE5_FIG_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(
        base / "data/processed/phase4/phase4_sample_manifest.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )

    # Verify exact Cohort A, B, C1, C2, D1, D2, D3 predicates
    df["cohort_A"] = df["n_lesion_at_t0"] == 0
    df["cohort_B"] = df["cohort_A"] & (df["n85"] == 0)
    # C1: zero raw 85, zero pycnidia (both mask 212 & counter), zero rust (both mask 255 & counter)
    df["cohort_C1_no_fungal"] = (
        df["cohort_B"]
        & (df["n_rust_at_t0"] == 0)
        & (df["n_pycn_at_t0"] == 0)
        & (df["n212"] == 0)
        & (df["n255"] == 0)
    )
    # C2: zero any damage at all (healthy 42 tissue only: n85=n127=n212=n255=0)
    df["cohort_C2_zero_damage"] = df["cohort_C1_no_fungal"] & (df["n127"] == 0)
    # D: sub-threshold / polygon-excluded lesion pixels (n85 > 0)
    df["cohort_D"] = df["cohort_A"] & (df["n85"] > 0)
    df["cohort_D1_small_lt500"] = df["cohort_D"] & (df["n85_max_cc"] < 500)
    df["cohort_D2_incip_500_999"] = df["cohort_D"] & (df["n85_max_cc"] >= 500) & (df["n85_max_cc"] < 1000)
    df["cohort_D3_margin_ge1000"] = df["cohort_D"] & (df["n85_max_cc"] >= 1000)

    # Strict morphological onset target within observed Cohort B sequences:
    # Earliest observed frame along the tracked trajectory with either n_lesion > 0 OR n85_max_cc >= 500
    t0_dt = pd.to_datetime(df["t0"])
    first_les_dt = pd.to_datetime(df["first_lesion_timestamp"], errors="coerce")
    seq_end_dt = pd.to_datetime(df["seq_end_timestamp"], errors="coerce")

    df["t0_dt_parsed"] = t0_dt
    strict_ts_map: Dict[str, pd.Timestamp] = {}
    for lid, grp in df.sort_values("t0_dt_parsed").groupby("leaf_UID"):
        hit = grp[grp["n85_max_cc"] >= 500]
        t_strict = hit["t0_dt_parsed"].iloc[0] if len(hit) else pd.NaT
        t_orig = pd.to_datetime(grp["first_lesion_timestamp"].iloc[0], errors="coerce")
        # Earliest of first tracked n_lesion>0 or incipient n85_max_cc>=500
        if pd.notna(t_strict) and pd.notna(t_orig):
            strict_ts_map[str(lid)] = min(t_strict, t_orig)
        elif pd.notna(t_orig):
            strict_ts_map[str(lid)] = t_orig
        else:
            strict_ts_map[str(lid)] = t_strict

    strict_dt = df["leaf_UID"].map(strict_ts_map)
    df["strict_onset_timestamp"] = strict_dt.astype(str).replace("NaT", "")
    df["days_until_strict_onset"] = (strict_dt - t0_dt).dt.total_seconds() / 86400.0
    dt_s = df["days_until_strict_onset"]
    dt_end = pd.to_numeric(df["days_until_seq_end"], errors="coerce")
    has_strict = strict_dt.notna()

    for h_name, h_days in (("H3", 3.0), ("H5", 5.0), ("H7", 7.0)):
        lbl = pd.Series(pd.NA, index=df.index, dtype="Int64")
        pos_m = has_strict & (dt_s > 0.0) & (dt_s <= h_days)
        neg_m = (has_strict & (dt_s > h_days)) | ((~has_strict) & (dt_end >= h_days))
        # Observations where strict onset already occurred <= t0 (i.e. inside D2/D3) are marked <NA> (already symptomatic)
        already = has_strict & (dt_s <= 0.0)
        lbl[pos_m] = 1
        lbl[neg_m] = 0
        lbl[already] = pd.NA
        df[f"strict_label_{h_name}"] = lbl

    # Temporal cadence & interval uncertainty audit across Cohort A & Cohort B
    dt_prev_list, dt_to_next_list = [], []
    for _, grp in df.sort_values("t0_dt_parsed").groupby("leaf_UID"):
        ts = grp["t0_dt_parsed"].tolist()
        for i in range(len(ts)):
            if i > 0:
                dt_prev_list.append((ts[i] - ts[i - 1]).total_seconds() / 3600.0)
            if i + 1 < len(ts):
                dt_to_next_list.append((ts[i + 1] - ts[i]).total_seconds() / 3600.0)

    # Gap from final n_lesion==0 observation to recorded first_lesion_timestamp per leaf
    last_zero_gaps = []
    for lid, grp in df[df["has_future_lesion"].astype(bool)].groupby("leaf_UID"):
        min_dt_days = pd.to_numeric(grp["days_until_first_lesion"], errors="coerce").min()
        if np.isfinite(min_dt_days):
            last_zero_gaps.append(float(min_dt_days * 24.0))

    temp_stats = {
        "n_leaves_total": int(df["leaf_UID"].nunique()),
        "n_leaves_with_future_lesion": int(df[df["has_future_lesion"].astype(bool)]["leaf_UID"].nunique()),
        "n_leaves_right_censored_never_seen_lesion": int(df[~df["has_future_lesion"].astype(bool)]["leaf_UID"].nunique()),
        "inter_obs_hours_quantiles": {
            "p10": float(np.percentile(dt_prev_list, 10)),
            "median": float(np.median(dt_prev_list)),
            "mean": float(np.mean(dt_prev_list)),
            "p90": float(np.percentile(dt_prev_list, 90)),
            "max": float(np.max(dt_prev_list)),
        },
        "last_pre_lesion_to_first_lesion_hours_quantiles": {
            "n_leaves": len(last_zero_gaps),
            "min": float(np.min(last_zero_gaps)),
            "p10": float(np.percentile(last_zero_gaps, 10)),
            "median": float(np.median(last_zero_gaps)),
            "mean": float(np.mean(last_zero_gaps)),
            "p90": float(np.percentile(last_zero_gaps, 90)),
            "max": float(np.max(last_zero_gaps)),
        },
        "subday_lt12h_count": int((pd.to_numeric(df["days_until_first_lesion"], errors="coerce") < 0.5).sum()),
        "sub1h_count": int((pd.to_numeric(df["days_until_first_lesion"], errors="coerce") < (1.0 / 24.0)).sum()),
        "cohort_counts": {},
    }

    for cname in (
        "cohort_A",
        "cohort_B",
        "cohort_C1_no_fungal",
        "cohort_C2_zero_damage",
        "cohort_D",
        "cohort_D1_small_lt500",
        "cohort_D2_incip_500_999",
        "cohort_D3_margin_ge1000",
    ):
        sub = df[df[cname]]
        h3 = sub["label_H3"].dropna()
        h5 = sub["label_H5"].dropna()
        h7 = sub["label_H7"].dropna()
        te = sub[sub["split"] == "test"]
        te_h3 = te["label_H3"].dropna()
        temp_stats["cohort_counts"][cname] = {
            "N": int(len(sub)),
            "leaves": int(sub["leaf_UID"].nunique()),
            "plots": int(sub["plot_UID"].nunique()),
            "train": int((sub["split"] == "train").sum()),
            "val": int((sub["split"] == "validation").sum()),
            "test": int(len(te)),
            "H3_valid": int(len(h3)),
            "H3_pos": int((h3 == 1).sum()),
            "H3_rate": round(float((h3 == 1).mean()), 4) if len(h3) else None,
            "H5_valid": int(len(h5)),
            "H5_pos": int((h5 == 1).sum()),
            "H7_valid": int(len(h7)),
            "H7_pos": int((h7 == 1).sum()),
            "test_H3_valid": int(len(te_h3)),
            "test_H3_pos": int((te_h3 == 1).sum()),
            "mean_rust": round(float(sub["n_rust_at_t0"].mean()), 2),
            "mean_pycn": round(float(sub["n_pycn_at_t0"].mean()), 2),
            "median_dt_lesion": round(float(pd.to_numeric(sub["days_until_first_lesion"], errors="coerce").median()), 3),
        }

    # Verify strict target impact on Cohort B
    cb = df[df["cohort_B"]]
    sh3 = cb["strict_label_H3"].dropna()
    oh3 = cb["label_H3"].dropna()
    temp_stats["cohort_B_strict_target_check"] = {
        "orig_H3_valid": int(len(oh3)),
        "orig_H3_pos": int((oh3 == 1).sum()),
        "strict_H3_valid": int(len(sh3)),
        "strict_H3_pos": int((sh3 == 1).sum()),
        "flipped_neg_to_pos_H3": int(((cb["label_H3"] == 0) & (cb["strict_label_H3"] == 1)).sum()),
    }

    df = df.drop(columns=["t0_dt_parsed"])
    df.to_csv(PHASE5_DATA_DIR / "phase5_cohort_manifest.csv", index=False)
    (PHASE5_RESULTS_DIR / "p5_temporal_and_cohort_audit.json").write_text(
        json.dumps(temp_stats, indent=2), encoding="utf-8"
    )

    # Generate 2.3 visual inspection figure
    _render_cohort_visual_examples(df, base)
    return df


def _render_cohort_visual_examples(df: pd.DataFrame, base: Path) -> None:
    examples = [
        ("C2: Zero Damage (42-only, n85=0)", df[df["cohort_C2_zero_damage"] & (df["label_H3"] == 1)].iloc[0]),
        ("D1: Small Insect Halo (n85=2543, max_cc<500)", df[df["sample_id"] == "ESWW0070250_2__20230620_154350"].iloc[0]),
        ("D2: Incipient Interior Spot (max_cc=888)", df[df["sample_id"] == "ESWW0090053_3__20240618_135545"].iloc[0]),
        ("D3: Margin-Excluded >=1,000px Lesion", df[df["sample_id"] == "ESWW0070105_7__20230530_131045"].iloc[0]),
        ("C1 Ambiguous: Rust/Zero-85 vs Margin Noise", df[df["cohort_B"] & (df["n_rust_at_t0"] > 20)].iloc[0]),
    ]

    fig, axes = plt.subplots(len(examples), 4, figsize=(15.5, 2.7 * len(examples)), dpi=170)
    col_titles = [
        "1. Aligned Leaf RGB (Mask > 0)",
        "2. Original Mask (42=Grn, 85=Red, 127=Amb)",
        "3. Raw 85 Pixels Inside Leaf Blade",
        "4. SymptomTracker Morphology Gate (>=1000 vs Removed)",
    ]
    for r_idx, (label, row) in enumerate(examples):
        with Image.open(base / row["image_path"]) as im, Image.open(base / row["mask_path"]) as mk:
            rgb = np.asarray(im.convert("RGB"))
            msk = np.asarray(mk)
            if msk.ndim == 3:
                msk = msk[:, :, 0]

        # Colorize discrete classes cleanly
        vis_msk = np.zeros_like(rgb)
        vis_msk[msk == 42] = [34, 139, 34]
        vis_msk[msk == 85] = [239, 68, 68]
        vis_msk[msk == 127] = [245, 158, 11]
        vis_msk[msk == 212] = [59, 130, 246]
        vis_msk[msk == 255] = [168, 85, 247]

        raw85, kept1000 = _replicate_symptom_tracker_lesion_filter(msk)
        # Overlay dilated raw85 & kept1000 on dimmed RGB so single-px & sub-1000 px are clearly visible
        ov_raw = (rgb * 0.45).astype(np.uint8)
        raw_dil = ndimage.binary_dilation(raw85, iterations=4)
        ov_raw[raw_dil] = [255, 40, 40]

        ov_filt = (rgb * 0.45).astype(np.uint8)
        removed_dil = ndimage.binary_dilation(raw85 & (~kept1000), iterations=4)
        kept_dil = ndimage.binary_dilation(kept1000, iterations=4)
        ov_filt[removed_dil] = [250, 204, 21]  # Yellow = removed by threshold
        ov_filt[kept_dil] = [56, 189, 248]     # Cyan = >=1000 px (dropped only by kpt polygon)

        panels = [rgb, vis_msk, ov_raw, ov_filt]
        for c_idx, p_img in enumerate(panels):
            ax = axes[r_idx, c_idx]
            ax.imshow(p_img, aspect="auto")
            if r_idx == 0:
                ax.set_title(col_titles[c_idx], fontsize=8.5, fontweight="bold")
            if c_idx == 0:
                ax.set_ylabel(f"{label}\n({row['sample_id'][:18]}...)\nn85={row['n85']}, cc={row['n85_max_cc']}", fontsize=7.2)
            ax.set_xticks([])
            ax.set_yticks([])

    plt.tight_layout()
    fig.savefig(PHASE5_FIG_DIR / "p5_fig02_strict_cohort_examples.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    out_df = build_strict_cohorts_and_temporal_audit()
    print(f"Built phase5_cohort_manifest.csv ({len(out_df)} rows) + p5_temporal_and_cohort_audit.json + p5_fig02_strict_cohort_examples.png")
