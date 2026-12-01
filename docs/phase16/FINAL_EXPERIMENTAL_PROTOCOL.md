# Phase 16 — Final Locked Experimental Protocol

**Protocol Version:** `1.0.0-final-software-only`  
**Effective Date:** 2026-11-30  

## 1. Research Questions
- **RQ1 (Multimodal Emergence Forecasting):** Can longitudinal leaf RGB imagery and causal meteorological dynamics (`t < t0`) forecast foliar disease emergence before a defined visible-lesion threshold at `H3` (`+3d`), `H5` (`+5d`), and `H7` (`+7d`)?
- **RQ2 (Modality Contribution):** What are the individual and fused contributions of RGB imagery versus meteorological dynamics?
- **RQ3 (Quantum-Classical vs. Classical):** Under parameter-matched and fair input conditions, does a data-reuploading Variational Quantum Circuit (`E6`, PennyLane `default.qubit`) outperform or perform equivalently to parameter-matched classical attention (`E5`)?
- **RQ4 (Cross-Year & External Generalization):** How do models generalize from `2023` to `2024`, under strict cohort restrictions (`Cohort B`, `Cohort C`), under computational perturbations, and on external wheat imagery (Zenodo)?

## 2. Dataset, Cohorts & Splits
- **Primary Dataset:** ETH Zürich *SympAtique* longitudinal wheat RGB + MeteoSwiss KLO meteorology (`1,628` pre-lesion origins, `260` leaves, `72` plots; `2023`: `936`, `2024`: `692`).
- **Strict Cohorts:** Primary (`1,628`), Cohort B (`strict_mask85_zero`, no prior `class 85` lesion pixels), Cohort C (`strict_clean_leaf`, zero `85/127/170/212/255` pixels).
- **Splits:** `primary_plot_grouped` (zero plot/leaf overlap) and `year_generalization_23_to_24` (`2023` train/val -> `2024` test).
- **Isolated Secondary Benchmarks:** Track B AgriDataValue & Lecce IoT (never merged with Track A); External Zenodo Wheat (`5`-fold CV).
- **Evaluation & Statistics:** AUROC, PR-AUC (AUPRC), F1, Brier score, ECE, plot-cluster bootstrap (`1,000` resamples), paired plot-cluster tests, and Holm-Bonferroni multiple-testing correction.
