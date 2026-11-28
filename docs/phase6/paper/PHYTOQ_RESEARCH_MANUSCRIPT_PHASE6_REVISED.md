# Hybrid Quantum-Classical Multimodal Temporal Forecasting of Pre-Lesion-Threshold Septoria Tritici Blotch Emergence in Wheat: Strict Lesion-Free Controls, Cross-Year Domain Shift, and Related-Task External Validation

**Authors:** PhytoQ Research Consortium (`Guru Prasannaa Manikandan` et al.)  
**Repository & Branch:** `PhytoQ` (`main`; reproducible Phase 5–6 verification scripts in `src/phase5/` & `docs/phase6/scripts/`)  
**Target Domains:** Agricultural Computer Vision, Longitudinal Plant Phenotyping, Scientific Quantum Machine Learning Auditing  
**Revision Status:** Phase 6 Independently Audited & Corrected Draft (preserves original Phase 5 draft unmodified)

---

## Abstract

Forecasting foliar plant disease before confirmed lesion emergence requires longitudinal datasets free of spatial/temporal leakage and rigorous scrutiny against visual co-infection confounders. Here we present **PhytoQ**, a causally aligned multimodal temporal forecasting framework evaluated primarily on the ETH Zürich *SympAtique* longitudinal wheat dataset (`N = 1,628` pre-threshold observations across `260` tracked flag leaves and `72` field plots in `2023–2024`, paired with `336`-hour ETH and Kloten meteorological series), alongside an external related-task longitudinal wheat stripe rust canopy benchmark (Zenodo archive `22769969`, `N = 240` spatial tiles across `5` folds) and isolated agricultural IoT benchmarks (`AgriDataValue` vineyard mildew and `Lecce` tomato soil moisture). Source-level reconstruction of *SympAtique*'s segmentation pipeline (`SymptomTracker.py`, `MaskAligner.py`) and cross-verification with upstream `data_leaf.rds` (`11,768` rows) establish that operational `"pre-lesion"` (`n_lesion == 0`) status reflects crossing a `500`-pixel -> morphology -> `1,000`-pixel central-ROI necrotic `mask == 85` gate rather than complete absence of necrosis: `958 / 1,628` (`58.8%`) pre-threshold origins already contain sub-threshold or ROI-margin-excluded `mask == 85` pixels (`Cohort D`), whose `3`-day (`H3`) emergence rate reaches `72.0%–75.8%` vs. `21.1%` in strictly zero-`85` leaves (`Cohort B`, `N = 670`, which still contains `51.2%` rust/`4.3%` pycnidia co-infections) and `8.7%` in strictly damage- and fungal-free leaves (`Cohort C`, `N = 326`). Retraining models strictly inside `Cohort B` and `Cohort C` via `5`-fold plot-grouped cross-validation confirms genuine predictive signal (`Cohort B` `H3` PR-AUC `0.407` vs `0.209` dummy, ROC-AUC `0.756`; `H5` PR-AUC `0.680` vs `0.481`), with `4`-frame longitudinal RGB sequences (`E2_rgb_resnet_seq4`) outperforming single-frame inputs (`E2_rgb_resnet_t0`) across all zero-`85` tasks and uniform mark-suppressed `128x512` aspect-preserving resolution lifting `H3` PR-AUC over `96x384` (`+0.066 A / +0.068 B`) and `224x224` squashing (`+0.050 A / +0.113 B`). Under `2023 -> 2024` out-of-year testing, severe acquisition (`leaf_foreground_pct KS = 0.940`) and rainfall (`KS = 0.986`) shifts degrade `RGB`-only models (collapsing on `2024 Cohort C` to `0.120–0.188`), whereas `14`-day meteorological `WeatherGRU` achieves `PR-AUC 0.718 (H3) / 0.902 (H5) / 0.948 (H7)` (`0.667 / 0.700` on `2024 Cohort C`). Finally, multi-seed parameter-matched ablations of hybrid `4`-qubit and `6`-qubit Variational Quantum Circuit (VQC) token attention (`E6`, depths `L=1..3`, ring/linear/no entanglement, data re-uploading) against classical bottlenecks (`d = 4, 6, 16, 32`) demonstrate **no statistically significant quantum advantage on Track A wheat** (`p >= 0.10` unadjusted across all `12` tests, Holm-adjusted `p = 1.000`; TOST equivalence inconclusive at `±0.03` PR-AUC; `~3–15x` simulation slowdown and near-uniform `~1.384` attention entropy), while regularized causal logistic regression (`ROC-AUC 0.959`, `PR-AUC 0.988`) leads on the external stripe rust canopy benchmark ahead of both `E5` and `E6`.

