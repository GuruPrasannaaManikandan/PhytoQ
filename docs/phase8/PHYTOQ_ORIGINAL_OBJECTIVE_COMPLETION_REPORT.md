# PHYTOQ PHASE 8 — ORIGINAL RESEARCH OBJECTIVE COMPLETION AUDIT

**Audit Date:** 2026-11-28  
**Repository:** `C:\Users\CH.SC.U4CSE24138\PhytoQ` (`main`)  
**Verdict:** **`B. Core framework implemented, but one or more original modalities/objectives remain incomplete.`**

---

## 1. Original Research Objective

As reconstructed from [`reports/dataset_discovery_report.md`](../../reports/dataset_discovery_report.md) and [`reports/research_gap_implications.md`](../../reports/research_gap_implications.md), the original PhytoQ research proposal was:

> **Original Title:** *Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction Using RGB Images, Environmental Dynamics, and IoT Sensor Data*

The original concept proposed:
1. **Three-modality synchronous fusion** over the same tracked plants: (i) longitudinal RGB leaf imagery, (ii) historical environmental/meteorological dynamics, and (iii) in-situ IoT sensor telemetry (soil moisture, soil temperature, soil pH, electrical conductivity [EC], and leaf wetness).
2. **Pre-symptomatic / pre-infection disease forecasting** prior to visible lesion emergence.
3. **Hybrid quantum-classical temporal/multimodal attention** evaluated rigorously against classical ML, deep learning, and parameter-matched classical attention baselines.
4. **End-to-end reproducibility, interpretability, external validation, and standalone inference.**

---

## 2. Actual Implemented Architecture

Due to the verified absence of any public dataset co-locating longitudinal leaf RGB sequences with in-situ soil/leaf-wetness IoT sensors (`26` candidate datasets audited in [`reports/dataset_compatibility_matrix.csv`](../../reports/dataset_compatibility_matrix.csv)), the implemented system follows a **Two-Track Anti-Fabrication Architecture**:

- **Track A (Primary Two-Modality + Metadata System):** ETH Zurich *SympAtique* winter wheat longitudinal RGB (`1,628` pre-lesion origins across `260` leaves / `72` plots) + strictly causal `7d/14d` hourly meteorology (on-site ETH temp/RH + MeteoSwiss `KLO` station `11.49 km` away) + observable metadata (`18d/22d`), forecasting **pre-lesion-threshold STB emergence** at `H3`, `H5`, and `H7` across `primary_plot_grouped` and `year_generalization` (`2023 -> 2024`) splits.
- **Track B (Isolated IoT Encoder Validation):** Separate chronological-embargo pipelines validating `TrackBSequenceAttentionNet` (`E5` classical vs `E6` `4`-qubit VQC attention) + tabular baselines on **AgriDataValue** real-only vineyard telemetry (`1,511` daily rows, `down_mildew` & `powdery_mildew`, `1d/3d/7d`) and **Lecce** multi-sector precision irrigation IoT (`zones 1,2,4,5`, `24h` soil moisture regression).
- **External Related-Task Benchmark:** **Zenodo `22769969`** (`N=240` spatial UAV wheat stripe rust tiles, `5`-fold GroupKFold, spectral/thermal features at `DAI 20–27` predicting `DAI >= 33`).

---

## 3. Three-Modality Feasibility Assessment (Track A + IoT)

**Conclusion:** **Unified three-modality (RGB + Weather + In-Situ IoT) integration on the same plants is scientifically impossible with the datasets currently in the repository or available publicly.**

| Compatibility Criterion | Track A (`ETH 739194`) | `AgriDataValue` (`14989522`) | `Parma LoRaWAN` (`35wh56287y`) | `Lecce` (`c837v6p8ph`) | Unified Fusion Possible? |
|---|---|---|---|---|---|
| **Crop** | Winter wheat | Grapevine | Tomato | Tomato / Zucchini / Blueberry | **No** (different species & pathogens) |
| **Geography** | Lindau-Eschikon, CH (`47.449°N, 8.682°E`) | EU vineyard (omitted) | Parma, IT (`318 km` away) | Lecce, IT (`1,091 km` away) | **No** (`318–1,091 km` apart) |
| **Time Period** | 2023–2024 | 2020–2024 | Summer 2023 | Feb–Sep 2025 | **No** (`Lecce` 2025 has 0 overlap) |
| **Shared Plot / Leaf IDs** | `plot_UID`, `leaf_UID` | Field-level only | 3 crop lines | 5 farm sectors | **No** (`0` shared IDs) |
| **In-Situ Soil / LWD IoT** | **None** (`weather_covariates.csv` = air T/RH only) | Air T/RH/Rain only (no soil) | Soil moisture/T20cm/EC (no pH) | Soil moisture/pH/EC | **No** |
| **Disease Labels** | `n_lesion`, `n_rust`, `n_pycn` | `down_mildew`, `powdery_mildew` | **None** | **None** | **No** |

