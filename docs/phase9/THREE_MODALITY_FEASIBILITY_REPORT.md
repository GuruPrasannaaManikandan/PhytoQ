# PHYTOQ PHASE 9 — THREE-MODALITY DATA ACQUISITION & FEASIBILITY REPORT

**Date:** 2026-11-28  
**Repository:** `C:\Users\CH.SC.U4CSE24138\PhytoQ`  
**Scope:** Independent evaluation of Strategy A (existing public datasets) and Strategy B (prospective field data-collection protocol) to support unified 3-modality fusion (**Longitudinal RGB + Meteorology + In-Situ IoT**) without fabricating cross-site links.

---

## 1. Executive Summary & Final Decision

1. **Best Available Compatible Dataset:** **ETH Zurich *SympAtique* (`10.3929/ethz-b-000739194`)** paired with MeteoSwiss `KLO` remains the strongest public longitudinal wheat disease dataset (`7/10` compatibility), but it is **strictly two-modality (RGB + Meteorology)** plus observable metadata.
2. **Does Any Public Dataset Support Genuine Three-Modality Fusion?** **NO.** Across `26` previously audited datasets and additional 2024–2026 repository searches (Zenodo, Figshare, Dryad, Mendeley Data, ETH Research Collection, GigaScience, Agrometeo), **zero** public datasets contain genuinely co-located longitudinal leaf/canopy RGB imagery, meteorological time series, and plot-level in-situ soil/leaf-wetness IoT sensors with matching plant/plot IDs and disease progression labels.
3. **Is Pre-Infection (`t_inf`) Prediction Possible with Existing Labels?** **NO.** Even *SympAtique* provides visual symptom-threshold emergence (`n_lesion > 0`, contour area `>= 1,000 px`), not per-leaf molecular inoculation/infection timestamps (`958/1,628` pre-lesion frames already exhibit sub-threshold/margin `mask == 85` pixels).
4. **Is Additional Data Collection Necessary for Three-Modality Fusion?** **YES.** A dedicated prospective field experiment (Strategy B) is mandatory before training or claiming a unified 3-modality RGB + Weather + IoT model.
5. **Preservation Guarantee:** Existing Track A (2-modality ETH wheat) and Track B (isolated `AgriDataValue` & `Lecce` IoT) pipelines and validated results remain **100% untouched**. No unrelated datasets were combined and no sensor streams were synthesized.

---

## 2. Strategy A — Public Dataset Compatibility Audit

Full structured comparison is saved in [`THREE_MODALITY_DATASET_CANDIDATES.csv`](THREE_MODALITY_DATASET_CANDIDATES.csv). Key findings by candidate class:

- **ETH Zurich *SympAtique* (`10.3929/ethz-b-000739194`, Anderegg & McDonald 2026):**
  - *Crop/Disease:* Winter wheat (*Z. tritici* STB, brown rust, yellow rust), Lindau-Eschikon (`2023–2024`), `1,029` tracked leaves (`11,768` obs).
  - *Why 3-Modality Fails:* Contains on-site hourly air temperature/RH (`weather_covariates.csv`), **but zero in-situ soil moisture, soil temperature, soil pH/EC, or plot-level leaf wetness sensors**. Nearby `Agrometeo` Lindau station (`~542 m`) logs leaf wetness & station soil temp at `10`-min resolution (accessible via Agroscope request), but is **one single station** rather than plot-level IoT across the `72–95` experimental plots.
- **ETH Zurich FIP 1.0 (`20.500.11850/697773`, Roth et al. 2025):**
  - *Crop/Modalities:* `>4,000` winter wheat plots at Eschikon (`6` seasons), `153,000+` aligned RGB/NDVI/thermal images + weather + `0.05 m` station soil temp.
  - *Why 3-Modality Fails:* Tracks general agronomic traits (cover, height, heading, senescence, yield, protein) rather than pathogen-specific lesion emergence, and lacks plot-level soil moisture/EC/LWD IoT.
