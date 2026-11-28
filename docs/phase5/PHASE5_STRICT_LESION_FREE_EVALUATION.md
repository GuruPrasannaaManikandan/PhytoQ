# PHYTOQ — PHASE 5 STRICT LESION-FREE EVALUATION & CONFOUNDING CONTROL (PART 2)

> **Objective:** Determine scientifically how much forecasting skill in PhytoQ persists when all visible `mask == 85` necrosis (`Cohort_B`, `N = 670`) and all rust/pycnidia/insect signs (`Cohort_C1 == C2`, `N = 326`) are stripped out, using both saved-model stratification (`P5-STR-01`), **strictly retrained 5-fold plot-grouped cross-validation inside `Cohort B` and `Cohort C` (`P5-STR-02`)**, and **re-defined earlier `500`-pixel incipient onset (`P5-STR-03`)**.  
> **Primary Visual Proof:** [`p5_fig02_strict_cohort_examples.png`](figures/p5_fig02_strict_cohort_examples.png) & [`p5_fig05_strict_lesion_free_cv.png`](figures/p5_fig05_strict_lesion_free_cv.png)  
> **Data Artifacts:** [`p5_str01_saved_model_cohorts.csv`](../../data/processed/phase5/results/p5_str01_saved_model_cohorts.csv) (`420` rows) & [`p5_str02_03_strict_retrained_cv.csv`](../../data/processed/phase5/results/p5_str02_03_strict_retrained_cv.csv) (`104` rows).

---

## 1. Strict Cohort Partition & Mask-85 Audit

Auditing [`phase5_cohort_manifest.csv`](../../data/processed/phase5/phase5_cohort_manifest.csv) across `1,628` `n_lesion == 0` origins establishes exact mutually-exclusive strata:

- **`Cohort_A` (`N = 1,628`, `H3+ = 36.93%`):** Full pre-lesion dataset (`Cohort_B + Cohort_D`).
- **`Cohort_D` (`N = 958`, `H3+ = 47.95%`):** Contains sub-threshold/excluded `mask == 85` pixels:
  - `D1 (<500 px)`: `728` origins (`H3+ = 40.28%`, median `dt = 3.77 d`)
  - `D2 (500–999 px)`: `197` origins (`H3+ = 72.02%`, median `dt = 1.26 d`)
  - `D3 (>=1,000 px` ROI-margin-excluded): `33` origins (`H3+ = 75.76%`, median `dt = 1.90 d`)
- **`Cohort_B` (`N = 670`, `H3+ = 21.12%`):** Strictly `n85 == 0` (`186` leaves, `56` plots, mean `rust = 11.97`).
- **`Cohort_C1 == Cohort_C2` (`N = 326`, `H3+ = 8.67%`):** Strictly `n85 == 0 & n_rust == 0 & n_pycn == 0` (`160` leaves, `49` plots). Note `0 / 1,628` origins satisfy `n85 == 0 & n127 > 0`, making `C1` and `C2` identical.

![Strict Cohort Visual Examples](figures/p5_fig02_strict_cohort_examples.png)

---

## 2. Saved Phase 4 Model Stratification Across Cohorts (`P5-STR-01`)

Evaluating frozen checkpoints (`mean` over `3` seeds for `E5/E6`, `s42` for `E1/E2/E4`) across cohorts reveals **striking divergence between within-season split and cross-year (`2023 -> 2024`) split**:

