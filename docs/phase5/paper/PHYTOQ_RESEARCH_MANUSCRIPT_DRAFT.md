# Hybrid Quantum-Classical Multimodal Temporal Forecasting of Pre-Lesion-Threshold Septoria Tritici Blotch Emergence in Wheat: Strict Lesion-Free Controls, Cross-Year Domain Shift, and External Crop Validation

**Authors:** PhytoQ Research Consortium (`Guru Prasannaa Manikandan` et al.)  
**Repository:** `PhytoQ` (`main`, reproducible artifact suite in `src/phase5/` & `docs/phase5/`)  
**Target Domains:** Agricultural Computer Vision, Longitudinal Plant Phenotyping, Scientific Quantum Machine Learning Auditing  

---

## Abstract

Forecasting foliar plant disease before confirmed lesion emergence requires longitudinal datasets free of spatial/temporal leakage and rigorous scrutiny against visual co-infection confounders. Here we present **PhytoQ**, a causally aligned multimodal temporal forecasting benchmark evaluated primarily on the ETH Zürich *SympAtique* longitudinal wheat dataset (`N = 1,628` pre-lesion observations across `260` tracked leaves and `72` field plots in `2023–2024`, paired with `336`-hour ETH and Kloten meteorological series) alongside an independent external longitudinal wheat stripe rust cohort (**Zenodo `10.5281/zenodo.22769969`**, `N = 240` spatial tiles across `5` folds) and isolated agricultural IoT benchmarks (`AgriDataValue` vineyard mildew and `Lecce` tomato soil moisture). Source-level reconstruction of SympAtique's segmentation pipeline (`SymptomTracker.py`, `MaskAligner.py`) reveals that operational `"pre-lesion"` (`n_lesion == 0`) status is defined by a `1,000`-pixel morphological component gate within keypoint ROIs rather than complete absence of necrosis: `958 / 1,628` (`58.8%`) pre-lesion leaves already contain sub-threshold or margin-excluded `mask == 85` pixels (`Cohort D`), whose `3`-day (`H3`) emergence rate reaches `72.0%–75.8%` vs. `21.1%` in strictly zero-`85` leaves (`Cohort B`, `N = 670`) and `8.7%` in fungal- and damage-free leaves (`Cohort C`, `N = 326`). Retraining models strictly inside `Cohort B` and `Cohort C` via `5`-fold plot-grouped cross-validation confirms real pre-emergence signal (`Cohort B` `H3` PR-AUC `0.408` vs `0.209` dummy, ROC-AUC `0.756`; `H5` PR-AUC `0.680` vs `0.481`), with `4`-frame longitudinal RGB sequences (`E2_rgb_resnet_seq4`) beating single-frame inputs (`E2_rgb_resnet_t0`) across all zero-`85` tasks and `128x512` aspect-preserving resolution lifting `H3` PR-AUC by `+0.066–0.068`. Across `2023 -> 2024` out-of-year testing, severe acquisition (`leaf_foreground_pct KS = 0.940`) and rainfall (`KS = 0.986`) shifts degrade `RGB`-only predictors (collapsing on `2024 Cohort C` to `0.120–0.188`), whereas `14`-day meteorological `WeatherGRU` maintains `PR-AUC 0.718 (H3) / 0.902 (H5) / 0.948 (H7)` (`0.667 / 0.700` on `2024 Cohort C`). Finally, multi-seed parameter-matched ablations of hybrid `4`-qubit and `6`-qubit Variational Quantum Circuit (VQC) token attention (`E6`, depths `L=1..3`, ring/linear/no entanglement, data re-uploading) against classical bottlenecks (`d = 4, 6, 16, 32`) demonstrate **empirical parity rather than universal quantum advantage on Track A wheat** (`p >= 0.10` across all `12` paired bootstrap tests, `~6–15x` simulation slowdown, and near-uniform `~1.384` attention entropy), with statistically significant `E6 > E5` multi-seed lifts confined to `1`-day vineyard risk (`p <= 0.005`) and `Zenodo` ensemble smoothing (`p = 0.010`), where regularized linear regression still leads overall (`ROC-AUC 0.959`, `PR-AUC 0.988`).

---

## 1. Introduction

Pre-symptomatic and early-emergence foliar disease forecasting promises targeted fungicide intervention before yield-limiting necrotic epidemics establish. Yet agricultural deep learning literature overwhelmingly benchmarks static post-symptomatic leaf photo classification datasets—most notably PlantVillage (Mohanty et al., 2016) and PlantDoc (Singh et al., 2020)—where models distinguish mature lesions under single-timestamp sampling rather than forecasting future symptom transitions. When static image models are misapplied to forecasting problems, spatial plot correlation, repeat-leaf autocorrelation, and post-timestamp environmental leakage routinely inflate apparent generalization.

