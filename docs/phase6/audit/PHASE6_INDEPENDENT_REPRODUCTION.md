# PHYTOQ — PHASE 6 PART B: INDEPENDENT REPRODUCTION OF CORE RESULTS

**Audit Date:** 2026-11-28  
**Independent Scripts:**  
- [`p6_part_bd_independent_data_and_biology.py`](../scripts/p6_part_bd_independent_data_and_biology.py) (`P6-B3-D-01`)  
- [`p6_part_bf_reproduction_and_stats.py`](../scripts/p6_part_bf_reproduction_and_stats.py) (`P6-B-F-01`)  
- [`p6_part_eg_external_and_interpretability.py`](../scripts/p6_part_eg_external_and_interpretability.py) (`P6-E-G-01`)  
**Result Artifacts:** [`p6_b1_b2_reproduction.csv`](../results/p6_b1_b2_reproduction.csv), [`p6_b4_cross_year_repro.csv`](../results/p6_b4_cross_year_repro.csv), [`p6_b5_qml_repro.csv`](../results/p6_b5_qml_repro.csv), [`p6_e_zenodo_repro_oof.csv`](../results/p6_e_zenodo_repro_oof.csv).

Every comparison below contrasts the Phase 5 published value with an **independent from-scratch Phase 6 execution** starting from `samples.csv`, raw masks (`data/processed/rgb/masks/`), hourly weather CSVs, cached ResNet embeddings, and raw Zenodo `.zip` archives.

---

## 1. Part B1 & B2 — Strict Cohort B (`N=670`) & Cohort C (`N=326`) 5-Fold Plot-Grouped CV

| Metric | Phase 5 Reported | Phase 6 Reproduced | Difference | Status |
|---|---:|---:|---:|---|
| `Cohort B` sample / leaf / plot count | `670 / 186 / 56` | `670 / 186 / 56` | `0` | **Reproduced** |
| `Cohort B H3` valid / pos (`prevalence`) | `663 / 140` (`0.2112`) | `663 / 140` (`0.2112`) | `0.0000` | **Reproduced** |
| `Cohort B H3`: `dummy_rate` PR-AUC | `0.2088` | `0.2088` | `0.0000` | **Reproduced** |
| `Cohort B H3`: `E1_weather_logreg` PR / ROC | `0.4074 / 0.7559` | `0.4074 / 0.7559` | `0.0000 / 0.0000` | **Reproduced** |
| `Cohort B H3`: `E1_weather_lgbm` PR / ROC | `0.3556 / 0.7353` | `0.3556 / 0.7353` | `0.0000 / 0.0000` | **Reproduced** |
| `Cohort B H3`: `E3_metadata_logreg` PR / ROC | `0.2870 / 0.6447` | `0.2870 / 0.6447` | `0.0000 / 0.0000` | **Reproduced** |
| `Cohort B H3`: `E1_weather_gru_14d` PR / ROC | `0.3803 / 0.7356` | `0.3803 / 0.7356` | `0.0000 / 0.0000` | **Reproduced** |
| `Cohort B H3`: `E2_rgb_resnet_t0` PR / ROC | `0.3245 / 0.6767` | `0.3245 / 0.6767` | `0.0000 / 0.0000` | **Reproduced** |
| `Cohort B H3`: `E2_rgb_resnet_seq4` PR / ROC | `0.3580 / 0.7039` | `0.3580 / 0.7039` | `0.0000 / 0.0000` | **Reproduced** |
| `Cohort B H3`: `E5_matched_cattn_4d` PR / ROC | `0.3388 / 0.6744` | `0.3388 / 0.6744` | `0.0000 / 0.0000` | **Reproduced** |
| `Cohort B H3`: `E6_quantum_attn_4q` PR / ROC | `0.3505 / 0.6852` | `0.3505 / 0.6852` | `0.0000 / 0.0000` | **Reproduced** |
| `Cohort B H5`: `E1_weather_lgbm` PR / ROC | `0.6800 / 0.7289` | `0.6800 / 0.7289` | `0.0000 / 0.0000` | **Reproduced** |
| `Cohort B H5`: `E1_weather_gru_14d` PR / ROC | `0.6617 / 0.7129` | `0.6617 / 0.7129` | `0.0000 / 0.0000` | **Reproduced** |
| `Cohort B H5`: `E2_t0` / `E2_seq4` PR-AUC | `0.6418 / 0.6531` | `0.6418 / 0.6531` | `0.0000 / 0.0000` | **Reproduced** |
| `Cohort B H7`: `E1_weather_gru_14d` PR / ROC | `0.8438 / 0.7703` | `0.8438 / 0.7703` | `0.0000 / 0.0000` | **Reproduced** |
| `Cohort B H7`: `E2_t0` / `E2_seq4` PR-AUC | `0.7733 / 0.7839` | `0.7733 / 0.7839` | `0.0000 / 0.0000` | **Reproduced** |
| `Cohort C` sample / leaf / plot (`C1==C2`) | `326 / 160 / 49` | `326 / 160 / 49` | `0` | **Reproduced** |
| `Cohort C H3`: `dummy` / `E1_LR` / `E1_GRU` / `E2_seq4` PR | `0.0742 / 0.1638 / 0.1535 / 0.2184` | `0.0742 / 0.1638 / 0.1535 / 0.2184` | `0.0000` | **Reproduced** |
| `Cohort C H5`: `dummy` / `E1_LR` / `E5` / `E6` PR-AUC | `0.3165 / 0.4068 / 0.3826 / 0.4209` | `0.3165 / 0.4068 / 0.3826 / 0.4209` | `0.0000` | **Reproduced** |
| `Cohort C H7`: `dummy` / `E1_LR` / `E2_seq4` PR-AUC | `0.5078 / 0.6138 / 0.6072` | `0.5078 / 0.6138 / 0.6072` | `0.0000` | **Reproduced** |

