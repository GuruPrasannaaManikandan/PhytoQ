# Dataset Statistics Report (Work 01)

**Project:** Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction  
**Generated:** 2026-11-26  
**Source:** Computed directly from downloaded raw/extracted files using `scripts/inspect_images.py`, `scripts/inspect_metadata.py`, `scripts/inspect_timeseries.py`, and `scripts/dataset_statistics.py`.

---

## 1. Local Verified Storage Footprint (`data/`)

- **Total Local Files Audited:** **3,239** files
- **Total Local Storage:** **2,551.87 MB** (**2.377 GiB**) across raw archives, extracted datasets, metadata, weather CSVs, IoT CSVs/XLSXs, selective ETH RGB sequences, and cleaned outputs.

---

## 2. Primary Longitudinal Dataset: ETH Zurich (`10.3929/ethz-b-000739194`)

### 2.1 Full Repository Inventory (ETH libdrive `oc:size`)
- **Total Full Dataset Size:** **377.9 GiB** (`~405.80 GB` decimal across `raw/` 240.40 GB, `processed/` 163.06 GB, `meta/` 2.31 GB, `models/` 23.39 MB).
- **Full Reported Paper Scope:** 12,520 raw RGB images across 1,032 sequences; `processed/reg/` contains 1,031 aligned sequence directories.

### 2.2 Compiled Longitudinal Tables (`data_leaf.rds`, `data_lesions.rds`, `experimental_design.csv`)
- **Leaf-Timepoint Observations (`data_leaf.rds`):** **11,768** rows across **1,029 unique `leaf_UID` sequences** from **95 unique `plot_UID` plots** (`0` unmatched plots against `experimental_design.csv` which has `544` rows).
- **Years & Season Distribution (`leaf_UID`):** **385** sequences in `2023` (`5,312` observations); **644** sequences in `2024` (`6,456` observations).
- **Cultivars Imaged:** **15** wheat genotypes (`BORNEO`: 120, `FORNO`: 109, `AUBUSSON`: 108, `ARINA`: 98, `RAISON`: 98, `BRANDO`: 97, `GULLIVER`: 90, `DIAVEL`: 91, `TAIFUN`: 80, `POTENZIAL`: 50, `KOBRA PLUS`: 30, `CH CLARO`: 28, `OCTET`: 10, `SIMANO`: 10, `ZEBEDEE`: 10).
- **Treatment Distribution (`leaf_UID`):** `0FI1` (`584`), `FI2` (`258`), `F0I` (`119`), `0F0I` (`68`).
- **Lesion-Level Tracking (`data_lesions.rds`):** **209,892** lesion-timepoint rows tracking **60,207 unique lesions (`lesion_UID`)**.
- **Observations per Sequence (`n_obs`):** Mean **11.44 ± 3.35**, Median **11.0**, Min **1**, Max **18**.
- **Sequence Duration (Days):** Mean **13.68 ± 3.63** days, Median **13.98** days, Min **0.00**, Max **19.88** days.
- **Inter-Frame Interval (Hours):** Mean **31.45 ± 26.24** h, Median **23.93** h, 95th percentile **72.55** h.

### 2.3 Pre-Lesion / Pre-Symptomatic Window Breakdown (`N = 1,029` Sequences)
| Criterion Measured in `data_leaf.rds` | Sequence Count | Share of 1,029 |
|---|---:|---:|
| Starts at $t_0$ with `n_lesion == 0` | 461 | 44.8% |
| Starts at $t_0$ with `n_lesion == 0`, `n_rust == 0`, `n_pycn == 0` | 461 | 44.8% |
| Starts `n_lesion == 0` and later develops `n_lesion > 0` | 456 | 44.3% |
| Starts zero-all and later develops any symptom (`n_lesion` / `n_rust` / `n_pycn` > 0) | 459 | 44.6% |
| Has $\ge 3$ zero-lesion frames (`n_lesion == 0`) before first lesion | 317 | 30.8% |
| Has $\ge 5$ zero-lesion frames (`n_lesion == 0`) before first lesion | 183 | 17.8% |
| Has $\ge 3$ completely symptom-free frames (`n_lesion == n_rust == n_pycn == 0`) before first symptom | 61 | 5.9% |
| Remains `n_lesion == 0` throughout entire sequence | 5 | 0.5% |
| Remains `n_lesion == n_rust == n_pycn == 0` throughout entire sequence | 2 | 0.2% |
| Remains `placl < 0.01` (`< 1%` lesion area) throughout sequence | 103 | 10.0% |
| Sequences with complete 7-day & 14-day pre-observation on-site weather history | 1,029 | 100.0% |

