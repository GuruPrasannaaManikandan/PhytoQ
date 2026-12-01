"""Stage 7: Local-first Central Experiment Management Dashboard."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from src.field_data.operations.iot_ops import get_sensor_health_summary
from src.field_data.storage.store import FieldDataStore, utc_now_iso
from src.field_data.temporal.sync import parse_utc


def generate_central_dashboard(
    store: FieldDataStore,
    season_id: str,
    out_dir: Path,
    now_utc: Optional[datetime] = None,
    min_free_gb: float = 5.0,
) -> Dict[str, Any]:
    """Generate local HTML, JSON, and CSV central experiment management dashboard."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ref_now = now_utc or datetime.now(timezone.utc)

    with store.connect() as conn:
        plots = pd.read_sql_query(
            """
            SELECT p.plot_id, p.block_id, b.block_number, p.cultivar_id, p.treatment_id, p.plot_number
            FROM plot p
            JOIN block b ON p.block_id = b.block_id
            JOIN field f ON b.field_id = f.field_id
            WHERE f.season_id = ?
            ORDER BY b.block_number, p.plot_number
            """,
            conn, params=(season_id,),
        )
        plants = pd.read_sql_query("SELECT plant_id, plot_id FROM plant", conn)
        leaves = pd.read_sql_query(
            "SELECT l.leaf_id, p.plot_id FROM leaf l JOIN plant p ON l.plant_id = p.plant_id", conn
        )
        imgs = pd.read_sql_query("SELECT image_id, plot_id, capture_timestamp_utc, qc_status FROM image", conn)
        meas = pd.read_sql_query("SELECT measurement_id, deployment_id, plot_id, timestamp_utc, qc_flag, observation_state FROM sensor_measurement", conn)
        wx = pd.read_sql_query("SELECT weather_obs_id, station_id, timestamp_utc, observation_state, qc_flag FROM weather_observation", conn)
        bio = pd.read_sql_query("SELECT sample_id, plot_id, sampling_timestamp_utc FROM biological_sample", conn)
        qpcr = pd.read_sql_query(
            "SELECT q.assay_record_id, q.sample_id, b.plot_id, q.detection_status, q.assay_quality_flag FROM qpcr_assay q JOIN biological_sample b ON q.sample_id = b.sample_id",
            conn,
        )
        qc_ev = pd.read_sql_query("SELECT * FROM data_quality_event", conn)
        ing_ev = pd.read_sql_query("SELECT * FROM data_ingestion_event", conn)
        cals = pd.read_sql_query("SELECT * FROM calibration_record", conn)

        # Optional Phase 15 deviation table
        has_dev = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='experimental_deviation'").fetchone() is not None
        devs = pd.read_sql_query("SELECT * FROM experimental_deviation WHERE season_id=?", conn, params=(season_id,)) if has_dev else pd.DataFrame()

    plot_ids = set(plots["plot_id"])
    imgs_s = imgs[imgs["plot_id"].isin(plot_ids)]
    meas_s = meas[meas["plot_id"].isin(plot_ids)]
    bio_s = bio[bio["plot_id"].isin(plot_ids)]
    qpcr_s = qpcr[qpcr["plot_id"].isin(plot_ids)]

    sensor_health = get_sensor_health_summary(store, now_utc=ref_now)

    # Plot-level view
    plot_rows: List[Dict[str, Any]] = []
    for _, r in plots.iterrows():
        pid = r["plot_id"]
        n_pl = int((plants["plot_id"] == pid).sum())
        n_lf = int((leaves["plot_id"] == pid).sum())
        n_im = int((imgs_s["plot_id"] == pid).sum())
        n_io = int((meas_s["plot_id"] == pid).sum())
        n_bi = int((bio_s["plot_id"] == pid).sum())
        n_qp = int((qpcr_s["plot_id"] == pid).sum())
        n_dv = int((devs["entity_id"] == pid).sum()) if len(devs) else 0
        plot_rows.append({
            "plot_id": pid, "block_id": r["block_id"], "cultivar_id": r["cultivar_id"],
            "treatment_id": r["treatment_id"], "plant_count": n_pl, "leaf_count": n_lf,
            "images_collected": n_im, "iot_measurements": n_io, "bio_samples": n_bi,
            "qpcr_assays": n_qp, "deviations": n_dv,
        })
    df_plots = pd.DataFrame(plot_rows)

    # Alerts
    alerts: List[Dict[str, str]] = []
    missing_img_plots = [r["plot_id"] for r in plot_rows if r["images_collected"] == 0]
    if missing_img_plots:
        alerts.append({"type": "MISSING_IMAGES", "severity": "WARNING", "detail": f"{len(missing_img_plots)} plots have 0 images"})
    if len(sensor_health):
        outages = sensor_health[sensor_health["heartbeat_status"].isin(["OUTAGE", "NO_DATA_OUTAGE"])]
        if len(outages):
            alerts.append({"type": "SENSOR_OUTAGE", "severity": "ERROR", "detail": f"{len(outages)} deployments in outage/no-data"})
    if len(wx) == 0:
        alerts.append({"type": "WEATHER_STATION_FAILURE", "severity": "ERROR", "detail": "0 weather observations recorded"})
    if len(meas_s) and (meas_s["qc_flag"] != "OK").any():
        alerts.append({"type": "INVALID_MEASUREMENTS", "severity": "WARNING", "detail": f"{int((meas_s['qc_flag'] != 'OK').sum())} flagged IoT rows"})
    expired_cals = [c["calibration_id"] for _, c in cals.iterrows() if parse_utc(c["valid_to_utc"]) < ref_now] if len(cals) else []
    if expired_cals:
        alerts.append({"type": "CALIBRATION_EXPIRY", "severity": "WARNING", "detail": f"Expired calibrations: {expired_cals}"})
    if len(bio_s) > len(qpcr_s["sample_id"].unique()):
        alerts.append({"type": "DELAYED_QPCR_RESULTS", "severity": "INFO", "detail": "Some registered biological samples lack qPCR assays"})
    failed_ings = ing_ev[ing_ev["status"].isin(["FAILED", "INTERRUPTED"])]
    if len(failed_ings):
        alerts.append({"type": "FAILED_INGESTION", "severity": "ERROR", "detail": f"{len(failed_ings)} failed/interrupted batches"})
    free_gb = shutil.disk_usage(store.root_dir).free / (1024 ** 3)
    if free_gb < min_free_gb:
        alerts.append({"type": "STORAGE_CAPACITY_WARNING", "severity": "WARNING", "detail": f"Free disk {free_gb:.2f} GB < {min_free_gb} GB"})

    overview = {
        "season_id": season_id,
        "generated_at_utc": utc_now_iso(),
        "total_plots": int(len(plots)),
        "registered_plants": int(plants["plot_id"].isin(plot_ids).sum()),
        "registered_leaves": int(leaves["plot_id"].isin(plot_ids).sum()),
        "images_collected": int(len(imgs_s)),
        "iot_measurements": int(len(meas_s)),
        "weather_observations": int(len(wx)),
        "biological_samples": int(len(bio_s)),
        "qpcr_assays": int(len(qpcr_s)),
        "outstanding_qc_issues": int(len(qc_ev)),
        "alert_count": len(alerts),
        "free_disk_gb": round(free_gb, 2),
    }

    (out_dir / "central_overview.json").write_text(json.dumps(overview, indent=2), encoding="utf-8")
    (out_dir / "alerts.json").write_text(json.dumps(alerts, indent=2), encoding="utf-8")
    df_plots.to_csv(out_dir / "plot_level_view.csv", index=False)
    sensor_health.to_csv(out_dir / "sensor_health_view.csv", index=False)

    html = (
        f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>PhytoQ Central Dashboard - {season_id}</title>"
        "<style>body{font-family:Arial,sans-serif;margin:20px;}table{border-collapse:collapse;width:100%;}th,td{border:1px solid #ccc;padding:5px;}</style></head>"
        f"<body><h1>PhytoQ Central Experiment Dashboard ({season_id})</h1>"
        f"<h2>Overview</h2><pre>{json.dumps(overview, indent=2)}</pre>"
        f"<h2>Alerts ({len(alerts)})</h2><pre>{json.dumps(alerts, indent=2)}</pre>"
        f"<h2>Plot View</h2>{df_plots.to_html(index=False) if len(df_plots) else '<p>No plots</p>'}"
        f"<h2>Sensor Health</h2>{sensor_health.to_html(index=False) if len(sensor_health) else '<p>No sensors</p>'}"
        "</body></html>"
    )
    (out_dir / "central_dashboard.html").write_text(html, encoding="utf-8")
    return {"overview": overview, "alerts": alerts, "html": str(out_dir / "central_dashboard.html")}
