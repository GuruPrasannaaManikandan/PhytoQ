# PHYTOQ — PHASE 4 TEST AND REPRODUCIBILITY REPORT

**Date:** 2026-11-28  
**Environment:** Windows x64, Python `3.13.14` (`.venv/`), PyTorch `2.15.0+cpu`, PennyLane `0.45.1`, scikit-learn `1.9.1`, LightGBM `4.7.0`, ReportLab `5.1.2`, pytest `9.2.0` (`requirements-phase4.txt`).

---

## 1. Automated Verification & Test Suite Results (`pytest tests -v`)

All **21 automated tests** across Phase 2 legacy invariants and Phase 4 modular suites executed cleanly (`21 passed in 92.51s (0:01:32)`, `0` failed, `0` skipped, `0` warnings):

| Test Suite File | Test Cases Covered | Latest Verified Outcome |
|---|---|---|
| [`tests/test_data_integrity.py`](../../tests/test_data_integrity.py) | `1` test — sample uniqueness & processed asset existence | **PASSED** (`1/1`) |
| [`tests/test_labels.py`](../../tests/test_labels.py) | `1` test — nullable `Int64` `<NA>` censoring & exact horizon bounds | **PASSED** (`1/1`) |
| [`tests/test_splits.py`](../../tests/test_splits.py) | `1` test — `0` `plot_UID` & `leaf_UID` overlap across splits | **PASSED** (`1/1`) |
| [`tests/test_temporal_alignment.py`](../../tests/test_temporal_alignment.py) | `2` tests — `168h`/`336h` strict weather causality (`< floor(t0_utc, 'h')`) & `t0 < first_lesion` | **PASSED** (`2/2`) |
| [`tests/data/test_phase4_data.py`](../../tests/data/test_phase4_data.py) | `7` tests — immutable SHA-256 verification, mask-path runtime rejection, forbidden feature allowlist guard, train-only scaler & metadata isolation, constrained neutral-chroma/edge-band white-mark suppression, causal sequence indexing | **PASSED** (`7/7`) |
| [`tests/evaluation/test_metrics_and_calibration.py`](../../tests/evaluation/test_metrics_and_calibration.py) | `3` tests — PR-AUC/ROC-AUC/Brier/ECE/lead-time exactness, validation threshold grid search, cluster bootstrap & paired p-values | **PASSED** (`3/3`) |
| [`tests/models/test_models_and_quantum.py`](../../tests/models/test_models_and_quantum.py) | `4` tests — PennyLane VQC forward bounds & backprop gradient flow (`theta.grad`), `E5` vs `E6` parameter budget parity (`<= 60` params diff), Track A forward shapes & seed determinism, Track B attention normalization | **PASSED** (`4/4`) |
| [`tests/integration/test_end_to_end_smoke.py`](../../tests/integration/test_end_to_end_smoke.py) | `2` tests — Track A mini end-to-end quantum training/checkpointing/thresholding roundtrip, Track B chronological split & embargo isolation | **PASSED** (`2/2`) |

---

## 2. Dataset Integrity Validation Checksum & Manifest Verification

Running `.venv\Scripts\python.exe -m src.validation.integrity` verified `overall_passed: true` across all **`1,628`** Track A samples ([`data/processed/phase4/phase4_data_validation_report.json`](../../data/processed/phase4/phase4_data_validation_report.json)):
- `upstream_samples_immutable`: `SHA-256 = 69bead687bd54fad9095b11a5fbca9434a80ffd7bf608970691de871cd39a3ab` (`passed: true`)
- `split_disjointness`: `primary_plot_overlap = 0`, `primary_leaf_overlap = 0`, `cross_year_plot_overlap = 0`
- `horizon_censoring_exact`: `error_count = 0` across `H3`, `H5`, `H7` (`14 / 21 / 26` `<NA>` censored rows)
- `mask_integrity_and_exclusion`: `n_other_pixels = 0`, `non_rgb_image_paths = 0`
- `longitudinal_sequence_causality`: `1,628 / 1,628` strictly `t <= t0`
- `weather_causality_and_shape`: `1,628 / 1,628` verified (`3,256` CSV files, `0` future rows)

---

## 3. Deterministic Reproduction Commands

```powershell
# 1. Build Phase 4 stratified manifests and run full integrity verification
.venv\Scripts\python.exe -m src.data.audit_strata
.venv\Scripts\python.exe -m src.validation.integrity

# 2. Run Track A Classical Tabular Baselines (E0-E4 across H3/H5/H7 & both protocols)
.venv\Scripts\python.exe -m src.training.run_tabular_baselines

# 3. Run Track A Deep Neural & Matched Quantum Attention Suite (primary + year_generalization)
.venv\Scripts\python.exe -m src.training.run_deep_and_quantum
.venv\Scripts\python.exe -m src.training.run_year_gen_multiseed

# 4. Run Isolated Track B Real-Only IoT Benchmarks (AgriDataValue + Lecce 5-Sector Soil)
.venv\Scripts\python.exe -m src.training.run_track_b_iot

# 5. Run Grad-CAM Saliency Audit, Subgroup Breakdown, Plots, Completion Matrix, PDF & Pytest
.venv\Scripts\python.exe -m src.evaluation.error_and_interpretability
.venv\Scripts\python.exe -m src.evaluation.subgroup_and_error_analysis
.venv\Scripts\python.exe -m src.evaluation.plotting_and_audit
.venv\Scripts\python.exe -m src.evaluation.build_audit_package
.venv\Scripts\python.exe -m pytest tests -v
```
