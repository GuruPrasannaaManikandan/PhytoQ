"""Canonical experimental data model loader, validator, and identifier utilities."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, Set

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "config" / "phase11" / "field_data_schema.json"

UTC_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$")

CANONICAL_UNITS: Dict[str, Set[str]] = {
    "soil_vwc": {"m3/m3", "pct"},
    "soil_temp": {"degC"},
    "soil_ec": {"dS/m", "mS/cm"},
    "soil_ph": {"pH"},
    "leaf_wetness": {"pct", "counts", "bool"},
    "canopy_temp": {"degC"},
    "canopy_rh": {"pct"},
    "air_temp": {"degC"},
    "air_rh": {"pct"},
    "precip": {"mm"},
    "solar_rad": {"W/m2"},
    "wind_speed": {"m/s"},
    "pressure": {"hPa"},
}


def load_schema(path: Path = SCHEMA_PATH) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_utc_timestamp(ts: str) -> str:
    if not isinstance(ts, str) or not UTC_ISO_RE.match(ts.strip()):
        raise ValueError(f"Timestamp must be ISO-8601 UTC ending in 'Z', got: {ts!r}")
    return ts.strip()


def validate_non_empty_id(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing or invalid identifier for '{field_name}': {value!r}")
    return value.strip()


def assert_required_keys(record: Dict[str, Any], required: Iterable[str], context: str) -> None:
    missing = [k for k in required if k not in record or record[k] is None or str(record[k]).strip() == ""]
    if missing:
        raise ValueError(f"Missing required metadata fields in {context}: {missing}")
