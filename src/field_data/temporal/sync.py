"""DST-safe timezone conversion, drift correction, grid alignment, and strict causal cutoffs."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Sequence
from zoneinfo import ZoneInfo

OBSERVATION_STATES = {"OBSERVED", "CALIBRATED", "INTERPOLATED", "MISSING", "INVALID"}


def parse_utc(ts_utc: str) -> datetime:
    if not ts_utc.endswith("Z"):
        raise ValueError(f"Expected UTC timestamp ending with 'Z', got {ts_utc!r}")
    return datetime.fromisoformat(ts_utc.replace("Z", "+00:00")).astimezone(timezone.utc)


def format_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def to_utc_iso(local_ts: str, tz_iana: str, fold: int = 0) -> str:
    """Convert local timestamp string to canonical UTC ISO-8601 'Z', handling DST via `fold`."""
    dt = datetime.fromisoformat(local_ts)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo(tz_iana), fold=fold)
    return format_utc(dt)


def utc_to_local_display(ts_utc: str, tz_iana: str) -> str:
    return parse_utc(ts_utc).astimezone(ZoneInfo(tz_iana)).isoformat()


def apply_clock_drift_correction(ts_utc: str, drift_seconds: float) -> str:
    """Subtract positive clock drift (device ahead of UTC) while retaining UTC format."""
    dt = parse_utc(ts_utc) - timedelta(seconds=float(drift_seconds))
    return format_utc(dt)


def assert_causal_cutoff(timestamps_utc: Sequence[str], t0_utc: str, allow_equal: bool = False) -> None:
    """Block future information leakage by verifying all timestamps satisfy t < t0 (or t <= t0)."""
    t0_dt = parse_utc(t0_utc)
    for ts in timestamps_utc:
        dt = parse_utc(ts)
        if allow_equal:
            if dt > t0_dt:
                raise ValueError(f"Causal cutoff violation: {ts} > {t0_utc}")
        else:
            if dt >= t0_dt:
                raise ValueError(f"Causal cutoff violation: {ts} >= {t0_utc}")


def get_forecast_cutoffs(t0_utc: str) -> Dict[str, str]:
    """Return exact H3 (+72h), H5 (+120h), and H7 (+168h) UTC horizon endpoints."""
    t0 = parse_utc(t0_utc)
    return {
        "t0_utc": format_utc(t0),
        "H3_end_utc": format_utc(t0 + timedelta(days=3)),
        "H5_end_utc": format_utc(t0 + timedelta(days=5)),
        "H7_end_utc": format_utc(t0 + timedelta(days=7)),
    }


def align_time_series(
    records: Sequence[Dict[str, Any]],
    start_utc: str,
    end_utc: str,
    freq_minutes: int = 60,
    max_interp_gap_steps: int = 0,
) -> List[Dict[str, Any]]:
    """Align irregular/out-of-order observations onto a fixed UTC grid with explicit provenance.

    By default (`max_interp_gap_steps=0`), missing slots are NEVER silently interpolated
    and remain explicitly marked `observation_state='MISSING'`.
    """
    start_dt = parse_utc(start_utc)
    end_dt = parse_utc(end_utc)
    step = timedelta(minutes=freq_minutes)

    # Sort out-of-order records and resolve duplicate grid slots (keep valid, latest seq_no/ts)
    buckets: Dict[datetime, List[Dict[str, Any]]] = {}
    for rec in sorted(records, key=lambda r: (r["timestamp_utc"], r.get("seq_no") or 0)):
        dt = parse_utc(rec["timestamp_utc"])
        if dt < start_dt or dt > end_dt:
            continue
        # Snap to nearest grid step within half-step tolerance
        offset_min = (dt - start_dt).total_seconds() / 60.0
        idx = int(round(offset_min / freq_minutes))
        slot_dt = start_dt + idx * step
        if start_dt <= slot_dt <= end_dt:
            buckets.setdefault(slot_dt, []).append(rec)

    grid: List[Dict[str, Any]] = []
    cur = start_dt
    while cur <= end_dt:
        recs = buckets.get(cur, [])
        valid_recs = [r for r in recs if r.get("qc_flag", "OK") == "OK" and r.get("value") is not None]
        if valid_recs:
            chosen = valid_recs[-1]
            grid.append({
                "timestamp_utc": format_utc(cur),
                "value": float(chosen["value"]),
                "observation_state": chosen.get("observation_state", "OBSERVED"),
                "provenance": chosen.get("provenance", "grid_align"),
            })
        elif recs:
            grid.append({
                "timestamp_utc": format_utc(cur),
                "value": None,
                "observation_state": "INVALID",
                "provenance": "qc_rejected",
            })
        else:
            grid.append({
                "timestamp_utc": format_utc(cur),
                "value": None,
                "observation_state": "MISSING",
                "provenance": "gap",
            })
        cur += step

    if max_interp_gap_steps > 0:
        # Optional bounded linear interpolation ONLY for short gaps <= max_interp_gap_steps
        n = len(grid)
        i = 0
        while i < n:
            if grid[i]["observation_state"] == "MISSING":
                j = i
                while j < n and grid[j]["observation_state"] == "MISSING":
                    j += 1
                gap_len = j - i
                if gap_len <= max_interp_gap_steps and i > 0 and j < n and grid[i - 1]["value"] is not None and grid[j]["value"] is not None:
                    v0, v1 = float(grid[i - 1]["value"]), float(grid[j]["value"])
                    for k in range(gap_len):
                        frac = (k + 1) / (gap_len + 1)
                        grid[i + k]["value"] = v0 + frac * (v1 - v0)
                        grid[i + k]["observation_state"] = "INTERPOLATED"
                        grid[i + k]["provenance"] = f"linear_interp_gap_{gap_len}"
                i = j
            else:
                i += 1
    return grid