---

## 1. Introduction

Pre-symptomatic and early-emergence foliar disease forecasting promises targeted fungicide intervention before yield-limiting necrotic epidemics establish. Yet agricultural deep learning literature overwhelmingly benchmarks static post-symptomatic leaf photo classification datasets—most notably PlantVillage (Mohanty et al., 2016) and PlantDoc (Singh et al., 2020)—where models classify mature lesions under single-timestamp sampling rather than forecasting future symptom transitions. When static image models are misapplied to forecasting problems, spatial plot correlation, repeat-leaf autocorrelation, and post-timestamp environmental leakage routinely inflate apparent generalization.

Recently, high-resolution longitudinal leaf tracking datasets such as *SympAtique* (Anderegg & McDonald, 2026) and multi-date field plot phenotyping platforms (Roth et al., 2025; Bömer et al.) enabled causal time-series risk modeling. Meanwhile, Variational Quantum Circuits (VQCs) have attracted exploratory interest as compact nonlinear projections inside small-sample hybrid architectures. Rigorously testing both "pre-lesion forecasting" and "hybrid quantum attention" requires:

1. **Cohort Purity:** Isolating microclimate and early physiological dynamics from sub-threshold necrotic lesions already visible before an arbitrary segmentation cutoff.
2. **Domain & Temporal Stability:** Evaluating image vs. weather predictors under real cross-season illumination and leaf-framing drift and testing validation calibration transfer.
3. **Fair Quantum Controls:** Benchmarking VQC attention against capacity-matched and wider classical bottlenecks (`d=16, 32`) across multiple random seeds, equivalence margins (`TOST`), and multiple-comparison adjustments (`Holm-Bonferroni`).

---

## 2. Biological & Dataset Background

Septoria tritici blotch (STB), caused by *Zymoseptoria tritici*, undergoes a prolonged latent endophytic phase (`~7–21` days depending on cultivar resistance and thermal/wetness regime) prior to rapid apoplastic switch and macro-necrotic lesion expansion. In *SympAtique* (`10.3929/ethz-b-000739194`), tracked winter wheat flag leaves (`ESWW007` in `2023`, `ESWW009` in `2024`) across four fungicide/insecticide regimes (`0F0I`, `0FI1`, `F0I`, `FI2`) and `13` cultivars were imaged repeatedly and geometrically aligned.

Critically, *SympAtique* provides **macro-lesion emergence timestamps (`first_lesion_timestamp`)** derived from automated segmentation rather than controlled molecular qPCR inoculation timestamps (`t_inf`). An origin labeled `n_lesion == 0` can coexist with yellow/brown rust pustules (`n_rust_at_t0`), pycnidia (`n_pycn_at_t0`), insect scars (`mask == 127`), or sub-threshold necrotic regions (`mask == 85`). Establishing exact three-way biological boundaries—distinguishing prediction before infection (unmeasured here), prediction before visible symptoms (`Cohort C` approximation only), and prediction before crossing a defined lesion-detection threshold—prevents biological overclaiming.

---

## 3. Related Work