Recently, high-resolution longitudinal leaf tracking datasets such as *SympAtique* (Anderegg & McDonald, 2026) and multi-date field plot phenotyping platforms (Roth et al., 2025; Bömer et al., Sugar4D) enabled genuine causal time-series risk modeling. Meanwhile, Variational Quantum Circuits (VQCs) have attracted exploratory interest as compact nonlinear projections inside small-sample hybrid architectures. However, claiming both "pre-symptomatic forecasting" and "quantum advantage" demands extraordinary experimental rigor:

1. **Cohort Purity:** Does forecasting skill originate from microclimate and early physiological dynamics, or merely from sub-threshold necrotic lesions already visible before an arbitrary annotation cutoff?
2. **Domain & Temporal Stability:** Do image representations survive cross-season illumination and leaf-framing drift, and does post-hoc probability calibration hold across years?
3. **Fair Quantum Controls:** Does a VQC attention bottleneck outperform matched classical transformations once random seeds (`42, 1337, 2026`), circuit depth, entanglement topology, data re-uploading, and unconstrained classical bottleneck widths (`d=16, 32`) are controlled?

We address all three questions end-to-end in **PhytoQ**, prioritizing negative results, biological transparency, and statistical discipline over inflated claims.

---

## 2. Biological & Dataset Background

Septoria tritici blotch (STB), caused by *Zymoseptoria tritici*, undergoes a prolonged asymptomatic/latent endophytic phase (`~7–21` days depending on cultivar resistance and thermal/wetness regime) prior to rapid apoplastic switch and macro-necrotic lesion expansion. In SympAtique (`10.3929/ethz-b-000739194`), tracked winter wheat flag leaves (`ESWW007` in `2023`, `ESWW009` in `2024`) across multiple fungicide/insecticide treatments (`0F0I`, `0FI1`, `F0I`, `FI2`) and cultivars (`ARINA`, `BORNEO`, `BRANDO`, `CH CLARO`, `DIAVEL`, `FORNO`, `GULLIVER`, `KOBRA PLUS`, `OCTET`, `POTENZIAL`, `RAISON`, `TAIFUN`, `AUBUSSON`) were imaged repeatedly and geometrically aligned.

Importantly, SympAtique provides **macro-lesion emergence timestamps (`first_lesion_timestamp`)** derived from automated segmentation rather than controlled molecular qPCR inoculation timestamps (`t_inf`). Consequently, an origin labeled `n_lesion == 0` can coexist with yellow/brown rust pustules (`n_rust_at_t0`), pycnidia (`n_pycn_at_t0`), insect scars (`mask == 127`), or sub-threshold necrotic regions (`mask == 85`). Establishing exact operational boundaries is therefore essential for scientifically valid interpretation.

---

## 3. Related Work

- **Longitudinal Crop Phenotyping:** Anderegg & McDonald (2026) introduced geometric leaf alignment in *SympAtique* (`10.1038/s41597-026-06567-y`); Roth et al. (2025) scaled wheat plot series in FIP 1.0 (`10.1093/gigascience/giaf051`); Bömer et al. introduced 4D instance tracking (`10.60507/FK2/IS8YBZ`). Our external validation builds directly on the open multi-date UAV wheat stripe rust phenomics benchmark (**Zenodo `10.5281/zenodo.22769969`**), tracking `240` field tiles across early days after inoculation (`DAI 20, 26, 27`) to predict `DAI >= 33` epidemic threshold crossing.
- **Static Disease Benchmarks (Contrast):** PlantVillage (`10.3389/fpls.2016.01419`), PlantDoc (`10.1145/3371158.3371196`), NLB maize field sets (Wiesner-Hanks et al., 2018, `10.1186/s13104-018-3548-6`), PlantSeg (`10.5281/zenodo.13958858`), and Paddy Doctor (`10.1145/3570991.3570994`) establish baseline leaf-symptom segmentation/classification tasks lacking pre-emergence temporal horizons.
- **Hybrid Quantum-Classical Attention:** Small-qubit data re-uploading VQCs simulated via `PennyLane` (`0.45.1`) serve here strictly as low-width (`4–6` qubit) nonlinear token transformations evaluated under strict parameter-parity and plot-cluster permutation/bootstrap testing.

---

## 4. Exact Operational Formulation & Terminology Correction

Through source-code inspection of [`SymptomTracker.py`](../../research/source_links/sympathique-wheat/Processors/SymptomTracker.py) (`get_lesion_mask`), [`MaskAligner.py`](../../research/source_links/sympathique-wheat/Processors/MaskAligner.py), `04_predict.py`, and `05_align_msk.py`, we verified the exact integer mask semantics (`0 = background`, `42 = healthy leaf`, `85 = necrotic/STB lesion class`, `127 = insect damage`, `255 = white paint marker`) and the exact post-processing gate defining `n_lesion > 0`:
1. Select `frame_ == 85` pixels.
2. Apply connected-component filtering at `min_size = 500` pixels.
3. Apply `dilate(2) -> erode(2) -> erode(1) -> dilate(1)`.
4. Filter again at `min_size = 1,000` pixels and intersect with the central leaf ROI polygon (`leaf_mask`).

