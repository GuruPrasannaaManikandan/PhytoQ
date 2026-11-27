# Dataset Schema & Provenance Dictionary (Work 02)

**Project:** Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Risk Forecasting  
**Primary Source:** ETH Zurich Leaf Image Sequences (`10.3929/ethz-b-000739194`, Anderegg & McDonald, *Scientific Data* 2026, `10.1038/s41597-026-06567-y`)

---

## 1. Source Data Schema Verified from Companion Repository (`sympathique-wheat`)

### 1.1 `data_leaf.rds` (11,768 rows × 25 columns; 1,029 unique `leaf_UID`s)
Verified against `Processors/SymptomTracker.py` (lines 284–348):
- `plot_UID` (`str`): Unique plot identifier (`ESWW007xxxx` in 2023, `ESWW009xxxx` in 2024).
- `leaf_UID` (`str`): Unique leaf identifier (`{plot_UID}_{leaf_nr}`).
- `leaf_nr` (`str`): Leaf index within plot.
- `timestamp` (`datetime64`, camera clock `CET / UTC+1`, EXIF `OffsetTime = +01:00`), `date` (`YYYYMMDD`), `time` (`HHMMSS`), `file_id` (`YYYYMMDD_HHMMSS_{leaf_UID}.txt`).
- `la_tot` (`int`): Total analyzable leaf area in pixels (`H*W - count(mask == 0)`).
- `la_damaged` (`int`): Non-healthy leaf pixels (`(mask != 0) & (mask != 42)`).
- `la_healthy` (`int`): Healthy green leaf tissue pixels (`mask == 42`).
- `la_damaged_f`, `la_healthy_f` (`float`): Fractions of `la_tot`.
- `la_insect` (`int`): Insect damage pixels (`mask == 127`).
- `n_pycn` (`int`): Count of detected *Zymoseptoria tritici* pycnidia (`mask == 212`).
- `n_rust` (`int`): Count of spatially filtered rust pustules (`mask == 255`, `min_distance = 7 px`).
- `n_lesion` (`int`): Count of watershed-segmented necrotic lesion contours (`mask == 85`, minimum size `1000 px`). **Primary target indicator for visible lesion emergence (`n_lesion > 0`).**
- `placl` (`float`): Percent Leaf Area Covered by Lesions (`(mask == 85 | mask == 212) / (la_tot - la_insect)`).
- `pycn_density`, `rust_density` (`float`): Counts per non-insect leaf pixel.
- `mean_dist`, `std_dist`, `cv_dist`, `mean_shortest_dist`, `std_shortest_dist`, `cv_shortest_dist` (`float`): Euclidean distance transform & inter-lesion spatial dispersion metrics (`NaN` when `< 2` lesions).

### 1.2 Aligned Segmentation Mask Pixel Encoding (`mask_aligned/piecewise/*.png`)
Verified against `Processors/MaskAligner.py` (lines 36–117) and `SymptomTracker.py` (lines 172–296):
- `0`: Background (non-leaf / outside aligned ROI)
- `42`: Healthy leaf tissue (`1 × 255 / 6`)
- `85`: Necrotic lesion tissue (`2 × 255 / 6`)
- `127`: Insect damage (`3 × 255 / 6`)
- `170`: Additional foliar disorder class (`4 × 255 / 6`, where present)
- `212`: Pycnidia fruiting bodies (`5 × 255 / 6`)
- `255`: Rust pustules (`6 × 255 / 6`)

### 1.3 `weather_covariates.csv` (12,073 hourly rows)
- `timestamp` (`UTC`, mixed string format `YYYY-MM-DD HH:MM:SS` with `00:00:00` omitted at midnight).
- `mean_tmp` (`°C`): On-site canopy air temperature (`-13.24` to `40.60 °C`).
- `mean_rh` (`%`): On-site canopy relative humidity (`22.31` to `100.00 %`).

---

## 2. Constructed Phase 2 Dataset Schema (`data/processed/metadata/samples.csv`)

| Column | Type | Description & Anti-Leakage Guarantee |
|---|---|---|
| `sample_id` | string | Unique sample key `{leaf_UID}__{YYYYMMDD_HHMMSS}` |
| `leaf_UID` | string | Tracked leaf identifier |
| `plot_UID` | string | Independent field plot identifier (primary grouping key for splits) |
| `year` | int | Growing season year (`2023` or `2024`) |
| `t0` | datetime | Prediction origin timestamp (camera `CET / UTC+1`); strictly `< first_lesion_timestamp` |
| `t0_utc` | datetime | Prediction origin converted to `UTC` (`t0 - 1h`) |
| `first_lesion_timestamp` | datetime | Earliest observed `n_lesion > 0` timestamp in sequence (empty if no lesion observed) |
| `days_until_first_lesion` | float | `(first_lesion_timestamp - t0)` in days (`> 0`); empty if no lesion observed |
| `days_until_seq_end` | float | `(seq_end_timestamp - t0)` in days; used to detect horizon censoring |
| `image_path` | string | Relative path to leaf-masked RGB crop (`data/processed/rgb/images/{sample_id}.jpg`) |
| `mask_path` | string | Relative path to aligned segmentation mask (`data/processed/rgb/masks/{sample_id}.png`) |
| `label_H3` | Int64 (0/1/null) | Binary target: `1` if first lesion emerges in `(t0, t0+3d]`, `0` if observed lesion-free past `3d`, `null` if censored |
| `label_H5` | Int64 (0/1/null) | Binary target for 5-day horizon (`null` if censored) |
| `label_H7` | Int64 (0/1/null) | Binary target for 7-day horizon (`null` if censored) |
| `weather_7d_path` | string | Relative path to 168-hour causal weather CSV ending strictly `< floor(t0_utc, 'h')` |
| `weather_14d_path` | string | Relative path to 336-hour causal weather CSV ending strictly `< floor(t0_utc, 'h')` |
| `split` | string | Plot-grouped split assignment (`train`, `validation`, or `test`) |
| `eligibility_status` | string | Sample eligibility status (`eligible_pre_lesion`) |
| `n_lesion_at_t0`, `n_rust_at_t0`, `n_pycn_at_t0`, `placl_at_t0` | numeric | Symptom counters at `t0` (`n_lesion_at_t0 == 0` guaranteed; rust/pycnidia preserved transparently) |
| `bg_nonblack_removed_pct`, `white_mark_pixel_pct` | float | Image QC metrics quantifying removed background artifacts and white ink marker pixels |
