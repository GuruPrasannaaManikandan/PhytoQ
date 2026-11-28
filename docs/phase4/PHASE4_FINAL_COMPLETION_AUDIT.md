# PHYTOQ — PHASE 4 FINAL COMPLETION AUDIT

**Date:** 2026-11-28  
**Audit Scope:** Independent end-to-end verification of Phase 4 deliverables across `src/`, `configs/`, `tests/`, `data/processed/phase4/`, `runs/phase4/`, and `docs/phase4/`.  
**Overall Classification:** **`PHASE 4 COMPLETE WITH DOCUMENTED LIMITATIONS`**

---

## 1. Component Readiness Classification (Section 10 Standard Rubric)

| Component / Deliverable | Assigned Classification | Exact Verified Evidence & Scope |
|---|---|---|
| **1. Environment, Config & Immutability** | **`VERIFIED COMPLETE`** | `.venv/` (`Python 3.13.14`, `torch 2.15.0+cpu`, `pennylane 0.45.1`, `lightgbm 4.7.0`, `reportlab 5.1.2`), [`configs/phase4_base.yaml`](../../configs/phase4_base.yaml), [`requirements-phase4.txt`](../../requirements-phase4.txt). Upstream `samples.csv` (`SHA-256: 69bead687bd54fad...`), `data/raw/`, and Phase 3 docs untouched; zero git commits/pushes. |
| **2. Modular Data Pipeline, Leakage Guards & Manifests** | **`VERIFIED COMPLETE`** | [`src/data/`](../../src/data/), [`src/validation/integrity.py`](../../src/validation/integrity.py), `phase4_data_validation_report.json` (`overall_passed: true` across `1,628` samples & `3,256` weather CSVs), `0` plot/leaf/year split overlap, exact `<NA>` horizon censoring, train-only scalers, mask-path guard, `7/7` data unit tests passing. |
| **3. Mask-85 Source Audit & Stratified Slices** | **`VERIFIED COMPLETE`** | Traced `mask == 85` directly in `MaskAligner.py` (`* 255 / 6`), `05_align_msk.py` (`n_classes=6`), `04_predict.py`, and `SymptomTracker.py` (`# get lesion mask`, `<500/1000 px` & white-dot polygon gates, `placl`). Stratified across `S0` (`1,628`), `S3a` (`1,398`), `S3b` (`670`), `sym0` (`598`), `S3c` (`326`). |
| **4. Track A Classical Baselines (`E0`–`E4`)** | **`VERIFIED COMPLETE`** | `tabular_baselines_summary.csv` (`996` rows), `tabular_feature_importances.json`, deep `WeatherGRU` (`7d/14d`), `ResNet18Seq` (`t0/Seq4/unsupp`), `LightLeafCNN`, `MultimodalConcatNet` executed across `H3/H5/H7`, `primary_plot_grouped` & `year_generalization` (deep baselines single-seed `42`; `E3` confounding diagnosed). |
| **5. Track A Quantum vs Classical (`E5` vs `E6`)** | **`VERIFIED COMPLETE`** | Parameter-matched (`<= 96` params diff) `3`-seed (`42, 1337, 2026`) runs across **both** `primary_plot_grouped` and `year_generalization` (`H3/H5/H7`, `54` checkpoints), circuit specs (`depth=14/18`), peak Python memory (`0.27 vs 0.37 MB`), and `21` cluster bootstrap tests (`PHASE4_QUANTUM_CLASSICAL_COMPARISON.md`). *Note:* `6d/6q` and `noreupload` ablations were scoped to `seed=42` on `primary H3/H5` only. |
| **6. Track B Isolated IoT Benchmarks (`TB-1`, `TB-2`)** | **`VERIFIED COMPLETE`** | Strictly isolated chronological splits with embargoes: `AgriDataValue` (`2020–21` / `2022` / `2023–24`, `down_mildew` & `powdery_mildew`, `1d/3d/7d`, `E5/E6` 3 seeds) and `Lecce` sectors `1, 2, 4, 5` (`24h` soil moisture, `6,607` test rows, single-seed `42` deep/quantum + Ridge/LGBM). |
| **7. Error, Subgroup & Grad-CAM Analysis** | **`VERIFIED COMPLETE`** | `subgroup_breakdown.csv` (`78` cultivar/treatment rows), `error_analysis_fp_fn.json`, and nearest-neighbor mask overlap Grad-CAM audit (`phase4_gradcam_audit.png`, `gradcam_audit_summary.json`). |
| **8. Automated `pytest` Suite** | **`VERIFIED COMPLETE`** | `21 / 21` tests passing (`pytest tests -v`, `40.43s`, `0` failed, `0` skipped, `0` warnings). |
| **9. Completion Package & PDF Report** | **`VERIFIED COMPLETE`** | Updated Markdown/CSV package under `docs/phase4/` (`PHASE4_EXPERIMENT_COMPLETION_MATRIX.csv` `142` rows, `PHASE4_QUANTUM_CLASSICAL_COMPARISON.md`, report + `3.4 MB` ReportLab PDF) with verified SHA-256 inventory. |

---

## 2. Final Artifact Inventory (Paths, Sizes, SHA-256 Prefixes)