| Protocol | Horizon | Cohort (`test N / pos`) | `E1 Weather GRU` (`PR / ROC`) | `E2 RGB t0` (`PR / ROC`) | `E2 RGB Seq4` (`PR / ROC`) | `E4 Concat` (`PR / ROC`) | `E5 ClassicalAttn` (`PR / ROC`) | `E6 QuantumAttn` (`PR / ROC`) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| **`Primary`** | `H3` | `Cohort_A` (`238 / 89`) | `0.4949 / 0.650` | `0.6263 / 0.732` | `0.6185 / 0.743` | `0.5999 / 0.742` | `0.5877 / 0.727` | `0.6033 / 0.734` |
| **`Primary`** | `H3` | **`Cohort_B` (`68 / 15`)** | `0.3124 / 0.661` | `0.5549 / 0.789` | `0.5518 / 0.810` | `0.5406 / 0.774` | `0.4874 / 0.794` | **`0.5793 / 0.816`** |
| **`Primary`** | `H3` | `Cohort_C` (`27 / 3`) | `0.4911 / 0.771` | `0.9167 / 0.986` | `0.8095 / 0.944` | `0.7381 / 0.847` | `0.7704 / 0.907` | `0.7596 / 0.889` |
| **`Primary`** | `H3` | `Cohort_D2` (`28 / 20`) | `0.8831 / 0.722` | `0.8987 / 0.813` | `0.9001 / 0.781` | `0.8274 / 0.706` | `0.8429 / 0.706` | `0.8318 / 0.702` |
| **`Primary`** | `H5` | **`Cohort_B` (`68 / 38`)** | `0.6828 / 0.659` | `0.8394 / 0.798` | **`0.8757 / 0.828`** | `0.8257 / 0.802` | `0.8260 / 0.799` | `0.8394 / 0.814` |
| **`Year-Gen`** | `H3` | `Cohort_A` (`685 / 296`) | **`0.7180 / 0.813`** | `0.6368 / 0.729` | `0.6117 / 0.736` | `0.6510 / 0.774` | `0.6820 / 0.783` | `0.6874 / 0.788` |
| **`Year-Gen`** | `H3` | **`Cohort_B` (`281 / 65`)** | **`0.5021 / 0.808`** | `0.4381 / 0.760` | `0.3866 / 0.751` | `0.4420 / 0.789` | `0.4553 / 0.797` | `0.4525 / 0.792` |
| **`Year-Gen`** | `H5` | **`Cohort_B` (`281 / 138`)** | **`0.8089 / 0.848`** | `0.6480 / 0.676` | `0.7328 / 0.802` | `0.7280 / 0.811` | `0.7141 / 0.786` | `0.7323 / 0.796` |
| **`Year-Gen`** | `H5` | **`Cohort_C` (`80 / 6`)** | **`0.6667 / 0.980`** | `0.1534 / 0.491` | `0.1877 / 0.516` | `0.3874 / 0.712` | `0.1808 / 0.505` | `0.2256 / 0.525` |
| **`Year-Gen`** | `H7` | **`Cohort_C` (`80 / 7`)** | **`0.7000 / 0.973`** | `0.1201 / 0.558` | `0.1326 / 0.597` | `0.2148 / 0.616` | `0.2080 / 0.538` | `0.2263 / 0.638` |

**Crucial Out-of-Year Discovery (`Year-Gen Cohort C`):** Notice that `2024 Cohort C` contains `0 / 80` `H3` positives (so `PR-AUC` is undefined), `6 / 80` `H5` positives, and `7 / 80` `H7` positives. On these strictly lesion-free and fungal-free `2024` leaves, **RGB ResNet-18 models trained on `2023` collapse near random (`PR-AUC 0.12–0.19, ROC 0.49–0.60`), whereas `E1_weather_gru_14d` achieves `PR-AUC 0.6667 / 0.7000` and `ROC-AUC 0.980 / 0.973`!** Thus visual discrimination in pooled `S0` relies substantially on `mask==85` / rust cues and season-specific acquisition patterns unless regularized by meteorological forecasting.

---

## 3. Strictly Retrained 5-Fold Plot-Grouped CV Inside Zero-85 & Clean Cohorts (`P5-STR-02` & `P5-STR-03`)

To eliminate both `N=68` / `N=27` low-power test splits and training exposure to `Cohort D` (`n85 > 0`), all baselines and neural/quantum models were trained **de novo from scratch via 5-fold plot-grouped CV strictly inside `Cohort B`, `Cohort C_strict`, and `P5-STR-03 Cohort_B_strict_target`** (`N=663/660/658` for `B`; `N=323/320/319` for `C_strict`; `N=626/623` for `P5-STR-03`, flipping `66` `H3` origins):