*(Clarification uncovered: Phase 6 `E6_quantum_attn_4q` ran explicitly with `entanglement="ring"` and matched `p5_str02_03_strict_retrained_cv.csv` to `1e-15`, showing that the stored `P5-STR-02` CSV was generated under `"ring"` entanglement rather than `"linear"` as surmised in the Phase 5 footnote.)*

---

## 2. Part B3 & B4 — Cross-Year (`2023 -> 2024`) Generalization & Recalibration

| Metric | Phase 5 Reported | Phase 6 Reproduced | Difference | Status |
|---|---:|---:|---:|---|
| Year partition (`2023` train+val vs `2024` test, plot overlap) | `936 / 692`, `0` overlap | `936 / 692`, `0` overlap | `0` | **Reproduced** |
| `Year-Gen H3`: `E1_weather_gru_14d` PR / ROC (fresh retrain) | `0.7180 / 0.8130` | `0.7180 / 0.8130` | `0.0000 / 0.0000` | **Reproduced** |
| `Year-Gen H5`: `E1_weather_gru_14d` PR / ROC (fresh retrain) | `0.9024 / 0.8645` | `0.9024 / 0.8645` | `0.0000 / 0.0000` | **Reproduced** |
| `Year-Gen H7`: `E1_weather_gru_14d` PR / ROC (fresh retrain) | `0.9480 / 0.9283` | `0.9480 / 0.9283` | `0.0000 / 0.0000` | **Reproduced** |
| `Year-Gen H3/H5/H7`: `E2_rgb_resnet_seq4` PR (fresh retrain) | `0.6117 / 0.8555 / 0.8500` | `0.6117 / 0.8555 / 0.8500` | `0.0000` | **Reproduced** |
| `2024 Cohort C1` (`N=80`): `E1_GRU` vs `E2_seq4` `H5` PR | `0.6667` vs `0.1877` | `0.6667` vs `0.1877` | `0.0000` | **Reproduced** |
| `2024 Cohort C1` (`N=80`): `E1_GRU` vs `E2_seq4` `H7` PR | `0.7000` vs `0.1326` | `0.7000` vs `0.1326` | `0.0000` | **Reproduced** |
| `Year-Gen H3` `E6_s42` Raw -> `2023`-Platt `ECE` | `0.1462 -> 0.2137` | `0.1462 -> 0.2137` | `0.0000` | **Reproduced** |
| `Year-Gen H5` `E6_s42` Raw -> `2023`-Platt `ECE` | `0.0927 -> 0.1389` | `0.0927 -> 0.1389` | `0.0000` | **Reproduced** |

---

## 3. Part B5 — Multi-Seed `E5` vs `E6` Central Comparison & QNode Overhead (`Primary S0`)

| Metric | Phase 5 Reported | Phase 6 Reproduced | Difference | Status |
|---|---:|---:|---:|---|
| `H3 E5_cattn_4d` `3s` PR-AUC (`42/1337/2026` mean) | `0.5877` | `0.5877` | `0.0000` | **Reproduced** |
| `H3 E6_qattn_4q` `3s` PR-AUC (`42/1337/2026` mean) | `0.6033` | `0.6033` | `0.0000` | **Reproduced** |
| `H3 E5_cattn_6d` `3s` PR-AUC (`42/1337/2026` mean) | `0.6378` | `0.6378` | `0.0000` | **Reproduced** |
| `H3 E6_qattn_6q` `3s` PR-AUC (`42/1337/2026` mean) | `0.6158` | `0.6158` | `0.0000` | **Reproduced** |
| `H5 E5_cattn_4d` / `E6_qattn_4q` `3s` PR-AUC | `0.8120 / 0.7946` | `0.8120 / 0.7946` | `0.0000` | **Reproduced** |
| `H5 E5_cattn_6d` / `E6_qattn_6q` `3s` PR-AUC | `0.7945 / 0.8332` | `0.7945 / 0.8332` | `0.0000` | **Reproduced** |
| `H3 4q vs 4d` / `6q vs 6d` paired PR `p`-value | `0.857 / 0.920` | `0.850 / 0.910` (`1,000` boot) | `<= 0.010` (`seed/boot`) | **Reproduced** |
| `H5 4q vs 4d` / `6q vs 6d` paired PR `p`-value | `0.760 / 0.137` | `0.814 / 0.128` (`1,000` boot) | `<= 0.054` (`n_boot`) | **Reproduced** |
| `E6_4q` QNode token-vector evals (`H3 / H5` mean) | `~99,616 / ~150,267` | **`124,944 / 186,640`** (`384–688` batched calls) | `+25%` (`P5` omitted val+test) | **Partially reproduced** |
| External `Zenodo` `LogReg 28d` OOF `PR / ROC` | `0.9875 / 0.9588` | `0.9875 / 0.9588` | `0.0000` | **Reproduced** |
| External `Zenodo` `E5` vs `E6` (`3s` ens.) `PR / ROC (p)` | `0.9724 / 0.9163` vs `0.9826 / 0.9442 (p=0.010)` | `0.9752 / 0.9258` vs `0.9819 / 0.9426 (p=0.090 PR, 0.084 ROC)` | `s1337` CPU thread diff (`0.9097 -> 0.9706`) | **Partially reproduced** |
| `224x224` `H3 Seq4` `Cohort A/B` w/o vs w/ mark supp. | `0.6276 / 0.5369` (unsupp) | `0.6037 / 0.4963` (suppressed) | `-0.0239 A / -0.0406 B` | **Partially reproduced** |
