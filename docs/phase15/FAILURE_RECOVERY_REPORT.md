# PhytoQ Phase 15 — Failure & Recovery Verification Report

All failure modes tested in `tests/field_data/` (`test_phase13_remediation.py`, `test_phase14_deployment.py`, `test_phase15_ecosystem.py`) recovered without silent data loss:
- **Image corruption / unsupported format / duplicate:** Rejected/deduplicated with raw SHA-256 preserved (`rgb.py`).
- **Sensor outages / power & comm loss / delayed packets:** Flagged in `get_sensor_health_summary` (`OUTAGE` / `NO_DATA_OUTAGE`) and sorted by `(timestamp_utc, seq_no)`.
- **Weather station outage / incompatible merge / inf / empty CSV:** `assert_compatible_weather_sources` blocks incompatible merges; `get_weather_completeness_and_outages` detects gaps; `inf` and `EmptyDataError` fail safely.
- **Interrupted ingestion & DB lock:** `recover_interrupted_ingestions` marks `IN_PROGRESS` as `INTERRUPTED`; QC events flush outside write locks; `@contextmanager` closes SQLite handles deterministically.
- **Invalid qPCR / delayed lab results / missing samples:** Flagged as `FAILED_QC` (`generate_lab_qc_report`) and `DELAYED_QPCR_RESULTS` (`central_dashboard.py`).