Therefore, PhytoQ solves **pre-lesion-threshold STB emergence forecasting**—predicting whether a tracked leaf will cross the operational `1,000`-pixel central-ROI STB lesion threshold within `H in {3, 5, 7}` days (`y_H = 1{t_first_lesion - t0 <= H}` with causal right-censoring `<NA>` when observation stops prior to `t0 + H`). Across all `260` leaves (`1,628` pre-lesion frames), `256` transition to `n_lesion > 0` while `4` are right-censored. Discrete monitoring creates interval uncertainty: consecutive observations are spaced at `p10 = 7.02 h`, median `22.81 h`, `p90 = 43.55 h` (`max = 172.0 h`), and the gap from the final `n_lesion == 0` visit to the first `n_lesion > 0` visit spans median `24.34 h` (`1.01 d`), `p90 = 45.47 h` (`1.89 d`), and minimum `60 s` (`11` visits `< 12 h`).

---

## 5. Multi-Dataset Audit & Strict Track Separation

Every local external dataset under `data/raw/` was independently audited before any model training (`Table 1`):

| Dataset | Modality & Scale | Suitability Classification | Experimental Usage in PhytoQ |
|---|---|---|---|
| **ETH Zürich SympAtique** (`eth_739194`) | Tracked wheat leaves (RGB+Mask) + hourly `336h` weather (`N=1,628`) | **Track A Primary Benchmark** | `H3/H5/H7` `Primary` + `Year-Gen` + `Cohorts B/C/D1-D3` |
| **UAV Wheat Stripe Rust** (`zenodo_22769969`) | Longitudinal UAV multispectral/thermal bands (`N=240` tiles, `718` DAI `20/26/27` obs) | **`SUITABLE FOR LONGITUDINAL FORECASTING VALIDATION`** | **`P5-EXT-01`**: `5`-fold spatial GroupKFold (`DAI >= 33`) |
| **AgriDataValue** (`14989522`) | Daily vineyard telemetry + `down_mildew` / `powdery_mildew` (`2020–2024`) | **`SUITABLE FOR IOT/WEATHER VALIDATION ONLY`** | **Track B (`TB-1`)**: Isolated chronological `1d/3d/7d` risk |
| **Lecce Tomato IoT** (`c837v6p8ph`) | Hourly multi-depth soil/air telemetry (`44,898` rows, `4` sectors) | **`SUITABLE FOR IOT/WEATHER VALIDATION ONLY`** | **Track B (`TB-2`)**: `24h` soil moisture (`SM1`) regression |
| **Pomegranate** (`mendeley_8mcz3w2wxd`) | `14` weekly weather `.xlsx` + `diseased/healthy.docx` (`scratch`, `sunburn`, `thrips`, `crack` from Week 1; no raw JPGs downloaded) | **`NOT SUITABLE`** | Excluded from modeling (metadata audit only) |
| **PlantDoc** (`PlantDoc-Dataset.zip`) | `2,639` static crowdsourced leaf photos (`0` timestamps; `1` misfiled wheat leaf) | **`UNSUITABLE WITHOUT LONGITUDINAL METADATA`** | Excluded |
| **Parma LoRaWAN / Greenhouse / SKILIKET / HRZSI** | IoT telemetry lacking longitudinal foliar disease onset labels | **`SUITABLE FOR IOT VALIDATION / NOT SUITABLE`** | Audited schema & provenance only |

---

## 6. PhytoQ Architecture & Hybrid Classical/Quantum Fusion

![PhytoQ Architecture and Validation Design](../figures/p5_fig01_architecture_and_pipeline.png)
*Figure 1: PhytoQ end-to-end multimodal temporal pipeline, causal `t <= t0` feature extraction, parameter-matched Classical (`E5`) vs Quantum VQC (`E6`) fusion branches, and Track A / External / Track B evaluation tracks.*

