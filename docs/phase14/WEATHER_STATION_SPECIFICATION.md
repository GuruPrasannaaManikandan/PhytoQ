# PhytoQ Phase 14 — Co-Located Weather Station Specification

- **Placement:** Open grass `< 50 m` from experimental blocks, `2.0 m` sensor height, clear of tree/building wind shadows.
- **Measured Variables (`10-min` cadence):** Air temperature (`degC`), relative humidity (`pct`), rainfall (`mm`), solar radiation (`W/m2`), wind speed/direction (`m/s`), barometric pressure, and auxiliary reference leaf wetness where available.
- **Timestamp & Sync:** Station logger configured to **UTC** (or fixed IANA timezone converted via `ZoneInfo` in `weather.py`) with weekly NTP/GPS clock drift check (`< 30 s` tolerance).
- **Maintenance & Calibration:** Weekly tipping-bucket rain-gauge funnel inspection, radiation-shield cleaning, and pre-season factory/reference certificate archival.
