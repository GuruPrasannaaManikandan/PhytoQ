# Dataset Discovery Report (Work 01)

**Project:** Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction Using RGB Images, Environmental Dynamics, and IoT Sensor Data  
**Audit Date:** 2026-11-26  
**Scope:** Verification of primary reference dataset (`10.3929/ethz-b-000739194`), longitudinal plant/leaf disease RGB datasets, historical weather APIs, agricultural IoT sensor repositories, and supplementary RGB classification benchmarks.

---

## 1. Verification of the Primary Reference Publication & Dataset

### 1.1 Bibliographic Verification
- **Title:** *High-Resolution Leaf Image Sequences with Geometric Alignment for Dynamic Phenotyping of Foliar Diseases*
- **Authors:** Jonas Anderegg and Bruce A. McDonald (Plant Pathology Group, Institute of Agricultural Sciences, ETH Zurich)
- **Journal:** *Scientific Data* (Nature Portfolio), 2026 (online publication: 2026-01-23; PMCID: `PMC12913674`; PMID: `41577730`)
- **Paper DOI:** `10.1038/s41597-026-06567-y` (Verified via Crossref API, DOI Handle API, and EuropePMC full-text XML)
- **Dataset DOI / Handle:** `10.3929/ethz-b-000739194` / `http://hdl.handle.net/20.500.11850/739194` (Verified via DataCite API and ETH Research Collection DSpace 8 API, item UUID `71c5b6be-74ff-4ef3-bf05-35bd92a628b4`)
- **Code Repository:** https://github.com/and-jonas/sympathique-wheat (cloned locally to [sympathique-wheat](../research/source_links/sympathique-wheat/README.md))
- **License:** Creative Commons Attribution 4.0 International (**CC BY 4.0**)

### 1.2 Repository Access Architecture & Selective Download
- **Access Requirement:** **No login or registration required.** Open Access under CC BY 4.0.
- **Storage Architecture:** In ETH Research Collection DSpace metadata (`ethz.size: 377.9 GB`), the repository stores `Readme.txt` on DSpace and hosts the full 377.9 GiB (~405.8 GB decimal) dataset on ETH Library's Nextcloud share (`ethz.libdrive.url`: `https://libdrive.ethz.ch/index.php/s/Agn94FpGxtKyLkd`), accessible programmatically via WebDAV (`/public.php/webdav/`).
- **Exact Measured Folder Breakdown on ETH libdrive (`oc:size`):**
  - `raw/` (**240.40 GB**): `raw/2023/` (98.74 GB across 31 date folders) and `raw/2024/` (141.66 GB across 26 date folders), holding 12,520 full-frame Canon EOS R5 45-MP `.JPG` images (`~0.03 mm/pixel`).
  - `processed/` (**163.06 GB**):
    - `processed/reg/` (94.93 GB across 1,031 leaf sequence folders: `crop/`, `keypoints/`, `mask_aligned/`, `overlay/`, `predictions/`, `preview/`, `result/`, `roi/`).
    - `processed/ts/` (68.00 GB across leaf sequence folders: `init_mask/`, `instance_mask/`, `leaf_data/`, `lesion_data/`, `leaf_mask/`, `mask/`, `overlay/`, `pycn_density_mask/`, `pycn_distance_mask/`).
    - `processed/res/` (129.45 MB): compiled R `.rds` tables (`data_leaf.rds`, `data_leaf_aug.rds`, `data_lesions.rds` in `dataset_2023/` and `dataset_2024/`).
  - `meta/` (**2.31 GB**): `experimental_design.csv` (64.7 KB), `heading_date.csv` (8.6 KB), `weather_covariates.csv` (571.2 KB), and `markers/` (2.31 GB YOLO-pose training images).
  - `models/` (**23.39 MB**): `best.pt` (YOLOv8 reference-mark detector).
- **Selective Download Strategy:** Because the local `C:` drive has 190.05 GB free (< 377.9 GiB), downloading the entire 405.8 GB archive would exceed disk capacity. Instead, we downloaded **100% of `meta/*.csv` and `processed/res/*.rds`** (covering all 1,029 tracked sequences and 11,768 observations) plus a **curated longitudinal subset of 10 leaf sequences** (`result/piecewise/*.JPG`, `mask_aligned/piecewise/*.png`, `ts/leaf_data/*.txt`, `ts/instance_mask/*.png`) and sample 45-MP raw frames.

