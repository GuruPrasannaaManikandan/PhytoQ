# PhytoQ Phase 12 — Independent Adversarial System Audit Report

**Audit Date:** 2026-11-30  
**Repository:** `C:\Users\CH.SC.U4CSE24138\PhytoQ` (`git HEAD: 236b99b28fd980d60a67468d7337e3a82da7afd2`)  
**Overall Acceptance Classification:** **B. Core system works, but specific defects or unresolved risks remain.**

---

## 1. Executive Summary

### What PhytoQ Can Genuinely Do Today
1. **Validated Track A & Track B Research Pipelines (Intact):** All `32` pre-Phase-11 repository tests pass, and `8/8` checksums in [reproducibility_manifest.json](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase7/reproducibility_manifest.json) match with zero discrepancies.
2. **Phase 11 Offline-First Relational Foundation:** `FieldDataStore` ([store.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/storage/store.py)) enforces all `21` schema entities, `PRAGMA foreign_keys = ON`, SQLite WAL mode, SHA-256 RGB deduplication without mutating raw files, concurrent multi-threaded IoT writes (`6–8` threads, `0` lock errors), and crash-recovery state tracking (`recover_interrupted_ingestions`).
3. **Causal Three-Modality Export:** `export_three_modality_dataset` ([three_modality_exporter.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/export/three_modality_exporter.py)) strictly enforces `t < t0_utc` for IoT/weather, `t <= t0_utc` for RGB, `max_interp_gap_steps=0`, plot-grouped splits, and `TrainOnlyScaler` invariance (`0.0` tensor delta and identical `scalers.json` under `t >= t0_utc` adversarial injection).

### What It Cannot Do Yet
1. **No Real Prospective Field/qPCR Data or 3-Modality Model:** No prospective field experiment has been conducted and no unified 3-modality model has been trained.
2. **Broken Weather Ingestion via CLI & Partial-Invalid Weather CSVs:** `cli.py import-weather` rejects all canonical weather variables (`UNIT_MISMATCH`), and `ingest_weather_csv` crashes with `sqlite3.OperationalError: database is locked` when a bad row follows a valid row.
3. **Overestimated 2×2 Interaction Power in Phase 11:** Phase 11's `power_revalidation.py` tested a simple cultivar effect within `t==2` rather than a true 2×2 interaction, overstating 4-block × 2-season interaction power (`0.8400` claimed vs. `0.5860 ± 0.0156` verified).

### What Must Happen Before Collecting Real Field Data
1. Fix defects **P12-D1** through **P12-D7** documented in Section 2 and [PHASE12_RISK_REGISTER.csv](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase12/PHASE12_RISK_REGISTER.csv).
2. Add `register-camera` and `register-weather-station` CLI subcommands (or auto-registration flags) and `--variable-units` / canonical-unit defaults to `cli.py import-weather`.
3. Obtain written sign-off from a qualified plant pathologist and molecular diagnostics lab on qPCR Ct cutoffs (`evaluate_qpcr_sample`) and symptom thresholds (`classify_biological_state`).

---

## 2. Failed Audit Criteria & Reproducible Defects

| ID | What Failed | Why It Matters | Exact File & Function | Severity | Implemented & Retested? |
|---|---|---|---|---|---|
| **P12-D1** | `ingest_weather_csv` holds open SQLite write lock across loop while calling `store.log_qc_event` on invalid row | Crashes entire batch with `sqlite3.OperationalError: database is locked`, rolls back valid rows, leaves batch `IN_PROGRESS` | `src/field_data/ingestion/weather.py`: `ingest_weather_csv` | **HIGH** | No (Phase 12 audit-only) |
| **P12-D2** | `ingest_weather_csv` and `ingest_iot_measurements` accept `float('inf')` as `OBSERVED` | Non-finite values enter scientific store and corrupt downstream statistics | `weather.py`: `ingest_weather_csv`; `iot.py`: `ingest_iot_measurements` | **HIGH** | No (Phase 12 audit-only) |
| **P12-D3** | `ingest_iot_measurements` stores `float('nan')` as SQLite `NULL` while setting `observation_state='OBSERVED'` | Falsely marks missing/NaN sensor readings as `OBSERVED` instead of `MISSING` or rejecting | `src/field_data/ingestion/iot.py`: `ingest_iot_measurements` | **HIGH** | No (Phase 12 audit-only) |
| **P12-D4** | `apply_calibration` omits `uncertainty` and `reference_instrument` from return dict | Calibration uncertainty cannot propagate to QC or downstream modeling | `src/field_data/calibration/calibrator.py`: `apply_calibration` | **MEDIUM** | No (Phase 12 audit-only) |
| **P12-D5** | `cli.py import-weather` omits `variable_units` and CLI lacks `register-camera` / `register-weather-station` | Pure-CLI users cannot import canonical weather CSVs (`UNIT_MISMATCH`) or register cameras/stations | `src/field_data/cli.py`: `main` | **HIGH** | No (Phase 12 audit-only) |
| **P12-D6** | `power_revalidation.py` tests simple cultivar effect (`t==2`) instead of 2×2 interaction and ignores RCBD blocking in `ttest_ind` | Overstates 4-block × 2-season interaction power (`0.8400` vs. true `0.5860 ± 0.0156`) | `src/field_data/statistics/power_revalidation.py`: `simulate_power_suite` | **HIGH** | No (Phase 12 audit-only) |
| **P12-D7** | `weather.py` fails with unhandled `EmptyDataError` on 0-byte CSV; `store.register_entity` interpolates `table`/column identifiers without allowlist; `store.connect()` leaves Windows handles open until GC | Leaves `IN_PROGRESS` batch on empty CSV; internal SQL identifier hygiene risk; `WinError 32` on temp cleanup | `weather.py`: `ingest_weather_csv`; `store.py`: `register_entity`, `connect` | **MEDIUM** | No (Phase 12 audit-only) |

Reproduction commands for `P12-D1`–`P12-D5` are automated in [test_phase12_adversarial_audit.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/tests/field_data/test_phase12_adversarial_audit.py) (`pytest tests/field_data/test_phase12_adversarial_audit.py -v`).