### 2.4 Locally Downloaded & Inspected ETH Image Subset (10 Sequences + 8 Raw Frames)
- **`ETH_739194_raw`:** **8** full-frame `8192×5464` `MPO` RGB images (`125.53 MB`), `0` corrupted, `0` SHA-256 duplicates.
- **`ETH_739194_reg`:** **258** files (`163.15 MB`), `0` corrupted, `0` duplicates:
  - **130** aligned RGB `.JPG` leaf crops (`result/piecewise/`, `0` EXIF timestamps, sequence-specific dimensions e.g. `4640×526`, `4987×776`, `5773×730`, `7016×1115`).
  - **128** aligned segmentation `.png` masks (`mask_aligned/piecewise/`, `L` grayscale mode).
- **`ETH_739194_ts`:** **41** instance mask `.png` files (`0.54 MB`, `L` mode, `0` corrupted).

---

## 3. Supplementary & Other Longitudinal RGB Datasets Inspected

### 3.1 PlantDoc-Dataset (Extracted & Audited)
- **Total Images:** **2,573** (`996.14 MB`), **0 corrupted**.
- **Formats & Modes:** `JPEG` (`2,565`), `PNG` (`6`), `MPO` (`2`); `RGB` (`2,561`), `RGBA` (`6`), `CMYK` (`5`), `L` (`1`).
- **Duplicates:** **12** exact SHA-256 duplicate groups (`12` redundant copies).
- **Top Classes:** `Corn leaf blight` (`191`), `Tomato Septoria leaf spot` (`151`), `Squash Powdery mildew leaf` (`130`), `Raspberry leaf` (`119`), `Corn rust leaf` (`116`), `Potato leaf early blight` (`116`), `Tomato leaf late blight` (`111`), `Potato leaf late blight` (`105`), `Apple Scab Leaf` (`93`).

### 3.2 Mendeley Pomegranate Time-Series (`10.17632/8mcz3w2wxd.2`) Metadata
- **Weekly Workbooks Inspected:** **14** (`week_01` to `week_14`), totaling **2,907** synchronized image-weather rows across 10 tree/fruit sheets per week. (Full 9.93 GB image archive left remote due to non-target fruit crop).

### 3.3 Zenodo Wheat Stripe Rust UAV Features (`10.5281/zenodo.22769969`)
- **Primary Feature Table:** **2,219** tile-date rows across **381** spatial tiles (7 dates, DAI 20–39), `0` missing values. (Raw UAV imagery not included in repository).

---

## 4. Weather & IoT Sensor Time-Series Statistics

| Dataset | Rows | Temporal Span | Sampling | Missing / Corrupt Summary | Distance to ETH |
|---|---:|---|---|---|---|
| **ETH On-Site Weather** (`weather_covariates.csv`) | 12,073 | 2022-11-08 to 2024-07-19 | 1 h | 0 missing; 1 inter-season gap (116 d) | 0.00 km |
| **NASA POWER Hourly** (Eschikon) | 10,608 | 2023-05-01 to 2024-07-15 | 1 h | 0 missing; 0 out-of-bounds | 0.00 km (grid) |
| **NASA POWER Daily** (Eschikon) | 623 | 2022-11-01 to 2024-07-15 | 24 h | 0 missing; 0 out-of-bounds | 0.00 km (grid) |
| **Open-Meteo ERA5** (Eschikon) | 14,952 | 2022-11-01 to 2024-07-15 | 1 h | 0 missing; 0 out-of-bounds | 0.00 km (grid) |
| **MeteoSwiss `KLO`** (Zürich/Kloten) | 15,049 | 2022-11-01 to 2024-07-20 | 1 h | 0 missing in key meteorological vars | 11.49 km |
| **MeteoSwiss `PFA`** (Pfäffikon ZH) | 14,151 | 2022-12-08 to 2024-07-20 | 1 h | 29 missing in `tre200h0` (0.20%) | 9.72 km |
| **AgriDataValue Real-Only** (`Zenodo 14989522`) | 1,511 | 2020 to May 2024 | 24 h | 0 missing (204 downy / 209 powdery mildew days) | N/A (EU vineyard) |
| **Parma Tomato LoRaWAN** (`35wh56287y`) | 10,964 env / 32,668 soil | 2023-06-28 to 2023-09-13 | 10 min | 0 env missing (except battery); 2 soil missing | 318.28 km |
| **Lecce Precision Irrigation** (`c837v6p8ph`) | 47,068 (5 zones) | 2025-02-11 to 2025-09-23 | 10 min | 144 missing cells/zone (24h target tail) | 1,090.98 km |
| **Greenhouse IoT** (`2tvpsht4s4`) | 95,669 | 2026-04-23 to 2026-05-24* | ~6 s | 42,460 missing labels; 42,383 invalid timestamps | Unknown |
| **HRZSI Soil Sensing** (`Zenodo 20092399`) | 227 | Daily (7.5 mo) | 24 h | Multi-depth soil moisture & temp (0–68 cm) | Indonesia |
| **SKILIKET IoT** (`Zenodo 17398551`) | 8,897 | 2025-04-17 to 2025-04-25 | ~1.5 min | 9-day single-device campus sample | Unknown |

