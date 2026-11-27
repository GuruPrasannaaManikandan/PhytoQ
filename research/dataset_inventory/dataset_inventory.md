# Comprehensive Dataset Inventory (26 Verified Candidates)

This inventory documents 26 verified, publicly discoverable datasets and data sources evaluated for the **Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction**.

---

## Group A: Longitudinal Plant / Leaf Phenotyping & Multimodal Disease Datasets

### 1. DS-01: High-Resolution Leaf Image Sequences with Geometric Alignment for Dynamic Trait Extraction (Anderegg & McDonald, 2026)
- **Publication:** *Scientific Data*, 2026 | DOI: `10.1038/s41597-026-06567-y` | PMCID: `PMC12913674`
- **Dataset DOI / Handle:** `10.3929/ethz-b-000739194` (`20.500.11850/739194`) | ETH libdrive: https://libdrive.ethz.ch/index.php/s/Agn94FpGxtKyLkd
- **Code Repository:** https://github.com/and-jonas/sympathique-wheat
- **Crop & Diseases:** Wheat (*Triticum aestivum*, 15 cultivars); *Zymoseptoria tritici* (Septoria tritici blotch), *Puccinia triticina* (brown rust), *Puccinia striiformis f.sp. tritici* (yellow/stripe rust), mixed infections.
- **Scale & Format:** 377.9 GiB (~405.8 GB decimal on ETH libdrive): 12,520 raw 45 MP `.JPG` images (`8192 x 5464`, ~0.03 mm/px), 1,032 target sequences (1,029 tracked in `data_leaf.rds`, 11,768 observations), 209,892 lesion observations across 60,207 unique tracked lesions, aligned `.JPG` leaf crops (`processed/reg/`), semantic/instance `.png` masks (`processed/ts/`), `.rds` summary tables (`processed/res/`), and on-site hourly weather CSV (`weather_covariates.csv`).
- **Location & Dates:** Lindau-Eschikon, Switzerland (`47.449°N, 8.682°E, 520 m a.s.l.`), 2023-05-25 to 2024-06-28.
- **License:** CC BY 4.0.
- **Suitability:** **Class B** (Best primary RGB longitudinal candidate; requires external weather enrichment for precipitation/radiation/wind/pressure/soil and lacks in-situ soil/IoT sensors; also only 2–5 completely lesion-free control leaves throughout).

### 2. DS-02: Time-Series Image Dataset of Pomegranate Fruits with Corresponding Environmental Data
- **Repository:** Mendeley Data V2 | DOI: `10.17632/8mcz3w2wxd.2`
- **Crop & Diseases:** Pomegranate fruit; Healthy vs. Diseased progression across 14 weekly intervals (`week_01` to `week_14`, `2024-10-13` to `2025-01-12`).
- **Scale & Format:** 2,915 files (~9.93 GB): 2,899 `.jpg` fruit images + 14 `.xlsx` weather/metadata workbooks (2,907 image-weather rows) + 2 `.docx` label lists.
- **Location:** Goudwadi, Taluka Sangola, Maharashtra, India.
- **License:** CC BY 4.0 (Mendeley public dataset).
- **Suitability:** **Class B** (Non-target fruit crop, coarse 7-day sampling, Excel date-column corruption in `week_13`/`week_14`).

### 3. DS-03: Thermal–Multispectral UAV Sensing for Early Detection of Wheat Stripe Rust
- **Repository:** Zenodo | DOI: `10.5281/zenodo.22769969`
- **Crop & Diseases:** Wheat; *Puccinia striiformis* (Stripe rust).
- **Scale & Format:** 14.84 MB (`Plant_Phenomics_Data_and_Models.zip`); 2,219 tile-date feature observations across 381 spatial tiles on 7 dates (DAI 20, 26, 27, 30, 33, 38, 39); exploratory longitudinal cohort of 240 tiles (182 later-positive at DAI ≥ 33, 58 healthy). **Raw UAV orthomosaics excluded.**
- **License:** CC BY 4.0.
- **Suitability:** **Class E** for RGB+IoT multimodal pipeline (no raw RGB imagery), though useful as a benchmark reference for early pre-threshold spectral detection.

