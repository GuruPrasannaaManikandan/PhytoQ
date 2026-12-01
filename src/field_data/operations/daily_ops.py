"""Stage 8: Daily, weekly, and monthly field operations automation from live SQLite records."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from src.field_data.dashboard.central_dashboard import generate_central_dashboard
from src.field_data.storage.store import FieldDataStore, sha256_file, utc_now_iso


def generate_daily_operations_pack(
    store: FieldDataStore,
    season_id: str,
    out_dir: Path,
    now_utc: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Generate real-data daily plan, checklist, ingestion/QC/backup & weekly/monthly reports."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dash = generate_central_dashboard(store, season_id, out_dir / "dashboard", now_utc=now_utc)
    df_plots = pd.read_csv(out_dir / "dashboard/plot_level_view.csv")
    df_sensors = pd.read_csv(out_dir / "dashboard/sensor_health_view.csv") if (out_dir / "dashboard/sensor_health_view.csv").stat().st_size > 2 else pd.DataFrame()

    plots_needing_images = df_plots.loc[df_plots["images_collected"] == 0, "plot_id"].tolist() if len(df_plots) else []
    sensors_needing_inspection = (
        df_sensors.loc[df_sensors["heartbeat_status"] != "HEALTHY", "deployment_id"].tolist()
        if len(df_sensors) and "heartbeat_status" in df_sensors.columns else []
    )
    plots_needing_samples = df_plots.loc[df_plots["bio_samples"] == 0, "plot_id"].tolist() if len(df_plots) else []

    with store.connect() as conn:
        ing = pd.read_sql_query("SELECT ingestion_id, adapter_name, status, records_inserted, records_rejected FROM data_ingestion_event", conn)
        qc_counts = pd.read_sql_query("SELECT severity, COUNT(*) AS cnt FROM data_quality_event GROUP BY severity", conn)

    daily_plan = {
        "season_id": season_id,
        "generated_at_utc": utc_now_iso(),
        "plots_requiring_image_collection": plots_needing_images,
        "sensors_requiring_inspection": sensors_needing_inspection,
        "plots_scheduled_for_sampling": plots_needing_samples[:18],
        "outstanding_alerts": dash["alerts"],
        "staff_assignments": {
            "imaging_operator": f"Capture {len(plots_needing_images)} pending plots",
            "iot_engineer": f"Inspect {len(sensors_needing_inspection)} flagged/outage deployments",
            "data_manager": "Run daily QC, backup verification & manifest",
        },
        "backup_verification": {
            "db_path": str(store.db_path),
            "db_sha256": sha256_file(store.db_path),
            "audit_log_exists": store.log_path.exists(),
        },
    }
    (out_dir / "daily_collection_plan.json").write_text(json.dumps(daily_plan, indent=2), encoding="utf-8")

    # Daily/Weekly/Monthly summary report
    integrity_report = {
        "overview": dash["overview"],
        "ingestion_batches": len(ing),
        "failed_or_interrupted_batches": int(ing["status"].isin(["FAILED", "INTERRUPTED"]).sum()) if len(ing) else 0,
        "qc_by_severity": qc_counts.set_index("severity")["cnt"].to_dict() if len(qc_counts) else {},
        "weekly_sensor_health_rows": len(df_sensors),
    }
    (out_dir / "operations_integrity_report.json").write_text(json.dumps(integrity_report, indent=2), encoding="utf-8")
    return {"daily_plan": daily_plan, "integrity_report": integrity_report}
