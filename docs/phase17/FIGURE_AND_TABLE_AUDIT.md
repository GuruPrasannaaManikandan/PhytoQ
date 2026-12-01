# Phase 17 Figure and Table Audit

## 1. Figures (`paper/FIGURES/`)
| File | Topic | Source Basis | Status |
|---|---|---|---|
| `fig01_architecture_overview.png` | PhytoQ software-only two-track & causal pipeline | Verified codebase (`src/pipeline.py`, `src/models/quantum_layers.py`) | GENERATED |
| `fig02_model_benchmark_horizons.png` | Primary `S0` test PR-AUC & ROC-AUC across `H3`, `H5`, `H7` | `runs/final_phase16/` & `docs/phase16/FINAL_RESULTS_TABLES.csv` | GENERATED |
| `fig03_quantum_vs_classical_comparison.png` | Paired QML vs matched classical attention (`4q/6q`) & runtime | `p5_qml_paired_comparisons.csv` | GENERATED |
| `fig04_cross_year_and_modality_drop.png` | Cross-year transfer & modality-drop ablations (`Cohort_B`) | `runs/final_phase16/` & `docs/phase16/FINAL_RESULTS_TABLES.csv` | GENERATED |
| `fig05_interpretability_audit.png` | Grad-CAM leaf vs background attribution (`N=71`) & attention entropy | `p5_int01_gradcam_cohort_stats.csv`, `p5_int01_attention_diagnostics.csv` | GENERATED |

## 2. Tables (`paper/TABLES/`)
| File | Contents | Status |
|---|---|---|
| `table01_main_results_summary.csv` | Primary `S0` (`n=238`) model benchmark across `H3/H5/H7` | GENERATED |
| `table02_classical_baselines.csv` | Classical baselines (`logreg`, `lightgbm`, handcrafted vs ResNet) | GENERATED |
| `table03_qml_paired_comparisons.csv` | All 12 paired QML vs matched classical statistical tests | GENERATED |
| `table04_modality_drop_ablations.csv` | `Cohort_B` modality-drop (`Full` vs `Drop_RGB` vs `Drop_Weather`) | GENERATED |
| `table05_cross_year_generalization.csv` | `2023 -> 2024` and `2024 -> 2023` zero-overlap transfer | GENERATED |
| `table06_zenodo_external_oof.csv` | Track B independent IoT benchmark OOF results | GENERATED |
| `table07_strict_cohort_cv.csv` | Strict `Cohort_B` (`n=663` OOF) cross-validation metrics | GENERATED |
