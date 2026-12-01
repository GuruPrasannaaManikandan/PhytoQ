# PhytoQ Phase 13 — Defect Reproduction Baseline Report

**Baseline Date:** 2026-11-30  
**Baseline Test Run:** `.venv\Scripts\python.exe -m pytest tests/field_data/test_phase12_adversarial_audit.py -v` -> **`3 passed, 5 xfailed in 11.91s`**

## Reproduced Phase 12 Defects (P12-D1 through P12-D7)

| Defect ID | Affected File & Function | Observed Reproduction Output | Root Cause |
|---|---|---|---|
| **P12-D1** | `src/field_data/ingestion/weather.py`: `ingest_weather_csv` | `OperationalError: database is locked` | `with store.connect() as conn:` holds an uncommitted SQLite write transaction across the CSV row loop while calling `store.log_qc_event(...)` (which opens a second write connection). |
| **P12-D2** | `src/field_data/ingestion/weather.py`: `ingest_weather_csv`; `src/field_data/ingestion/iot.py`: `ingest_iot_measurements` | Weather `inf`: `{'inserted': 1, 'rejected': 0}` stored as `OBSERVED`; IoT `inf`: stored as `OBSERVED` | `pd.isna(float('inf'))` is `False` and `float(val)` lacks `math.isfinite()` checks. |
| **P12-D3** | `src/field_data/ingestion/iot.py`: `ingest_iot_measurements` | IoT `nan`: `{'calibrated_value': None, 'observation_state': 'OBSERVED'}` | `float('nan') is not None` evaluates `True`, setting `observation_state='OBSERVED'` before SQLite coerces `NaN` to `NULL`. |
| **P12-D4** | `src/field_data/calibration/calibrator.py`: `apply_calibration` | Keys returned: `['calibrated_value', 'calibration_version', 'observation_state', 'qc_flag']` | `uncertainty`, `reference_instrument`, `calibration_id`, `raw_value`, and validity bounds were omitted from the return dict. |
| **P12-D5** | `src/field_data/cli.py`: `main` | `import-weather` output: `{'inserted': 0, 'rejected': 1}` | `cli.py` omits `variable_units` when calling `ingest_weather_csv`, causing `CANONICAL_UNITS` check to reject canonical variables (`air_temp`); CLI also lacks `register-camera` and `register-weather-station`. |
| **P12-D6** | `src/field_data/statistics/power_revalidation.py`: `simulate_power_suite` | Phase 11 reported `0.8400` for 4-block × 2-season interaction vs. `0.5860 ± 0.0156` in independent block-adjusted OLS | Tested simple cultivar difference within `t == 2` rather than 2×2 cultivar × treatment interaction contrast, and omitted RCBD block/season adjustment in `ttest_ind`. |
| **P12-D7** | `src/field_data/ingestion/weather.py`; `src/field_data/storage/store.py` | `EmptyDataError: No columns to parse from file` (leaving `IN_PROGRESS` batch); `WinError 32` on Windows temp cleanup; `register_entity` lacked table/column allowlist | `pd.read_csv` not guarded for empty files; `sqlite3.Connection` context manager commits without closing OS handle; `register_entity` interpolated table/column names directly. |
