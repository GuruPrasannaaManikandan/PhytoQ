"""Non-destructive sensor quality control engine.

Never deletes suspicious raw readings; attaches QC flags and logs `data_quality_event` records.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Dict, List, Tuple

from src.field_data.calibration.calibrator import apply_calibration
from src.field_data.schema import CANONICAL_UNITS
from src.field_data.storage.store import FieldDataStore
from src.field_data.temporal.sync import parse_utc

PHYSICAL_BOUNDS: Dict[str, Tuple[float, float]] = {
    "soil_vwc": (0.0, 1.0),
    "soil_temp": (-35.0, 60.0),
    "soil_ec": (0.0, 25.0),
    "soil_ph": (2.5, 10.5),
    "leaf_wetness": (0.0, 100.0),
    "canopy_temp": (-35.0, 60.0),
    "canopy_rh": (0.0, 100.0),
    "air_temp": (-40.0, 60.0),
    "air_rh": (0.0, 100.0),
    "precip": (0.0, 250.0),
}

MAX_STEP_JUMP: Dict[str, float] = {
    "soil_vwc": 0.25,
    "soil_temp": 8.0,
    "soil_ec": 3.0,
    "soil_ph": 1.5,
    "canopy_temp": 12.0,
    "canopy_rh": 45.0,
}


def run_sensor_qc(
    store: FieldDataStore,
    max_gap_minutes: int = 60,
    stuck_run_len: int = 6,
    now_utc: datetime | None = None,
) -> Dict[str, int]:
    """Run all 9 sensor QC checks across `sensor_measurement`, preserving raw data."""
    ref_now = now_utc or datetime.now(timezone.utc)
    summary = {
        "out_of_range": 0,
        "abrupt_jump": 0,
        "stuck_sensor": 0,
        "repeated_seq": 0,
        "clock_inconsistency": 0,
        "missing_interval": 0,
        "unit_mismatch": 0,
        "expired_calibration": 0,
        "cross_sensor_discrepancy": 0,
    }

    with store.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM sensor_measurement ORDER BY sensor_id, deployment_id, variable_name, timestamp_utc"
        ).fetchall()

        # Optional weather lookup for cross-sensor temperature check
        wx_temp = {
            r["timestamp_utc"]: float(r["value"])
            for r in conn.execute("SELECT timestamp_utc, value FROM weather_observation WHERE variable_name='air_temp' AND value IS NOT NULL").fetchall()
        }

        groups: Dict[Tuple[str, str, str], List] = {}
        for r in rows:
            groups.setdefault((r["sensor_id"], r["deployment_id"], r["variable_name"]), []).append(r)

        qc_events: List[Tuple[str, str, str, str, str, str, str]] = []

        def _flag(meas_id: str, ent_id: str, check: str, sev: str, code: str, details: str) -> None:
            conn.execute("UPDATE sensor_measurement SET qc_flag=? WHERE measurement_id=?", (code, meas_id))
            qc_events.append((f"QC_{uuid.uuid4().hex[:10]}", "sensor_measurement", ent_id, check, sev, code, details))

        for (sid, dep_id, var), grp in groups.items():
            prev_val = None
            prev_dt = None
            seen_seq = set()
            stuck_count = 1

            for idx, r in enumerate(grp):
                mid = r["measurement_id"]
                val = r["calibrated_value"]
                ts_dt = parse_utc(r["timestamp_utc"])

                # 1. Unit mismatch
                if var in CANONICAL_UNITS and r["calibrated_unit"] not in CANONICAL_UNITS[var]:
                    summary["unit_mismatch"] += 1
                    _flag(mid, sid, "unit_check", "ERROR", "UNIT_MISMATCH", f"Unit {r['calibrated_unit']} invalid for {var}")

                # 2. Clock inconsistency (future timestamp beyond 5-min tolerance)
                if (ts_dt - ref_now).total_seconds() > 300:
                    summary["clock_inconsistency"] += 1
                    _flag(mid, sid, "clock_check", "WARNING", "FUTURE_TIMESTAMP", f"{r['timestamp_utc']} > now")

                # 3. Repeated seq_no
                if r["seq_no"] is not None:
                    if r["seq_no"] in seen_seq:
                        summary["repeated_seq"] += 1
                        _flag(mid, sid, "seq_check", "WARNING", "REPEATED_PACKET_SEQ", f"Duplicate seq_no={r['seq_no']}")
                    seen_seq.add(r["seq_no"])

                # 4. Expired calibration check (if calibration records exist for this sensor+var)
                cal_chk = apply_calibration(store, sid, var, float(r["raw_value"]) if r["raw_value"] is not None else 0.0, r["timestamp_utc"])
                if cal_chk["qc_flag"] == "EXPIRED_CALIBRATION":
                    summary["expired_calibration"] += 1
                    _flag(mid, sid, "calibration_expiry", "WARNING", "EXPIRED_CALIBRATION", f"Timestamp {r['timestamp_utc']} outside valid window")

                if val is not None:
                    fval = float(val)
                    # 5. Out-of-range
                    if var in PHYSICAL_BOUNDS:
                        lo, hi = PHYSICAL_BOUNDS[var]
                        if fval < lo or fval > hi:
                            summary["out_of_range"] += 1
                            _flag(mid, sid, "range_check", "ERROR", "OUT_OF_RANGE", f"{var}={fval} outside [{lo}, {hi}]")

                    # 6. Abrupt jump & Stuck sensor
                    if prev_val is not None:
                        if var in MAX_STEP_JUMP and abs(fval - prev_val) > MAX_STEP_JUMP[var]:
                            summary["abrupt_jump"] += 1
                            _flag(mid, sid, "jump_check", "WARNING", "ABRUPT_JUMP", f"Delta={abs(fval-prev_val):.3f}")
                        if abs(fval - prev_val) < 1e-9:
                            stuck_count += 1
                            if stuck_count >= stuck_run_len:
                                summary["stuck_sensor"] += 1
                                _flag(mid, sid, "stuck_check", "WARNING", "STUCK_SENSOR", f"{stuck_count} identical readings={fval}")
                        else:
                            stuck_count = 1

                    # 7. Cross-sensor discrepancy (canopy_temp vs station air_temp)
                    if var == "canopy_temp" and r["timestamp_utc"] in wx_temp:
                        if abs(fval - wx_temp[r["timestamp_utc"]]) > 15.0:
                            summary["cross_sensor_discrepancy"] += 1
                            _flag(mid, sid, "cross_sensor", "WARNING", "CROSS_SENSOR_TEMP_DIFF", f"Canopy={fval} vs Station={wx_temp[r['timestamp_utc']]}")

                    prev_val = fval

                # 8. Missing interval
                if prev_dt is not None:
                    gap_min = (ts_dt - prev_dt).total_seconds() / 60.0
                    if gap_min > max_gap_minutes:
                        summary["missing_interval"] += 1
                        qc_events.append((
                            f"QC_{uuid.uuid4().hex[:10]}", "sensor_deployment", dep_id,
                            "gap_check", "WARNING", "MISSING_INTERVAL", f"Gap {gap_min:.1f} min > {max_gap_minutes}",
                        ))
                prev_dt = ts_dt

    for ev in qc_events:
        store.log_qc_event(*ev)

    return summary