Merging Parma/Lecce/AgriDataValue sensor streams with ETH Zurich wheat leaves would fabricate cross-site/cross-crop pairs and violate scientific integrity. Track B is therefore rightly preserved as an independent IoT benchmark.

---

## 4. Objective Completion Matrix (15 Research Objectives)

| # | Original Research Objective | Status | Verified Evidence & Remaining Qualification |
|---|---|---|---|
| 1 | **Classical Machine Learning** | **Complete** | `LogReg`, `RF`, `LGBM`, `Ridge` across Track A (`108` `.joblib` bundles), Track B (`20` bundles), Phase 5 CV (`225`), Zenodo (`15`). |
| 2 | **Deep Learning** | **Complete** | `WeatherOnlyNet`, `RGBPrecomputedNet`, `LightLeafCNN`, `MultimodalConcatNet`, `TrackBSequenceAttentionNet` trained & saved (`507` `.pt` weights). |
| 3 | **Temporal Modelling** | **Complete** | Causal `Conv1d+GRU+Attn` (`336h`), `TemporalSequenceHead` (`K<=4`, `dt<=0`), and Track B `GRU+diurnal` pooling. |
| 4 | **Multimodal Fusion** | **Partial (2/3 Modalities)** | **Implemented for RGB + Weather + Metadata (`E4/E5/E6`)**; **3-modality RGB + Weather + In-Situ IoT NOT implemented** due to zero co-located IoT data. |
| 5 | **Quantum Feature Encoding** | **Complete (Simulated)** | `RX(pi * tanh(x * in_scale + in_shift))` with optional data re-uploading (`reupload=True/False`) in `VariationalQuantumTransform`. |
| 6 | **Variational Quantum Circuits** | **Complete (Simulated)** | `4q`/`6q`, `L=1..3`, `RY/RZ` rotations + `CNOT` (`ring`/`linear`/`none`), `PauliZ` expval on PennyLane `default.qubit` (`backprop`). No physical QPU run. |
| 7 | **Quantum-Classical Optimization** | **Complete** | End-to-end PyTorch `AdamW` + `BCEWithLogitsLoss`/`SmoothL1Loss` + `clip_grad_norm_` across `E6` & Track B; `5,926` epoch history rows saved. |
| 8 | **Forecasting (`H3/H5/H7`)** | **Complete (Scoped)** | `0` censoring errors across `1,628` samples. Scoped to **pre-lesion-threshold emergence**, not molecular pre-infection (`t_inf`). |
| 9 | **Independent Inference** | **Complete** | `src/inference/predict.py` + `875` `.bundle.json` artifacts; verified `<= 4.4e-7` diff on Track A (`126` preds) & Track B (`14` preds). |
| 10 | **Model Comparison** | **Complete** | Parameter-matched `E5` vs `E6` (`<= 96` params diff), `E0..E4`, `16d/32d` wide classical, `6q`, `L1/L3/noent/linear` ablations. |
| 11 | **Interpretability** | **Complete (w/ Caveat)** | Quantitative Grad-CAM (`71` leaves), weather temporal saliency, permutation drop (`DewPoint` #1), modality-drop, attention entropy. *(Grad-CAM background leak documented: bg > leaf).* |
| 12 | **Robustness** | **Complete** | `2023 -> 2024` KS shift, Platt recalibration, `72h/168h/336h` windows, Gaussian weather noise, `96x384` vs `128x512` vs `224x224` geometry. |
| 13 | **External Validation** | **Partial (Related-Task)** | `Zenodo 22769969` (`N=240` UAV stripe rust tiles) executed leak-free, but classified as **related-task benchmark**, not direct ETH wheat external validation. |
| 14 | **Statistical Significance** | **Complete** | Plot-clustered bootstrap CIs, Holm-Bonferroni (`12/12` QML `p=1.000`), TOST equivalence (inconclusive at `±0.03`). |
| 15 | **Reproducibility** | **Complete** | `875/875` bundles validated, `src/pipeline.py --stage smoke` passed (`7.64s`), `32/32` pytest tests passed (`57.71s`), SHA-256 checksums verified (`0` mismatches). |

---

## 5. Adversarial Verification Findings

Independent inspection of Phase 7 scripts, CSVs, and tests confirmed:
1. **`126` Track A predictions:** Genuinely computed from raw `.jpg` leaf crops (via `load_processed_rgb` + `ResNet-18` / `LightLeafCNN` / handcrafted features) and raw `weather_14d` `.csv` files (via `load_weather_window`), **not** from cached `.npy`/`.npz` arrays.
2. **`14` Track B predictions:** Genuinely sliced from raw `agridatavalue_vine_real_only_cleaned.csv` and `dataset_zone_1_preprocessed.csv` with `already_scaled=False`. *Minor gap:* `track_b_raw_inference_verification.csv` exercised neural `E5/E6` only; Track B classical tabular bundles (`20` `.joblib`) were verified separately in `verify_all_artifacts.py`.
3. **Coverage Matrix & `875` Bundles:** `875/875` `.bundle.json` files (`507` `.pt` + `368` `.joblib`) and `8/8` reproducibility SHA-256 checksums matched with `0` mismatches.
4. **Causality Audit Distinction:** `docs/phase7/forecasting_causality_audit.json` audited **target label/censoring invariants** (`0` errors), while input-feature causality (`3,256` weather CSVs `hours_before_t0 < 0` and `1,628` RGB sequences) is verified by `src/validation/integrity.py` (`overall_passed: true`).
5. **Test Realism:** `tests/integration/test_end_to_end_smoke.py` uses synthetic `torch.randn` tensors for fast mini-training smoke checks, whereas `tests/data/test_phase4_data.py`, `tests/integration/test_inference_and_pipeline.py`, `tests/integration/test_phase7_acceptance.py`, and `tests/phase5/test_phase5_pipeline.py` execute against real disk files and saved weights (`32/32` passing).
6. **Unused Raw IoT Data:** `data/processed/sensors/parma_tomato_env_cleaned.csv` and `parma_tomato_soil_cleaned.csv` exist on disk but have no Track B model runner (scientifically justified since Parma contains zero disease labels).

---

## 6. Scientific Limitations & Required Additional Data

1. **Missing Co-Located Three-Modality Field Data:** To execute a genuine RGB + Weather + In-Situ IoT fusion model, a new field trial must simultaneously collect: (a) longitudinal leaf-level RGB sequences (`plot_UID`, `leaf_UID`, `t0`), (b) hourly canopy/station weather, and (c) co-located plot-level soil moisture, soil temp, soil pH/EC, and **leaf wetness duration (LWD)** sensors sharing exact `plot_UID` and UTC timestamps.
2. **No True Molecular Infection Timestamp (`t_inf`):** Requires qPCR or controlled-inoculation leaf-level timestamps to distinguish latent infection from sub-threshold chlorosis (`mask == 85`).
3. **No Quantum Advantage Demonstrated:** On Track A wheat, `E6` (`4q` VQC on `default.qubit`) performs at statistical parity with `E5`.
4. **Single-Site Primary Cohort:** Track A covers one station (ETH Eschikon) over two seasons (`2023–2024`).

---

## 7. Recommended Future Implementation Work (Only When New Data Exists)

1. If a co-located wheat RGB + Weather + In-Situ IoT dataset is acquired, add a 5th domain token `tok_iot` (`IoTSequenceEncoder -> (B, 48) -> (B, d_bot)`) into `MultimodalTokenAttentionNet`, keeping the existing two-modality Track A pipeline unchanged as the ablation baseline.
2. Optionally benchmark `E6` on noisy quantum backends (`qiskit`/`pennylane` noise models or QPU) if hardware access is obtained.

---

## 8. Final Verdict

**`B. Core framework implemented, but one or more original modalities/objectives remain incomplete.`**

The PhytoQ software framework, anti-leakage data pipelines, two-modality Track A system, isolated Track B IoT system, hybrid quantum-classical attention models, `875` serialized bundles, standalone inference CLI, unified pipeline, and `32` automated tests are **100% implemented, verified, and reproducible**. The original **three-modality (RGB + Weather + In-Situ IoT) fusion** and **true pre-infection (`t_inf`) detection** remain incomplete solely because **no compatible co-located dataset exists publicly**, and the project rightly refused to fabricate invalid cross-site merges.
