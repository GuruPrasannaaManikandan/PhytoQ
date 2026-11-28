"""Canonical paths, immutable dataset contracts, and anti-leakage schemas for PhytoQ."""

from pathlib import Path
from typing import FrozenSet, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SAMPLES_CSV = PROJECT_ROOT / "data/processed/metadata/samples.csv"
SPLITS_DIR = PROJECT_ROOT / "data/processed/splits"
SPLIT_SUMMARY_JSON = PROJECT_ROOT / "data/processed/splits/split_summary.json"
PHASE2_VALIDATION_JSON = PROJECT_ROOT / "data/processed/metadata/validation_report.json"

PHASE4_DATA_DIR = PROJECT_ROOT / "data/processed/phase4"
PHASE4_MANIFEST_CSV = PHASE4_DATA_DIR / "phase4_sample_manifest.csv"
PHASE4_SPLIT_MANIFEST_JSON = PHASE4_DATA_DIR / "phase4_split_manifest.json"
PHASE4_RESULTS_DIR = PHASE4_DATA_DIR / "results"
PHASE4_VALIDATION_JSON = PHASE4_DATA_DIR / "phase4_data_validation_report.json"

HORIZONS: Tuple[str, ...] = ("H3", "H5", "H7")
HORIZON_DAYS = {"H3": 3.0, "H5": 5.0, "H7": 7.0}

# Mask class encoding verified from RadekZenkl/leaf-toolkit + MaskAligner.py
MASK_CLASSES = {
    0: "LEAF_BACKGROUND",
    42: "LEAF_HEALTHY",
    85: "LESION_OR_LEAF_DAMAGE",
    127: "INSECT_DAMAGE",
    170: "POWDERY_MILDEW",
    212: "PYCNIDIA",
    255: "RUST",
}

WEATHER_CORE_VARS: Tuple[str, ...] = (
    "eth_temp_c",
    "eth_rh_pct",
    "klo_temp_c",
    "klo_rh_pct",
    "klo_dewpt_c",
    "klo_precip_mm",
    "klo_solar_wm2",
    "klo_pressure_hpa",
    "klo_wind_ms",
)
WEATHER_MISSING_FLAGS: Tuple[str, ...] = ("is_missing_eth_temp", "is_missing_eth_rh")

# Columns strictly forbidden as model inputs (identifiers, targets, future timestamps, post-hoc mask stats)
FORBIDDEN_FEATURE_COLS: FrozenSet[str] = frozenset({
    "sample_id",
    "leaf_UID",
    "plot_UID",
    "t0",
    "t0_utc",
    "first_lesion_timestamp",
    "days_until_first_lesion",
    "seq_end_timestamp",
    "has_future_lesion",
    "days_until_seq_end",
    "image_path",
    "mask_path",
    "raw_aligned_rgb_path",
    "raw_aligned_mask_path",
    "weather_7d_path",
    "weather_14d_path",
    "label_H3",
    "label_H5",
    "label_H7",
    "censor_status_H3",
    "censor_status_H5",
    "censor_status_H7",
    "split",
    "eligibility_status",
    # Upstream mask-derived columns (excluded from standard pre-lesion forecasting models)
    "n_lesion_at_t0",
    "n_rust_at_t0",
    "n_pycn_at_t0",
    "placl_at_t0",
    "la_damaged_f_at_t0",
    "la_healthy_f_at_t0",
    "la_insect_at_t0",
    "n85",
    "n85_n_cc",
    "n85_max_cc",
    "n85_cc_ge_500",
    "n85_cc_ge_1000",
    "n127",
    "n212",
    "n255",
    "n42",
    "n0",
    "n_other",
    "in_S0",
    "in_S3a",
    "in_S3b",
    "in_sym0",
    "in_S3c",
    "is_subday_lt_05d",
})

# Strict causal observable metadata features safe for E3 metadata control
SAFE_METADATA_CATEGORICAL: Tuple[str, ...] = ("trt", "genotype_name")
SAFE_METADATA_NUMERIC: Tuple[str, ...] = (
    "day_of_year",
    "hour_of_day",
    "obs_index_in_seq",
    "leaf_foreground_pct",
)
