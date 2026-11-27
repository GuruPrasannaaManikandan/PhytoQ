"""
Machine-Readable Dataset Validation Script (Work 02)
Project: Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Risk Forecasting

Runs comprehensive anti-leakage, file-integrity, temporal-alignment, censoring,
and split-isolation checks on the final constructed dataset.
"""

import argparse
import json
from pathlib import Path

import pandas as pd
from PIL import Image


def run_validation(base: Path) -> dict:
    samples = pd.read_csv(
        base / "data/processed/metadata/samples.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    train = pd.read_csv(base / "data/processed/splits/train.csv", dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"})
    val = pd.read_csv(base / "data/processed/splits/validation.csv", dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"})
    test = pd.read_csv(base / "data/processed/splits/test.csv", dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"})

    checks = {}

    # 1. Duplicate sample_id check
    dup_ids = int(samples["sample_id"].duplicated().sum())
    checks["no_duplicate_samples"] = {"passed": dup_ids == 0, "duplicate_count": dup_ids}

    # 2. Image and mask existence + readability + matching dimensions (spot/full check)
    missing_img = int((~samples["image_path"].apply(lambda p: (base / p).exists())).sum())
    missing_msk = int((~samples["mask_path"].apply(lambda p: (base / p).exists())).sum())
    missing_w7 = int((~samples["weather_7d_path"].apply(lambda p: (base / p).exists())).sum())
    missing_w14 = int((~samples["weather_14d_path"].apply(lambda p: (base / p).exists())).sum())
    checks["all_files_exist"] = {
        "passed": (missing_img + missing_msk + missing_w7 + missing_w14) == 0,
        "missing_images": missing_img,
        "missing_masks": missing_msk,
        "missing_weather_7d": missing_w7,
        "missing_weather_14d": missing_w14,
    }

    # Verify every processed image & mask opens with matching dimensions
    dim_mismatches = 0
    corrupt_imgs = 0
    for _, r in samples.iterrows():
        try:
            with Image.open(base / r["image_path"]) as im, Image.open(base / r["mask_path"]) as mk:
                if im.size != mk.size or im.mode != "RGB":
                    dim_mismatches += 1
        except Exception:
            corrupt_imgs += 1
    checks["image_mask_integrity_and_dimensions"] = {
        "passed": (dim_mismatches == 0 and corrupt_imgs == 0),
        "corrupt_images": corrupt_imgs,
        "dim_or_mode_mismatches": dim_mismatches,
    }

    # 3. Pre-lesion temporal ordering: every t0 strictly < first_lesion_timestamp and n_lesion_at_t0 == 0
    t0_ts = pd.to_datetime(samples["t0"])
    first_les_ts = pd.to_datetime(samples["first_lesion_timestamp"], errors="coerce")
    has_les = samples["has_future_lesion"].astype(bool)
    bad_order = int(((has_les) & (t0_ts >= first_les_ts)).sum())
    nonzero_les_t0 = int((samples["n_lesion_at_t0"] > 0).sum())
    checks["origin_precedes_first_lesion"] = {
        "passed": (bad_order == 0 and nonzero_les_t0 == 0),
        "t0_ge_first_lesion": bad_order,
        "nonzero_n_lesion_at_t0": nonzero_les_t0,
    }

    # 4. Weather causality check across ALL samples
    future_weather_violations = 0
    bad_row_counts = 0
    eth_missing_violations = 0
    for _, r in samples.iterrows():
        t0_utc = pd.to_datetime(r["t0_utc"])
        w7 = pd.read_csv(base / r["weather_7d_path"])
        w14 = pd.read_csv(base / r["weather_14d_path"])
        if len(w7) != 168 or len(w14) != 336:
            bad_row_counts += 1
        max_w14_utc = pd.to_datetime(w14["timestamp_utc"]).dt.tz_localize(None).max()
        if max_w14_utc >= t0_utc.floor("h"):
            future_weather_violations += 1
        if (w14["hours_before_t0"] >= 0).any():
            future_weather_violations += 1
        if w14["is_missing_eth_temp"].sum() > 0 or w14["is_missing_eth_rh"].sum() > 0:
            eth_missing_violations += 1

    checks["weather_causality_and_completeness"] = {
        "passed": (future_weather_violations == 0 and bad_row_counts == 0 and eth_missing_violations == 0),
        "future_weather_violations": future_weather_violations,
        "bad_row_counts": bad_row_counts,
        "eth_missing_violations": eth_missing_violations,
    }

    # 5. Label correctness and censoring verification
    label_errors = 0
    censor_errors = 0
    for k in [3, 5, 7]:
        for _, r in samples.iterrows():
            lbl = r[f"label_H{k}"]
            hl = bool(r["has_future_lesion"])
            dt_les = r["days_until_first_lesion"]
            dt_end = float(r["days_until_seq_end"])
            if hl:
                expected = 1 if float(dt_les) <= k else 0
                if pd.isna(lbl) or int(lbl) != expected:
                    label_errors += 1
            else:
                if dt_end >= k:
                    if pd.isna(lbl) or int(lbl) != 0:
                        label_errors += 1
                else:
                    if pd.notna(lbl):
                        censor_errors += 1
    checks["labels_and_censoring_valid"] = {
        "passed": (label_errors == 0 and censor_errors == 0),
        "label_errors": label_errors,
        "censored_labeled_as_negative": censor_errors,
    }

    # 6. Split isolation (plot_UID and leaf_UID disjoint across train/validation/test)
    p_tr, p_va, p_te = set(train["plot_UID"]), set(val["plot_UID"]), set(test["plot_UID"])
    l_tr, l_va, l_te = set(train["leaf_UID"]), set(val["leaf_UID"]), set(test["leaf_UID"])
    plot_overlap = len(p_tr & p_va) + len(p_tr & p_te) + len(p_va & p_te)
    leaf_overlap = len(l_tr & l_va) + len(l_tr & l_te) + len(l_va & l_te)
    split_sum_match = (len(train) + len(val) + len(test) == len(samples))
    checks["split_plot_and_leaf_isolation"] = {
        "passed": (plot_overlap == 0 and leaf_overlap == 0 and split_sum_match),
        "plot_overlap": plot_overlap,
        "leaf_overlap": leaf_overlap,
        "split_row_sum_matches_samples": split_sum_match,
    }

    all_passed = all(v["passed"] for v in checks.values())
    return {"overall_passed": all_passed, "total_samples_validated": int(len(samples)), "checks": checks}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args()

    report = run_validation(args.project_dir)
    out_p = args.project_dir / "data/processed/metadata/validation_report.json"
    out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not report["overall_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
