# 00 — Baseline and Repository Inventory (recovery_v2, Part 1)

Recorded 2026-12-12, before any recovery_v2 change to source code.

## 1. Git state

| Item | Value |
|---|---|
| Working branch (new) | `recovery/full-scientific-remediation`, created from `audit/investigation-and-fixes` at `11f303e` |
| Preserved branches | `audit/investigation-and-fixes` (local, and remote at `11f303e`); `main` (local, and remote at `b15e11f`) |
| The 31-file recovery_v1 commit | **Verified:** `11f303e research: add scientific validity recovery audit (R1, R2 tabular, R2 deep/quantum)`, 31 files, +4,500/−1, present on origin |
| Working tree at branch creation | Clean |
| Running experiments | None. No PhytoQ Python process was running when checked. |

recovery_v2 will not push, merge, delete branches or shut down the machine without explicit approval.

## 2. Environment

| Item | Value |
|---|---|
| OS | Windows 11 Home 10.0.26300 |
| CPU / GPU | 22 logical CPUs; no CUDA GPU (no `nvidia-smi`; torch is the `+cpu` build) |
| Python | 3.13.9 (Anaconda) |
| Key packages | torch 2.13.0+cpu, PennyLane 0.45.1 (simulator `default.qubit` only), scikit-learn 1.7.2, lightgbm 4.7.0 (installed during recovery_v1), pandas 2.3.3, numpy 2.4.6 |
| Cached weights | torchvision `resnet18-f37072fd.pth` (ImageNet), in `~/.cache/torch` |

## 3. Inventory

| Category | Location | Contents / status |
|---|---|---|
| Source code | `src/` (96 files), `scripts/` (23 files) | Historical pipeline plus `src/recovery/` and `scripts/recovery/` (v1). Only `src/models/quantum_layers.py` was changed in v1, adding the opt-in `final_rz` flag; the default keeps the historical behaviour. |
| Raw data (gitignored) | `data/raw/longitudinal` (2.1 GB), `data/raw/metadata`, `data/raw/weather` | 1,628 RGB images and 1,628 masks for the 260 v1 leaves. Also ETH `weather_covariates.csv` and MeteoSwiss KLO hourly data. SHA-256 manifests are in `data/raw/recovery_v1_download_manifest*.json`. |
| Normalised metadata (tracked) | `data/processed/metadata/` | `eth_739194_leaf_observations_normalized.csv` (**all 1,029 leaves, 11,768 observations**), plot table, sequence summary, `samples_*.csv` (1,628 v1 samples, 260 leaves) |
| Preprocessed (gitignored) | `data/processed/rgb`, `data/processed/weather` | Regenerated in v1 with the historical scripts; outputs verified identical to the tracked CSVs |
| Labels | `data/processed/metadata/samples_labeled.csv` | H3/H5/H7 labels plus censor status. v1 rebuilt them with 0 mismatches. |
| Feature caches | `runs/recovery_v1/feature_cache/` (gitignored) | ResNet-18 features, hand-crafted RGB features, 14-day weather summaries |
| Model checkpoints | **None found** (no `.pt`/`.pth`/`.pkl`/`.joblib`/`.ckpt` files in the repo) | Historical models were never saved, so results can be reproduced only by retraining |
| Historical results | `runs/final_phase16/` (13 CSVs), `data/processed/phase4/{predictions,results}`, `data/processed/phase5/`, `paper/TABLES`, `paper/FIGURES` | Read-only for recovery_v2 |
| recovery_v1 results | `runs/recovery_v1/` (17 tracked files) | R1, R2 tabular, R2 deep/quantum (225 seed runs) |
| Tests | `tests/` (19 files, including `tests/recovery/`) | See section 4 |
| Manuscripts | `paper/PHYTOQ_MANUSCRIPT.{md,docx,pdf}`, `paper/PHYTOQ_MANUSCRIPT_v2_DRAFT.md` | Kept unchanged |
| Documentation | `docs/` (367 files, 79 MB): phase 3–17, audit, investigation, `docs/recovery/` (v1) | Read-only |
| recovery_v2 outputs | `docs/recovery_v2/`, `runs/recovery_v2/`, `scripts/recovery_v2/` | New |

