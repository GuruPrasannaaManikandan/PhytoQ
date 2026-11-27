# Pre-Symptomatic Feasibility, Dataset Selection & Next-Phase Handover Report

**Project:** Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction Using RGB Images, Environmental Dynamics, and IoT Sensor Data  
**Audit Date:** 2026-11-26

---

## 1. Pre-Symptomatic Data Feasibility Assessment (Deliverable 6)

### 1.1 Can ETH Zurich `10.3929/ethz-b-000739194` Support Genuine Pre-Symptomatic Forecasting?
Based on direct inspection of `PMC12913674_Anderegg_2026.xml` and quantitative audit of all **11,768 observations** across **1,029 tracked leaves** in `data_leaf.rds` (`209,892` lesion-timepoint rows across `60,207` tracked lesions):

1. **What exists:**
   - **461 of 1,029 leaf sequences (44.8%)** begin at $t_0$ with zero detected necrotic lesions (`n_lesion == 0`), zero rust pustules (`n_rust == 0`), and zero pycnidia (`n_pycn == 0`).
   - **456 sequences** start with `n_lesion == 0` and subsequently develop `n_lesion > 0` (`317` have $\ge 3$ pre-lesion frames; `183` have $\ge 5$ pre-lesion frames).
   - **61 sequences** have $\ge 3$ frames where **all three symptom counters** (`n_lesion`, `n_rust`, `n_pycn`) equal zero before any symptom appears.
   - All **1,029 sequences** have full **7-day and 14-day pre-observation hourly weather history** (`mean_tmp`, `mean_rh` on-site + external NASA POWER, ERA5, MeteoSwiss OGD).

2. **Critical Scientific Gaps & Limitations (Why ETH 739194 is Class B, NOT Class A):**
   - **Gap 1 — Absence of True Healthy Control Cohort ("Healthy plants that remain healthy"):** Only **5 of 1,029 leaves** remain `n_lesion == 0` throughout their sequence, and only **2 leaves** (`ESWW0070023_10`, 7 frames; `ESWW0090129_8`, 1 frame) remain completely zero across `n_lesion`, `n_rust`, and `n_pycn`. Even under the `F0I` (fungicide, no inoculation) treatment (119 leaves), all sequences eventually develop minor lesions or senescence (`min max_placl = 0.017` for sequences $\ge 8$ frames). Consequently, a binary classifier distinguishing *"will stay healthy"* vs *"will develop disease"* is **severely class-imbalanced** unless reformulated as **time-to-symptom-onset / future severity trajectory forecasting** or low-vs-high disease severity classification (e.g., `placl < 0.01` gives 103 leaves).
   - **Gap 2 — Unknown Per-Leaf Latent Infection Date:** The dataset records plot-level inoculation treatments (`0FI1`, `FI2`), not the exact molecular infection timestamp of each individual leaf (natural infection also occurred). Thus, frames with `n_lesion == 0` represent **pre-lesion-detection** (visual/model-threshold pre-symptomatic) rather than confirmed latent infection vs uninfected states. Furthermore, tiny chlorotic/insect-damage pixels (`la_damaged > 0`) can appear before a `>1000 px` lesion contour triggers `n_lesion > 0` in `SymptomTracker.py`.
   - **Gap 3 — Artificial White Reference Marks:** Every leaf in the dataset carries manually drawn white ink alignment marks. Any CNN/EfficientNet feature extractor must mask or ignore these marks to prevent shortcut learning.
   - **Gap 4 — Zero In-Situ Soil or Leaf-Wetness IoT Sensors:** ETH 739194 contains only on-site air temperature and relative humidity (`weather_covariates.csv`). It has **no** soil moisture, soil temperature, soil pH, rainfall, or leaf wetness sensors.
   - **Gap 5 — Single Geography & Crop:** All sequences come from winter wheat at one station (Lindau-Eschikon, Switzerland).

---

## 2. Weather & IoT Availability Assessment (Deliverable 7)

| Modality | Verified Available Data for ETH Eschikon (`47.449°N, 8.682°E`) | Missing / Unverified Modalities |
|---|---|---|
| **On-Site Micro-Weather** | `weather_covariates.csv`: 12,073 hourly rows (`mean_tmp`, `mean_rh`), 0 missing values during active 2023 & 2024 seasons. | Precipitation, solar radiation, wind, pressure, dew point, leaf wetness. |
| **External Weather (Downloaded)** | **MeteoSwiss OGD** (`KLO` 11.49 km, `PFA` 9.72 km): hourly temp, RH, dew point, precip, global radiation, pressure, wind, ET₀, station soil temp (5/10/20 cm). **NASA POWER** (hourly & daily) and **Open-Meteo ERA5** (hourly, incl. reanalysis 0–7 cm soil temp & moisture). | Measured in-canopy **leaf wetness duration (LWD)**. Must be derived (with explicit disclosure) or omitted. |
| **In-Situ Agricultural IoT** | Independent real datasets downloaded from **Parma, Italy** (`35wh56287y`, 318 km away, Tomato 2023, soil moisture/temp/EC/CO2), **Lecce, Italy** (`c837v6p8ph`, 1,091 km away, 2025, soil moisture/pH/EC), and **AgriDataValue** (`Zenodo 14989522`, EU vineyard, daily temp/RH/rain + mildew labels, real + synthetic separated). | **ZERO** co-located in-situ soil moisture, soil pH, or leaf wetness IoT telemetry exists for ETH Eschikon wheat plots or any other longitudinal RGB leaf disease dataset. |

