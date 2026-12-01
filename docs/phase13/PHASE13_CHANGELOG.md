# PhytoQ Phase 13 — Source Code Changelog

1. **[src/field_data/storage/store.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/storage/store.py)**
   - Converted `FieldDataStore.connect()` to a `@contextmanager` with `timeout=30.0`, explicit commit/rollback, and `finally: conn.close()` for deterministic Windows handle release (**P12-D7**).
   - Added strict schema entity and column allowlist validation in `register_entity()` (**P12-D7**).
   - Normalized `out_path = Path(out_path)` in `export_manifest()`.

2. **[src/field_data/ingestion/weather.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/ingestion/weather.py)**
   - Buffered QC events inside the transaction and flushed `store.log_qc_event(...)` after closing the write connection to eliminate `OperationalError: database is locked` (**P12-D1**).
   - Guarded `pd.read_csv()` against `EmptyDataError`, `ParserError`, and `UnicodeDecodeError`, marking failed batches `FAILED` (**P12-D7**).
   - Added `math.isfinite()` and `OverflowError` validation for numeric cells (**P12-D2**).

3. **[src/field_data/ingestion/iot.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/ingestion/iot.py)**
   - Added `math.isfinite()` validation on `raw_value` and `calibrated_value`, preventing `NaN`/`inf` from being marked `OBSERVED`, and forced `observation_state='MISSING'` when `cal_val is None` (**P12-D2**, **P12-D3**).

4. **[src/field_data/calibration/calibrator.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/calibration/calibrator.py)**
   - Validated calibration parameters and non-empty `reference_instrument` in `register_calibration()`.
   - Updated `apply_calibration()` to return `raw_value`, `calibrated_value`, `raw_unit`, `calibrated_unit`, `calibration_id`, `calibration_version`, `calibration_valid`, `valid_from_utc`, `valid_to_utc`, `uncertainty`, `propagated_uncertainty`, `reference_instrument`, and `provenance` without inventing unknown uncertainty (**P12-D4**).

5. **[src/field_data/cli.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/cli.py)**
   - Added `register-camera` and `register-weather-station` subcommands (reconciling CLI from `15` to `17` subcommands) (**P12-D5**).
   - Added `--variable-units` and canonical single-unit schema defaults to `import-weather` (**P12-D5**).

6. **[src/field_data/statistics/power_revalidation.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/statistics/power_revalidation.py)**
   - Replaced unadjusted `ttest_ind` and simple `t==2` contrast with block+season-adjusted OLS (`_ols_contrast_pval`), explicit `icc=0.30` leaf-mean variance, AR(1) spatial noise, MC SEs, and `analytical_rcbd_power()` cross-check, writing to `docs/phase13/PHASE13_POWER_SIMULATION_RESULTS.csv` (**P12-D6**).

7. **Tests (`tests/field_data/`)**
   - Converted all `5` `xfail` tests in [test_phase12_adversarial_audit.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/tests/field_data/test_phase12_adversarial_audit.py) to passing regression tests.
   - Added cross-system and Phase 13 remediation tests in [test_phase13_remediation.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/tests/field_data/test_phase13_remediation.py).
