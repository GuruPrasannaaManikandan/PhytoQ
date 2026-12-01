# PhytoQ Phase 15 — Cross-Modal Data Quality Specification

**Module:** [cross_modal_qc.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/quality/cross_modal_qc.py)  
**CLI:** `python -m src.field_data.cli cross-qc --season 2027`

## Checks & Lifecycle (`qc_resolution`)
- Cross-checks RGB plot coverage vs. IoT telemetry, `sensor_measurement.plot_id` vs. `sensor_deployment.plot_id`, canonical IoT/weather units, `qpcr_assay.assay_quality_flag`, and unassayed `biological_sample` records.
- Every issue records `issue_id`, `entity_id`, `severity`, `modality`, `detected_at_utc`, `explanation`, `source_ref`, `resolution_status`, and append-only `resolution_history_json` updated via `resolve_qc_issue()`. Never silently discards raw observations.