1. **Temporal Weather Encoder (`E1`, `26,978` params):** `WeatherSequenceEncoder` (`Conv1d` + `GRU`, `hidden=48`) processes `336`-hour sequences (`11` channels: `ETH` temp/RH, `KLO` temp/RH/dewpoint/precip/solar/pressure/wind + `2` binary missing flags) strictly up to `t0`.
2. **Longitudinal Leaf RGB Encoder (`E2`, `24,769–39,122` params):** White alignment paint marks (`> 210` in all RGB channels near ends) are masked in-memory prior to feature extraction (`suppress_marks=True`). Images are resized aspect-preserving to `96x384` (and `128x512 HD` vs squashed `224x224` in `P5-GEN-03`), encoded by frozen ImageNet `ResNet-18` (`512d`) across up to `4` causal prior visits (`<= t0`), and aggregated via `TemporalSequenceHead` with `dt_days` sinusoidal/linear time embeddings (`E2_seq4`) vs static `t0` (`E2_t0`) and end-to-end `LightLeafCNN` (`52,417` params).
3. **Allowlist Metadata Context (`E3`):** Train-only one-hot genotype, treatment (`trt`), year, and `obs_index_in_seq` (`20–22` safe features), excluding `n_lesion`, `placl`, `n85`, `n_rust`, and future timestamps.
4. **Matched Classical (`E5`, `68,507` params) vs. Quantum VQC (`E6`, `68,475` params) Attention:** Four domain tokens `[weather, rgb_seq, rgb_t0, metadata]` project linearly into bottleneck width `d_bot` (`4` baseline, ablated to `6, 16, 32`). In `E6`, `q/k` and `v` representations pass through `VariationalQuantumTransform`: angle mapping `pi * tanh(x * scale + shift)`, `RX` encoding, trainable `RY/RZ` rotations per qubit per layer `L in {1,2,3}`, and `CNOT` entangling topology (`ring`, `linear`, or `none`), with optional data re-uploading (`RX` repeated every layer) measured via Pauli-Z expectation values. In `E5`, `MatchedClassicalTransform` replaces only the VQC block with orthogonal linear + residual `tanh` layers of matched capacity (`<= 96` params difference).

---

## 7. Anti-Leakage Engineering & Experimental Setup

Every experiment strictly enforces:
1. **Group Split Isolation:** `primary_plot_grouped` splits (`1,142 train / 244 val / 242 test` origins across `72` plots) guarantee `0` plot or leaf overlap between splits (`tests/test_splits.py`); `year_generalization` trains/validates strictly on `2023` (`936` rows) and evaluates unseen `2024` (`692` rows).
2. **Runtime Leakage Guards:** `assert_feature_allowlist` blocks target/mask columns; `image_loader.py` rejects `mask_path`; `TrainOnlyScaler` fits zero-mean/unit-variance statistics exclusively inside training folds.
3. **Optimization & Statistics:** PyTorch models train with `pos_weight`-balanced `BCEWithLogitsLoss`, `AdamW` (`lr=8e-4..1e-3`, weight decay `5e-4`), early stopping on validation `PR-AUC`, and multi-seed evaluation (`42, 1337, 2026`). Paired `E6 - E5` differences report `95%` plot-cluster bootstrap confidence intervals and two-sided empirical `p`-values (`>= 400–600` cluster resamples).

---

## 8. Primary & Cross-Year Benchmark Results (Full Dataset `S0`, `N = 1,628`)

![Main Benchmark PR-AUC Across Primary and Year-Gen](../figures/p5_fig04_main_model_benchmark_cis.png)
*Figure 4: Held-out `S0` PR-AUC comparison across classical (`E0–E4`), deep neural (`E1 GRU`, `E2 Seq4`, `E4 Concat`), and parameter-matched attention (`E5 ClassicalAttn` vs `E6 QuantumAttn`, 3-seed mean) models across `H3`, `H5`, and `H7`.*

Table 2 reports Primary (`N=238/236/234` valid) and Out-of-Year `2023 -> 2024` (`N=685/683/681`) test `PR-AUC [95% CI]` and `ROC-AUC`:

| Model | Primary `H3` (`PR / ROC`) | Primary `H5` (`PR / ROC`) | Primary `H7` (`PR / ROC`) | `Year-Gen H3` (`PR / ROC`) | `Year-Gen H5` (`PR / ROC`) | `Year-Gen H7` (`PR / ROC`) |
|---|---:|---:|---:|---:|---:|---:|
| `E0_dummy` (Base Rate) | `0.3739 / 0.500` | `0.6186 / 0.500` | `0.7821 / 0.500` | `0.4321 / 0.500` | `0.6515 / 0.500` | `0.7372 / 0.500` |
| `E1_weather_rf` (`Tab`) | `0.5622 [0.41,0.76] / 0.747` | `0.6961 [0.58,0.89] / 0.616` | `0.8586 / 0.624*` | `0.4309 / 0.457` | `0.7547 / 0.543` | `0.8871 / 0.678` |
| `E1_weather_gru_14d` | `0.4949 [0.35,0.71] / 0.650` | `0.6840 [0.58,0.87] / 0.569` | `0.8586 [0.81,0.96] / 0.624` | **`0.7180 [0.64,0.80] / 0.813`** | **`0.9024 [0.85,0.94] / 0.865`** | **`0.9480 [0.89,1.00] / 0.928`** |
| `E2_rgb_handcrafted_lr` | **`0.6402`** `[0.55,0.76] /` **`0.791`** | **`0.8226`** `[0.73,0.92] / 0.732` | `0.9034 / 0.727` | `0.6582 / 0.781` | `0.7651 / 0.682` | `0.9322 / 0.836` |
| `E2_rgb_resnet_t0` | `0.6263 [0.53,0.75] / 0.732` | **`0.8256 [0.75,0.93] / 0.737`** | `0.8660 [0.78,0.97] / 0.679` | `0.6368 / 0.729` | `0.7653 / 0.653` | `0.8646 / 0.757` |
| `E2_rgb_resnet_seq4` | `0.6185 [0.52,0.79] / 0.743` | `0.8193 [0.74,0.93] / 0.739` | **`0.9191 [0.86,0.98] / 0.759`** | `0.6117 / 0.736` | `0.8555 / 0.805` | `0.8500 / 0.734` |
| `E3_metadata_lr` *(conf.)* | `0.6488 [0.57,0.79] / 0.732` | `0.8240 / 0.743` | `0.9215 [0.85,0.99] / 0.756` | `0.6872 / 0.755` | `0.8585 / 0.741` | `0.9243 / 0.785` |
| `E4_multimodal_concat` | `0.5999 [0.46,0.80] / 0.742` | `0.8176 [0.70,0.95] /` **`0.754`** | `0.9089 [0.83,0.98] / 0.745` | `0.6510 / 0.774` | `0.8478 / 0.823` | `0.8928 / 0.819` |
| `E5_matched_cattn_4d` (`3s`) | `0.5877 ± 0.023 / 0.727` | `0.8120 ± 0.036 / 0.746` | `0.8974 ± 0.041 / 0.732` | `0.6820 ± 0.030 / 0.783` | `0.8426 ± 0.014 / 0.785` | `0.9017 ± 0.021 / 0.800` |
| `E6_quantum_attn_4q` (`3s`) | `0.6033 ± 0.027 / 0.734` | `0.7946 ± 0.043 / 0.725` | `0.8907 ± 0.033 / 0.729` | `0.6874 ± 0.021 / 0.788` | `0.8583 ± 0.027 / 0.802` | `0.8833 ± 0.014 / 0.774` |

