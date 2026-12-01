"""Stage 5: Weather station provenance, compatibility guards, outages & completeness."""

from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd

from src.field_data.storage.store import FieldDataStore


def assert_compatible_weather_sources(store: FieldDataStore, station_ids: List[str]) -> None:
    """Prevent silently merging weather stations from different fields or timezones."""
    if len(station_ids) <= 1:
        return
    with store.connect() as conn:
        rows = conn.execute(
            f"SELECT station_id, field_id, timezone_iana FROM weather_station WHERE station_id IN ({','.join('?' for _ in station_ids)})",
            station_ids,
        ).fetchall()
    fields = {r["field_id"] for r in rows}
    tzs = {r["timezone_iana"] for r in rows}
    if len(fields) > 1 or len(tzs) > 1:
        raise ValueError(f"Incompatible weather stations {station_ids}: fields={fields}, timezones={tzs}")


def get_weather_completeness_and_outages(
    store: FieldDataStore,
    station_id: str,
    max_gap_minutes: int = 120,
) -> Dict[str, Any]:
    """Summarize weather observations, missingness, flagged count, and gap outages."""
    with store.connect() as conn:
        df = pd.read_sql_query(
            "SELECT timestamp_utc, variable_name, value, observation_state, qc_flag FROM weather_observation WHERE station_id=? ORDER BY timestamp_utc",
            conn,
            params=(station_id,),
        )
    if len(df) == 0:
        return {"station_id": station_id, "total_obs": 0, "missing_obs": 0, "outage_gaps": 0, "status": "OUTAGE_NO_DATA"}

    ts = pd.to_datetime(df["timestamp_utc"].drop_duplicates().sort_values(), utc=True)
    diffs = ts.diff().dropna().dt.total_seconds() / 60.0
    outage_gaps = int((diffs > max_gap_minutes).sum()) if len(diffs) else 0
    return {
        "station_id": station_id,
        "total_obs": int(len(df)),
        "missing_obs": int((df["observation_state"] == "MISSING").sum()),
        "flagged_obs": int((df["qc_flag"] != "OK").sum()),
        "outage_gaps": outage_gaps,
        "status": "OUTAGE_GAPS_DETECTED" if outage_gaps > 0 else "OK",
    }