- **Longitudinal Crop Phenotyping:** Anderegg & McDonald (2026) introduced piecewise leaf alignment in *SympAtique* (`10.1038/s41597-026-06567-y`); Roth et al. (2025) scaled wheat plot series in FIP 1.0 (`10.1093/gigascience/giaf051`); Bömer et al. introduced `Sugar4D` (`10.60507/FK2/IS8YBZ`). Our related-task external benchmark evaluates an open multi-date UAV wheat stripe rust canopy dataset (*"Thermal–Multispectral UAV Sensing Improves Early Detection of Wheat Stripe Rust"*, archive record `22769969`), tracking `240` `512x512` spatial tiles across `DAI 20, 26, 27` to predict `DAI >= 33` threshold crossing.
- **Static Disease Benchmarks (Contrast):** PlantVillage (`10.3389/fpls.2016.01419`), PlantDoc (`10.1145/3371158.3371196`), NLB maize field sets (Wiesner-Hanks et al., 2018, `10.1186/s13104-018-3548-6`), PlantSeg (`10.5281/zenodo.13958858`), and Paddy Doctor (Petchiammal et al., 2023, `10.1145/3570991.3570994`) establish baseline leaf-symptom classification/segmentation benchmarks lacking pre-emergence horizons.
- **Hybrid Quantum-Classical Attention:** Small-qubit data re-uploading VQCs simulated noise-free via `PennyLane` (`0.45.1`) serve strictly as low-width (`4–6` qubit) nonlinear token transforms evaluated under parameter-matched classical controls and plot-cluster bootstrap tests.

---

## 4. Exact Operational Formulation & Terminology Standard

Source-code inspection of [`SymptomTracker.py`](../../../research/source_links/sympathique-wheat/Processors/SymptomTracker.py) (`get_lesion_mask`) and [`MaskAligner.py`](../../../research/source_links/sympathique-wheat/Processors/MaskAligner.py), verified across all `7,656,516,544` pixels of `1,628` masks (`0` unmapped pixel values) and matched against `11,768` upstream rows in `data_leaf.rds`, confirms integer mask semantics (`0 = background`, `42 = healthy leaf`, `85 = necrotic/STB lesion class`, `127 = insect damage`, `170 = powdery mildew [absent]`, `212 = pycnidia`, `255 = rust`) and the exact morphological gate defining `n_lesion > 0`:
1. Select `frame_ == 85` pixels.
2. Apply connected-component filtering at `min_size = 500` pixels.
3. Apply `dilate(2) -> erode(2) -> erode(1) -> dilate(1)`.
4. Filter again at `min_size = 1,000` pixels and multiply by the central leaf ROI polygon (`leaf_mask`). `32 / 33` `Cohort D3` masks pass the size/morphology filter but are zeroed solely by `leaf_mask` margin cropping.

PhytoQ therefore forecasts **pre-lesion-threshold STB emergence** within `H in {3, 5, 7}` days (`y_H = 1{t_first_lesion - t0 <= H}` with causal `<NA>` right-censoring). Across `260` leaves, `256` transition to `n_lesion > 0` while `4` are right-censored. Discrete monitoring visits are spaced at `p10 = 7.02 h`, median `22.81 h`, `p90 = 43.55 h` (`max = 172.0 h`), creating a final-zero-to-first-lesion bracket of median `24.34 h` (`p90 = 45.47 h`, minimum `60 s`, `11` origins `< 12 h`).

---

## 5. Multi-Dataset Audit & Strict Track Separation

| Dataset | Modality & Scale | Suitability Classification | Experimental Usage in PhytoQ |
|---|---|---|---|
| **ETH Zürich SympAtique** (`eth_739194`) | Tracked wheat leaves (RGB+Mask) + `336h` weather (`N=1,628`) | **Track A Primary Benchmark** (`Pre-lesion-threshold`) | `H3/H5/H7` `Primary` + `Year-Gen` + `Cohorts B/C/D1-D3` |
| **UAV Wheat Stripe Rust** (`zenodo_22769969`) | Longitudinal UAV multispectral/thermal (`N=240` `512x512` tiles, `718` DAI `20/26/27` obs) | **Related-Task External Benchmark** (`DAI >= 33`) | `P5-EXT-01` (`5`-fold spatial `GroupKFold`) |
| **AgriDataValue** (`archive 14989522`) | Daily vineyard telemetry + `down_mildew` / `powdery_mildew` (`2020–2024`) | **IoT/Weather Validation Only** | Track B (`TB-1`): Chronological `1d/3d/7d` risk |
| **Lecce Tomato IoT** (`mendeley c837v6p8ph`) | Hourly soil/air telemetry (`44,898` rows, `4` sectors) | **IoT/Weather Validation Only** | Track B (`TB-2`): `24h` soil moisture (`SM1`) |
| **Pomegranate / PlantDoc / Parma / Greenhouse / SKILIKET / HRZSI** | Missing raw JPGs, static crowdsourced, or missing disease labels | **Excluded from Pre-Lesion Disease Modeling** | Schema/biological provenance audit only |