### 4. DS-04: FIP 1.0 Data Set: Annotated Image Time Series of 4,000 Winter Wheat Plots
- **Repository:** ETH Research Collection (`20.500.11850/697773`) / HuggingFace (`mikeboss/FIP1`) | Paper DOI: `10.1093/gigascience/giaf051`
- **Crop & Traits:** Winter wheat (4,000+ plots across 6 years, >153,000 canopy RGB images), canopy cover, plant height, heading, senescence, yield, protein, weather covariates.
- **License:** CC BY 4.0.
- **Suitability:** **Class E** for pathogen-specific disease onset (lacks leaf-level disease lesion/onset annotations).

### 5. DS-05: Sugar4D: Temporally Consistent Instance Annotations for 4D Plant Phenotyping
- **Repository:** Bonndata Dataverse | DOI: `10.60507/FK2/IS8YBZ`
- **Crop & Data:** Sugar beet; 768 terrestrial LiDAR 3D point clouds (6.27 GB) from 48 plants across 16 timepoints.
- **License:** CC BY 4.0.
- **Suitability:** **Class E** (3D point clouds only; no RGB images, no disease labels).

---

## Group B: Static RGB Plant Disease Datasets (Supplementary Only)

### 6. DS-06: PlantDoc-Dataset
- **Repository:** GitHub (`pratikkayal/PlantDoc-Dataset`) | Paper DOI: `10.1145/3371158.3371196`
- **Crops & Diseases:** 13 species (Tomato, Potato, Maize, Grape, Apple, Wheat, Bell Pepper, etc.), 27 classes (~2,598 field-condition images).
- **License:** CC BY 4.0.
- **Suitability:** **Class D** (Selected **best supplementary field RGB dataset** for domain/backbone pretraining or cross-crop visual evaluation; zero temporal/weather/IoT data).

### 7. DS-07: PlantVillage Dataset
- **Repository:** GitHub (`spMohanty/PlantVillage-Dataset`) / TFDS | Paper DOI: `10.3389/fpls.2016.01419`
- **Scale:** ~54,303 lab-background leaf images across 14 crops and 38 classes.
- **License:** CC0 1.0 (TFDS/Kaggle; no LICENSE file in GitHub root).
- **Suitability:** **Class D** (Classification only; uniform studio background, zero timestamps or longitudinal tracking).

### 8. DS-08: PlantSeg
- **Repository:** Zenodo | DOI: `10.5281/zenodo.13958858` (1.71 GB) | arXiv: `2409.04038`
- **Scale:** >11,400 in-the-wild images with pixel-level segmentation masks across 115 diseases.
- **License:** CC BY-NC-ND 4.0.
- **Suitability:** **Class D** (Static segmentation/classification only; NC-ND license).

### 9. DS-09: Irish Potato Imagery Dataset for Early Detection of Crop Diseases
- **Repository:** Zenodo | DOI: `10.5281/zenodo.8286529` (~7.17 GB) | Paper DOI: `10.1016/j.dib.2025.111549`
- **Scale:** >58,000 field potato leaf images (Early blight, Late blight, Healthy), Kenya.
- **License:** CC BY 4.0.
- **Suitability:** **Class D** (Static classification only; no leaf tracking or onset dates).

### 10. DS-10: Maize Northern Leaf Blight Annotated Field Image Set
- **Repository:** OSF (`https://osf.io/p67rz/`) | Paper DOI: `10.1186/s13104-018-3548-6`
- **Scale:** 18,222 field maize images with 105,705 NLB lesion annotations.
- **License:** CC BY 4.0.
- **Suitability:** **Class D** (Static classification/detection only).

### 11. DS-11: Paddy Disease w/ Non Rice Feature (Zenodo 15465369) & Paddy Doctor
- **Repository:** Zenodo `10.5281/zenodo.15465369` (1.22 GB) | Paddy Doctor DOI: `10.1145/3570991.3570994`
- **Crop & Diseases:** Rice; Rice blast, Sheath blight, Bacterial leaf blight, Healthy.
- **License:** CC BY 4.0 (Zenodo 15465369).
- **Suitability:** **Class D** (Static classification only).

### 12. DS-12: Rice Leaf Diseases Dataset (Mendeley)
- **Repository:** Mendeley Data | DOI: `10.17632/dwtn3c6w6p.1` (184.3 MB)
- **Crop & Diseases:** Rice; Bacterial blight, Brown spot, Leaf smut.
- **License:** CC BY 4.0.
- **Suitability:** **Class D** (Static classification only).

