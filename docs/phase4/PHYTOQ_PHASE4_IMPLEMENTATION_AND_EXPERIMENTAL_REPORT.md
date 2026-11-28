# PHYTOQ — PHASE 4 IMPLEMENTATION AND EXPERIMENTAL REPORT

**Project:** PhytoQ — Hybrid Quantum-Classical Multimodal Temporal Framework for Pre-Lesion Foliar Disease Emergence Forecasting  
**Date:** 2026-11-28  
**Repository:** [GuruPrasannaaManikandan/PhytoQ](https://github.com/GuruPrasannaaManikandan/PhytoQ) (`main`, commit `e45cc70`)  
**Phase 4 Verdict:** **`PHASE 4 COMPLETE WITH DOCUMENTED LIMITATIONS`**

---

## 1. Executive Summary & Answers to Core Research Questions

Phase 4 transformed the PhytoQ Phase 2/3 validated ETH Zurich *SympAtique* wheat benchmark and isolated Track B IoT streams into an end-to-end, leak-free, reproducible experimental platform across classical tabular baselines (`E0`–`E4`), deep temporal/visual models (`WeatherGRU`, `ResNet-18`, `LightLeafCNN`, `MultimodalConcat`), parameter-matched classical self-attention (`E5`), and PennyLane variational quantum self-attention (`E6`).

### Direct Evidence-Based Answers to the Eight Research Questions
1. **Does RGB imagery provide predictive information?** **Yes.** Leaf-masked RGB baselines (`E2`) substantially exceed the prevalence dummy (`H3`: `PR-AUC 0.6263–0.6402`, `ROC-AUC 0.7318–0.7914` vs. `0.3740 / 0.5000`; `H5`: `0.8193–0.8420`; `H7`: `0.9191` with `ResNet-18 Seq4`). However, `H3` visual performance decays across `S0 (0.626) -> S3a (0.539) -> S3b (0.555)` and drops on `sym0` (`0.390` for `t0`), showing that part of RGB predictability derives from incipient chlorosis/rust/margin damage (`mask == 85`) already present in `n_lesion == 0` frames.
2. **Does meteorological data provide additional predictive information?** **Yes.** Causal 14-day meteorology (`E1 WeatherRF`: `H3 PR=0.5622, ROC=0.7470`; `WeatherGRU_14d` > `7d`: `H3 PR=0.4949` vs `0.4074`) predicts emergence above chance, rises to **`PR-AUC 0.8095` (`LGBM`) / `0.7000` (`WeatherGRU_14d`) inside fruiting-body-free `sym0` (`H3`)**, and transfers strongly across unseen years (`2023 -> 2024`: `WeatherGRU_14d H3=0.7180, H5=0.9024, H7=0.9480`).
3. **Does multimodal fusion improve forecasting?** **Yes relative to weather-only on mixed pre-lesion trajectories, and synergistically inside clean `sym0 H5`.** `E6` and `E5` surpass weather-only `WeatherGRU_14d` on `primary S0 ROC-AUC` (`H3 +0.087, p=0.020`; `H5 +0.125, p<0.001`), and multimodal `E4_concat / E5 / E6` beat both `E1` (`0.4225`) and `E2_t0` (`0.5456`) on clean `sym0 H5` (`0.7137 / 0.6551 / 0.6672`). On pooled `S0`, visual `ResNet-18` alone already matches multimodal accuracy (`H7 Seq4 = 0.9191`) because visual symptoms dominate late-stage frames.
4. **Does quantum attention outperform matched classical attention?** **Not universally.** Under exact parameter-matched `3`-seed comparison on Track A (`d_bot=4`), `E6` (`68,475` params) and `E5` (`68,507` params) are at **statistical parity** on `primary_plot_grouped` (`H3 0.6033 vs 0.5877`; `H5 0.7946 vs 0.8120`; `H7 0.8907 vs 0.8974`) and `year_generalization` (`H3 0.6874 vs 0.6820`; `H5 0.8583 vs 0.8426`; while `E5` leads on `H7`: `0.9017 vs 0.8833`). On Track B `AgriDataValue H=1d`, `E6` (`4,377` params) beats `E5` (`4,409` params) across all `3` seeds, though linear `LogReg` still outperforms both.
5. **Is any observed difference statistically supported?** **Only selectively.** Paired plot-cluster bootstrap tests confirm `E6` vs `E5` is **non-significant** on Track A `primary S0` (`p = 0.793–0.853`) and `year_gen H3/H5` (`p = 0.688 / 0.128`), whereas **`E5 > E6` on `year_gen H7` (`delta PR = -0.0496, p < 0.001`)**, and **`E6 > E5` on Track B `AgriDataValue 1d` (`down_mildew +0.182, p < 0.001`; `powdery_mildew +0.141, p = 0.005`)**. Single-seed `s42` advantages (`year_gen H5 +0.0526`, `6q H5 0.847 vs 0.816`) are explicitly classified as non-conclusive exploratory signals.
6. **How well does the model generalize across years (`2023 -> 2024`, `936 -> 692`, `0` shared plots)?** Strongly: `E1 WeatherGRU_14d` reaches `H3 PR=0.7180 / ROC=0.8130`, `H5 0.9024 / 0.8645`, `H7 0.9480 / 0.9283`; `E5`/`E6` achieve `H3 ~0.682–0.687`, `H5 ~0.843–0.858`, `H7 ~0.883–0.902`.
7. **What limitations remain?** Unobserved biological inoculation (`t_inf`); `mask == 85` incipient/margin lesions inside `958/1,628` `n_lesion == 0` samples; confounding in `E3_metadata` from `obs_index_in_seq` and `day_of_year`; small test sizes in ultra-pure strata (`S3b N=68`, `S3c N=27`); single-seed ablations (`6d/6q/noreupload`, `Lecce`); CPU statevector quantum simulation overhead (`1.7–3.2x` slower, no hardware noise); absence of soil sensors in ETH wheat (`Track B` isolated).
8. **What scientific claims can PhytoQ currently defend?** PhytoQ defends a **verified, leak-free, reproducible multimodal forecasting benchmark** demonstrating that causal meteorology + longitudinal RGB sequence modeling forecasts wheat foliar lesion emergence `1–7` days ahead across plot-disjoint and cross-year splits, while establishing rigorously that parameter-matched `4`-qubit VQC attention achieves **empirical parity (not universal superiority)** against matched classical attention on primary wheat splits alongside targeted gains in short-horizon daily environmental forecasting (`Track B 1d`) and cross-year probability calibration (`H3/H7 ECE`).

---

## 2. Mask-Value-85 Source Verification, Data Integrity & Leakage Protocol

Direct source inspection of upstream ETH pipelines ([`MaskAligner.py`](../../research/source_links/sympathique-wheat/Processors/MaskAligner.py), [`05_align_msk.py`](../../research/source_links/sympathique-wheat/05_align_msk.py), [`04_predict.py`](../../research/source_links/sympathique-wheat/04_predict.py), [`SymptomTracker.py`](../../research/source_links/sympathique-wheat/Processors/SymptomTracker.py)) proves:
- `MaskAligner.transform_mask` encodes classes `0..6` via `(complete.astype("uint32")) * 255 / 6`: `0=background`, `42=healthy leaf`, **`85 = LESION / LeafDamage (int(2*255/6))`**, `127=insect damage`, `170=powdery mildew (0 px in cohort)`, `212=pycnidia`, `255=rust`.
- `SymptomTracker.py` extracts `n_lesion` (`# get lesion mask: frame = np.where(frame_ == 85, 255, 0)`) **only after** size-thresholding (`<500 px`, morphological open/close, `<1000 px`) AND keypoint-polygon ROI multiplication (`seg = seg * leaf_mask`), while `placl` includes **all** `85` pixels. Spot check on `ESWW0070087_8__20230531_101329` confirms `n85 = 3,599` (RGB mean `[149.8, 140.5, 101.8]` yellow-tan vs `[63.0, 90.9, 75.3]` green `42`), `n_lesion_at_t0 = 0`, and `placl_at_t0 = 0.0011349`.
- **Anti-Leakage & Label Validity:** Masks never enter models (`assert_non_mask_path`), preventing mask-ID leakage, while `S3a` (`n85_max_cc < 500`, `1,398`), `S3b` (`n85 == 0`, `670`), and `sym0` (`598`) prevent inflated claims from sub-threshold/margin lesions.

### Track A & Track B Split Isolation Summary
- **Track A Primary (`1,628` origins, `260` leaves, `72` plots):** `train=1,142 / val=244 / test=242`, `0` plot/leaf overlap. Right-censored `<NA>` preserved (`H3: 14`, `H5: 21`, `H7: 26`). All `11` sub-day (`<0.5 d`) origins lie in `train (9)` and `val (2)`, `0` in `test`.
- **Track A Year Gen (`2023 -> 2024`):** `train_2023 = 936` (`28` plots, `4` plots held out inside `2023` for early stopping) -> `test_2024 = 692` (`44` plots), `0` plot overlap. All `TrainOnlyScaler` & `MetadataEncoder` statistics fit exclusively on training indices.
- **Track B Isolation:** Strictly separate (`AgriDataValue` daily `2020-21` `641` -> `2022` `336` -> `2023-24` `464/462/458` with `>= 28`-day boundary gap; `Lecce` sectors `1,2,4,5` `31,879 / 6,412 / 6,607` hourly rows with `48h` embargo).

![Figure 1: PhytoQ Phase 4 Hybrid Quantum-Classical Multimodal Architecture](figures/phase4_fig1_architecture.png)

---

## 3. Track A Experimental Results

### 3.1 Classical Tabular Baselines (`E0`–`E4`, Primary `S0` Test Set)

| Experiment | Best Family | `H3` PR / ROC | `H5` PR (Best) | `H7` PR (Best) | Primary Takeaway |
|---|---|---:|---:|---:|---|
| **`E0_prevalence_dummy`** | Constant rate | `0.3740 / 0.5000` | `0.6186` | `0.7821` | Reference prevalence baseline |
| **`E1_weather`** | `RF` / `LGBM` | `0.5622 / 0.7470` | `0.7013` | `0.8789` | Top performer on `sym0 H3` (`0.8095`) |
| **`E2_rgb_handcrafted_supp`** | `LogReg` | `0.6402 / 0.7914` | `0.8177` | `0.9047` | Matches unsuppressed (`0.6376 / 0.7873`) |
| **`E3_metadata`** | `LogReg` | `0.6488 / 0.7322` | `0.8246` | `0.9215` | Confounded by `obs_idx` + DOY; drops to `0.391` in `sym0` |
| **`E4_tab_weather_rgb_supp_meta`** | `LogReg` / `RF` | `0.6036 / 0.6996` | `0.8060` | `0.8764` | High-dim `LGBM` overfits (`H3=0.500`) |

### 3.2 Deep Temporal, Visual, `E5` Classical & `E6` Quantum Attention (`Primary S0`)

| Model (`S0` Test) | `H3` PR-AUC | `H3` ROC-AUC | `H3` ECE | `H5` PR-AUC | `H5` ROC-AUC | `H7` PR-AUC | `H7` ROC-AUC | Params | Mean Train (`s`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`E1_weather_gru_7d`** (`1s`) | `0.4074` | `0.5075` | `0.2885` | `0.6520` | `0.5489` | `0.8833` | `0.6896` | `26,978` | `5.8–24.3` |
| **`E1_weather_gru_14d`** (`1s`) | `0.4949` | `0.6496` | `0.1657` | `0.6840` | `0.5686` | `0.8586` | `0.6241` | `26,978` | `15.7–30.6` |
| **`E2_rgb_lightcnn_e2e`** (`1s`) | `0.5652` | `0.6947` | `0.1558` | `0.7646` | `0.6591` | `0.8690` | `0.6626` | `52,417` | `66.0–68.2` |
| **`E2_rgb_resnet_t0`** (`1s`) | `0.6263` | `0.7318` | `0.0942` | `0.8256` | `0.7368` | `0.8660` | `0.6793` | `24,769` | `0.8–2.8` |
| **`E2_rgb_resnet_seq4`** (`1s`) | `0.6185` | `0.7429` | `0.1352` | `0.8193` | `0.7393` | **`0.9191`** | **`0.7587`** | `39,122` | `1.4–4.3` |
| **`E4_multimodal_concat`** (`1s`) | `0.5999` | `0.7421` | `0.1503` | `0.8176` | `0.7541` | `0.9089` | `0.7447` | `71,971` | `13.9–21.3` |
| **`E5_matched_cattn_4d`** (`3s`) | `0.5877±.023` | `0.7270±.019` | `0.1557` | `0.8120±.036` | `0.7462±.034` | `0.8974±.041` | `0.7315±.065` | `68,507` | `17.2–23.5` |
| **`E6_quantum_attn_4q`** (`3s`) | `0.6033±.027` | `0.7340±.017` | `0.1950` | `0.7946±.043` | `0.7248±.049` | `0.8907±.033` | `0.7289±.056` | `68,475` | `34.5–74.8` |
| **`E5_matched_cattn_6d`** (`1s` abl.) | `0.6472` | `0.7521` | `0.1564` | `0.8159` | `0.7577` | — | — | `69,275` | `19.2–52.2` |
| **`E6_quantum_attn_6q`** (`1s` abl.) | `0.6200` | `0.7619` | `0.1657` | **`0.8471`** | **`0.7762`** | — | — | `69,179` | `44.2–139.4` |

### 3.3 Track A Year Generalization (`train_2023 -> test_2024`) & Paired Statistical Tests

| Horizon | `E1_weather_gru_14d` (`1s`) PR / ROC | `E2_resnet_seq4` (`1s`) PR / ROC | `E5_4d` (`3s` Mean±SD) PR | `E6_4q` (`3s` Mean±SD) PR | `3`-Seed Ens. `Delta PR (E6-E5)` & `p-val` | `3`-Seed `E5 / E6` ECE |
|---|---:|---:|---:|---:|---|---:|
| **`H3`** | `0.7180 / 0.8130` | `0.6117 / 0.7362` | `0.6820±0.030` | `0.6874±0.021` | `-0.0098 [-0.058, 0.038]` (`p=0.6875`) | `0.1505 / 0.1091` |
| **`H5`** | `0.9024 / 0.8645` | `0.8555 / 0.8054` | `0.8426±0.014` | `0.8583±0.027` | `+0.0182 [-0.005, 0.043]` (`p=0.1275`) | `0.1240 / 0.1351` |
| **`H7`** | `0.9480 / 0.9283` | `0.8500 / 0.7343` | `0.9017±0.021` | `0.8833±0.014` | **`-0.0496 [-0.077, -0.016]` (`p<0.001`)** | `0.1804 / 0.1324` |

![Figure 2: Model Discrimination Comparison Across H3, H5, H7](figures/phase4_fig2_model_comparison.png)

---

## 4. Mask-85 Stratified Sensitivity, Subgroups & Grad-CAM Interpretability

| `H3` Mean Test PR-AUC | `S0` (`N=238`) | `S3a` (`max_cc<500`, `199`) | `S3b` (`n85==0`, `68`) | `sym0` (`rust/pycn=0`, `61`) | `S3c` (`la_dam=0`, `27`, descr.) |
|---|---:|---:|---:|---:|---:|
| **`E1_weather_gru_14d`** | `0.4949` | `0.4180` | `0.3124` | **`0.7000`** | `0.4911` |
| **`E2_rgb_resnet_t0`** | `0.6263` | `0.5386` | `0.5549` | `0.3896` | `0.9167` |
| **`E2_rgb_resnet_seq4`** | `0.6185` | `0.5550` | `0.5518` | `0.5436` | `0.8095` |
| **`E5_matched_cattn_4d`** | `0.5877` | `0.4957` | `0.4874` | `0.5223` | `0.7704` |
| **`E6_quantum_attn_4q`** | `0.6033` | `0.5066` | **`0.5793`** | `0.5261` | `0.7596` |

- **Grad-CAM Audit (`phase4_gradcam_audit.png`):** On `ESWW0070105_7` (`n85=2,778, p=0.6147`) and `ESWW0090053_3` (`n85=3,713, p=0.6517`), saliency aligns with upper chlorotic blade margins and damaged streaks; on clean test leaf `ESWW0070112_7` (`n85=0, p=0.3516`), residual upper-border reference dot halos attract focal activations.

![Figure 3: H3 & H5 PR-AUC Sensitivity Across Mask-85 & Symptom Strata](figures/phase4_fig3_strata_sensitivity.png)

![Figure 4: LightLeafCNN Grad-CAM Spatial Attribution Audit](figures/phase4_gradcam_audit.png)

---

## 5. Track B Isolated Real-Only IoT Benchmarks

1. **`AgriDataValue` Real-Only (`2020–21` train / `2022` val / `2023–24` test):**
   - `down_mildew` (`1d/3d/7d`): `Dummy 0.162/0.225/0.299`; `LogReg 0.619/0.807/0.951`; `E6_4q` (`4,377` p) = `0.525/0.720/0.971` vs `E5_4d` (`4,409` p) = `0.428/0.705/0.977` (`H=1d` `E6` wins `3/3` seeds, ensemble `+0.182, p<0.001`).
   - `powdery_mildew` (`1d/3d/7d`): `LogReg 0.594/0.777/0.902`; `E6_4q` = `0.519/0.732/0.978` vs `E5_4d` = `0.421/0.716/0.981` (`H=1d` `E6` wins `3/3` seeds, ensemble `+0.141, p=0.005`).
2. **`Lecce` 5-Sector Real IoT `24h` Soil Moisture (`N_test=6,607`, `48h` embargo):**
   - `Ridge`: **`RMSE=4.016, R2=0.9646`** | `E5_4d` (`4,565` p): `RMSE=11.270, R2=0.7212` | `E6_4q` (`4,533` p): `RMSE=12.062, R2=0.6806` | `LGBM`: `RMSE=36.338, R2=-1.899`.

![Figure 5: Track B AgriDataValue Disease Risk & Lecce Soil Moisture Results](figures/phase4_fig4_track_b_results.png)

---

## 6. Verification & Key Deliverable Checksums

- **Full Test Suite:** `.venv\Scripts\python.exe -m pytest tests -v` -> **`21 passed in 92.51s`** (`0` failed, `0` skipped, `0` warnings).
- **Completion Matrix:** `142` audited rows in [`PHASE4_EXPERIMENT_COMPLETION_MATRIX.csv`](PHASE4_EXPERIMENT_COMPLETION_MATRIX.csv) (`134` executed + `8` explicitly scoped `NOT SCHEDULED` ablations).
- **Key Checksums (`SHA-256` 16-hex prefix):** `samples.csv` (`69bead687bd54fad`), `tabular_baselines_summary.csv` (`356f8e86e714ee94`), `deep_and_quantum_summary.csv` (`57591e4d30c3d188`), `deep_and_quantum_comparisons.csv` (`f5037cd231b0abbe`), `track_b_agridatavalue_results.csv` (`440bfd49afebd473`), `track_b_lecce_results.csv` (`1506e008539cb50c`).