---

## 6. PhytoQ Architecture & Hybrid Classical/Quantum Fusion

![PhytoQ Architecture and Validation Design](../../phase5/figures/p5_fig01_architecture_and_pipeline.png)
*Figure 1: PhytoQ causal (`t <= t0`) multimodal temporal architecture and Track A / Related-Task / Track B evaluation tracks.*

1. **Temporal Weather Encoder (`E1`, `26,978` params):** `WeatherSequenceEncoder` (`Conv1d` + `GRU`, `hidden=48`) over `336`-hour sequences (`11` channels: ETH temp/RH, KLO temp/RH/dewpoint/precip/solar/pressure/wind + `2` missing flags, with `0` KLO/ETH NaNs found).
2. **Longitudinal Leaf RGB Encoder (`E2`, `24,769–39,122` params):** Constrained white-mark suppression (`suppress_marks=True`), aspect-preserving `(96, 384)` / `(128, 512)` ResNet-18 embeddings (`512d`) over `<= 4` causal frames (`TemporalSequenceHead` `Seq4`) vs static `t0` and `LightLeafCNN` (`52,417` params).
3. **Allowlist Metadata (`E3`):** Train-only encoded cultivar, treatment (`trt`), `doy`, `hod`, `obs_index_in_seq`, and `leaf_foreground_pct` (explicitly audited as an acquisition/epidemic confounder control).
4. **Matched Classical (`E5`, `68,507` params) vs. Quantum VQC (`E6`, `68,475` params) Attention:** Projects `[weather, rgb_seq, rgb_t0, metadata]` to `d_bot` (`4` baseline; ablated to `6, 16, 32`). In `E6`, `q_transform` and `v_transform` apply `VariationalQuantumTransform` (`RX` angle encoding + `L` layers of `RY/RZ` + `CNOT` `ring/linear/none` + Pauli-Z expectation; **`48` trainable VQC params at `4q, L=2`**, `72` at `6q, L=2`, representing `0.07%–0.10%` of total capacity), while `E5` replaces only those blocks with orthogonal linear + `tanh` residual layers.

---

## 7. Anti-Leakage Engineering & Experimental Design Controls

Every Track A split enforces zero plot/leaf overlap (`primary_plot_grouped`: `1,142 / 244 / 242` across `72` plots; `year_generalization`: `936` in `2023` -> `692` in `2024`), runtime `assert_feature_allowlist` + `.png` mask blocking, and `TrainOnlyScaler`. Phase 6 audited an unsafe validation fallback branch in `run_strict_cohort_eval.py` (`L195`) across all `45` CV folds (`0 / 45` triggered). Repeated evaluation on the `11`-plot `Primary` test split motivates reporting plot-cluster CIs alongside out-of-year and `5`-fold CV tests.

---

## 8. Primary & Cross-Year Benchmark Results (Full Dataset `S0`, `N = 1,628`)

![Main Benchmark PR-AUC Across Primary and Year-Gen](../../phase5/figures/p5_fig04_main_model_benchmark_cis.png)
*Figure 4: Held-out `S0` PR-AUC comparison across classical (`E0–E4`), deep (`E1, E2, E4`), and attention (`E5` vs `E6`, 3-seed mean) models across `H3`, `H5`, and `H7`.*

