"""Configurable sensor calibration engine with validity intervals, uncertainty, and provenance."""

from __future__ import annotations

import math
from typing import Any, Dict, Optional

from src.field_data.schema import CANONICAL_UNITS, validate_non_empty_id, validate_utc_timestamp
from src.field_data.storage.store import FieldDataStore
from src.field_data.temporal.sync import parse_utc


def register_calibration(
    store: FieldDataStore,
    calibration_id: str,
    sensor_id: str,
    calibration_version: str,
    variable_name: str,
    offset_val: float,
    slope_val: float,
    uncertainty: Optional[float],
    reference_instrument: str,
    calibrated_at_utc: str,
    valid_from_utc: str,
    valid_to_utc: str,
    notes: str = "",
) -> None:
    """Register a versioned linear calibration record with explicit reference & optional uncertainty."""
    cal_id = validate_non_empty_id(calibration_id, "calibration_id")
    sid = validate_non_empty_id(sensor_id, "sensor_id")
    ver = validate_non_empty_id(calibration_version, "calibration_version")
    var = validate_non_empty_id(variable_name, "variable_name")
    ref = validate_non_empty_id(reference_instrument, "reference_instrument")

    off = float(offset_val)
    slp = float(slope_val)
    if not (math.isfinite(off) and math.isfinite(slp)):
        raise ValueError("Calibration offset_val and slope_val must be finite.")

    unc_val: Optional[float] = None
    if uncertainty is not None:
        unc_val = float(uncertainty)
        if not math.isfinite(unc_val) or unc_val < 0.0:
            raise ValueError(f"Calibration uncertainty must be finite and >= 0, got {uncertainty!r}")

    store.register_entity(
        "calibration_record",
        {
            "calibration_id": cal_id,
            "sensor_id": sid,
            "calibration_version": ver,
            "variable_name": var,
            "offset_val": off,
            "slope_val": slp,
            "uncertainty": unc_val,
            "reference_instrument": ref,
            "calibrated_at_utc": validate_utc_timestamp(calibrated_at_utc),
            "valid_from_utc": validate_utc_timestamp(valid_from_utc),
            "valid_to_utc": validate_utc_timestamp(valid_to_utc),
            "notes": notes,
        },
        ignore_dup=True,
    )


def apply_calibration(
    store: FieldDataStore,
    sensor_id: str,
    variable_name: str,
    raw_value: float,
    timestamp_utc: str,
    raw_unit: Optional[str] = None,
    calibrated_unit: Optional[str] = None,
    raw_uncertainty: Optional[float] = None,
) -> Dict[str, Any]:
    """Apply active calibration record (`raw * slope + offset`), preserving uncertainty & provenance.

    Never invents unknown uncertainty: if `uncertainty` in `calibration_record` is NULL/None,
    `uncertainty` and `propagated_uncertainty` remain `None`.
    """
    r_val = float(raw_value)
    if not math.isfinite(r_val):
        raise ValueError(f"Non-finite raw_value for calibration: {raw_value!r}")

    default_unit = sorted(CANONICAL_UNITS[variable_name])[0] if variable_name in CANONICAL_UNITS else "unknown"
    r_unit = raw_unit or default_unit
    c_unit = calibrated_unit or default_unit
    ts_dt = parse_utc(timestamp_utc)

    with store.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM calibration_record WHERE sensor_id=? AND variable_name=? ORDER BY calibrated_at_utc DESC",
            (sensor_id, variable_name),
        ).fetchall()

    if not rows:
        return {
            "raw_value": r_val,
            "calibrated_value": r_val,
            "raw_unit": r_unit,
            "calibrated_unit": c_unit,
            "calibration_id": None,
            "calibration_version": "NONE",
            "calibration_valid": False,
            "valid_from_utc": None,
            "valid_to_utc": None,
            "uncertainty": None,
            "propagated_uncertainty": None,
            "reference_instrument": None,
            "qc_flag": "NO_CALIBRATION_RECORD",
            "observation_state": "OBSERVED",
            "provenance": "uncalibrated_raw",
        }

    selected = rows[0]
    is_valid = False
    for r in rows:
        vf = parse_utc(r["valid_from_utc"])
        vt = parse_utc(r["valid_to_utc"])
        if vf <= ts_dt <= vt:
            selected = r
            is_valid = True
            break

    slope = float(selected["slope_val"])
    offset = float(selected["offset_val"])
    cal_v = r_val * slope + offset

    rec_unc = None if selected["uncertainty"] is None else float(selected["uncertainty"])
    if rec_unc is None:
        prop_unc = None
    elif raw_uncertainty is not None:
        r_unc = float(raw_uncertainty)
        prop_unc = math.sqrt((abs(slope) * r_unc) ** 2 + rec_unc ** 2)
    else:
        prop_unc = rec_unc

    return {
        "raw_value": r_val,
        "calibrated_value": cal_v,
        "raw_unit": r_unit,
        "calibrated_unit": c_unit,
        "calibration_id": selected["calibration_id"],
        "calibration_version": selected["calibration_version"],
        "calibration_valid": is_valid,
        "valid_from_utc": selected["valid_from_utc"],
        "valid_to_utc": selected["valid_to_utc"],
        "uncertainty": rec_unc,
        "propagated_uncertainty": prop_unc,
        "reference_instrument": selected["reference_instrument"],
        "qc_flag": "OK" if is_valid else "EXPIRED_CALIBRATION",
        "observation_state": "CALIBRATED",
        "provenance": f"calibration:{selected['calibration_id']}@{selected['calibration_version']}",
    }
