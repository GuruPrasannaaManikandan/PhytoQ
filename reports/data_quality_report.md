# Data Quality & Integrity Audit Report (Work 01)

**Project:** Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction  
**Audit Date:** 2026-11-26  
**Scope:** Real-data integrity, timestamp consistency, missingness, bounds anomalies, duplicate detection, and visual/structural artifacts detected across all downloaded datasets.

---

## 1. ETH Zurich Leaf Image Sequences (`10.3929/ethz-b-000739194`)

### 1.1 Image & Mask Quality Findings
1. **Partial Download Detected & Cleaned:** During initial selective acquisition, an interrupted download created a single unreadable JPEG (`ESWW0070173_6/result/piecewise/20230527_113409_ESWW0070173_6.JPG`), which was immediately flagged by `scripts/inspect_images.py` (`PIL.Image.verify()`). After switching to atomic `.part` downloads and removing the aborted directory, **0 corrupted files** remained in the 10-sequence subset (`8` raw 45-MP `8192×5464` `MPO` images + aligned `.JPG` crops + `.png` masks).
2. **EXIF Metadata Stripped in Aligned Crops (`exif_present = 0`):** While raw 45-MP Canon EOS R5 images preserve full camera metadata (`MPO` container), aligned RGB crops under `processed/reg/*/result/piecewise/*.JPG` contain **0 EXIF timestamps**. Temporal ordering relies strictly on the filename prefix (`YYYYMMDD_HHMMSS_ESWW00X_N.JPG`), which matched `^\d{8}_\d{6}_ESWW\d+_\d+\.(JPG|jpg|png)$` with **0 naming inconsistencies**.
3. **2024 Frame-1 Background Mismatch Artifact (Visual Contact Sheet Finding):** Visual inspection of [contact_sheet_eth_ESWW0090025_4_progression.png](../data/processed/images/contact_sheet_eth_ESWW0090025_4_progression.png) revealed that **Frame 1 (`20240528_100041`) retains the blue acrylic base-plate background**, whereas **Frames 2–8 (`20240529` onward) have a black masked background**. Models trained on unmasked aligned RGB sequences would suffer a severe spurious background-color shortcut between `t=0` and `t>=1`. **Mitigation:** Always apply the leaf mask (`mask_aligned` / `leaf_mask`) before feature extraction.
4. **Artificial White Ink Reference Marks:** All leaves contain white ink dots along the leaf margins for piecewise affine registration. These marks must be masked/inpainted or excluded from CNN attention regions.
5. **Variable Crop Dimensions:** Aligned sequence dimensions are fixed *within* a single leaf sequence (e.g., `4640×526` for `ESWW0070173_4`, `7016×1115` for `ESWW0090025_4`) because each sequence aligns to its own Frame-1 bounding box, requiring standardized resizing/tiling across sequences.
6. **Duplicate / Identical RDS Files:** In `processed/res/`, `dataset_2023/data_leaf.rds` and `dataset_2024/data_leaf.rds` (`1,186,340` bytes each) are **byte-for-byte identical** (`df23.equals(df24) == True`), both containing the pooled 2023+2024 records (`11,768` rows). `data_leaf_aug.rds` failed `pyreadr` parsing (`LibrdataError: Invalid file, or file has unsupported features`), likely due to non-DataFrame R object serialization.

### 1.2 Metadata & On-Site Weather Quality Findings
- **`experimental_design.csv`:** 544 plot rows, **0 missing values**; 95 unique `plot_UID`s appear in the 1,029 imaged leaf sequences (`0` unmatched plots).
- **`heading_date.csv`:** 336 rows, **19 missing heading dates (`NaN`)**.
- **`weather_covariates.csv` (On-Site Station):** 12,073 hourly rows (`2022-11-08 15:00:00` to `2024-07-19 14:00:00`), **0 missing values** in `mean_tmp` (`-13.24°C` to `40.60°C`) and `mean_rh` (`22.31%` to `100.0%`), **0 out-of-bounds values**.
  - **Mixed Timestamp Format Bug:** Midnight timestamps drop `00:00:00` (e.g., `"2022-11-09"` alongside `"2022-11-08 15:00:00"`), causing strict `%Y-%m-%d %H:%M:%S` parsers to crash unless `format="mixed"` is specified.
  - **Expected Inter-Season Gap:** Exactly 1 gap > 1 hour (`2,784` hours = `116` days) between `2023-07-14 15:00:00` (post-harvest) and `2023-11-07 15:00:00` (next winter-wheat sowing). Both active growing seasons have **zero hourly gaps**.

---

## 2. External Weather & Reanalysis Quality Findings

- **NASA POWER (Lindau-Eschikon `47.449°N, 8.682°E`):**
  - Hourly (`10,608` rows, `2023-05-01` to `2024-07-15`) and Daily (`623` rows, `2022-11-01` to `2024-07-15`): **0 missing values** after replacing `-999.0` sentinel; **0 out-of-bounds values**. Note spatial resolution is coarse (`0.5° × 0.625°` MERRA-2 / `1°` CERES), and daily CSV uses `YEAR, DOY` whereas hourly uses `YEAR, MO, DY, HR`.
