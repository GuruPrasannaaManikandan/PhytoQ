# PhytoQ Phase 15 — Daily Field Operations Automation Specification

**Module:** [daily_ops.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/operations/daily_ops.py)  
**CLI:** `python -m src.field_data.cli daily-plan --season 2027 --out-dir data/field_store/daily_ops`

Generates `daily_collection_plan.json` and `operations_integrity_report.json` strictly from live SQLite tables (never placeholders):
- `plots_requiring_image_collection`
- `sensors_requiring_inspection`
- `plots_scheduled_for_sampling`
- `outstanding_alerts` & role-based `staff_assignments`
- `backup_verification` (`db_sha256` + `ingestion_audit.jsonl` presence)
- Ingestion batch counts, QC counts by severity, and weekly sensor-health row count.