---

## 3. Dataset Selection Recommendation & Fallback Strategy (Deliverable 8)

### 3.1 Selected Datasets by Role
1. **Best Primary RGB / Longitudinal Dataset:** **ETH Zurich Leaf Image Sequences (`10.3929/ethz-b-000739194`)**
   - *Rationale:* Only open-access dataset providing near-daily (~24–31 h), sub-millimeter (~0.03 mm/px), geometrically aligned RGB sequences of individual leaves (`1,029` tracked leaves, `60,207` lesions) with timestamps, cultivar/treatment metadata, segmentation masks, and transitions from zero-lesion frames to established disease.
2. **Best Supplementary RGB Dataset:** **PlantDoc-Dataset (`pratikkayal/PlantDoc-Dataset`, CC BY 4.0)**
   - *Rationale:* Real-field RGB disease imagery across 13 crop species (27 classes) suitable for visual backbone pretraining/domain validation, avoiding PlantVillage's artificial studio-background bias. *(Note: strictly static; never use for temporal forecasting).*
3. **Best Weather Dataset Combination:** **ETH On-Site `weather_covariates.csv` + MeteoSwiss OGD (`KLO`/`PFA`) + NASA POWER / Open-Meteo ERA5**
   - *Rationale:* On-site hourly temperature & RH capture exact canopy microclimate; MeteoSwiss stations (`9.7–11.5 km` away) supply verified ground-measured precipitation, solar radiation, wind, pressure, dew point, and station soil temperature (`5–20 cm`); NASA POWER & ERA5 provide gap-free hourly/daily fallback.
4. **Best IoT Dataset (For Architectural Validation Only — NOT Multimodal Fusion with ETH RGB):** **Mendeley `10.17632/c837v6p8ph.2` (Lecce soil moisture/pH/EC) + `10.17632/35wh56287y.2` (Parma LoRaWAN soil moisture/temp/EC) + Zenodo `10.5281/zenodo.14989522` (AgriDataValue real-only grapevine mildew daily telemetry)**
   - *Rationale:* These are genuine, non-simulated physical sensor logs with verified timestamps and metadata.

### 3.2 Mandatory Scientific Fallback Strategy (Anti-Fabrication Rule)
Because **no public dataset aligns RGB leaf sequences with in-situ soil/IoT sensors from the same plants**, combining Parma/Lecce IoT sensors with ETH Zurich wheat leaf images into a single "synchronized sample" would be **scientifically invalid and dishonest**. We therefore recommend a **Two-Track Experimental Architecture** (or scoped research claim):

- **Track A (Primary Longitudinal Vision + Weather Forecasting Benchmark):**
  - Use **ETH 739194** (aligned RGB sequences + `data_leaf.rds` onset/severity targets) + **ETH on-site weather + MeteoSwiss OGD (`KLO`/`PFA`) + NASA POWER** (7–14 day historical weather encoder).
  - **Recommended Claim Modification:** Explicitly scope the primary multimodal claim to **"Pre-Lesion / Early-Symptom Foliar Disease Risk & Progression Forecasting from Longitudinal RGB + Site-Matched Meteorological Dynamics"** (removing unverified in-situ soil IoT from the ETH experimental claim unless ERA5/MeteoSwiss soil covariates are explicitly labeled as regional meteorological/reanalysis covariates).
- **Track B (Standalone Sensor-Encoder Validation / Transfer Ablation):**
  - Validate the **IoT Time-Series Encoder** and **Hybrid Quantum Temporal Attention** independently on **AgriDataValue real-only (`1,511` daily rows, weather $\rightarrow$ mildew risk)** and **Lecce/Parma real IoT sensor streams** (multivariate sensor forecasting/imputation), demonstrating architectural readiness for future co-located IoT+RGB field trials.

---

## 4. Handover for Phase 2 (Deliverable 11)

1. **Data Scope Expansion (Optional):** Only 10 of 1,029 ETH leaf sequences' RGB crops (`processed/reg/`) were downloaded locally (`289.26 MB`) due to the 190 GB `C:` free-space constraint vs. 377.9 GiB full archive. Phase 2 modeling can either stream/download batches of `processed/reg/<uid>/result/piecewise/` (~70 GB total for all 1,029 sequences' crops/results) onto `D:` (`535 GB` free) or download `~150–300` targeted pre-lesion sequences (~15–25 GB).
2. **Immediate Preprocessing Actions Before Modeling:**
   - Mask out white reference marks in ETH RGB images before CNN/EfficientNet feature extraction.
   - Define rigorous, leak-free prediction horizons (e.g., given frames $t_{-k}\dots t_0$ where `n_lesion == 0` and `placl < 0.001`, plus causal weather window $[t_0 - 14\text{d}, t_0]$, predict symptom emergence `n_lesion > 0` or `placl >= 0.01` within $t_0 + \{3, 5, 7\}$ days).
   - Enforce `GroupKFold` / temporal-block splitting by `plot_UID` and `year` (2023 vs 2024) so leaves from the same plot or same imaging date never leak between train and test folds.
   - Exclude all `*_synth_*` and `*_noised_*` files from `AgriDataValue` during any real-data IoT evaluation.
