"""Phase 4 sample manifest and multi-stratum evaluation slice generator.

Reads immutable `data/processed/metadata/samples.csv` and scans segmentation masks
solely to assign evaluation strata (`S0`, `S3a`, `S3b`, `sym0`, `S3c`, `subday_ge_05d`).
Never modifies upstream Phase 2 metadata or splits, and never exposes mask class IDs
to model feature pipelines.
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd
from PIL import Image
from scipy import ndimage

from src.data.config import (
    PHASE4_DATA_DIR,
    PHASE4_MANIFEST_CSV,
    PHASE4_SPLIT_MANIFEST_JSON,
    PROJECT_ROOT,
    SAMPLES_CSV,
)

CC_STRUCTURE = np.ones((3, 3), dtype=int)


def _scan_one_mask(args: tuple[str, Path]) -> Dict[str, object]:
    sid, msk_path = args
    with Image.open(msk_path) as mk:
        arr = np.asarray(mk)
        if arr.ndim == 3:
            arr = arr[:, :, 0]

    n0 = int((arr == 0).sum())
    n42 = int((arr == 42).sum())
    m85 = arr == 85
    n85 = int(m85.sum())
    n127 = int((arr == 127).sum())
    n170 = int((arr == 170).sum())
    n212 = int((arr == 212).sum())
    n255 = int((arr == 255).sum())
    n_other = int(arr.size - (n0 + n42 + n85 + n127 + n170 + n212 + n255))

    if n85 > 0:
        labeled, n_cc = ndimage.label(m85, structure=CC_STRUCTURE)
        counts = np.bincount(labeled.ravel())[1:]
        max_cc = int(counts.max()) if len(counts) else 0
        cc_ge_500 = int((counts >= 500).sum())
        cc_ge_1000 = int((counts >= 1000).sum())
    else:
        n_cc = 0
        max_cc = 0
        cc_ge_500 = 0
        cc_ge_1000 = 0

    return {
        "sample_id": sid,
        "n0": n0,
        "n42": n42,
        "n85": n85,
        "n127": n127,
        "n170": n170,
        "n212": n212,
        "n255": n255,
        "n_other": n_other,
        "n85_n_cc": int(n_cc),
        "n85_max_cc": max_cc,
        "n85_cc_ge_500": cc_ge_500,
        "n85_cc_ge_1000": cc_ge_1000,
    }


def build_phase4_manifests(base: Path = PROJECT_ROOT, workers: int = 8) -> pd.DataFrame:
    """Build enriched read-only Phase 4 manifest and split/stratum JSON summary."""
    PHASE4_DATA_DIR.mkdir(parents=True, exist_ok=True)
    samples = pd.read_csv(
        base / "data/processed/metadata/samples.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )

    tasks = [(str(r["sample_id"]), base / str(r["mask_path"])) for _, r in samples.iterrows()]
    with ThreadPoolExecutor(max_workers=workers) as ex:
        mask_rows = list(ex.map(_scan_one_mask, tasks))

    mask_df = pd.DataFrame(mask_rows)
    if int(mask_df["n_other"].sum()) != 0:
        raise RuntimeError(f"Unexpected non-dictionary mask pixels: {int(mask_df['n_other'].sum())}")

    merged = samples.merge(mask_df, on="sample_id", how="left", validate="one_to_one")

    t0_dt = pd.to_datetime(merged["t0"])
    merged["day_of_year"] = t0_dt.dt.day_of_year.astype(int)
    merged["hour_of_day"] = (t0_dt.dt.hour + t0_dt.dt.minute / 60.0).round(4)
    merged["year_split"] = np.where(merged["year"] == 2023, "train_2023", "test_2024")

    # Evaluation strata per Phase 3 Final Verification decision
    merged["in_S0"] = True
    merged["in_S3a"] = merged["n85_max_cc"] < 500
    merged["in_S3b"] = merged["n85"] == 0
    merged["in_sym0"] = (merged["n_rust_at_t0"] == 0) & (merged["n_pycn_at_t0"] == 0)
    merged["in_S3c"] = (
        merged["in_sym0"]
        & (merged["n85"] == 0)
        & (merged["n127"] == 0)
    )
    dt = pd.to_numeric(merged["days_until_first_lesion"], errors="coerce")
    merged["is_subday_lt_05d"] = dt.notna() & (dt < 0.5)

    out_csv = base / "data/processed/phase4/phase4_sample_manifest.csv"
    merged.to_csv(out_csv, index=False)

    # Compute exact stratum + split counts
    strata_cols = ["in_S0", "in_S3a", "in_S3b", "in_sym0", "in_S3c"]
    summary = {
        "total_samples": int(len(merged)),
        "unique_leaves": int(merged["leaf_UID"].nunique()),
        "unique_plots": int(merged["plot_UID"].nunique()),
        "n_other_mask_pixels": int(merged["n_other"].sum()),
        "subday_lt_05d_count": int(merged["is_subday_lt_05d"].sum()),
        "strata": {},
        "year_generalization": {
            "train_2023": int((merged["year_split"] == "train_2023").sum()),
            "test_2024": int((merged["year_split"] == "test_2024").sum()),
        },
    }

    for sc in strata_cols:
        sub = merged[merged[sc]]
        h3 = sub["label_H3"].dropna()
        test_sub = sub[sub["split"] == "test"]
        test_h3 = test_sub["label_H3"].dropna()
        summary["strata"][sc.replace("in_", "")] = {
            "total": int(len(sub)),
            "leaves": int(sub["leaf_UID"].nunique()),
            "plots": int(sub["plot_UID"].nunique()),
            "train": int((sub["split"] == "train").sum()),
            "validation": int((sub["split"] == "validation").sum()),
            "test": int((sub["split"] == "test").sum()),
            "H3_valid": int(len(h3)),
            "H3_pos": int((h3 == 1).sum()),
            "test_H3_valid": int(len(test_h3)),
            "test_H3_pos": int((test_h3 == 1).sum()),
        }

    out_json = base / "data/processed/phase4/phase4_split_manifest.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return merged


if __name__ == "__main__":
    df = build_phase4_manifests()
    print(f"Built {PHASE4_MANIFEST_CSV} ({len(df)} rows) and {PHASE4_SPLIT_MANIFEST_JSON}")
