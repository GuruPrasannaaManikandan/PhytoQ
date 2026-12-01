# PhytoQ Phase 11 — Temporal Alignment & Causal Cutoff Specification

**Module:** [sync.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/temporal/sync.py)

## 1. UTC & DST Handling
- `to_utc_iso(local_ts, tz_iana, fold=0)`: Converts naive local timestamps to canonical ISO-8601 UTC (`...Z`) via Python `zoneinfo.ZoneInfo`, handling spring-forward gaps and autumn-fallback `fold` disambiguation.
- `utc_to_local_display(ts_utc, tz_iana)`: Projects canonical UTC timestamps back to site-local ISO-8601 offsets for field operator display.
- `apply_clock_drift_correction(ts_utc, drift_seconds)`: Subtracts positive device clock drift while preserving UTC formatting.

## 2. Non-Interpolated Grid Alignment
- `align_time_series(records, start_utc, end_utc, freq_minutes=60, max_interp_gap_steps=0)`:
  - Sorts out-of-order packets by `(timestamp_utc, seq_no)`.
  - Snaps timestamps to the nearest UTC grid slot within half-step tolerance.
  - With the default `max_interp_gap_steps=0`, missing grid slots remain explicitly marked `observation_state='MISSING'` with `value=None`.

## 3. Causal Forecasting Cutoffs
- `assert_causal_cutoff(timestamps_utc, t0_utc, allow_equal=False)`: Raises `ValueError` if any timestamp violates `t < t0_utc` (for IoT and meteorological inputs) or `t <= t0_utc` (for RGB capture at `t0_utc`).
- `get_forecast_cutoffs(t0_utc)`: Computes exact horizon endpoints `H3_end_utc` (+3 days), `H5_end_utc` (+5 days), and `H7_end_utc` (+7 days).
