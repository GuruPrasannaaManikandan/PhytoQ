# Phase 2 Constructed Dataset Quality Report

**Project:** Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction  
**Date:** 2026-11-26  
**Validation Script:** [`validate_dataset.py`](../scripts/validate_dataset.py)  
**Test Suite:** `tests/` (`pytest`: **5 / 5 passed**)  
**JSON Verification Record:** [`validation_report.json`](../data/processed/metadata/validation_report.json)

---

## 1. Automated Validation Checks (`N = 1,628` Samples)

| Check Name | Metric / Assertion | Observed Result | Status |
|---|---|---|---|
| `no_duplicate_samples` | `duplicate_count == 0` | `0` duplicates | **PASS** |
| `all_files_exist` | Every RGB, mask, 7d & 14d CSV exists | `0` missing (`1,628/1,628` complete) | **PASS** |
| `image_mask_integrity_and_dimensions` | Readable RGB `.jpg` & `L` `.png`, exact W×H match | `0` corrupt, `0` dimension/mode mismatches | **PASS** |
| `origin_precedes_first_lesion` | `t0 < first_lesion_timestamp` and `n_lesion == 0` | `0` violations (`n_lesion_at_t0 == 0` for all `1,628`) | **PASS** |
| `weather_causality_and_completeness` | `hours_before_t0 < 0`, `168`/`336` rows, `0` ETH NaNs | `0` future leaks, `0` bad row counts, `0` missing | **PASS** |
| `labels_and_censoring_valid` | Exact match vs `dt_lesion` & `dt_end`, censored = `NaN` | `0` label errors, `0` censored-as-negative bugs | **PASS** |
| `split_plot_and_leaf_isolation` | Disjoint `plot_UID` & `leaf_UID` across train/val/test | `plot_overlap = 0`, `leaf_overlap = 0`, sum = `1,628` | **PASS** |

**Pytest Results:** `5 passed in 5.33s` across [`test_data_integrity.py`](../tests/test_data_integrity.py), [`test_labels.py`](../tests/test_labels.py), [`test_splits.py`](../tests/test_splits.py), and [`test_temporal_alignment.py`](../tests/test_temporal_alignment.py).

---

## 2. Image & Mask Preprocessing Audit

Raw ETH crops span variable aspect ratios matching real leaf geometry (`width`: `4,404`–`7,957` px, median `5,943` px; `height`: `479`–`1,184` px, median `753` px). [`preprocess_images.py`](../scripts/preprocess_images.py) preserved 100% native resolution (`0.03 mm/px`) without distorting leaf aspect ratio, and removed non-leaf background (`mask == 0` -> RGB `(0, 0, 0)`):

- **Artifact Eliminated:** In raw acquisitions, Frame 0 of each leaf is imaged against a blue acrylic plate (`260` sequences / **260** samples had `> 5%` non-black background), whereas Frame 1+ is warped onto a black canvas. Leaf masking equalized background to `0,0,0` across all timepoints, removing spurious Frame-0 color shortcuts (verified visually in [`qc_preprocessing_contact_sheet.png`](../data/processed/images/qc_preprocessing_contact_sheet.png)).
- **Persistent Paint Marks:** Small white leaf boundary dots used by ETH camera alignment (`RoiAligner`) occupy a mean of **`0.3304%`** (`median = 0.2896%`, `max = 2.2841%`) of pixels; kept unmodified and logged as `white_mark_pixel_pct` rather than heuristically inpainted.

![Preprocessing QC Contact Sheet](../data/processed/images/qc_preprocessing_contact_sheet.png)

---

## 3. Known Limitations & Modeling Precautions

1. **Class Imbalance Across Horizons:** Positive prevalence increases with horizon (`H3: 36.93%`, `H5: 62.10%`, `H7: 76.40%`), requiring weighted/focal loss or calibrated decision thresholds during Phase 3 modeling.
2. **Rust / Pycnidia Presence Before Necrotic Lesions:** `999 / 1,628` pre-lesion (`n_lesion == 0`) origins have `n_rust_at_t0 > 0` (`261` have `n_pycn_at_t0 > 0`), and `598` have zero detected lesions, rust, and pycnidia (`n_lesion == n_rust == n_pycn == 0`). Models should evaluate performance both overall and stratified on the `598`-sample symptom-free subset.
3. **Environmental Concurrency Within Plot/Day:** Canopy temperature (`eth_temp_c`, `mean = 14.09 °C`) and humidity (`eth_rh_pct`, `mean = 88.59%`) vary smoothly across dates and are shared across concurrent plots; plot-grouped and cross-year (`train_2023` vs `test_2024`) evaluations are both needed to test weather vs visual generalization.
