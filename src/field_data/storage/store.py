"""Offline-first persistent SQLite + JSONL storage with idempotent upserts,
foreign-key enforcement, raw immutability logging, and interrupted-batch recovery.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from src.field_data.schema import SCHEMA_PATH, load_schema

DDL_SQL = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS research_project (
    project_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    pi_name TEXT,
    institution TEXT,
    created_at_utc TEXT NOT NULL,
    schema_version TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS season (
    season_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES research_project(project_id),
    year INTEGER NOT NULL,
    start_date_utc TEXT NOT NULL,
    end_date_utc TEXT,
    status TEXT NOT NULL DEFAULT 'PLANNED'
);

CREATE TABLE IF NOT EXISTS field (
    field_id TEXT PRIMARY KEY,
    season_id TEXT NOT NULL REFERENCES season(season_id),
    site_name TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    elevation_m REAL,
    timezone_iana TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS block (
    block_id TEXT PRIMARY KEY,
    field_id TEXT NOT NULL REFERENCES field(field_id),
    block_number INTEGER NOT NULL,
    soil_type TEXT
);

CREATE TABLE IF NOT EXISTS cultivar (
    cultivar_id TEXT PRIMARY KEY,
    cultivar_name TEXT NOT NULL,
    species TEXT NOT NULL DEFAULT 'Triticum aestivum',
    stb_resistance_rating TEXT
);

CREATE TABLE IF NOT EXISTS treatment (
    treatment_id TEXT PRIMARY KEY,
    treatment_code TEXT NOT NULL,
    description TEXT,
    inoculated INTEGER NOT NULL DEFAULT 0,
    fungicide_protected INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS plot (
    plot_id TEXT PRIMARY KEY,
    block_id TEXT NOT NULL REFERENCES block(block_id),
    cultivar_id TEXT NOT NULL REFERENCES cultivar(cultivar_id),
    treatment_id TEXT NOT NULL REFERENCES treatment(treatment_id),
    plot_number INTEGER NOT NULL,
    area_m2 REAL NOT NULL DEFAULT 9.0,
    sowing_date_utc TEXT
);

CREATE TABLE IF NOT EXISTS plant (
    plant_id TEXT PRIMARY KEY,
    plot_id TEXT NOT NULL REFERENCES plot(plot_id),
    plant_number INTEGER NOT NULL,
    tag_label TEXT
);

CREATE TABLE IF NOT EXISTS leaf (
    leaf_id TEXT PRIMARY KEY,
    plant_id TEXT NOT NULL REFERENCES plant(plant_id),
    leaf_position TEXT NOT NULL,
    tag_color TEXT,
    tagged_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS camera (
    camera_id TEXT PRIMARY KEY,
    model TEXT NOT NULL,
    sensor_mp REAL,
    lens TEXT,
    serial_number TEXT
);

CREATE TABLE IF NOT EXISTS data_ingestion_event (
    ingestion_id TEXT PRIMARY KEY,
    adapter_name TEXT NOT NULL,
    source_path TEXT NOT NULL,
    source_sha256 TEXT,
    started_at_utc TEXT NOT NULL,
    completed_at_utc TEXT,
    status TEXT NOT NULL,
    records_inserted INTEGER NOT NULL DEFAULT 0,
    records_skipped_dup INTEGER NOT NULL DEFAULT 0,
    records_rejected INTEGER NOT NULL DEFAULT 0,
    schema_version TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS image (
    image_id TEXT PRIMARY KEY,
    camera_id TEXT NOT NULL REFERENCES camera(camera_id),
    plot_id TEXT NOT NULL REFERENCES plot(plot_id),
    plant_id TEXT NOT NULL REFERENCES plant(plant_id),
    leaf_id TEXT NOT NULL REFERENCES leaf(leaf_id),
    capture_timestamp_utc TEXT NOT NULL,
    local_timezone TEXT NOT NULL,
    file_path TEXT NOT NULL,
    sha256 TEXT NOT NULL UNIQUE,
    width_px INTEGER NOT NULL,
    height_px INTEGER NOT NULL,
    file_format TEXT NOT NULL,
    colorchecker_ok INTEGER NOT NULL DEFAULT 0,
    sharpness_score REAL,
    metadata_json TEXT,
    qc_status TEXT NOT NULL DEFAULT 'OK',
    ingestion_id TEXT NOT NULL REFERENCES data_ingestion_event(ingestion_id)
);

CREATE TABLE IF NOT EXISTS sensor (
    sensor_id TEXT PRIMARY KEY,
    manufacturer TEXT NOT NULL,
    model TEXT NOT NULL,
    interface_type TEXT NOT NULL,
    measured_variables_json TEXT NOT NULL,
    serial_number TEXT
);

CREATE TABLE IF NOT EXISTS sensor_deployment (
    deployment_id TEXT PRIMARY KEY,
    sensor_id TEXT NOT NULL REFERENCES sensor(sensor_id),
    plot_id TEXT REFERENCES plot(plot_id),
    block_id TEXT REFERENCES block(block_id),
    install_depth_cm REAL,
    install_height_cm REAL,
    deployed_at_utc TEXT NOT NULL,
    removed_at_utc TEXT,
    active INTEGER NOT NULL DEFAULT 1,
    CHECK (plot_id IS NOT NULL OR block_id IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS calibration_record (
    calibration_id TEXT PRIMARY KEY,
    sensor_id TEXT NOT NULL REFERENCES sensor(sensor_id),
    calibration_version TEXT NOT NULL,
    variable_name TEXT NOT NULL,
    offset_val REAL NOT NULL DEFAULT 0.0,
    slope_val REAL NOT NULL DEFAULT 1.0,
    uncertainty REAL,
    reference_instrument TEXT,
    calibrated_at_utc TEXT NOT NULL,
    valid_from_utc TEXT NOT NULL,
    valid_to_utc TEXT NOT NULL,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS sensor_measurement (
    measurement_id TEXT PRIMARY KEY,
    sensor_id TEXT NOT NULL REFERENCES sensor(sensor_id),
    deployment_id TEXT NOT NULL REFERENCES sensor_deployment(deployment_id),
    plot_id TEXT REFERENCES plot(plot_id),
    block_id TEXT REFERENCES block(block_id),
    timestamp_utc TEXT NOT NULL,
    variable_name TEXT NOT NULL,
    raw_value REAL,
    raw_unit TEXT NOT NULL,
    calibrated_value REAL,
    calibrated_unit TEXT NOT NULL,
    calibration_version TEXT,
    seq_no INTEGER,
    rssi_dbm REAL,
    snr_db REAL,
    observation_state TEXT NOT NULL,
    qc_flag TEXT NOT NULL DEFAULT 'OK',
    provenance TEXT NOT NULL,
    ingestion_id TEXT NOT NULL REFERENCES data_ingestion_event(ingestion_id),
    UNIQUE(sensor_id, deployment_id, timestamp_utc, variable_name)
);

CREATE TABLE IF NOT EXISTS weather_station (
    station_id TEXT PRIMARY KEY,
    field_id TEXT NOT NULL REFERENCES field(field_id),
    station_name TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    elevation_m REAL,
    timezone_iana TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS weather_observation (
    weather_obs_id TEXT PRIMARY KEY,
    station_id TEXT NOT NULL REFERENCES weather_station(station_id),
    timestamp_utc TEXT NOT NULL,
    variable_name TEXT NOT NULL,
    value REAL,
    unit TEXT NOT NULL,
    observation_state TEXT NOT NULL,
    qc_flag TEXT NOT NULL DEFAULT 'OK',
    provenance TEXT NOT NULL,
    ingestion_id TEXT NOT NULL REFERENCES data_ingestion_event(ingestion_id),
    UNIQUE(station_id, timestamp_utc, variable_name)
);

CREATE TABLE IF NOT EXISTS biological_sample (
    sample_id TEXT PRIMARY KEY,
    plot_id TEXT NOT NULL REFERENCES plot(plot_id),
    plant_id TEXT REFERENCES plant(plant_id),
    leaf_id TEXT REFERENCES leaf(leaf_id),
    sampling_timestamp_utc TEXT NOT NULL,
    sampling_location TEXT NOT NULL,
    surface_sterilized INTEGER NOT NULL DEFAULT 0,
    dpi INTEGER,
    collector_id TEXT
);

CREATE TABLE IF NOT EXISTS qpcr_assay (
    assay_record_id TEXT PRIMARY KEY,
    sample_id TEXT NOT NULL REFERENCES biological_sample(sample_id),
    assay_id TEXT NOT NULL,
    technical_replicate_id TEXT NOT NULL,
    target_pathogen TEXT NOT NULL,
    ct_value REAL,
    internal_ctrl_ct REAL,
    ntc_passed INTEGER NOT NULL,
    positive_ctrl_passed INTEGER NOT NULL,
    detection_status TEXT NOT NULL,
    assay_quality_flag TEXT NOT NULL DEFAULT 'OK',
    lab_metadata_json TEXT,
    ingestion_id TEXT NOT NULL REFERENCES data_ingestion_event(ingestion_id),
    UNIQUE(sample_id, assay_id, technical_replicate_id)
);

CREATE TABLE IF NOT EXISTS data_quality_event (
    qc_event_id TEXT PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    check_name TEXT NOT NULL,
    severity TEXT NOT NULL,
    flag_code TEXT NOT NULL,
    details TEXT,
    detected_at_utc TEXT NOT NULL,
    ingestion_id TEXT REFERENCES data_ingestion_event(ingestion_id)
);
"""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