| Artifact Path | Size (Bytes) | SHA-256 Prefix (`16 hex`) |
|---|---:|---|
| [`data/processed/metadata/samples.csv`](../../data/processed/metadata/samples.csv) *(Immutable)* | `1,455,863` | `69bead687bd54fad` |
| [`data/processed/phase4/phase4_sample_manifest.csv`](../../data/processed/phase4/phase4_sample_manifest.csv) | `1,608,358` | `967c2aea844e6697` |
| [`data/processed/phase4/phase4_split_manifest.json`](../../data/processed/phase4/phase4_split_manifest.json) | `1,489` | `fc30ca75836c73b8` |
| [`data/processed/phase4/phase4_data_validation_report.json`](../../data/processed/phase4/phase4_data_validation_report.json) | `944` | `47f422c273712cad` |
| [`data/processed/phase4/results/tabular_baselines_summary.csv`](../../data/processed/phase4/results/tabular_baselines_summary.csv) | `333,418` | `356f8e86e714ee94` |
| [`data/processed/phase4/results/tabular_feature_importances.json`](../../data/processed/phase4/results/tabular_feature_importances.json) | `149,428` | `fd8b384776f91288` |
| [`data/processed/phase4/results/deep_and_quantum_summary.csv`](../../data/processed/phase4/results/deep_and_quantum_summary.csv) | `222,377` | `57591e4d30c3d188` |
| [`data/processed/phase4/results/deep_and_quantum_comparisons.csv`](../../data/processed/phase4/results/deep_and_quantum_comparisons.csv) | `4,328` | `f5037cd231b0abbe` |
| [`data/processed/phase4/results/track_b_agridatavalue_results.csv`](../../data/processed/phase4/results/track_b_agridatavalue_results.csv) | `14,886` | `440bfd49afebd473` |
| [`data/processed/phase4/results/track_b_lecce_results.csv`](../../data/processed/phase4/results/track_b_lecce_results.csv) | `781` | `1506e008539cb50c` |
| [`data/processed/phase4/results/subgroup_breakdown.csv`](../../data/processed/phase4/results/subgroup_breakdown.csv) | `15,847` | `83c4714c365bf759` |
| [`data/processed/phase4/results/error_analysis_fp_fn.json`](../../data/processed/phase4/results/error_analysis_fp_fn.json) | `6,561` | `b0a3d2c66956fca5` |
| [`data/processed/phase4/results/gradcam_audit_summary.json`](../../data/processed/phase4/results/gradcam_audit_summary.json) | `990` | `cc5652b07a870e15` |
| [`docs/phase4/figures/phase4_fig1_architecture.png`](figures/phase4_fig1_architecture.png) | `369,349` | `4b4362b2710a23bb` |
| [`docs/phase4/figures/phase4_fig2_model_comparison.png`](figures/phase4_fig2_model_comparison.png) | `104,724` | `0d02b00386685c05` |
| [`docs/phase4/figures/phase4_fig3_strata_sensitivity.png`](figures/phase4_fig3_strata_sensitivity.png) | `201,866` | `683dd1b27159237` |
| [`docs/phase4/figures/phase4_fig4_track_b_results.png`](figures/phase4_fig4_track_b_results.png) | `108,923` | `8cce4d61c7b61e93` |
| [`docs/phase4/figures/phase4_gradcam_audit.png`](figures/phase4_gradcam_audit.png) | `1,168,124` | `99923d8bfebc9d17` |
| [`docs/phase4/PHYTOQ_PHASE4_IMPLEMENTATION_AND_EXPERIMENTAL_REPORT.pdf`](PHYTOQ_PHASE4_IMPLEMENTATION_AND_EXPERIMENTAL_REPORT.pdf) | `3,408,828` | `a45b040e3e76b27e` |
| [`docs/phase4/PHASE4_EXPERIMENT_COMPLETION_MATRIX.csv`](PHASE4_EXPERIMENT_COMPLETION_MATRIX.csv) | `142 rows` | Generated dynamically from verified CSVs & checkpoints |

---

## 3. Why "PHASE 4 COMPLETE WITH DOCUMENTED LIMITATIONS"

Phase 4 passes every engineering, causal anti-leakage, reproducibility, and testing requirement without unresolved blocking defects. The qualification **"WITH DOCUMENTED LIMITATIONS"** accurately reflects intrinsic domain and experimental bounds verified in our audit:
1. Biological infection timestamps (`t_inf`) are absent in the primary ETH dataset (`n_lesion == 0` includes `958/1,628` samples with sub-threshold or margin-excluded `mask == 85` chlorosis/necrosis).
2. Under multi-seed (`42, 1337, 2026`) parameter-matched benchmarking on Track A wheat, `4`-qubit VQC attention (`E6`) exhibits **empirical discrimination parity** with classical attention (`E5`), rather than universal quantum advantage; statistically significant `E6 > E5` multi-seed gains appear only in Track B short-horizon daily disease risk (`AgriDataValue 1d`, where linear `LogReg` still achieves higher PR-AUC).
3. Capacity ablations (`6q/6d`, `noreupload`), `E1/E2/E4` deep baselines, and Track B `Lecce` neural runs used `seed=42`, ultra-pure slice `S3c` (`test=27`) lacks statistical power, and quantum circuits ran on noise-free CPU statevector simulation (`default.qubit`).
