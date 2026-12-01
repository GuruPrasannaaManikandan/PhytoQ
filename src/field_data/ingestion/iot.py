"""Configurable IoT sensor measurement & generic payload adapter (Dragino/SenseCAP/TEROS/PHYTOS/SDI-12)."""

from __future__ import annotations

import math
import uuid
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional

from src.field_data.schema import CANONICAL_UNITS, assert_required_keys, validate_non_empty_id, validate_utc_timestamp
from src.field_data.storage.store import FieldDataStore


@dataclass
class PayloadMappingRule:
    """Configurable decoding rule mapping a raw device payload key to canonical PhytoQ variable."""

    raw_key: str
    variable_name: str
    raw_unit: str
    calibrated_unit: str
    scale: float = 1.0
    offset: float = 0.0


class GenericPayloadAdapter:
    """Decodes heterogeneous IoT JSON payloads into canonical sensor measurement dicts."""

    def __init__(self, adapter_name: str, rules: List[PayloadMappingRule]) -> None:
        self.adapter_name = adapter_name
        self.rules = rules

    def decode(
        self,
        payload: Dict[str, Any],
        sensor_id: str,
        deployment_id: str,
        timestamp_utc: str,
        plot_id: Optional[str] = None,
        block_id: Optional[str] = None,
        provenance: str = "iot_gateway",
    ) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        seq_no = payload.get("seq_no")
        rssi = payload.get("rssi_dbm")
        snr = payload.get("snr_db")
        for r in self.rules:
            if r.raw_key not in payload:
                continue
            raw_v = float(payload[r.raw_key])
            out.append({
                "sensor_id": sensor_id,
                "deployment_id": deployment_id,
                "plot_id": plot_id,
                "block_id": block_id,
                "timestamp_utc": timestamp_utc,
                "variable_name": r.variable_name,
                "raw_value": raw_v,
                "raw_unit": r.raw_unit,
                "calibrated_value": raw_v * r.scale + r.offset,
                "calibrated_unit": r.calibrated_unit,
                "calibration_version": payload.get("calibration_version", "UNSPECIFIED"),
                "seq_no": seq_no,
                "rssi_dbm": rssi,
                "snr_db": snr,
                "observation_state": "CALIBRATED" if (r.scale != 1.0 or r.offset != 0.0) else "OBSERVED",
                "qc_flag": "OK",
                "provenance": f"{self.adapter_name}:{provenance}",
            })
        return out


def ingest_iot_measurements(
    store: FieldDataStore,
    records: Iterable[Dict[str, Any]],
    source_label: str = "iot_stream",
) -> Dict[str, Any]:
    """Validate and idempotently ingest canonical IoT measurements into SQLite."""
    ing_id = f"ING_IOT_{uuid.uuid4().hex[:12]}"
    store.start_ingestion(ing_id, "iot_adapter", source_label)

    inserted = 0
    skipped_dup = 0
    rejected = 0

    for rec in records:
        try:
            assert_required_keys(rec, ("sensor_id", "deployment_id", "timestamp_utc", "variable_name", "raw_unit", "calibrated_unit", "provenance"), "IoT measurement")
            sensor_id = validate_non_empty_id(rec["sensor_id"], "sensor_id")
            dep_id = validate_non_empty_id(rec["deployment_id"], "deployment_id")
            ts_utc = validate_utc_timestamp(rec["timestamp_utc"])
            var_name = validate_non_empty_id(rec["variable_name"], "variable_name")
            raw_unit = validate_non_empty_id(rec["raw_unit"], "raw_unit")
            cal_unit = validate_non_empty_id(rec["calibrated_unit"], "calibrated_unit")

            if var_name in CANONICAL_UNITS and cal_unit not in CANONICAL_UNITS[var_name]:
                raise ValueError(f"Unit mismatch for {var_name}: '{cal_unit}' not in {sorted(CANONICAL_UNITS[var_name])}")

            if not rec.get("plot_id") and not rec.get("block_id"):
                raise ValueError("IoT measurement must specify plot_id or block_id explicitly.")

            m_id = rec.get("measurement_id") or f"M_{uuid.uuid4().hex[:14]}"
            if rec.get("raw_value") is None:
                raw_val = None
            else:
                raw_val = float(rec["raw_value"])
                if not math.isfinite(raw_val):
                    raise ValueError(f"Non-finite raw_value: {rec.get('raw_value')!r}")

            if rec.get("calibrated_value") is None:
                cal_val = raw_val
            else:
                cal_val = float(rec["calibrated_value"])
                if not math.isfinite(cal_val):
                    raise ValueError(f"Non-finite calibrated_value: {rec.get('calibrated_value')!r}")

            obs_state = rec.get("observation_state", "OBSERVED" if cal_val is not None else "MISSING")
            if cal_val is None and obs_state == "OBSERVED":
                obs_state = "MISSING"

            with store.connect() as conn:
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO sensor_measurement (
                        measurement_id, sensor_id, deployment_id, plot_id, block_id,
                        timestamp_utc, variable_name, raw_value, raw_unit,
                        calibrated_value, calibrated_unit, calibration_version,
                        seq_no, rssi_dbm, snr_db, observation_state, qc_flag, provenance, ingestion_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        m_id, sensor_id, dep_id, rec.get("plot_id"), rec.get("block_id"),
                        ts_utc, var_name, raw_val, raw_unit, cal_val, cal_unit,
                        rec.get("calibration_version", "RAW"), rec.get("seq_no"),
                        rec.get("rssi_dbm"), rec.get("snr_db"), obs_state,
                        rec.get("qc_flag", "OK"), str(rec["provenance"]), ing_id,
                    ),
                )
                if cur.rowcount > 0:
                    inserted += 1
                else:
                    skipped_dup += 1
        except Exception as exc:
            rejected += 1
            store.log_qc_event(
                f"QC_{uuid.uuid4().hex[:10]}", "sensor_measurement", str(rec.get("sensor_id", "UNKNOWN")),
                "iot_ingestion_validation", "ERROR", "INVALID_IOT_RECORD", repr(exc), ing_id,
            )

    store.complete_ingestion(ing_id, inserted, skipped_dup, rejected)
    return {"ingestion_id": ing_id, "inserted": inserted, "skipped_dup": skipped_dup, "rejected": rejected}