### 13. DS-13: Plant Pathology 2020 / 2021 (FGVC7 / FGVC8)
- **Repository:** Kaggle Competitions (`plant-pathology-2020-fgvc7`, `plant-pathology-2021-fgvc8`)
- **Scale:** 3,651 (2020) / 23,249 (2021) field apple leaf RGB images (Scab, Rust, Frogeye leaf spot, Healthy).
- **License:** Kaggle Competition Rules (Apache-2.0 on HF mirror).
- **Suitability:** **Class D** (Static classification only; requires Kaggle account).

### 14. DS-14: NUST Wheat Rust Disease Dataset (NWRD)
- **Repository:** GitHub (`dll-ncai/NUST-Wheat-Rust-Disease-NWRD`) / Zenodo
- **Crop & Disease:** Wheat stripe rust field images + semantic masks.
- **License:** MIT.
- **Suitability:** **Class D** (Static segmentation/classification only).

---

## Group C: Historical Weather & Meteorological Data Sources

### 15. W-01: NASA POWER (Agroclimatology Hourly & Daily API)
- **URL:** https://power.larc.nasa.gov/
- **Variables:** `T2M` (°C), `RH2M` (%), `PRECTOTCORR` (mm/h or mm/day), `WS2M` (m/s), `ALLSKY_SFC_SW_DWN` (MJ/m²/h or day), `PS` (kPa), `T2MDEW` (°C). No native leaf wetness.
- **Resolution & Coverage:** Hourly (2001+) & Daily (1981+), global `0.5° × 0.625°` (MERRA-2) / `1°` (CERES).
- **License:** Public Domain (NASA Open Data). **Verified live download for Lindau-Eschikon.**

### 16. W-02: ERA5 / ERA5-Land (Copernicus CDS & Open-Meteo Archive API)
- **URL:** https://cds.climate.copernicus.eu/ | https://archive-api.open-meteo.com/v1/archive
- **Variables:** Hourly 2m temp, 2m RH, 2m dew point, precipitation, rain, surface pressure, 10m wind speed, shortwave radiation, FAO ET₀, plus **reanalysis-modeled** `0–7 cm` soil temp & soil moisture (NOT in-situ IoT).
- **Resolution & Coverage:** Hourly, 1940–present, `0.25°` (ERA5, ~31 km) / `0.1°` (ERA5-Land, ~9 km).
- **License:** Copernicus License / CC BY 4.0 (Open-Meteo). **Verified live download for Lindau-Eschikon.**

### 17. W-03: MeteoSwiss Open Government Data (`ch.meteoschweiz.ogd-smn`)
- **URL:** https://data.geo.admin.ch/api/stac/v1/collections/ch.meteoschweiz.ogd-smn
- **Variables:** Hourly & daily station air temp (`tre200h0`), RH (`ure200h0`), dew point (`tde200h0`), precipitation (`rre150h0`), global radiation (`gre000h0`), station pressure (`prestah0`), wind (`fkl010h0`), FAO ET₀ (`erefaoh0`), **soil temp at 5, 10, 20 cm** (`tso005hs`, `tso010hs`, `tso020hs`). No leaf wetness, no soil moisture/pH.
- **Geographic Match:** Stations `KLO` (Zürich/Kloten, **11.49 km** from ETH Eschikon) and `PFA` (Pfäffikon ZH, **9.72 km** from ETH Eschikon).
- **License:** Swiss OGD (attribution required). **Verified live download.**

### 18. W-04: NOAA NCEI ISD (Global Hourly) & GSOD
- **URL:** https://www.ncei.noaa.gov/ (AWS NODD / BigQuery mirrors)
- **Variables:** Station temp, dew point, pressure, wind, precipitation (no solar radiation or leaf wetness in standard SYNOP/METAR).
- **License:** Public Domain / CC0.

### 19. W-05: NASA Earthdata (MODIS, SMAP, Daymet, GPM IMERG)
- **URL:** https://www.earthdata.nasa.gov/
- **Variables:** LST/NDVI (MODIS 250 m–1 km), surface/root-zone soil moisture (SMAP 1–36 km), daily surface weather (Daymet 1 km, North America only), precipitation (IMERG 0.1°, half-hourly). Requires free Earthdata Login.

---

## Group D: Agricultural IoT & Soil Sensor Datasets