### 1.3 Crops, Diseases, Plot/Leaf Tracking, and Modalities in ETH 739194
- **Crop & Genotypes:** Winter wheat (*Triticum aestivum*), **15 cultivars** imaged across **95 unique `plot_UID`s** (out of 544 rows in `experimental_design.csv`) under 4 treatments: `0FI1` (584 leaves, early inoculation without fungicide), `FI2` (258 leaves, fungicide + late inoculation), `F0I` (119 leaves, fungicide without inoculation), `0F0I` (68 leaves, untreated control).
- **Diseases:** Septoria tritici blotch (*Zymoseptoria tritici*), brown rust (*Puccinia triticina*), yellow/stripe rust (*Puccinia striiformis f.sp. tritici*), and natural mixed infections.
- **Temporal Tracking:** Each image filename (`YYYYMMDD_HHMMSS_ESWW00X_N.JPG`) encodes exact capture timestamp, `plot_UID`, and `leaf_nr`. White ink reference marks enable piecewise affine registration of the **exact same leaf** over time (median alignment error ~0.16 mm / ~5 px reported in paper).
- **Weather Availability:** **Yes (partial variables)** — `weather_covariates.csv` provides **12,073 hourly observations** of on-site air temperature (`mean_tmp`) and relative humidity (`mean_rh`), missing precipitation, solar radiation, wind speed, pressure, and dew point (which we integrated from NASA POWER, ERA5/Open-Meteo, and MeteoSwiss OGD).
- **Soil / IoT Sensor Data Availability:** **No.** Neither soil moisture, soil temperature, soil pH, EC, nor leaf wetness sensors are present in ETH 739194.

---

## 2. Multi-Source Discovery Summary (26 Investigated Candidates)

Full structured records are stored in [dataset_inventory.md](../research/dataset_inventory/dataset_inventory.md) and [dataset_compatibility_matrix.csv](../reports/dataset_compatibility_matrix.csv).

### Key Findings Across Repositories
1. **No single public dataset contains all three required modalities (longitudinal RGB leaf sequences + historical weather + in-situ soil/IoT sensors) with confirmed pre-symptomatic infection ground truth.**
2. **Longitudinal Plant RGB Datasets:** Only two genuinely longitudinal, time-stamped, individual-organ disease progression RGB datasets were verified:
   - **ETH Zurich (`10.3929/ethz-b-000739194`)** — Wheat foliar diseases, near-daily (~24–31 h median/mean) alignment, **Class B** (best primary candidate).
   - **Mendeley Pomegranate (`10.17632/8mcz3w2wxd.2`)** — Pomegranate fruit, 7-day cadence across 14 weeks with per-capture weather tables, **Class B** (non-target fruit crop, coarse 7-day resolution, Excel date bugs in weeks 13–14).
   - *Note:* **Zenodo `10.5281/zenodo.22769969`** (Wheat stripe rust UAV) tracks 240 tiles across 7 dates (DAI 20–39) and predicts DAI ≥ 33 disease index crossing from DAI 20–27 spectral/thermal features, **but raw orthomosaic images are excluded** from the public archive (**Class E** for RGB modeling, useful as spectral reference).
3. **Static RGB Datasets (Class D):** `PlantDoc` (`CC BY 4.0`, downloaded & extracted), `PlantVillage` (`54,303` lab images), `PlantSeg` (`CC BY-NC-ND 4.0`), `Irish Potato` (`Zenodo 8286529`, 7.17 GB), `Maize NLB` (`OSF p67rz`, 18,222 images), `Paddy Disease` (`Zenodo 15465369`), `Rice Leaf Diseases` (`Mendeley dwtn3c6w6p.1`), `Plant Pathology FGVC7/8` (Apple), and `NUST Wheat Rust (NWRD)` are strictly static snapshots lacking timestamps, repeated plant tracking, onset dates, and environmental history. **They cannot support disease forecasting.**
4. **Weather Sources (Verified & Downloaded for Eschikon `47.449°N, 8.682°E`):**
   - **On-site ETH weather station** (`weather_covariates.csv`: hourly `mean_tmp`, `mean_rh`).
   - **MeteoSwiss OGD-SMN** (Stations `KLO` at 11.49 km and `PFA` at 9.72 km: hourly temp, RH, dew point, precipitation, global solar radiation, pressure, wind, FAO ET₀, and station soil temperature at 5/10/20 cm).
   - **NASA POWER** (hourly & daily `T2M, RH2M, PRECTOTCORR, WS2M, ALLSKY_SFC_SW_DWN, PS, T2MDEW`).
   - **Open-Meteo / ERA5** (hourly 14,952 rows including reanalysis-modeled `0–7 cm` soil temp and soil moisture — explicitly flagged as gridded reanalysis, not in-situ IoT).
   - *Leaf Wetness:* Not natively provided by NASA POWER, ERA5, or MeteoSwiss OGD; requires Agrometeo network or physical humidity/dew-point threshold modeling (which must be disclosed as derived, not measured).
5. **IoT Sensor Datasets (Real vs. Synthetic Verified):**
   - **AgriDataValue (`Zenodo 10.5281/zenodo.14989522`):** Real daily grapevine IoT weather (temp/RH/rain, 1,511 rows, 2020–2024) + binary mildew labels, **explicitly separated from synthetic Gaussian Copula/noised files**; lacks RGB images and soil sensors (**Class C**).
   - **Parma Tomato LoRaWAN (`Mendeley 10.17632/35wh56287y.2`)** & **Lecce Multi-Sector Irrigation (`Mendeley 10.17632/c837v6p8ph.2`):** Real in-situ soil moisture, soil temperature, EC, and soil pH (`c837v6p8ph`), **but located 318 km and 1,091 km from ETH Eschikon in different years/crops and containing zero disease labels or RGB images** (**Class E** for disease forecasting).