*\*Note:* Classical `E1_weather` RF reaches `0.8586` (`H7 GRU` shown); `E3_metadata_lr` is explicitly marked confounded (`genotype`/`trt` epidemic priors). Notably, on unseen `2024` plots (`year_generalization`), **`E1_weather_gru_14d` achieves the highest `PR-AUC` and `ROC-AUC` across all three horizons**, outperforming every RGB and multimodal network!

---

## 9. Strict Lesion-Free Control (`Cohorts A–D3`, `P5-STR-01/02/03`)

![Strict Cohort Visual Evidence](../figures/p5_fig02_strict_cohort_examples.png)
*Figure 2: Native-resolution RGB (`suppress_marks=True`), segmentation mask (`85` = necrotic red, `127` = insect purple, `42` = healthy green), overlay, and zoomed crops across Cohort `C2`, `D1`, `D2` (`888`-px near-cutoff lesion), `D3` (margin-excluded `1,000+` px lesion), and `C1` (rust without `85`).*

![Cohort Partition and Interval Censoring](../figures/p5_fig03_cohort_funnel_and_intervals.png)
*Figure 3: (a) Monotonic increase in `H3/H5/H7` emergence rate from `Cohort C` (`8.7% H3`) and `Cohort B` (`21.1%`) up to `D2` (`72.0%`) and `D3` (`75.8%`). (b) Interval-censoring gap width (`median 24.3h`, `p90 45.5h`).*

![Saved vs Retrained Strict Cohorts](../figures/p5_fig05_strict_lesion_free_cv.png)
*Figure 5: (a) `Year-Gen H5` collapse of RGB models vs `WeatherGRU` resilience inside `Cohort C1`. (b) Models trained de novo via `5`-fold plot-grouped CV strictly inside `Cohort B`, `Cohort C`, and `P5-STR-03` (`>=500`-px threshold).*

1. **Out-of-Year Clean-Leaf Failure of RGB:** On strictly zero-`85`, zero-rust/pycnidia `2024 Cohort C1` leaves (`N=80`, `H5+ = 6`, `H7+ = 7`), saved `2023` RGB ResNet models fall to random (`H5 PR = 0.153–0.188, ROC = 0.491–0.516`; `H7 PR = 0.120–0.133`), whereas **`E1_weather_gru_14d` maintains `PR-AUC 0.6667 (ROC 0.980)` at `H5` and `0.7000 (ROC 0.973)` at `H7`**.
2. **Retrained `5`-Fold CV Strictly Inside `Cohort B` (`n85==0`, `N=670`):** Models trained from scratch without ever seeing `n85 > 0` frames clearly beat both `dummy_rate` (`0.209 H3 / 0.481 H5 / 0.660 H7`) and `E3_metadata` (`0.287 / 0.577 / 0.745`): `E1_weather_logreg` / `lgbm` achieve **`0.407 (ROC 0.756)` on `H3`**, **`0.680 (0.729)` on `H5`**, and `E1_weather_gru` **`0.844 (0.770)` on `H7`** (`E4_tab_logreg` `0.867 / 0.783`). Importantly, `4`-frame longitudinal **`E2_rgb_resnet_seq4`** (`0.358 H3 / 0.653 H5 / 0.784 H7`) consistently beats single-frame `E2_t0` (`0.325 / 0.642 / 0.773`).
3. **Strict Fungal-Free `Cohort C` (`N=326`, `8.7%` `H3+`) & `500`-px Onset (`P5-STR-03`):** On `Cohort C H3`, `E2_seq4` (`PR 0.218, ROC 0.748`) leads `E2_t0` (`0.137 / 0.611`); at `H5/H7`, weather and multimodal fusion carry signal (`E4/E6 ~0.42 H5`, `E6 0.679 / E1 0.620 H7`). Redefining onset strictly at `n85_max_cc >= 500` (`P5-STR-03`) shifts `66` `Cohort B` frames to positive (`31.3%` `H3+`), where `E5_matched_cattn_4d` (`0.544`) and `E1_weather_gru_14d` (`0.800 H5`) predict early incipient onset strongly above chance (`0.305 / 0.583`). Across all `8` strict-cohort CV comparisons, **`E6` and `E5` show zero significant difference (`p = 0.130–0.735`)**.