## 4. Test baseline (full `pytest tests`, 2026-12-12)

**Result: 98 passed, 7 failed.** The run took about 2–4 minutes.

All 7 failures are `FileNotFoundError` on gitignored artefacts that are not present on this machine. None of them is an assertion failure in the logic.

| Failing test | Missing artefact |
|---|---|
| integration/test_end_to_end_smoke::test_track_b_real_loaders_isolation_and_shapes | `data/processed/sensors/agridatavalue_vine_real_only_cleaned.csv` |
| integration/test_inference_and_pipeline::test_phase4_deep_quantum_bundle_roundtrip_and_raw_inference | `runs/phase4/bundles/*.bundle.json` |
| integration/test_inference_and_pipeline::test_inference_blocks_mask_image_and_future_dt | `runs/phase4/bundles/*` |
| integration/test_inference_and_pipeline::test_unified_pipeline_smoke_workflow | phase-4 bundles / sensor CSV |
| integration/test_phase7_acceptance::test_track_a_raw_inference_across_h3_h5_h7 | phase-4 bundles |
| integration/test_phase7_acceptance::test_track_b_raw_csv_inference_isolated | sensor CSV |
| phase5/test_phase5_pipeline::test_zenodo_longitudinal_causal_bounds_and_folds | `data/raw/longitudinal/zenodo_22769969/Plant_Phenomics_Data_and_Models.zip` |

Notes on these failures:
- The Track B sensor data (vine) and the Zenodo data are non-wheat or external sources outside the current wheat scope.
- The phase-4 model bundles were never committed and are not on disk, which is consistent with "no checkpoints found".
- These tests are recorded as **blocked by missing data**, not as passed.

## 5. Verification of the recovery_v1 claims quoted in the brief

All of these were re-read from the CSVs, not from memory.

| Claim | Verified source | Status |
|---|---|---|
| Grouped-CV PR-AUC, date + design: 0.588 / 0.802 / 0.886 | `runs/recovery_v1/recovery_v1_r2_grouped_cv_folds.csv` (25 folds) | Verified in v1. Exact figures are re-exported in doc 04. |
| E6 (quantum) vs E5 (classical), 10 seeds; noVQC as good or better | `recovery_v1_r2_deep_comparisons.csv` | Verified. E6 is significantly worse in year generalisation at H5 and H7. |
| 256/260 selected leaves eventually lesion | `samples_labeled.csv` | Verified. **The full cohort is similar:** 456 of 461 at-risk leaves and 1,024 of 1,029 leaves overall, so the near-universal event is a property of the dataset, not of the selection. |
| 34% of first lesions show pycnidia | normalised observations | Verified (0.340, n=1,024) |
| Final-layer RZ is ineffective | `docs/recovery/04` and `tests/recovery` (function-identical circuit with/without final RZ) | Verified numerically in v1. The analytic proof is given in doc 06 (Part 7). |

## 6. Important new finding from the inventory

The v1 and historical pipeline used **260 of the 461 at-risk leaves**, chosen by a ranking rule (`scripts/select_sequences.py` L132–165):
- it requires ≥3 pre-lesion observations;
- it prefers leaves with more of them;
- it hard-codes 10 leaves.

This biases the cohort towards late onset. The tabular metadata for all 1,029 leaves is already in the repository, so the bias can be measured and removed. See doc 01 §2 and doc 02.


> **Correction appended 2026-12-12 (Stage A audit, `STAGE_A_EVIDENCE_AND_REPRODUCIBILITY_AUDIT.md` §A0).** The 34% pycnidia share is the share at the first lesion image of all 1,024 leaves that ever show a lesion. Most of those leaves were already lesioned at their first image, so that image is not an onset. For the onset images of the 461-leaf at-risk cohort that is actually modelled (456 events), the share with `n_pycn > 0` is **76.3%**. The target remains *first segmenter-detected lesion or damage* (pycnidia are also segmenter outputs). Arguments that rely on '34% of onsets' must use 76.3%. The original text above is unchanged.