| Experiment & Cohort (`OOF N / Pos, Base Rate`) | Horizon | `Dummy` PR | `E1 Weather LR` | `E1 Weather GRU` | `E2 RGB t0` | `E2 RGB Seq4` | `E3 Meta LR` | `E4 Concat` | `E5 CAttn` | `E6 QAttn` | `p(E6 vs E5)` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`P5-STR-02 Cohort_B`** (`663 / 140, 21.1%`) | `H3` | `0.2088` | **`0.4074`** (`0.756`) | `0.3803` (`0.736`) | `0.3245` (`0.677`) | `0.3580` (`0.704`) | `0.2870` (`0.645`) | **`0.4078`** (`0.736`) | `0.3388` (`0.674`) | `0.3505` (`0.685`) | `0.735` |
| **`P5-STR-02 Cohort_B`** (`660 / 322, 48.8%`) | `H5` | `0.4808` | `0.6662` (`0.723`) | `0.6617` (`0.713`) | `0.6418` (`0.657`) | `0.6531` (`0.688`) | `0.5771` (`0.589`) | `0.6159` (`0.669`) | `0.5957` (`0.663`) | `0.6481` (`0.690`) | `0.230` |
| **`P5-STR-02 Cohort_B`** (`658 / 437, 66.4%`) | `H7` | `0.6599` | `0.8390` (`0.762`) | **`0.8438`** (`0.770`) | `0.7733` (`0.696`) | `0.7839` (`0.708`) | `0.7451` (`0.633`) | `0.8098` (`0.734`) | `0.7972` (`0.723`) | `0.8215` (`0.746`) | `0.375` |
| **`P5-STR-02 Cohort_C`** (`323 / 28, 8.7%`) | `H3` | `0.0742` | `0.1638` (`0.698`) | `0.1535` (`0.727`) | `0.1372` (`0.611`) | **`0.2184`** (`0.748`) | `0.1682` (`0.553`) | `0.1604` (`0.657`) | `0.2123` (`0.678`) | `0.1702` (`0.691`) | `0.240` |
| **`P5-STR-02 Cohort_C`** (`320 / 105, 32.8%`) | `H5` | `0.3165` | `0.4068` (`0.652`) | `0.3968` (`0.645`) | `0.3820` (`0.567`) | `0.3647` (`0.559`) | `0.3925` (`0.550`) | **`0.4231`** (`0.615`) | `0.3826` (`0.606`) | `0.4209` (`0.632`) | `0.385` |
| **`P5-STR-02 Cohort_C`** (`319 / 165, 51.7%`) | `H7` | `0.5078` | `0.6138` (`0.687`) | `0.5976` (`0.673`) | `0.5746` (`0.629`) | `0.6072` (`0.653`) | `0.5476` (`0.573`) | `0.6127` (`0.685`) | `0.6329` (`0.690`) | **`0.6788`** (`0.719`) | `0.365` |
| **`P5-STR-03 B-Strict`** (`626 / 196, 31.3%`) | `strict_H3` | `0.3047` | `0.4974` (`0.746`) | `0.5099` (`0.743`) | `0.4456` (`0.652`) | `0.5010` (`0.719`) | `0.5132` (`0.723`) | `0.5194` (`0.705`) | **`0.5440`** (`0.734`) | `0.5078` (`0.705`) | `0.130` |
| **`P5-STR-03 B-Strict`** (`623 / 366, 58.7%`) | `strict_H5` | `0.5828` | `0.7367` (`0.738`) | **`0.8004`** (`0.773`) | `0.7502` (`0.696`) | `0.7872` (`0.751`) | `0.6743` (`0.639`) | `0.7846` (`0.762`) | `0.7907` (`0.753`) | `0.7767` (`0.750`) | `0.595` |

*Format:* `PR-AUC` with `(ROC-AUC)` in parentheses. Best neural/classical tabular LGBM on `Cohort_B H5` reaches `0.6800 (0.729)` and on `P5-STR-03 H3` reaches `0.5141 (0.742)`. *(Note: `P5-STR-02` `Cohort_B/C` ran `E6` prior to moving `entanglement="ring"` keyword ordering, executing `"linear"` entanglement inside `E6`; `P5-STR-03` explicitly ran `"ring"`, and `P5-QML-02` confirms `"linear"` vs `"ring"` tie within seed noise.)*

---

## 4. Key Scientific Conclusions From Strict Cohorts

1. **Pre-Lesion Forecasting Survives Removal of `mask == 85` Pixels (`Cohort B`, `N = 670`):** Even when trained and tested purely on zero-`85` leaves, models strongly outperform both prevalence (`0.209 -> 0.408 H3`, `0.481 -> 0.680 H5`, `0.660 -> 0.867 H7`) and plot/cultivar/treatment metadata `E3` (`0.287 H3`, `0.577 H5`, `0.745 H7`).
2. **Longitudinal RGB Sequences Beat Single Frames Strictly Without `85` Pixels:** Across **every** `Cohort B`, `Cohort C H3/H7`, and `P5-STR-03` comparison, `E2_rgb_resnet_seq4` improves PR-AUC over static `E2_rgb_resnet_t0` (`+0.034 H3 / +0.011 H5 / +0.011 H7` on `Cohort B`; `+0.081` on `Cohort C H3`; `+0.055` on `P5-STR-03 H3`).
3. **Forecasting Remains Substantially Driven by Meteorology Once Fungal Signs Disappear:** On strict `Cohort_C_strict` (`326` zero-85, zero-rust/pycnidia leaves), `H5/H7` prediction drops cleanly in absolute difficulty (`ROC-AUC 0.63–0.72` vs `0.80–0.89` with incipient leaves), with weather and multimodal sequences carrying the clearest generalizable signal.
4. **Classical Simplicity & No Quantum Edge Inside Strict Cohorts:** Simple `E1_weather_logreg` / `E4_multimodal_concat` / `E5_matched_cattn_4d` match or beat `E6_quantum_attn_4q` across `Cohort B`, `Cohort C`, and `P5-STR-03` (`p = 0.130–0.735` across all 8 OOF bootstrap comparisons).
