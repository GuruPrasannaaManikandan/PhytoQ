# Temporal Alignment Report

**Project:** Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction  
**Date:** 2026-11-26  
**Script:** [`align_weather.py`](../scripts/align_weather.py)  
**Audit Table:** [`weather_alignment.csv`](../data/processed/metadata/weather_alignment.csv)

---

## 1. Timezone Verification

Before aligning hourly meteorology to leaf RGB prediction origins (`t0`), timezone provenance was verified from primary files:
- **Camera EXIF & Filenames (`t0`):** Raw Canon EOS R5 `.MPO` metadata carries `OffsetTime: +01:00`, matching the local timestamp encoded in leaf image filenames (`YYYYMMDD_HHMMSS`) without DST jump (`CET / UTC+1` fixed camera clock).
- **ETH On-Site Weather (`weather_covariates.csv`):** Cross-checking solar radiation (`klo_solar_wm2`) and diurnal temperature peaks against MeteoSwiss Station `KLO` (Zürich/Kloten, 11.49 km away, documented UTC) confirmed `weather_covariates.csv` timestamps are in **UTC**. Midnight rows omit `00:00:00` in raw CSV strings (`YYYY-MM-DD`), requiring `format="mixed"` UTC parsing.

Conversion applied identically across all **1,628** samples:
$$\text{t0\_utc} = \text{t0} - 1\text{ hour}$$

---

## 2. Strict Causal Window Definition

To prevent same-hour or post-observation weather leakage, only **strictly completed UTC hours** preceding `t0_utc` are included:
- **Window End (`window_end_utc`):** `floor(t0_utc, "h") - 1 hour` (so `hours_before_t0 <= -1` for every weather row).
- **7-Day History (`weather_7d`):** Exactly **168** contiguous hourly rows spanning `hours_before_t0` from `-168` to `-1`.
- **14-Day History (`weather_14d`):** Exactly **336** contiguous hourly rows spanning `hours_before_t0` from `-336` to `-1`.

No weather record at `floor(t0_utc, "h")` or `t0_utc` or later is ever included (`future_weather_violations = 0` verified across all `1,628 × 336 = 547,008` weather window rows).

---

## 3. Aligned Weather Variables & Completeness

Each per-sample CSV (`data/processed/weather/weather_7d/<sample_id>.csv` and `weather_14d/<sample_id>.csv`) merges on-site ETH canopy station data with gap-free MeteoSwiss `KLO` hourly observations:

| Column | Source | Unit | Total Window Rows (14d) | Missing Count | Min | Median | Max |
|---|---|---|---:|---:|---:|---:|---:|
| `eth_temp_c` | ETH `weather_covariates.csv` (`mean_tmp`) | °C | 547,008 | 0 | 3.95 | 12.81 | 33.23 |
| `eth_rh_pct` | ETH `weather_covariates.csv` (`mean_rh`) | % | 547,008 | 0 | 28.62 | 94.30 | 100.00 |
| `klo_temp_c` | MeteoSwiss KLO | °C | 547,008 | 0 | 6.40 | 14.20 | 30.50 |
| `klo_rh_pct` | MeteoSwiss KLO | % | 547,008 | 0 | 21.10 | 76.40 | 99.90 |
| `klo_dewpt_c` | MeteoSwiss KLO | °C | 547,008 | 0 | 0.10 | 10.10 | 19.80 |
| `klo_precip_mm` | MeteoSwiss KLO | mm/h | 547,008 | 0 | 0.00 | 0.00 | 8.10 |
| `klo_solar_wm2` | MeteoSwiss KLO | W/m² | 547,008 | 0 | 1.00 | 71.00 | 1127.00 |
| `klo_pressure_hpa` | MeteoSwiss KLO | hPa | 547,008 | 0 | 954.20 | 967.00 | 974.70 |
| `klo_wind_ms` | MeteoSwiss KLO | m/s | 547,008 | 0 | 0.40 | 2.40 | 8.30 |

*Alignment Success Rate:* **1,628 / 1,628 samples (100.0%)** have exact `168` (`7d`) and `336` (`14d`) hourly timestamps with **0** missing ETH on-site cells and **0** missing MeteoSwiss KLO cells. Verified automatically by [`test_temporal_alignment.py`](../tests/test_temporal_alignment.py) and [`validate_dataset.py`](../scripts/validate_dataset.py).

![Example 14-Day Weather Sequences](../data/processed/statistics/figures/sample_14d_weather_sequences.png)