- **Zenodo `22769969` (Wheat Stripe Rust UAV):** `240` longitudinal tiles (`DAI 20–39`), **excludes raw RGB orthomosaics** and lacks weather and soil/IoT sensors.
- **Mendeley `65jxyrxv7b.1` (Kathole et al. 2024, Smart Agriculture IoT):** Real Arduino/ESP8266 ThingSpeak IoT (temp, RH, light, soil moisture/temp/pH, TDS), **zero RGB images, zero crop/plot IDs, zero disease labels**.
- **AgriDataValue (`Zenodo 14989522`), Parma (`35wh56287y.2`), Lecce (`c837v6p8ph.2`):** Isolated Track B IoT benchmarks (`1,511` daily vineyard rows; `318 km` / `1,091 km` from ETH; `2025` vs `2023–2024`; zero RGB imagery).
- **Static Vision Repositories (`NWRD`, `WFD`, `PlantSeg`, `PlantDoc`, `PlantVillage`):** Single-frame snapshots lacking longitudinal leaf IDs, timestamps, weather, and IoT sensors.

---

## 3. Strategy B — Prospective Three-Modality Field Data-Collection Protocol

Because no public dataset closes the 3-modality + `t_inf` gap, the following prospective protocol specifies the minimum scientifically valid field trial required to enable unified RGB + Weather + IoT pre-symptomatic forecasting. *(Note: This is a prospective design, not an executed dataset.)*

### 3.1 Experimental Plot & Crop Design
- **Species & Cultivars:** Winter wheat (*Triticum aestivum*), `6–8` European cultivars spanning resistant, intermediate, and susceptible *Zymoseptoria tritici* (STB) and *Puccinia striiformis* (yellow rust) ratings (e.g., matching CH/EU reference panels).
- **Plot Layout:** Randomized Complete Block Design (RCBD), `3` biological replicates $\times$ `3` treatments (`Untreated Control`, `Controlled Inoculation`, `Fungicide-Protected Control`) $\times$ `6` cultivars = **`54` plots** (`1.5 m x 6 m` each, separated by `1 m` buffer strips to limit splash dispersal).
- **Experimental Duration:** `2` full growing seasons (March–July, GS31 stem elongation through GS75 milk development; `~120` days/season) to capture inter-annual microclimate shift.

### 3.2 Synchronized Three-Modality Sensing Schedule
1. **Longitudinal RGB Leaf Imagery:**
   - Tagged flag-1 (`F-1`) and flag (`F`) leaves (`6` leaves/plot = `324` tracked leaves/season) marked with non-reflective geometric fiducials outside the central lamina.
   - **Cadence:** Daily (`24 h` target interval, `< 30 h` max gap) high-resolution (`>= 12 MP`, `~0.03–0.05 mm/px`) macro RGB under diffused portable hood illumination + Macbeth color card for cross-day white-balance normalization.
2. **Plot-Level In-Situ IoT Sensor Placement & Sampling:**
   - **Per-Plot Node (`1` LoRaWAN/SDI-12 node per plot = `54` nodes):**
     - **Soil Moisture & Temperature:** Capacitive/TDR probe at `10 cm` and `25 cm` root-zone depth (`volumetric water content m^3/m^3`, `°C`).
     - **Soil Electrical Conductivity (EC) & pH:** Root-zone probe at `10 cm` (`dS/m`, `pH`).
     - **In-Canopy Leaf Wetness Duration (LWD):** Dielectric leaf-wetness sensor mounted at flag-leaf height (`0–100%` wetness / binary wet-dry minutes).
     - **In-Canopy Microclimate:** Shielded canopy air temperature (`°C`) and relative humidity (`% RH`) at `40 cm` canopy height.
   - **Sampling Interval:** Continuous `15`-minute logging synchronized to **UTC** via NTP/GNSS gateway (`96` samples/day/plot).