---

## 10. Generalization, Distribution Shift, Calibration & Input Stress (`P5-GEN-01..04`)

![Year Shift and Platt Calibration](../figures/p5_fig06_year_shift_and_calibration.png)
![Window Noise and Image Geometry](../figures/p5_fig07_robustness_window_noise_geom.png)
*Figures 6 & 7: Cross-year `2023 -> 2024` KS shift, validation-Platt `ECE` repair on Primary split, meteorological window (`72/168/336h`), weather noise (`sigma=0..1.0`), and image geometry (`96x384` vs `128x512 HD` vs `224x224 squashed`).*

1. **Quantified `2023 -> 2024` Drift:** KS tests reveal near-non-overlapping acquisition framing (`leaf_foreground_pct`: `90.9% -> 66.8%`, `KS = 0.940`), `7.4x` precipitation surge (`6.7 -> 49.5 mm`, `KS = 0.986`), solar irradiance drop (`268.5 -> 178.4 W/m2`, `KS = 0.761`), and `7.5x` heavier background rust (`4.9 -> 36.9`, `KS = 0.496`), while sub-threshold `n85` stays invariant (`KS = 0.048, p = 0.311`).
2. **Calibration Repair:** Fitting logistic Platt scaling strictly on Primary validation logits slashes test `ECE` across all `6` comparisons (`H3 E6: 0.225 -> 0.083`; `H5 E5: 0.118 -> 0.039`, `E6: 0.266 -> 0.094`), whereas `2023`-fitted Platt scaling fails on `2024` (`E6 H3: 0.146 -> 0.214`) due to seasonal shift.
3. **Window, Noise & High-Res Leaf Geometry:** `14`-day weather (`336h`) beats `7d` (`H3 0.498 vs 0.399`; `H5 0.698 vs 0.654`) and resists Gaussian noise up to `sigma = 1.0` SD (`PR >= 0.515 E1 / 0.619 E6`). Raising aspect-preserving resolution from `96x384` to **`128x512 HD`** boosts `ResNet18 Seq4 H3` by **`+0.066` PR-AUC on `Cohort A` (`0.654 vs 0.588`)** and **`+0.068` on `Cohort B` (`0.609 vs 0.541`)**, outperforming `224x224` squashing (`0.537 B`).

---

## 11. Critical Quantum vs. Classical Attention Ablations (`P5-QML-01/02`)

![Quantum vs Classical Ablations](../figures/p5_fig08_quantum_classical_ablations.png)
*Figure 8: Multi-seed (`42, 1337, 2026`) comparison of classical widths (`4d, 6d, 16d, 32d`) against quantum VQC configurations (`4q/6q`, `L=1..3`, `none/linear/ring` entanglement, `noreup`) and wall-clock runtime Pareto.*

Paired plot-cluster bootstrap tests across all `12` ensemble pairs on Primary `H3` and `H5` demonstrate **no statistically significant quantum advantage** (`Table 3`):
- **Capacity-Matched & Width Controls:** Classical `E5_cattn_6d` (`0.638 ± 0.021`, `4.2s`) outperforms `6q` (`0.616 ± 0.015`, `65.0s`) on `H3` (`delta = -0.010, p = 0.920`), and classical `16d` (`0.612 A / 0.562 B`, `4.5s`) / `32d` (`0.599 / 0.810`, `5.4s`) match `E6` (`p = 0.217–0.950`) at `6–15x` faster training with zero QNode calls. Even where multi-seed `6q` edges upward on `H5` (`0.833 ± 0.025, ECE 0.127`), paired bootstrap yields `delta PR = +0.0368 [-0.005, +0.079], p = 0.137`.
- **Circuit Mechanistic Ablations:** Removing all `CNOT` entanglers (`E6_noent`, `24` gates, depth `6`) drops `H5 PR-AUC` to `0.763` (ring minus noent `+0.061, p = 0.100`; `ROC p = 0.073`), and dropping data re-uploading (`noreup`) lowers `H5 ROC` (`-0.037, p = 0.070`). Entanglement and re-uploading supply real inductive nonlinearity inside the VQC, yet CPU simulation requires `86k–150k` QNode evaluations (`0.20–0.36 MB` vs `0.14–0.18 MB` peak memory) without surpassing unconstrained classical bottlenecks.

