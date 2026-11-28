"""Comprehensive Phase 4 anti-leakage, split-isolation, and integrity validation suite."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict, Iterable, List

import numpy as np
import pandas as pd

from src.data.config import (
    FORBIDDEN_FEATURE_COLS,
    HORIZON_DAYS,
    PHASE4_VALIDATION_JSON,
    PROJECT_ROOT,
)
from src.data.sequence_builder import build_causal_sequence_index
from src.data.weather_loader import load_weather_window

IMMUTABLE_SAMPLES_SHA256 = "69bead687bd54fad9095b11a5fbca9434a80ffd7bf608970691de871cd39a3ab"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def assert_feature_allowlist(feature_names: Iterable[str]) -> None:
    """Fail immediately if any forbidden target/ID/post-hoc mask column enters model inputs."""
    overlap = set(feature_names) & FORBIDDEN_FEATURE_COLS
    if overlap:
        raise AssertionError(f"Leakage guard triggered on forbidden columns: {sorted(overlap)}")


def run_phase4_validation(
    base: Path = PROJECT_ROOT,
    verify_all_weather: bool = True,
) -> Dict[str, object]:
    """Run exhaustive Phase 4 validation across immutable inputs and derived manifests."""
    samples_path = base / "data/processed/metadata/samples.csv"
    manifest_path = base / "data/processed/phase4/phase4_sample_manifest.csv"

    samples_sha = sha256_file(samples_path)
    samples = pd.read_csv(samples_path, dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"})
    manifest = pd.read_csv(manifest_path, dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"})

    train_csv = pd.read_csv(base / "data/processed/splits/train.csv")
    val_csv = pd.read_csv(base / "data/processed/splits/validation.csv")
    test_csv = pd.read_csv(base / "data/processed/splits/test.csv")

    checks: Dict[str, dict] = {}

    # 1. Immutable upstream checksum check
    checks["upstream_samples_immutable"] = {
        "passed": samples_sha == IMMUTABLE_SAMPLES_SHA256,
        "sha256": samples_sha,
    }

    # 2. Manifest parity with immutable samples.csv
    parity = (len(manifest) == len(samples)) and (manifest["sample_id"].tolist() == samples["sample_id"].tolist())
    checks["manifest_parity"] = {"passed": bool(parity), "n_rows": int(len(manifest))}

    # 3. Plot & leaf split isolation (primary) + year isolation (secondary)
    tr_p, va_p, te_p = set(train_csv["plot_UID"]), set(val_csv["plot_UID"]), set(test_csv["plot_UID"])
    tr_l, va_l, te_l = set(train_csv["leaf_UID"]), set(val_csv["leaf_UID"]), set(test_csv["leaf_UID"])
    plot_overlap = len((tr_p & va_p) | (tr_p & te_p) | (va_p & te_p))
    leaf_overlap = len((tr_l & va_l) | (tr_l & te_l) | (va_l & te_l))

    y23_p = set(manifest.loc[manifest["year"] == 2023, "plot_UID"])
    y24_p = set(manifest.loc[manifest["year"] == 2024, "plot_UID"])
    year_plot_overlap = len(y23_p & y24_p)
    checks["split_disjointness"] = {
        "passed": (plot_overlap == 0 and leaf_overlap == 0 and year_plot_overlap == 0),
        "primary_plot_overlap": plot_overlap,
        "primary_leaf_overlap": leaf_overlap,
        "cross_year_plot_overlap": year_plot_overlap,
    }

    # 4. Target censoring validity (H3/H5/H7)
    censor_errors = 0
    dt_les = pd.to_numeric(manifest["days_until_first_lesion"], errors="coerce")
    dt_end = pd.to_numeric(manifest["days_until_seq_end"], errors="coerce")
    has_les = manifest["has_future_lesion"].astype(bool)
    for h_col, h_days in HORIZON_DAYS.items():
        lbl_col = f"label_{h_col}"
        y = manifest[lbl_col]
        exp_pos = has_les & (dt_les <= h_days)
        exp_neg = (has_les & (dt_les > h_days)) | ((~has_les) & (dt_end >= h_days))
        exp_na = ~(exp_pos | exp_neg)
        err = (
            int((exp_pos & (y != 1)).sum())
            + int((exp_neg & (y != 0)).sum())
            + int((exp_na & y.notna()).sum())
        )
        censor_errors += err
    checks["horizon_censoring_exact"] = {
        "passed": censor_errors == 0,
        "error_count": censor_errors,
    }

    # 5. Mask dictionary completeness & zero-ID leakage guard
    n_other_total = int(manifest["n_other"].sum())
    bad_img_paths = sum(
        1 for p in manifest["image_path"] if "/masks/" in str(p).lower() or not str(p).lower().endswith(".jpg")
    )
    checks["mask_integrity_and_exclusion"] = {
        "passed": (n_other_total == 0 and bad_img_paths == 0),
        "n_other_pixels": n_other_total,
        "non_rgb_image_paths": bad_img_paths,
    }

    # 6. Causal longitudinal RGB sequence ordering
    seq_idx = build_causal_sequence_index(manifest, max_frames=4)
    causal_seq_errs = 0
    for sid, item in seq_idx.items():
        if len(item.dt_hours_before_t0) == 0 or item.dt_hours_before_t0[-1] != 0.0:
            causal_seq_errs += 1
        if any(dt > 0.0 for dt in item.dt_hours_before_t0):
            causal_seq_errs += 1
    checks["longitudinal_sequence_causality"] = {
        "passed": causal_seq_errs == 0 and len(seq_idx) == len(manifest),
        "indexed_samples": len(seq_idx),
        "causal_errors": causal_seq_errs,
    }

    # 7. Causal hourly weather check across samples
    weather_errs = 0
    if verify_all_weather:
        for _, r in manifest.iterrows():
            try:
                load_weather_window(str(r["weather_7d_path"]), base=base, expected_rows=168)
                load_weather_window(str(r["weather_14d_path"]), base=base, expected_rows=336)
            except Exception:
                weather_errs += 1
    checks["weather_causality_and_shape"] = {
        "passed": weather_errs == 0,
        "verified_samples": int(len(manifest)) if verify_all_weather else 0,
        "error_count": weather_errs,
    }

    overall = all(bool(c["passed"]) for c in checks.values())
    report = {
        "overall_passed": overall,
        "total_samples": int(len(manifest)),
        "checks": checks,
    }
    out_path = base / "data/processed/phase4/phase4_data_validation_report.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_phase4_validation()
    print(json.dumps(rep, indent=2))
    if not rep["overall_passed"]:
        raise SystemExit(1)