class FieldDataStore:
    """Offline-first SQLite + JSONL audit log store for PhytoQ field experiments."""

    def __init__(self, root_dir: Path) -> None:
        self.root_dir = Path(root_dir)
        self.root_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.root_dir / "phytoq_field.sqlite"
        self.log_path = self.root_dir / "ingestion_audit.jsonl"
        self.schema = load_schema(SCHEMA_PATH)
        self._init_db()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self.connect() as conn:
            conn.executescript(DDL_SQL)

    def _append_log(self, event: Dict[str, Any]) -> None:
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event) + "\n")

    def start_ingestion(self, ingestion_id: str, adapter_name: str, source_path: str, source_sha256: str | None = None) -> None:
        now = utc_now_iso()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO data_ingestion_event
                (ingestion_id, adapter_name, source_path, source_sha256, started_at_utc, status, schema_version)
                VALUES (?, ?, ?, ?, ?, 'IN_PROGRESS', ?)
                """,
                (ingestion_id, adapter_name, source_path, source_sha256, now, self.schema["schema_version"]),
            )
        self._append_log({"event": "INGESTION_START", "ingestion_id": ingestion_id, "adapter": adapter_name, "at_utc": now})

    def complete_ingestion(self, ingestion_id: str, inserted: int, skipped_dup: int, rejected: int, status: str = "COMPLETED") -> None:
        now = utc_now_iso()
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE data_ingestion_event
                SET completed_at_utc=?, status=?, records_inserted=?, records_skipped_dup=?, records_rejected=?
                WHERE ingestion_id=?
                """,
                (now, status, inserted, skipped_dup, rejected, ingestion_id),
            )
        self._append_log({
            "event": "INGESTION_END",
            "ingestion_id": ingestion_id,
            "status": status,
            "inserted": inserted,
            "skipped_dup": skipped_dup,
            "rejected": rejected,
            "at_utc": now,
        })

    def recover_interrupted_ingestions(self) -> int:
        """Mark any crashed/interrupted IN_PROGRESS batches as INTERRUPTED for safe retry."""
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE data_ingestion_event SET status='INTERRUPTED', completed_at_utc=? WHERE status='IN_PROGRESS'",
                (utc_now_iso(),),
            )
            return cur.rowcount

    def register_entity(self, table: str, record: Dict[str, Any], ignore_dup: bool = False) -> bool:
        entities = self.schema.get("entities", {})
        if table not in entities:
            raise ValueError(f"Unknown schema entity table: {table!r}")
        allowed_cols = set(entities[table]["columns"])
        cols = list(record.keys())
        if not cols:
            raise ValueError(f"Empty record for table {table!r}")
        bad_cols = [c for c in cols if c not in allowed_cols]
        if bad_cols:
            raise ValueError(f"Disallowed column(s) {bad_cols} for table {table!r}")
        placeholders = ",".join("?" for _ in cols)
        verb = "INSERT OR IGNORE" if ignore_dup else "INSERT"
        sql = f"{verb} INTO {table} ({','.join(cols)}) VALUES ({placeholders})"
        with self.connect() as conn:
            cur = conn.execute(sql, [record[c] for c in cols])
            return cur.rowcount > 0

    def log_qc_event(
        self,
        qc_event_id: str,
        entity_type: str,
        entity_id: str,
        check_name: str,
        severity: str,
        flag_code: str,
        details: str,
        ingestion_id: Optional[str] = None,
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO data_quality_event
                (qc_event_id, entity_type, entity_id, check_name, severity, flag_code, details, detected_at_utc, ingestion_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (qc_event_id, entity_type, entity_id, check_name, severity, flag_code, details, utc_now_iso(), ingestion_id),
            )

    def export_manifest(self, out_path: Path) -> Dict[str, Any]:
        out_path = Path(out_path)
        tables = list(self.schema["entities"].keys())
        counts: Dict[str, int] = {}
        with self.connect() as conn:
            for t in tables:
                counts[t] = int(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
        manifest = {
            "schema_version": self.schema["schema_version"],
            "exported_at_utc": utc_now_iso(),
            "db_path": str(self.db_path),
            "db_sha256": sha256_file(self.db_path),
            "table_counts": counts,
        }
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest
