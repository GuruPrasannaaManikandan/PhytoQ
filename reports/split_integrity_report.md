# Split Integrity & Anti-Leakage Report

**Project:** Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction  
**Date:** 2026-11-26  
**Script:** [`create_splits.py`](../scripts/create_splits.py)  
**Outputs:** [`train.csv`](../data/processed/splits/train.csv), [`validation.csv`](../data/processed/splits/validation.csv), [`test.csv`](../data/processed/splits/test.csv), [`split_summary.json`](../data/processed/splits/split_summary.json)

---

## 1. Grouping & Anti-Leakage Rules

In longitudinal agricultural trials, splitting at the frame level leaks leaf morphology and splitting only by `leaf_UID` leaks plot microclimate, inoculum dose, fungicide regime, and cultivar block effects. Therefore:
1. **Primary Split (`split`):** Strictly **plot-grouped (`plot_UID`)** into `train` / `validation` / `test`, stratified by `year` (`2023` vs `2024`) and optimized across 5,000 plot permutations to match **70% / 15% / 15%** sample proportions while preserving **0** shared plots and **0** shared leaves across any pair of splits.
2. **Temporal Generalization Split (`year_split`):** `train_2023` (`2023` season) vs `test_2024` (`2024` season), also having **0** overlapping `plot_UID`s (`28` plots vs `44` plots).

---

## 2. Primary Plot-Grouped Split Summary

| Split | Samples | Sample % | Plots (`plot_UID`) | Leaves (`leaf_UID`) | 2023 / 2024 Samples | H3 (`1` / `0` / Cens) | H5 (`1` / `0` / Cens) | H7 (`1` / `0` / Cens) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **train** | 1,142 | 70.15% | 44 | 180 | 650 / 492 | 423 / 709 / 10 | 701 / 426 / 15 | 853 / 271 / 18 |
| **validation** | 244 | 14.99% | 10 | 39 | 139 / 105 | 84 / 160 / 0 | 151 / 93 / 0 | 188 / 56 / 0 |
| **test** | 242 | 14.86% | 18 | 41 | 147 / 95 | 89 / 149 / 4 | 146 / 90 / 6 | 183 / 51 / 8 |
| **Total** | **1,628** | **100.00%** | **72** | **260** | **936 / 692** | **596 / 1,018 / 14** | **998 / 609 / 21** | **1,224 / 378 / 26** |

---

## 3. Secondary Cross-Year Generalization Split (`train_2023` vs `test_2024`)

| Split | Samples | Plots (`plot_UID`) | Leaves (`leaf_UID`) | H3 (`1` / `0` / Cens) | H5 (`1` / `0` / Cens) | H7 (`1` / `0` / Cens) |
|---|---:|---:|---:|---:|---:|---:|
| **train_2023** | 936 | 28 | 133 | 300 / 629 / 7 | 553 / 371 / 12 | 722 / 199 / 15 |
| **test_2024** | 692 | 44 | 127 | 296 / 389 / 7 | 445 / 238 / 9 | 502 / 179 / 11 |

---

## 4. Automated Isolation Verification

- `split_plot_and_leaf_isolation` in [`validation_report.json`](../data/processed/metadata/validation_report.json): **`plot_overlap = 0`**, **`leaf_overlap = 0`**, **`split_row_sum_matches_samples = true`**.
- [`test_splits.py`](../tests/test_splits.py): **PASSED**.

![Horizon Class Distributions](../data/processed/statistics/figures/class_distributions.png)
