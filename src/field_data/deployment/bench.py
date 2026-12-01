"""Software test adapters for sensor bench validation across SDI-12, RS485, I2C, and analog mV.

These functions decode synthetic protocol frames into canonical PhytoQ measurement dicts
and do NOT constitute physical hardware verification.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List


def decode_sdi12_soil_frame(
    frame: str,
    sensor_id: str,
    deployment_id: str,
    plot_id: str,
    timestamp_utc: str,
    seq_no: int | None = None,
) -> List[Dict[str, Any]]:
    """Parse an SDI-12-style `addr+vwc+temp+ec` frame into canonical soil measurements."""
    parts = frame.strip().split("+")
    if len(parts) != 4:
        raise ValueError(f"Malformed SDI-12 soil frame: {frame!r}")
    vwc = float(parts[1])
    temp = float(parts[2])
    ec = float(parts[3])
    for name, val in (("soil_vwc", vwc), ("soil_temp", temp), ("soil_ec", ec)):
        if not math.isfinite(val):
            raise ValueError(f"Non-finite {name} in SDI-12 frame: {frame!r}")
    return [
        {"sensor_id": sensor_id, "deployment_id": deployment_id, "plot_id": plot_id, "timestamp_utc": timestamp_utc, "variable_name": "soil_vwc", "raw_value": vwc, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "seq_no": seq_no, "provenance": "bench_sdi12"},
        {"sensor_id": sensor_id, "deployment_id": deployment_id, "plot_id": plot_id, "timestamp_utc": timestamp_utc, "variable_name": "soil_temp", "raw_value": temp, "raw_unit": "degC", "calibrated_unit": "degC", "seq_no": seq_no, "provenance": "bench_sdi12"},
        {"sensor_id": sensor_id, "deployment_id": deployment_id, "plot_id": plot_id, "timestamp_utc": timestamp_utc, "variable_name": "soil_ec", "raw_value": ec, "raw_unit": "dS/m", "calibrated_unit": "dS/m", "seq_no": seq_no, "provenance": "bench_sdi12"},
    ]


def decode_rs485_ph_register(
    reg_value: int,
    sensor_id: str,
    deployment_id: str,
    block_id: str,
    timestamp_utc: str,
    scale: float = 0.01,
) -> Dict[str, Any]:
    """Decode a 16-bit unsigned Modbus register (`pH * 100`) into canonical `soil_ph`."""
    if not (0 <= int(reg_value) <= 65535):
        raise ValueError(f"Modbus register out of uint16 range: {reg_value!r}")
    ph = float(reg_value) * scale
    return {
        "sensor_id": sensor_id, "deployment_id": deployment_id, "block_id": block_id,
        "timestamp_utc": timestamp_utc, "variable_name": "soil_ph",
        "raw_value": ph, "raw_unit": "pH", "calibrated_unit": "pH", "provenance": "bench_rs485",
    }


def decode_analog_lwd_mv(
    mv: float,
    sensor_id: str,
    deployment_id: str,
    plot_id: str,
    timestamp_utc: str,
    dry_mv: float = 250.0,
    wet_mv: float = 750.0,
) -> Dict[str, Any]:
    """Convert analog mV dielectric leaf-wetness output to clamped [0, 100] pct."""
    f_mv = float(mv)
    if not math.isfinite(f_mv):
        raise ValueError(f"Non-finite analog mV reading: {mv!r}")
    pct = max(0.0, min(100.0, 100.0 * (f_mv - dry_mv) / max(1e-6, wet_mv - dry_mv)))
    return {
        "sensor_id": sensor_id, "deployment_id": deployment_id, "plot_id": plot_id,
        "timestamp_utc": timestamp_utc, "variable_name": "leaf_wetness",
        "raw_value": f_mv, "raw_unit": "mV", "calibrated_value": pct, "calibrated_unit": "pct",
        "provenance": "bench_analog_lwd",
    }


def decode_i2c_canopy_frame(
    temp_c: float,
    rh_pct: float,
    sensor_id: str,
    deployment_id: str,
    plot_id: str,
    timestamp_utc: str,
) -> List[Dict[str, Any]]:
    """Package I2C canopy temperature & RH readings into canonical records."""
    t_v, rh_v = float(temp_c), float(rh_pct)
    if not (math.isfinite(t_v) and math.isfinite(rh_v)):
        raise ValueError("Non-finite I2C canopy reading")
    return [
        {"sensor_id": sensor_id, "deployment_id": deployment_id, "plot_id": plot_id, "timestamp_utc": timestamp_utc, "variable_name": "canopy_temp", "raw_value": t_v, "raw_unit": "degC", "calibrated_unit": "degC", "provenance": "bench_i2c"},
        {"sensor_id": sensor_id, "deployment_id": deployment_id, "plot_id": plot_id, "timestamp_utc": timestamp_utc, "variable_name": "canopy_rh", "raw_value": rh_v, "raw_unit": "pct", "calibrated_unit": "pct", "provenance": "bench_i2c"},
    ]
