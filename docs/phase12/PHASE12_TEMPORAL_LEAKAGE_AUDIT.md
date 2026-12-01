# PhytoQ Phase 12 — Temporal Correctness & Leakage Audit

**Target:** [sync.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/temporal/sync.py), [weather.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/ingestion/weather.py)

## 1. Verified Temporal Guarantees
- **UTC Enforcement:** `parse_utc` and `validate_utc_timestamp` strictly require trailing `'Z'` and reject naive or non-UTC offset strings.
- **Ambiguous Fall-Back DST:** `to_utc_iso("2027-10-31 02:30:00", "Europe/Zurich", fold=0)` vs `fold=1` correctly resolves `2027-10-31T00:30:00Z` vs `2027-10-31T01:30:00Z`.
- **Clock Drift Correction:** `apply_clock_drift_correction` subtracts positive device drift while preserving UTC `'Z'` formatting.
- **Forecast Cutoffs:** `get_forecast_cutoffs` returns exact `+72h` (`H3_end_utc`), `+120h` (`H5_end_utc`), and `+168h` (`H7_end_utc`) horizons.
- **Causal Cutoffs:** `assert_causal_cutoff` raises `ValueError` on `t >= t0_utc` (`allow_equal=False`) and `t > t0_utc` (`allow_equal=True`).
- **Missingness Preservation:** With default `max_interp_gap_steps=0`, `align_time_series` marks empty grid slots `observation_state='MISSING'` (`value=None`) and QC-rejected slots `observation_state='INVALID'`.

## 2. Adversarial Findings & Warnings
1. **Nonexistent Spring-Forward DST Timestamps (WARN):** `to_utc_iso("2027-03-28 02:30:00", "Europe/Zurich")` silently resolves to `2027-03-28T01:30:00Z` without raising an error or logging a warning, and `ingest_weather_csv` always uses `fold=0` on ambiguous autumn timestamps.
2. **Conditional Interpolation Leakage Risk (WARN):** When `max_interp_gap_steps > 0`, `align_time_series` linearly interpolates using `grid[j]["value"]` (the right endpoint). This is **only** causally safe when the caller has already filtered inputs to `t < t0_utc` (as `three_modality_exporter.py` does) and leaves `max_interp_gap_steps=0` as the default.
