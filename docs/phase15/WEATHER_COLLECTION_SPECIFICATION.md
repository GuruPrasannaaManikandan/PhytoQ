# PhytoQ Phase 15 — Weather Collection Specification

**Modules:** [weather.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/ingestion/weather.py) & [weather_ops.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/operations/weather_ops.py)

- **Variables:** `air_temp`, `air_rh`, `precip`, `solar_rad`, `wind_speed`, plus wind direction and auxiliary leaf wetness where available.
- **Provenance & Compatibility:** `assert_compatible_weather_sources()` raises `ValueError` if callers attempt to merge stations from different `field_id`s or `timezone_iana`s.
- **Completeness & Outages:** `get_weather_completeness_and_outages()` tracks `MISSING` observations, non-finite rejections, QC flags, and inter-observation gap outages (`> max_gap_minutes`).