| Model | Primary `H3` (`PR / ROC`) | Primary `H5` (`PR / ROC`) | Primary `H7` (`PR / ROC`) | `Year-Gen H3` (`PR / ROC`) | `Year-Gen H5` (`PR / ROC`) | `Year-Gen H7` (`PR / ROC`) |
|---|---:|---:|---:|---:|---:|---:|
| `E0_dummy` (Base Rate) | `0.3739 / 0.500` | `0.6186 / 0.500` | `0.7821 / 0.500` | `0.4321 / 0.500` | `0.6515 / 0.500` | `0.7372 / 0.500` |
| `E1_weather_rf` (`Tab`) | `0.5622 / 0.747` | `0.6961 / 0.616` | `0.8684 / 0.657` | `0.4309 / 0.457` | `0.7547 / 0.543` | `0.8871 / 0.678` |
| `E1_weather_gru_14d` | `0.4949 / 0.650` | `0.6840 / 0.569` | `0.8586 / 0.624` | **`0.7180 / 0.813`** | **`0.9024 / 0.865`** | **`0.9480 / 0.928`** |
| `E2_rgb_handcrafted_lr` | **`0.6402 / 0.791`** | **`0.8226 / 0.732`** | `0.9034 / 0.727` | `0.6582 / 0.781` | `0.7651 / 0.682` | `0.9322 / 0.836` |
| `E2_rgb_resnet_t0` | `0.6263 / 0.732` | **`0.8256 / 0.737`** | `0.8660 / 0.679` | `0.6368 / 0.729` | `0.7653 / 0.653` | `0.8646 / 0.757` |
| `E2_rgb_resnet_seq4` | `0.6185 / 0.743` | `0.8193 / 0.739` | **`0.9191 / 0.759`** | `0.6117 / 0.736` | `0.8555 / 0.805` | `0.8500 / 0.734` |
| `E3_metadata_lr` *(conf.)* | `0.6488 / 0.732` | `0.8240 / 0.743` | `0.9215 / 0.756` | `0.6872 / 0.755` | `0.8585 / 0.741` | `0.9243 / 0.785` |
| `E4_multimodal_concat` | `0.5999 / 0.742` | `0.8176 / 0.754` | `0.9089 / 0.745` | `0.6510 / 0.774` | `0.8478 / 0.823` | `0.8928 / 0.819` |
| `E5_matched_cattn_4d` (`3s`) | `0.5877 ± 0.023 / 0.727` | `0.8120 ± 0.036 / 0.746` | `0.8974 ± 0.041 / 0.732` | `0.6820 ± 0.030 / 0.783` | `0.8426 ± 0.014 / 0.785` | `0.9017 ± 0.021 / 0.800` |
| `E6_quantum_attn_4q` (`3s`) | `0.6033 ± 0.027 / 0.734` | `0.7946 ± 0.043 / 0.725` | `0.8907 ± 0.033 / 0.729` | `0.6874 ± 0.021 / 0.788` | `0.8583 ± 0.027 / 0.802` | `0.8833 ± 0.014 / 0.774` |

*(Phase 6 audit corrected Table 2 `E1_weather_rf` Primary `H7` from `0.8586 / 0.624*` to actual `0.8684 / 0.657`.)*

---

## 9. Strict Zero-`85` (`Cohort B`) & Fungal-Free (`Cohort C`) Controls

![Strict Cohort Visual Evidence](../../phase5/figures/p5_fig02_strict_cohort_examples.png)
![Cohort Partition and Interval Censoring](../../phase5/figures/p5_fig03_cohort_funnel_and_intervals.png)
![Saved vs Retrained Strict Cohorts](../../phase5/figures/p5_fig05_strict_lesion_free_cv.png)

