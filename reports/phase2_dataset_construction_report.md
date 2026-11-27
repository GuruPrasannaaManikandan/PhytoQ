# Phase 2 Dataset Construction Report

**Project:** Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction  
**Task Terminology:** Future visible lesion emergence prediction  
**Date:** 2026-11-26  
**Primary Source Dataset:** ETH Zurich (`10.3929/ethz-b-000739194`, Anderegg & McDonald, *Scientific Data* 2026)

---

## 1. Executive Summary

Work 02 constructed a clean, temporally aligned, leak-free multimodal dataset for **future visible lesion emergence prediction** from longitudinal pre-lesion wheat leaf RGB observations paired with strictly causal 7-day (`168 h`) and 14-day (`336 h`) weather histories and binary horizon targets (**H3**, **H5**, **H7**). No machine learning, deep learning, or quantum models were trained, and no synthetic images, labels, or weather records were created.

Key construction outcomes:
- **Selected Longitudinal Sequences:** **260** `leaf_UID` sequences from **72** unique `plot_UID` plots (`2023`: 133 sequences across 28 plots; `2024`: 127 sequences across 44 plots).
- **Pre-Lesion Candidate Samples (`t0 < first_lesion_timestamp`):** **1,628** samples (`0` missing RGB images, `0` missing segmentation masks, `0` missing weather windows).
- **Selective Acquisition Verification (`logs/phase2_download_manifest.json`):** **3,768 / 3,768** pre-lesion and onset-frame files verified (`3,267` newly downloaded, `501` reused from Work 01 cache, `0` HTTP 404, `0` errors; `2,526,061,101` bytes).
- **Automated Validation (`validate_dataset.py` & `pytest`):** All **7** integrity/leakage checks passed (`overall_passed: true`), and all **5** automated unit tests passed.

---

## 2. Reproducible Pipeline Architecture

| Stage | Script | Primary Input | Primary Output |
|---|---|---|---|
| 1. Sequence Selection | [`select_sequences.py`](../scripts/select_sequences.py) | [`eth_739194_sequence_summary.csv`](../data/processed/metadata/eth_739194_sequence_summary.csv) | [`sequence_metadata.csv`](../data/processed/metadata/sequence_metadata.csv), [`exclusions.csv`](../data/processed/metadata/exclusions.csv), [`exclusion_report.csv`](../reports/exclusion_report.csv) |
| 2. Selective Download | [`download_selected_sequences.py`](../scripts/download_selected_sequences.py) | Selected sequences & ETH libdrive | `data/raw/images/ETH_739194_reg/`, [`phase2_download_manifest.json`](../logs/phase2_download_manifest.json) |
| 3. Sample Construction | [`construct_samples.py`](../scripts/construct_samples.py) | [`eth_739194_leaf_observations_normalized.csv`](../data/processed/metadata/eth_739194_leaf_observations_normalized.csv) | [`samples_base.csv`](../data/processed/metadata/samples_base.csv), [`excluded_observations.csv`](../data/processed/metadata/excluded_observations.csv) |
| 4. Weather Alignment | [`align_weather.py`](../scripts/align_weather.py) | ETH on-site + MeteoSwiss KLO hourly UTC | `data/processed/weather/weather_{7d,14d}/*.csv`, [`weather_alignment.csv`](../data/processed/metadata/weather_alignment.csv) |
| 5. Horizon Labeling | [`generate_labels.py`](../scripts/generate_labels.py) | `samples_weather.csv` & `sequence_metadata.csv` | [`samples_labeled.csv`](../data/processed/metadata/samples_labeled.csv) |
| 6. Image Preprocessing | [`preprocess_images.py`](../scripts/preprocess_images.py) | Raw aligned `.JPG` & `.png` masks | `data/processed/rgb/{images,masks}/`, [`qc_preprocessing_contact_sheet.png`](../data/processed/images/qc_preprocessing_contact_sheet.png) |
| 7. Leakage-Free Splits | [`create_splits.py`](../scripts/create_splits.py) | `samples_images.csv` | [`samples.csv`](../data/processed/metadata/samples.csv), [`train.csv`](../data/processed/splits/train.csv), [`validation.csv`](../data/processed/splits/validation.csv), [`test.csv`](../data/processed/splits/test.csv), [`split_summary.json`](../data/processed/splits/split_summary.json) |
| 8. Stats, Plots, Validation | [`generate_statistics.py`](../scripts/generate_statistics.py), [`generate_visualizations.py`](../scripts/generate_visualizations.py), [`validate_dataset.py`](../scripts/validate_dataset.py) | `samples.csv` & processed artifacts | `data/processed/statistics/`, [`validation_report.json`](../data/processed/metadata/validation_report.json) |

---

## 3. Sequence Eligibility & Selection Decisions

Out of **1,029** total sequences in `data_leaf.rds`:
1. **Excluded (`starts_with_existing_lesion`):** **568** sequences already had `n_lesion > 0` at frame 0.
2. **Excluded (`fewer_than_3_pre_lesion_observations`):** **140** sequences had `< 3` zero-lesion observations before onset (or total `< 3`).
3. **Eligible Pool:** **321** sequences with `starts_zero_lesion == True`, `n_pre_lesion_obs >= 3`, and 100% 14-day pre-observation weather coverage.
4. **Target Selection (`--target-n 260`):** Prioritized all **187** sequences with `n_pre_lesion_obs >= 5` (including all **4** lesion-free `n_pre >= 3` negative control sequences that never developed lesions), plus **73** highest-priority sequences with `3 <= n_pre_lesion_obs < 5` balanced across years and treatments (`61` remaining eligible sequences recorded in `exclusions.csv` as `not_selected_beyond_target_cap`).

Within the **260** selected sequences (`3,323` total observations across all visits):
- **1,628** pre-lesion observations (`t0 < first_lesion_timestamp`, `n_lesion_at_t0 == 0`) were retained as prediction origins in [`samples.csv`](../data/processed/metadata/samples.csv).
- **1,695** observations (`at_or_after_first_lesion_detection`) were excluded from prediction origins and documented in [`excluded_observations.csv`](../data/processed/metadata/excluded_observations.csv).

---

## 4. Scientific Scope & Domain Assumptions

1. **Ground-Truth Boundary:** The target label reflects **first visible necrotic lesion detection** (`n_lesion > 0`, contour area `>= 1000 px` in `SymptomTracker.py`), not molecular inoculation or pathogen infection timing.
2. **Pre-Lesion Secondary Symptoms:** Among the **1,628** pre-lesion (`n_lesion == 0`) origins, **999** samples already exhibit `n_rust_at_t0 > 0` and **261** exhibit `n_pycn_at_t0 > 0`, whereas **598** samples have `n_lesion == n_rust == n_pycn == 0`. Both states are preserved as metadata columns (`n_rust_at_t0`, `n_pycn_at_t0`) so downstream ablation studies can evaluate both pre-lesion forecasting and strictly symptom-free forecasting.
3. **Supplemental IoT Exclusion:** External IoT soil/microclimate datasets audited in Work 01 (Parma, Lecce, Greenhouse IoT, HRZSI) belong to non-wheat crops, non-matching years (`2025`–`2026`), or distances `318–1,091 km` away from Eschikon, Switzerland, and were **not** joined to ETH wheat leaves to prevent invalid cross-site fabrication.