---

## 12. External Longitudinal Wheat (`Zenodo 22769969`) & Track B IoT Validation

![External Zenodo and Track B IoT](../figures/p5_fig09_external_zenodo_and_track_b.png)
*Figure 9: (a) External `5`-fold spatial OOF validation on Zenodo `22769969` wheat stripe rust (`N=240`, `DAI 20–27 -> DAI >= 33`). (b) Isolated Track B IoT AgriDataValue daily downy mildew (`1d, 3d, 7d`).*

1. **`P5-EXT-01` Zenodo `22769969` Longitudinal Wheat (`N=240` spatial tiles, `75.8%` pos):** Early causal trajectories (`DAI 20, 26, 27`) strongly predict `DAI >= 33` threshold crossing across unseen spatial folds: `LogReg` reaches **`PR-AUC 0.9875 / ROC-AUC 0.9588`** (`Brier 0.0825`, exceeding the `0.9009` upstream reference); `LightGBM` hits `0.9826 / 0.9443`. Three-seed `E6_4q` ensemble (`0.9826 / 0.9442`) outperforms `E5_4d` (`0.9724 / 0.9163`, `p = 0.010`), yet seed-level inspection exposes VQC variance (`seed 2026 E6` drops to `ROC 0.7888` vs `E5 0.8929`), and `E6_mean3s` simply ties `LightGBM` (`p = 0.997`) behind `LogReg`.
2. **Track B IoT Benchmarks:** On `AgriDataValue` (`2023–2024`), `E6` beats `E5` on `3/3` seeds at `H = 1d` (`down_mildew` `0.525 vs 0.428, p < 0.001`; `powdery_mildew` `0.519 vs 0.421, p = 0.005`), though `LogReg` achieves `0.619 / 0.594`. On `Lecce` `24h` soil moisture (`N=6,607` test hours), linear `Ridge` (`RMSE 4.02, R2 = 0.965`) strongly beats both `E5` (`11.27, R2 = 0.721`) and `E6` (`12.06, R2 = 0.681`).

---

## 13. Quantitative Interpretability & Error Mode Analysis (`P5-INT-01`)

![Grad-CAM and Weather Saliency](../figures/p5_fig10_gradcam_and_weather_saliency.png)
![Modality Drop and Attention Diagnostics](../figures/p5_fig11_modality_drop_and_attention.png)
![Subgroup Generalization](../figures/p5_fig12_subgroup_and_failure_modes.png)
*Figures 10–12: Cohort-wide Grad-CAM (`71` test images), `WeatherGRU` `336h` temporal & channel saliency, modality-drop & uniform attention collapse (`~1.384` entropy), and `obs_0` / cultivar subgroup behavior.*

1. **Grad-CAM Across `71` Leaves (`LightLeafCNN`):** Mean activation on `mask == 85` rises above healthy `42` pixels (`0.207 vs 0.151` in `D2`, `0.302 vs 0.215` in `D3`), yet **background padding retains slightly higher mean CAM (`0.217–0.271`) than leaf interiors (`0.151–0.227`, `hot20_in_leaf = 28%–39%`)**, cautioning that coarse boundary silhouettes contribute to CNN logits.
2. **Weather Biological Alignment:** Gradient saliency peaks cleanly during **`-168h..-72h` (`3–7` days pre-`t0`, STB latent wetness window)** rather than the last `24h`, and `10`-repeat permutation identifies **`DewPoint (KLO)`** (`PR drop +0.091 H3 / +0.046 H5, H7`) and **`Wind (KLO)`** (`+0.023 / +0.044 / +0.033`) as causal meteorological drivers, with `0.000` reliance on imputation flags.
3. **Modality Drop & Attention Collapse:** At `d_bot = 4`, both `E5` and `E6` exhibit near-maximum uniform Shannon entropy (`1.382–1.385` vs `ln(4) = 1.3863`, `~0.25` per token). Zeroing `RGB` causes steep `Primary H3` PR-AUC loss (`E5: -0.083`, `E6: -0.074`; `Cohort B E6: 0.665 -> 0.460`), whereas zeroing `Weather` mildly helps within-season `Primary S0` (`E5: +0.044, E6: +0.033`) while cold-start first-visit leaves (`obs_0`) depend overwhelmingly on `E1 Weather` (`PR 0.726 Primary H3 / 0.705 YearGen H5` vs `0.246 / 0.292` RGB-only).
4. **Error Breakdown:** Top false positives (`p >= 0.80`) carry existing co-infection (`n85 <= 1,726`, `n_rust <= 64`) crossing `1,000` px just outside `72h` (`3.03–7.05 d` horizon-boundary misses), while top false negatives (`p <= 0.25`) arise in rapid `DIAVEL`/`KOBRA PLUS` transitions (`dt ~ 2.83 d` from `n85 = 0`).