1. **Out-of-Year Clean-Leaf RGB Collapse:** Inside `2024 Cohort C1` (`N = 80`, `H5+ = 6`, `H7+ = 7`), saved `2023` RGB ResNets fall to random (`H5 PR = 0.153–0.188`), whereas `E1_weather_gru_14d` achieves **`0.6667 (ROC 0.980)` at `H5` and `0.7000 (ROC 0.973)` at `H7`**.
2. **Retrained `5`-Fold CV Inside `Cohort B` (`N = 670` zero-`85` leaves) & `Cohort C` (`N = 326` strictly damage/fungal-free):** While `Cohort B` still contains `51.2%` rust and `4.3%` pycnidia co-infections, de novo `5`-fold CV proves signal above `dummy` (`0.2088 / 0.4808 / 0.6599`) and `E3_metadata` (`0.2870 / 0.5771 / 0.7451`): `E1_weather_logreg` (`0.4074 H3`), `LGBM` (`0.6800 H5`), `E1_GRU` (`0.8438 H7`), with `E2_seq4` beating `E2_t0` everywhere (`0.3580` vs `0.3245 H3`; `0.6531` vs `0.6418 H5`; `0.7839` vs `0.7733 H7`). In strictly damage/fungal-free `Cohort C`, `E2_seq4` (`0.2184 H3`) and weather/multimodal models (`0.421–0.423 H5`, `0.614–0.679 H7`) remain above dummy (`0.0742 / 0.3165 / 0.5078`). Both `P5-STR-02` and `P5-STR-03` used `"ring"` entanglement identically (`reproduced bit-for-bit`), with `0 / 8` significant `E6 - E5` differences (`p = 0.130–0.735`).

---

## 10. Generalization, Distribution Shift, Calibration & Input Stress

![Year Shift and Platt Calibration](../../phase5/figures/p5_fig06_year_shift_and_calibration.png)
![Window Noise and Image Geometry](../../phase5/figures/p5_fig07_robustness_window_noise_geom.png)

1. **`2023 -> 2024` Drift:** KS tests reveal severe framing shrinkage (`90.88% -> 66.85%`, `KS = 0.9400`), `7.4x` precipitation surge (`6.72 -> 49.49 mm`, `KS = 0.9861`), solar irradiance drop (`268.5 -> 178.4 W/m2`, `KS = 0.7611`), and `7.5x` heavier rust (`4.90 -> 36.86`, `KS = 0.4958`), while `n85` stays invariant (`KS = 0.0478, p = 0.311`).
2. **Calibration:** Validation Platt scaling repairs within-season `ECE` (`H3 E6: 0.225 -> 0.083`, `H5 E5: 0.118 -> 0.040`, `H5 E6: 0.266 -> 0.094`), whereas static `2023`-fit Platt scaling degrades `2024` (`H3 E6: 0.146 -> 0.214`).
3. **Window, Noise & Geometry (`Uniform Mark-Suppressed Check`):** `336h` weather outperforms `168h` (`H5 0.698 vs 0.654`) and resists Gaussian noise up to `sigma = 1.0`. Under uniform white-mark suppression, `128x512 HD Seq4` (`0.6537 A / 0.6090 B`) outperforms both `96x384` (`0.5876 A / 0.5412 B`) and mark-suppressed `224x224` squashing (`0.6037 A / 0.4963 B`).

---

## 11. Critical Quantum vs. Classical Attention Ablations

![Quantum vs Classical Ablations](../../phase5/figures/p5_fig08_quantum_classical_ablations.png)

Across all `12` multi-seed (`42, 1337, 2026`) ablations on `Primary H3/H5`, **`E6` shows no demonstrated quantum advantage** (`p >= 0.100` unadjusted; **Holm-Bonferroni adjusted `p = 1.000`** across all `12` tests). Classical `E5_cattn_6d` (`0.6378 ± 0.021`) beats `6q` (`0.6158 ± 0.015`) on `H3`; `16d/32d` classical widths match `E6` with zero QNode overhead. Under Two One-Sided Tests (`TOST`, `90%` cluster-bootstrap CI), **`0 / 4` core `4q/6q` pairs establish strict equivalence within `±0.03` PR-AUC** (and `6q vs 6d` also fails at `±0.05`, spanning `[-0.052, +0.036]` on `H3` and `[-0.002, +0.077]` on `H5`), so absence of significance indicates insufficient evidence of advantage rather than proven equivalence. Actual instrumented VQC execution across full train+val+test loops spans `114k–201k` token-vector evaluations (`384–688` batched statevector calls), adding `3–15x` CPU training overhead while `CNOT` removal (`E6_noent`) confirms non-linear VQC mixing within the quantum branch.

