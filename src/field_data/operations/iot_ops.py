"""Stage 4: IoT sensor fleet monitoring, firmware/maintenance history, battery/signal & outages."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import pandas as pd

from src.field_data.storage.store import FieldDataStore, utc_now_iso
from src.field_data.temporal.sync import parse_utc

IOT_OPS_DDL = """
CREATE TABLE IF NOT EXISTS sensor_firmware (
    firmware_record_id TEXT PRIMARY KEY,
    sensor_id TEXT NOT NULL REFERENCES sensor(sensor_id),
    firmware_version TEXT NOT NULL,
    config_json TEXT NOT NULL,
    updated_at_utc TEXT NOT NULL,
    updated_by TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sensor_maintenance (
    maintenance_id TEXT PRIMARY KEY,
    sensor_id TEXT NOT NULL REFERENCES sensor(sensor_id),
    deployment_id TEXT REFERENCES sensor_deployment(deployment_id),
    action_type TEXT NOT NULL,
    performed_at_utc TEXT NOT NULL,
    performed_by TEXT NOT NULL,
    replacement_sensor_id TEXT,
    notes TEXT
);
"""


def ensure_iot_ops_tables(store: FieldDataStore) -> None:
    with store.connect() as conn:
        conn.executescript(IOT_OPS_DDL)


def register_sensor_firmware(
    store: FieldDataStore,
    sensor_id: str,
    firmware_version: str,
    config: Dict[str, Any],
    updated_by: str,
) -> str:
    import json
    ensure_iot_ops_tables(store)
    fid = f"FW_{uuid.uuid4().hex[:10]}"
    with store.connect() as conn:
        conn.execute(
            "INSERT INTO sensor_firmware (firmware_record_id, sensor_id, firmware_version, config_json, updated_at_utc, updated_by) VALUES (?, ?, ?, ?, ?, ?)",
            (fid, sensor_id, firmware_version, json.dumps(config), utc_now_iso(), updated_by),
        )
    return fid


def record_sensor_maintenance(
    store: FieldDataStore,
    sensor_id: str,
    action_type: str,
    performed_by: str,
    deployment_id: Optional[str] = None,
    replacement_sensor_id: Optional[str] = None,
    notes: str = "",
) -> str:
    ensure_iot_ops_tables(store)
    mid = f"MNT_{uuid.uuid4().hex[:10]}"
    with store.connect() as conn:
        conn.execute(
            "INSERT INTO sensor_maintenance (maintenance_id, sensor_id, deployment_id, action_type, performed_at_utc, performed_by, replacement_sensor_id, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (mid, sensor_id, deployment_id, action_type, utc_now_iso(), performed_by, replacement_sensor_id, notes),
        )
    return mid


def get_sensor_health_summary(
    store: FieldDataStore,
    outage_threshold_minutes: int = 120,
    now_utc: Optional[datetime] = None,
) -> pd.DataFrame:
    """Compute per-deployment heartbeat, last-seen, RSSI/SNR, outage status & flagged counts."""
    ref_now = now_utc or datetime.now(timezone.utc)
    with store.connect() as conn:
        deps = pd.read_sql_query("SELECT deployment_id, sensor_id, plot_id, block_id, active FROM sensor_deployment", conn)
        meas = pd.read_sql_query(
            "SELECT deployment_id, timestamp_utc, rssi_dbm, snr_db, qc_flag, observation_state FROM sensor_measurement",
            conn,
        )
    rows: List[Dict[str, Any]] = []
    for _, d in deps.iterrows():
        did = d["deployment_id"]
        sub = meas[meas["deployment_id"] == did]
        if len(sub) == 0:
            rows.append({
                "deployment_id": did, "sensor_id": d["sensor_id"], "plot_id": d["plot_id"],
                "n_obs": 0, "last_seen_utc": None, "age_minutes": None,
                "mean_rssi_dbm": None, "mean_snr_db": None, "n_flagged": 0,
                "heartbeat_status": "NO_DATA_OUTAGE",
            })
            continue
        last_ts = str(sub["timestamp_utc"].max())
        age_min = (ref_now - parse_utc(last_ts)).total_seconds() / 60.0
        n_flag = int((sub["qc_flag"] != "OK").sum())
        status = "OUTAGE" if age_min > outage_threshold_minutes else ("DEGRADED_QC" if n_flag > 0 else "HEALTHY")
        rows.append({
            "deployment_id": did,
            "sensor_id": d["sensor_id"],
            "plot_id": d["plot_id"],
            "n_obs": int(len(sub)),
            "last_seen_utc": last_ts,
            "age_minutes": round(age_min, 1),
            "mean_rssi_dbm": round(float(sub["rssi_dbm"].dropna().mean()), 1) if sub["rssi_dbm"].notna().any() else None,
            "mean_snr_db": round(float(sub["snr_db"].dropna().mean()), 1) if sub["snr_db"].notna().any() else None,
            "n_flagged": n_flag,
            "heartbeat_status": status,
        })
    return pd.DataFrame(rows)
