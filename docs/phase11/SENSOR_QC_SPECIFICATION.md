# PhytoQ Phase 11 — Sensor Calibration & Non-Destructive QC Specification

**Calibration Module:** [calibrator.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/calibration/calibrator.py)  
**QC Engine:** [qc.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/quality/qc.py)

## 1. Versioned Linear Calibration
- `register_calibration(...)` stores `offset_val`, `slope_val`, `uncertainty`, `reference_instrument`, and `[valid_from_utc, valid_to_utc]` in `calibration_record`.
- `apply_calibration(store, sensor_id, variable_name, raw_value, timestamp_utc)` evaluates `offset_val + slope_val * raw_value` and returns `qc_flag`:
  - `OK` when inside `[valid_from_utc, valid_to_utc]`
  - `EXPIRED_CALIBRATION` when outside validity window
  - `NO_CALIBRATION_RECORD` when uncalibrated (falls back to raw value without mutating `raw_value`)

## 2. Nine Non-Destructive QC Checks (`run_sensor_qc`)
Raw `sensor_measurement` rows are **never deleted**; anomalies update `qc_flag` and emit `data_quality_event` rows:
1. `unit_check` (`UNIT_MISMATCH`) against `CANONICAL_UNITS`
2. `clock_check` (`FUTURE_TIMESTAMP`) beyond 5-minute tolerance
3. `seq_check` (`REPEATED_PACKET_SEQ`) duplicate `seq_no` per deployment/variable
4. `calibration_expiry` (`EXPIRED_CALIBRATION`)
5. `range_check` (`OUT_OF_RANGE`) against `PHYSICAL_BOUNDS`
6. `jump_check` (`ABRUPT_JUMP`) against `MAX_STEP_JUMP`
7. `stuck_check` (`STUCK_SENSOR`) for `>= stuck_run_len` identical readings
8. `cross_sensor` (`CROSS_SENSOR_TEMP_DIFF`) comparing `canopy_temp` vs. co-located station `air_temp` (`> 15.0 degC`)
9. `gap_check` (`MISSING_INTERVAL`) exceeding `max_gap_minutes`