---

## 12. Related-Task External Wheat Benchmark (`Zenodo 22769969`) & Track B IoT

![External Zenodo and Track B IoT](../../phase5/figures/p5_fig09_external_zenodo_and_track_b.png)

1. **`P5-EXT-01` (`Zenodo 22769969`, Related-Task Canopy Tiles, `N = 240`, `75.8%` pos):** Upstream `longitudinal_data_dictionary.md` warns that `512x512` spatial tiles straddle micro-plots and cannot isolate stable tile-level cultivar/soil priors from pre-symptomatic infection. Within `5`-fold spatial `GroupKFold`, causal trajectory features (`28d`: mean + last `DAI27` + delta) explain the lift from `LogReg 9d` (`ROC 0.8986`, matching upstream `0.9009`) to **`LogReg 28d` (`PR 0.9875 / ROC 0.9588`, Brier `0.0825`)**, outperforming `LightGBM` (`0.9826 / 0.9443`), `E6_mean3s`, and `E5_mean3s`. Furthermore, `E6 seed 2026` suffers early epoch-2–4 prediction variance collapse across `4/5` folds (`p_test_std = 0.0066–0.0260`, `ROC 0.7887`), and `E6_mean3s > E5_mean3s` significance is thread-schedule brittle on `N = 48` validation folds (`p = 0.010` in Phase 5 vs `p = 0.084 ROC / 0.090 PR` under Phase 6 8-thread re-execution).
2. **Track B IoT (`AgriDataValue` & `Lecce`):** On daily vineyard `AgriDataValue` (`H=1d`), `E6` beats `E5` (`p <= 0.005`, unclustered autocorrelation caveat) yet `LogReg` wins overall (`0.619 / 0.594` PR-AUC); on hourly `Lecce` `24h` soil moisture, linear `Ridge` (`R2 = 0.965, RMSE = 4.02`) strongly beats both `E5` (`11.27`) and `E6` (`12.06`).

---

## 13. Quantitative Interpretability & Methodological Cautions

![Grad-CAM and Weather Saliency](../../phase5/figures/p5_fig10_gradcam_and_weather_saliency.png)
![Modality Drop and Attention Diagnostics](../../phase5/figures/p5_fig11_modality_drop_and_attention.png)
![Subgroup Generalization](../../phase5/figures/p5_fig12_subgroup_and_failure_modes.png)

1. **`LightLeafCNN` Grad-CAM (`N = 71`):** CAM elevates on `mask == 85` vs `42` (`0.207 vs 0.151 D2`; `0.302 vs 0.215 D3`), yet **background padding intensity (`0.217–0.271`) exceeds interior leaf mean (`0.151–0.227`)**, proving sensitivity to outer leaf silhouettes.
2. **`WeatherGRU` Saliency & Multi-Seed Permutation (`P6-G-01`):** Input gradients peak at `-168..-72 h` (`3–7 d` pre-`t0`), and `DewPoint (KLO)` ranks stably `#1` across all `3` seeds (`+0.0912 s42`, `+0.0842 s1337`, `+0.0750 s2026`) with `0.0000` reliance on missing flags.
3. **Non-Causal Attention Warning:** Near-uniform softmax weights (`entropy 1.382–1.385` vs `ln(4) = 1.3863`) allocate `~0.25` mass per token, yet zeroing `RGB` degrades `Primary H3` (`-0.074 to -0.083`) while zeroing `Weather` slightly improves `Primary S0` (`+0.033 to +0.044`), proving softmax weights inside `d_bot=4` fusion must not be interpreted causally.
4. **Error Breakdown:** Top `H3` FPs occur on co-infected leaves crossing `1,000` px at `3.03–7.05 d` (`horizon boundary` misses); top FNs reflect rapid `DIAVEL`/`KOBRA PLUS` emergence from `n85 = 0`.

---

## 14–16. Negative Results, Limitations & Conclusion

