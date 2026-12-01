"""Stage 9: Cross-modal data quality engine and issue resolution lifecycle."""

from __future__ import annotations

import json
import uuid
from typing import Any, Dict, List

import pandas as pd

from src.field_data.schema import CANONICAL_UNITS
from src.field_data.storage.store import FieldDataStore, utc_now_iso

CROSS_QC_DDL = """
CREATE TABLE IF NOT EXISTS qc_resolution (
    issue_id TEXT PRIMARY KEY,
    entity_id TEXT NOT NULL,
    severity TEXT NOT NULL,
    modality TEXT NOT NULL,
    detected_at_utc TEXT NOT NULL,
    explanation TEXT NOT NULL,
    source_ref TEXT NOT NULL,
    resolution_status TEXT NOT NULL DEFAULT 'OPEN',
    resolution_history_json TEXT NOT NULL
);
"""


def ensure_cross_qc_tables(store: FieldDataStore) -> None:
    with store.connect() as conn:
        conn.executescript(CROSS_QC_DDL)


def run_cross_modal_qc(store: FieldDataStore, season_id: str) -> List[Dict[str, Any]]:
    """Run non-destructive cross-modal consistency checks and log tracked QC issues."""
    ensure_cross_qc_tables(store)
    issues: List[Dict[str, Any]] = []
    now = utc_now_iso()

    def _add(entity_id: str, severity: str, modality: str, explanation: str, source_ref: str) -> None:
        issues.append({
            "issue_id": f"XQC_{uuid.uuid4().hex[:10]}",
            "entity_id": entity_id,
            "severity": severity,
            "modality": modality,
            "detected_at_utc": now,
            "explanation": explanation,
            "source_ref": source_ref,
            "resolution_status": "OPEN",
            "resolution_history": [{"status": "OPEN", "at_utc": now}],
        })

    with store.connect() as conn:
        imgs = pd.read_sql_query("SELECT image_id, plot_id, plant_id, leaf_id, capture_timestamp_utc FROM image", conn)
        meas = pd.read_sql_query("SELECT measurement_id, sensor_id, deployment_id, plot_id, timestamp_utc, variable_name, calibrated_unit, qc_flag FROM sensor_measurement", conn)
        wx = pd.read_sql_query("SELECT weather_obs_id, station_id, timestamp_utc, variable_name, unit FROM weather_observation", conn)
        bio = pd.read_sql_query("SELECT sample_id, plot_id, plant_id, leaf_id FROM biological_sample", conn)
        qpcr = pd.read_sql_query("SELECT assay_record_id, sample_id, assay_quality_flag FROM qpcr_assay", conn)
        deps = pd.read_sql_query("SELECT deployment_id, sensor_id, plot_id FROM sensor_deployment", conn)

    # 1. Image vs sensor timestamp coverage check
    for _, im in imgs.iterrows():
        pid = im["plot_id"]
        if len(meas[meas["plot_id"] == pid]) == 0:
            _add(im["image_id"], "WARNING", "cross_modal_rgb_iot", f"Plot {pid} has RGB image {im['image_id']} but 0 IoT measurements", "image/sensor_measurement")

    # 2. Sensor deployment plot consistency
    dep_plot = dict(zip(deps["deployment_id"], deps["plot_id"]))
    for _, m in meas.iterrows():
        if m["deployment_id"] in dep_plot and dep_plot[m["deployment_id"]] is not None and m["plot_id"] != dep_plot[m["deployment_id"]]:
            _add(m["measurement_id"], "ERROR", "iot", f"Measurement plot {m['plot_id']} mismatches deployment plot {dep_plot[m['deployment_id']]}", "sensor_deployment")
        if m["variable_name"] in CANONICAL_UNITS and m["calibrated_unit"] not in CANONICAL_UNITS[m["variable_name"]]:
            _add(m["measurement_id"], "ERROR", "iot", f"Unit {m['calibrated_unit']} invalid for {m['variable_name']}", "CANONICAL_UNITS")

    # 3. Weather unit consistency
    for _, w in wx.iterrows():
        if w["variable_name"] in CANONICAL_UNITS and w["unit"] not in CANONICAL_UNITS[w["variable_name"]]:
            _add(w["weather_obs_id"], "ERROR", "weather", f"Weather unit {w['unit']} invalid for {w['variable_name']}", "CANONICAL_UNITS")

    # 4. qPCR assay quality flags
    for _, q in qpcr[qpcr["assay_quality_flag"] != "OK"].iterrows():
        _add(q["assay_record_id"], "ERROR", "biology_qpcr", f"qPCR quality flag: {q['assay_quality_flag']}", "qpcr_assay")

    # 5. Biological sample missing qPCR
    assayed_samples = set(qpcr["sample_id"])
    for _, b in bio.iterrows():
        if b["sample_id"] not in assayed_samples:
            _add(b["sample_id"], "INFO", "biology", f"Sample {b['sample_id']} has no qPCR assay records yet", "biological_sample")

    with store.connect() as conn:
        for iss in issues:
            conn.execute(
                """
                INSERT INTO qc_resolution (
                    issue_id, entity_id, severity, modality, detected_at_utc,
                    explanation, source_ref, resolution_status, resolution_history_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    iss["issue_id"], iss["entity_id"], iss["severity"], iss["modality"],
                    iss["detected_at_utc"], iss["explanation"], iss["source_ref"],
                    iss["resolution_status"], json.dumps(iss["resolution_history"]),
                ),
            )
    return issues


def resolve_qc_issue(store: FieldDataStore, issue_id: str, new_status: str, note: str, actor: str) -> None:
    """Update resolution status & append immutable audit entry in `resolution_history_json`."""
    ensure_cross_qc_tables(store)
    with store.connect() as conn:
        row = conn.execute("SELECT resolution_history_json FROM qc_resolution WHERE issue_id=?", (issue_id,)).fetchone()
        if row is None:
            raise KeyError(f"Unknown QC issue_id: {issue_id}")
        hist = json.loads(row["resolution_history_json"])
        hist.append({"status": new_status, "note": note, "actor": actor, "at_utc": utc_now_iso()})
        conn.execute("UPDATE qc_resolution SET resolution_status=?, resolution_history_json=? WHERE issue_id=?", (new_status, json.dumps(hist), issue_id))