---

## 5. Phase 2 Constructed Benchmark Dataset (`data/processed/`, Work 02)

### 5.1 Selection & Sample Summary
- **Total Sequences in Source Metadata:** `1,029` (`95` plots) -> **Eligible Pool (`starts_zero_lesion`, `n_pre >= 3`, `14d weather`):** `321` -> **Selected:** **`260`** sequences across **`72`** `plot_UID`s.
- **Season & Depth Distribution:** `2023` (`133` sequences, `28` plots, `936` pre-lesion samples, mean `7.04` pre-lesion obs/leaf); `2024` (`127` sequences, `44` plots, `692` pre-lesion samples, mean `5.45` pre-lesion obs/leaf); `n_pre >= 5` sequences: **`187`**; lesion-free negative controls: **`4`**.
- **Pre-Lesion Candidate Samples (`samples.csv`):** **`1,628`** (`1,695` observations at or after first lesion excluded).
- **Pre-Lesion Secondary Symptom Counts at `t0`:** `n_lesion == 0` (`1,628 / 1,628`), `n_rust > 0` (`999`), `n_pycn > 0` (`261`), completely `n_lesion == n_rust == n_pycn == 0` (`598`).

### 5.2 Horizon Class Distribution (`data/processed/statistics/class_distribution.csv`)
| Split | Horizon | Positive (`1`) | Negative (`0`) | Censored (`NaN`) | Total Valid | Positive Rate |
|---|---|---:|---:|---:|---:|---:|
| **ALL** | `H3` | 596 | 1,018 | 14 | 1,614 | 36.93% |
| **ALL** | `H5` | 998 | 609 | 21 | 1,607 | 62.10% |
| **ALL** | `H7` | 1,224 | 378 | 26 | 1,602 | 76.40% |
| `train` (`70.15%`, 44 plots, 180 leaves) | `H3` / `H5` / `H7` | 423 / 701 / 853 | 709 / 426 / 271 | 10 / 15 / 18 | 1,132 / 1,127 / 1,124 | 37.37% / 62.20% / 75.89% |
| `validation` (`14.99%`, 10 plots, 39 leaves) | `H3` / `H5` / `H7` | 84 / 151 / 188 | 160 / 93 / 56 | 0 / 0 / 0 | 244 / 244 / 244 | 34.43% / 61.89% / 77.05% |
| `test` (`14.86%`, 18 plots, 41 leaves) | `H3` / `H5` / `H7` | 89 / 146 / 183 | 149 / 90 / 51 | 4 / 6 / 8 | 238 / 236 / 234 | 37.39% / 61.86% / 78.21% |

### 5.3 Time-to-First-Lesion, Images & Weather Windows (`horizon_statistics.csv`, `weather_statistics.csv`)
- **Days Until First Visible Lesion (`N = 1,593` transitioning origins):** Mean `4.8804` d (`SD = 3.5121` d), Min `0.0007` d, Median `3.9527` d, P75 `6.8185` d, Max `18.5581` d.
- **Image Geometry & QC:** Native RGB `.jpg` & `L` `.png` masks, width `4,404`–`7,957` px (median `5,943` px), height `479`–`1,184` px (median `753` px); white alignment marks mean `0.3304%` (`max = 2.2841%`); `260` Frame-0 non-black plate backgrounds standardized cleanly to `(0, 0, 0)`.
- **Causal Weather Windows (`547,008` total hourly 14d rows across `1,628` samples):** `0` missing cells across all `9` ETH + MeteoSwiss `KLO` variables (`eth_temp_c` mean `14.0868 °C`, `eth_rh_pct` mean `88.5854 %`, `klo_precip_mm` max `8.1 mm/h`, `klo_solar_wm2` max `1,127.0 W/m²`).