### 20. IOT-01: AgriDataValue - Environmental Data for Powdery Mildew, Downy Mildew
- **Repository:** Zenodo | DOI: `10.5281/zenodo.14989522` (738 KB)
- **Crop & Diseases:** Grapevine; Downy mildew, Powdery mildew, Botrytis, Erysiphe.
- **Sensors & Provenance:** Real field IoT daily environmental data (2020–2024: **1,511 real rows** across 5 annual files) + explicitly separated synthetic Gaussian Copula / Gaussian-noised files (`6,044` rows). Variables: `air_hum` (mean/min/max), `air_temp` (mean/min/max), `pluvm` (rainfall). **No soil sensors, no leaf wetness, no RGB images.**
- **License:** CC BY 4.0.
- **Suitability:** **Class C** (Environmental disease-risk estimation only).

### 21. IOT-02: IoT-based Dataset of a Tomato Cultivation Under Different Irrigation Regimes (Parma, Italy)
- **Repository:** Mendeley Data V2 | DOI: `10.17632/35wh56287y.2` (7.75 MB)
- **Crop:** Tomato (*Solanum lycopersicum* cv. HEINZ 1301), Azienda Sperimentale Stuard, Parma (`44.808°N, 10.275°E`, **318.28 km** from ETH).
- **Sensors:** Real LoRaWAN Milesight EM500 CO2 (air temp, RH, CO2, pressure) + 3 Milesight EM500 SMTC soil probes at 20 cm depth (soil moisture, soil temp, EC) + 3 Talkpool water meters, 10-min sampling, Summer 2023. **No pH, no leaf wetness, no disease labels, no RGB images.**
- **License:** CC BY 4.0.
- **Suitability:** **Class E** for disease forecasting; ideal real-sensor benchmark for soil-IoT encoder validation.

### 22. IOT-03: Soil Moisture, Irrigation Actuator and Weather Dataset from a Multi-Sector Precision-Irrigation (Lecce, Italy)
- **Repository:** Mendeley Data V2 | DOI: `10.17632/c837v6p8ph.2` (481 MB total; preprocessed zone CSVs downloaded)
- **Crops:** Open-field tomato (×2), potted tomato, zucchini, blueberry (5 sectors), Feb–Sep 2025 (**1,091 km** from ETH).
- **Sensors:** Real in-situ soil moisture (`SUT`), **soil pH** (`*_PH`), electrical conductivity (`*_CE`), and irrigation actuators, merged with Open-Meteo weather/soil-temp. **No leaf wetness, no disease labels, no RGB images.**
- **License:** CC BY 4.0.
- **Suitability:** **Class E** for disease forecasting; best verified reference for real soil pH + EC + moisture IoT telemetry.

### 23. IOT-04: IoT Greenhouse Irrigation Sensor Dataset
- **Repository:** Mendeley Data V1 | DOI: `10.17632/2tvpsht4s4.1` (4.83 MB)
- **Data:** 95,669 semicolon-separated rows (`Soil Percent`, `Soil Raw`, `Suhu Tanah`, `Suhu Udara`, `Humidity`, `Label`). **No disease labels, no pH, no coordinates, anomalous 2026-04-23 timestamps (42,383 invalid/missing parsed timestamps).**
- **Suitability:** **Class E**.

### 24. IOT-05: Smart Multidepth Soil Sensing System (HRZSI, Oil Palm)
- **Repository:** Zenodo | DOI: `10.5281/zenodo.20092399` (2.63 MB `.xlsx`)
- **Data:** 227 daily rows of soil moisture & soil temp at 3 depths (0–68 cm) + AirTemp, RH, Solar, Rainfall in Central Kalimantan, Indonesia. **No disease labels, no RGB images.**
- **Suitability:** **Class E**.

### 25. IOT-06: iRON Soil Moisture Calibrated Network
- **Repository:** Zenodo | DOI: `10.5281/zenodo.10694850` (139.9 MB)
- **Data:** 6 Colorado mountain watershed soil moisture stations (non-agricultural, known sensor mislabeling/timezone errata noted by authors).
- **Suitability:** **Class E**.

### 26. IOT-07: SKILIKET IoT Environmental Dataset
- **Repository:** Zenodo | DOI: `10.5281/zenodo.17398551` (478 KB `.xlsx`)
- **Data:** 8,897 rows from 1 campus device over 9 days (Apr 17–25, 2025): AQI, CO2e, RH, Soil Moisture, TVOC, Ambient Temp. **No crops, no disease labels.**
- **Suitability:** **Class E**.
