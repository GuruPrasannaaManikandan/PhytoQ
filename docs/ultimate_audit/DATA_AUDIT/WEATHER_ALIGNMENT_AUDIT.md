# Weather Alignment Audit (`docs/ultimate_audit/DATA_AUDIT/WEATHER_ALIGNMENT_AUDIT.md`)

- **Windows:** `weather_7d_path` (`168` hourly rows × `13` cols) and `weather_14d_path` (`336` hourly rows × `13` cols).
- **Columns:** `timestamp_utc`, `hours_before_t0`, `eth_temp_c`, `eth_rh_pct`, `klo_temp_c`, `klo_rh_pct`, `klo_dewpt_c`, `klo_precip_mm`, `klo_solar_wm2`, `klo_pressure_hpa`, `klo_wind_ms`, `is_missing_eth_temp`, `is_missing_eth_rh`.
- **Causality:** Verified across all `1,628` samples (`src.pipeline --stage validate`: `weather_causality_and_shape.error_count = 0`); sample `max(hours_before_t0) = -1.406 < 0`.