PhytoQ establishes clear empirical boundaries: (1) no demonstrated quantum advantage on Track A wheat (`p_adj = 1.000`) plus epoch-2 VQC collapse (`seed 2026` on `Zenodo`), (2) `58.8%` sub-threshold `85` contamination in pooled `S0` alongside `51.2%` rust in `Cohort B`, (3) `2024` RGB clean-leaf collapse and cross-year Platt calibration failure, (4) `Grad-CAM` silhouette leak, and (5) software caveats (`0` `.pt` weights saved under `runs/phase5/`, `11`-plot `Primary` reuse multiplicity). Operational deployment should anchor on `14`-day meteorology (`DewPoint`/`Wind`) + mark-suppressed `128x512` `Seq4` leaf tracking with per-season calibration and regularized classical baselines.

---

## 17. Verified & Provenance-Tagged References

1. Anderegg, J., & McDonald, B. A. (2026). High-Resolution Leaf Image Sequences with Geometric Alignment for Dynamic Phenotyping of Foliar Diseases (*SympAtique*). *Scientific Data*. DOI: `10.1038/s41597-026-06567-y`; Dataset DOI: `10.3929/ethz-b-000739194`. *(Independently verified via EuropePMC `PMC12913674` & ETH metadata records.)*
2. Roth, L., Boss, M., Kirchgessner, N., et al. (2025). The FIP 1.0 Data Set: Highly resolved annotated image time series of 4,000 wheat plots grown in 6 years. *GigaScience*. DOI: `10.1093/gigascience/giaf051`.
3. Bömer, J., Marks, E., Ispizua Yamati, F. R., Stachniss, C., Paulus, S., & Mahlein, A.-K. Sugar4D: A Dataset of Temporally Consistent Instance Annotations for 4D Plant Phenotyping. University of Bonn (`bonndata`). DOI: `10.60507/FK2/IS8YBZ`.
4. *Thermal–Multispectral UAV Sensing Improves Early Detection of Wheat Stripe Rust* (`Plant_Phenomics_Data_and_Models.zip`, longitudinal `DAI 20–39` archive record `22769969`, workspace provenance; external DOI handle unverified).
5. Singh, D., Jain, N., Jain, P., Kayal, P., Kumawat, S., & Batra, N. (2020). PlantDoc: A Dataset for Visual Plant Disease Detection. *Proc. 7th ACM IKDD CoDS & 25th COMAD*. DOI: `10.1145/3371158.3371196`.
6. Mohanty, S. P., Hughes, D. P., & Salathé, M. (2016). Using Deep Learning for Image-Based Plant Disease Detection. *Frontiers in Plant Science*, 7, 1419. DOI: `10.3389/fpls.2016.01419`.
7. Wiesner-Hanks, T., Stewart, E. L., Kaczmar, N., DeChant, C., Wu, H., Nelson, R. J., Lipson, H., & Gore, M. A. (2018). Image set for deep learning: field images of maize annotated with disease symptoms. *BMC Research Notes*. DOI: `10.1186/s13104-018-3548-6`.
8. Wei, T., Chen, Z., Yu, X., Chapman, S., Melloy, P., & Huang, Z. (2024). PlantSeg: A Large-Scale In-the-wild Dataset for Plant Disease Segmentation. Zenodo DOI: `10.5281/zenodo.13958858`.
9. Petchiammal, Briskline Kiruba, S., Murugan, D., & Arjunan, P. (2023). Paddy Doctor: A Visual Image Dataset for Automated Paddy Disease Classification and Benchmarking. *Proc. 6th Joint Int. Conf. on Data Science & Management of Data (ACM IKDD CODS-COMAD)*. DOI: `10.1145/3570991.3570994`.
10. Local IoT Archives Audited: `AgriDataValue` (`data/raw/iot/`, ID `14989522`) & `Lecce` Smart-Farm Irrigation IoT (`mendeley_c837v6p8ph_lecce`). *(Recommend adding formal software citations for PyTorch, PennyLane, LightGBM, ResNet-18, and Grad-CAM upon journal formatting.)*