- **Open-Meteo ERA5 (`47.449°N, 8.682°E`):**
  - `14,952` hourly rows (`2022-11-01` to `2024-07-15`), **0 missing values**, **0 out-of-bounds values**. Includes modeled `soil_temperature_0_to_7cm` (`-4.8°C` to `31.9°C`) and `soil_moisture_0_to_7cm` (`0.159` to `0.441 m³/m³`), which represent gridded reanalysis estimates rather than physical soil probes.
- **MeteoSwiss OGD-SMN (`KLO` 11.49 km & `PFA` 9.72 km):**
  - Semicolon-separated `;` CSV with `%d.%m.%Y %H:%M` timestamps. `KLO` (`15,049` rows in window) has **0 missing values** across air temp, RH, precipitation, global radiation, and pressure; `PFA` (`14,151` rows) has **29 missing hourly values** in `tre200h0` (`0.20%`) and starts `2022-12-08`.

---

## 3. Longitudinal & IoT Sensor Quality Findings

1. **Mendeley Pomegranate (`10.17632/8mcz3w2wxd.2`) — Excel Date Serialization Bug:**
   - Across the 14 weekly workbooks (`2,907` image-weather rows), **`week_13_(05_01_2025).xlsx` and `week_14_(12_01_2025).xlsx` (20 sheets) have corrupted `date` columns** formatted as Excel timedelta strings (`"84 days 09:01:05"`, `"84 days 09:01:12"`) instead of `YYYY:MM:DD`. Minor typos also exist in `weather_desc` (`"sacttered_clouds"`).
2. **Zenodo AgriDataValue (`10.5281/zenodo.14989522`) — Real vs. Synthetic Separation:**
   - Tab-separated (`\t`) CSVs with an extra `Unnamed: 0` index column in noised files. Real data (`*_original_*`, `1,511` daily rows, 0 missing) is cleanly distinguishable from synthetic Gaussian Copula (`6,044` rows) and Gaussian-noised files, which **must remain excluded** from real-data validation.
3. **Mendeley Parma Tomato LoRaWAN (`10.17632/35wh56287y.2`):**
   - `stuard_environmental_data.csv` (`10,964` rows, `2023-06-29` to `2023-09-13`): `battery` is missing in `10,889` rows (`99.3%`), while `temperature` (`10.1–43.7°C`), `humidity` (`18–97%`), `pressure` (`993.7–1019.4 hPa`), and `co2` (`396–858 ppm`) have **0 missing and 0 out-of-bounds values**.
   - `stuard_soil_data.csv` (`32,668` rows): inspectable bounds/missingness verified in `timeseries_audit_summary.json` (numeric coercion required for non-numeric strings/`\N` if present; `battery` nearly always empty).
4. **Mendeley Lecce Precision Irrigation (`10.17632/c837v6p8ph.2`):**
   - `dataset_zone_1..5_preprocessed.csv` (`47,068` total rows across 5 sectors, Feb–Sep 2025): `144` missing cells per zone (`24h` forward-target tail at end of series), includes real in-situ `soil_moisture`, `ph`, `ec`, plus merged Open-Meteo `soil_temperature_0-7cm` / `weather_*`. Note `DATA_DICTIONARY.md` documents that `80.9%` of raw actuator rows and `91.9%` of minute-grid rows carry `is_raw=False` platform-interpolated states — **only `is_raw=True` or validated event layers should be used without leakage**.
5. **Mendeley IoT Greenhouse (`10.17632/2tvpsht4s4.1`):**
   - Semicolon-separated `;` CSV (`95,669` rows); **`42,460` missing `Label` values (44.4%)**, **`42,383` unparseable/missing timestamps (44.3%)**, and timestamps dated **`2026-04-23` to `2026-05-24`** (clock anomaly or rapid 6-second synthetic/bench logging), with `0` crop or location metadata.


---

## 4. Supplementary RGB Dataset Quality Findings (`PlantDoc-Dataset`)

- **Total Image Files Audited:** **2,573** (`2,570` `.jpg`, `2` `.png`, `1` `.jpeg`; `996.14 MB`), **0 corrupted images**.
- **Color Mode & Container Mismatches (Critical Loader Hazard):** Only `2,561` images are standard 3-channel `RGB`. **`6` files with `.jpg` extensions are actually `PNG` containers in `RGBA` mode**, **`5` files are `CMYK`**, **`2` are `MPO`**, and **`1` is single-channel grayscale (`L`)**. Downstream PyTorch/TensorFlow loaders must enforce `.convert("RGB")` + `ImageOps.exif_transpose()`.
- **Exact SHA-256 Duplicates:** **`12` exact duplicate SHA-256 groups (`12` redundant copies)** detected across `PlantDoc_RGB`, requiring deduplication prior to train/test splitting to prevent image leakage.
- **Class Imbalance:** Sample counts span from `191` (`Corn leaf blight`) down to `2` (`Tomato two spotted spider mites leaf`), plus `1` root-level asset image (`""` folder).

---

## 5. Pre-Modeling Leak-Prevention Compliance Checklist
- No synthetic samples generated.
- No fabricated onset dates or artificial disease labels assigned.
- No forward/future interpolation applied across timestamps in any cleaned weather or sensor file.