---

## 14. Summary of Negative Results & Boundaries

1. **No Track A Quantum Advantage:** Across `12` multi-seed width/depth/entanglement controls on wheat, `E6` provides zero significant discrimination gain (`p >= 0.100`) at `6–15x` higher CPU simulation cost.
2. **No Pure Asymptomatic Claim Inside `S0`:** `58.8%` (`958/1,628`) of SympAtique pre-lesion leaves contain `85` damage (`33` >= `1,000` px at ROI margins). True clean-leaf (`Cohort C`) `H3` risk drops to `8.7%` and `2024` RGB ResNet models fail without weather features.
3. **Simple Tabular Models Lead Small/Clean Cohorts:** Regularized `LogReg` leads `Zenodo 22769969` (`ROC 0.959`), `AgriDataValue 1d` (`0.619`), `Lecce` (`Ridge R2 = 0.965`), and `Cohort B H3` (`0.407`).
4. **Cross-Year Calibration Failure:** Static `2023` Platt scaling does not stabilize `2024` `ECE` under extreme precipitation/framing drift.

---

## 15. Limitations & Reproducibility Statement

Simulation uses noise-free CPU statevectors (`default.qubit`) on small `4–6` qubit bottlenecks; NISQ hardware shot/gate noise was intentionally excluded because ideal simulation already showed Track A parity. Full environment locks (`Python 3.13.14`, `PyTorch 2.15.0+cpu`, `PennyLane 0.45.1`), command sequences, and `25/25` unit/integration tests reside in [`PHASE5_REPRODUCIBILITY_PACKAGE.md`](../PHASE5_REPRODUCIBILITY_PACKAGE.md) and [`tests/`](../../../tests/), with machine-readable plotting tables under `data/processed/phase5/figure_source_data/`.

---

## 16. Ethics, Domain Utility & Conclusion

By auditing label semantics down to upstream morphology kernels, exposing non-uniform cross-year acquisition drift (`leaf_foreground_pct` shift), and publishing negative quantum-advantage results alongside reproducible `5`-fold clean-cohort baselines, PhytoQ provides a transparent methodological template for operational digital agronomy: deploy weather-anchored (`DewPoint`/`Wind` `336h`) risk forecasting during cold-start/cross-year regimes, fuse aspect-preserving `128x512` longitudinal imagery as serial leaf observations accumulate, and reserve VQCs for targeted scientific hypothesis testing rather than premature field deployment.

---

## 17. Verified References

1. Anderegg, J., & McDonald, B. A. (2026). High-Resolution Leaf Image Sequences with Geometric Alignment for Dynamic Phenotyping of Foliar Diseases (*SympAtique*). *Scientific Data*. DOI: `10.1038/s41597-026-06567-y`; Dataset DOI: `10.3929/ethz-b-000739194`.
2. Roth, L., Boss, M., Kirchgessner, N., et al. (2025). The FIP 1.0 Data Set: Highly resolved annotated image time series of 4,000 wheat plots grown in 6 years. *GigaScience*. DOI: `10.1093/gigascience/giaf051`.
3. Bömer, J., Marks, E., et al. Sugar4D: A Dataset of Temporally Consistent Instance Annotations for 4D Plant Phenotyping. *Scientific Data*. DOI: `10.60507/FK2/IS8YBZ`.
4. Plant Phenomics Longitudinal UAV Wheat Stripe Rust Benchmark & Reference Code. Zenodo DOI: `10.5281/zenodo.22769969`.
5. Singh, D., Jain, N., Jain, P., Kayal, P., Kumawat, S., & Batra, N. (2020). PlantDoc: A Dataset for Visual Plant Disease Detection. *ACM CoDS COMAD*. DOI: `10.1145/3371158.3371196`.
6. Mohanty, S. P., Hughes, D. P., & Salathé, M. (2016). Using Deep Learning for Image-Based Plant Disease Detection. *Frontiers in Plant Science*, 7, 1419. DOI: `10.3389/fpls.2016.01419`.
7. Wiesner-Hanks, T., et al. (2018). Image set for deep learning: field images of maize annotated with disease symptoms. *BMC Research Notes*. DOI: `10.1186/s13104-018-3548-6`.
8. Wei, T., Chen, Z., Yu, X., Chapman, S., Melloy, P., & Huang, Z. (2024). PlantSeg: A Large-Scale In-the-wild Dataset for Plant Disease Segmentation. Zenodo DOI: `10.5281/zenodo.13958858`.
9. Petchiammal, et al. (2022/2023). Paddy Doctor: Visual Image Dataset for Automated Paddy Disease Classification and Benchmarking. *ACM*. DOI: `10.1145/3570991.3570994`.
10. Local IoT Benchmarks Audited: `AgriDataValue` (`agridatavalue_14989522`) & `Lecce` Tomato Smart-Farm IoT (`mendeley_c837v6p8ph`).