3. **Site Meteorological Station:**
   - Co-located WMO-grade automated weather station (`< 100 m` from plots) logging `10`-minute precipitation (`mm`), global solar radiation (`W/m^2`), wind speed/direction (`m/s`), barometric pressure (`hPa`), and dew point (`°C`).

### 3.3 Biological Ground Truth & Disease Annotation
- **Controlled Inoculation & Latent Infection (`t_inf`) Verification:**
  - Record exact plot/leaf spray-inoculation timestamp (`t_inoc`) in inoculated plots.
  - Collect paired destructive sibling leaves (`2` leaves/plot at `0, 2, 4, 7, 10, 14` days post-inoculation) for **qPCR *Z. tritici* fungal DNA quantification** to verify true latent infection onset (`t_inf`) independent of visual thresholds.
- **Visual & Mask Annotation:**
  - Expert pathology scoring + piecewise-aligned pixel segmentation distinguishing `healthy`, `chlorosis/sub-threshold (85)`, `insect damage`, `pycnidia`, `rust`, and `necrotic lesion (>= 1,000 px)` with exact UTC capture timestamps.

### 3.4 Storage Schema & Leakage-Safe Splits
- **Storage Layout:**
  - `images/<season>/<plot_UID>/<leaf_UID>/<YYYYMMDD_HHMMSS>.jpg`
  - `iot_plots/<season>/<plot_UID>_15min_utc.parquet` (strict UTC timestamps, unit metadata)
  - `weather_site/<season>/site_station_10min_utc.parquet`
  - `manifests/master_samples.parquet` (linking `sample_id`, `plot_UID`, `leaf_UID`, `t0_utc`, `t_inoc_utc`, `qpcr_pg_dna`, `first_lesion_utc`)
- **Leakage-Safe Splits:**
  - **Primary:** Stratified block/plot-grouped `70/15/15` split (`0` shared `plot_UID` or `leaf_UID` across train/val/test).
  - **Secondary:** Cross-season holdout (Train Season 1 $\rightarrow$ Test Season 2).
  - **Strict Causality:** All RGB frames, weather rows, and `15`-min IoT telemetry must satisfy `timestamp <= t0_utc` (with `IoT` & `weather` strictly `< t0_utc`).

---

## 4. Exact Acquisition Requirements & Estimated Implementation Work

- **Acquisition Requirements:** `54` plot IoT nodes (soil VWC/T/EC/pH + dielectric LWD + canopy T/RH) + `1` LoRaWAN gateway + `1` site weather station + macro RGB rig + qPCR lab assays for `~650` sibling leaf samples/season.
- **Estimated Software Engineering Effort (Once Valid Data Is Collected):**
  - **~2–3 weeks** inside the existing PhytoQ codebase (`src/data/iot_plot_loader.py` + `IoTSequenceEncoder` 5th token in `MultimodalTokenAttentionNet` + unit/causality tests), keeping the 2-modality Track A pipeline intact as the baseline ablation (`W+RGB+Meta` vs `W+RGB+IoT+Meta`).

---

## 5. Final Recommended Research Architecture

- **Immediate / Current System (Validated):** Maintain the **Two-Track Architecture** (Track A: 2-modality ETH *SympAtique* RGB + Causal Weather + Metadata; Track B: Isolated `AgriDataValue` & `Lecce` IoT; External: `Zenodo 22769969`) with honest pre-lesion-threshold framing and simulator-verified quantum-classical parity.
- **Future Three-Modality Extension (Post-Strategy B Acquisition):** Extend `MultimodalTokenAttentionNet` with a 5th domain token `tok_iot` (`Conv1d+GRU` over `15`-min plot-level LWD, soil VWC, soil T, and canopy microclimate) aligned strictly at `t < t0_utc`, evaluated against 2-modality `W+RGB` and `W+IoT` ablations.
