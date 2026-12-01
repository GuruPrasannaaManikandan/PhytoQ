"""Meteorological CSV ingestion adapter with timezone conversion, finite checks, and unit validation."""

from __future__ import annotations

import math
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple
from zoneinfo import ZoneInfo

import pandas as pd

from src.field_data.schema import CANONICAL_UNITS, validate_non_empty_id
from src.field_data.storage.store import FieldDataStore, sha256_file


def ingest_weather_csv(
    store: FieldDataStore,
    csv_path: Path,
    station_id: str,
    timestamp_col: str = "timestamp",
    source_timezone: str = "UTC",
    variable_units: Dict[str, str] | None = None,
    provenance: str = "weather_csv",
) -> Dict[str, Any]:
    """Ingest meteorological CSV converting local timestamps (with DST) to canonical UTC.

    Partial-batch policy: valid rows are committed per-batch while invalid timestamps,
    non-finite values, or unit mismatches are rejected and logged in `data_quality_event`
    after the write transaction closes (preventing SQLite lock contention).
    """
    csv_path = Path(csv_path)
    station_id = validate_non_empty_id(station_id, "station_id")
    src_sha = sha256_file(csv_path)
    ing_id = f"ING_WX_{uuid.uuid4().hex[:12]}"
    store.start_ingestion(ing_id, "weather_csv_adapter", str(csv_path), src_sha)

    inserted = 0
    skipped_dup = 0
    rejected = 0
    qc_events: List[Tuple[str, str, str, str, str, str, str, str]] = []

    try:
        try:
            df = pd.read_csv(csv_path)
        except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as exc:
            store.log_qc_event(
                f"QC_{uuid.uuid4().hex[:10]}", "weather_observation", station_id,
                "csv_parse", "ERROR", "EMPTY_OR_MALFORMED_CSV", repr(exc), ing_id,
            )
            store.complete_ingestion(ing_id, 0, 0, 0, status="FAILED")
            raise ValueError(f"Empty or malformed weather CSV '{csv_path}': {exc}") from exc

        if timestamp_col not in df.columns:
            store.log_qc_event(
                f"QC_{uuid.uuid4().hex[:10]}", "weather_observation", station_id,
                "schema_check", "ERROR", "MISSING_TIMESTAMP_COL",
                f"Missing timestamp_col '{timestamp_col}'", ing_id,
            )
            store.complete_ingestion(ing_id, 0, 0, len(df), status="FAILED")
            raise ValueError(f"Missing timestamp_col '{timestamp_col}' in {csv_path}")

        tz = ZoneInfo(source_timezone)
        v_units = variable_units or {}
        val_cols = [c for c in df.columns if c != timestamp_col]

        with store.connect() as conn:
            for idx, row in df.iterrows():
                raw_ts = str(row[timestamp_col]).strip()
                try:
                    if pd.isna(row[timestamp_col]) or not raw_ts:
                        raise ValueError("Empty timestamp")
                    if raw_ts.endswith("Z"):
                        dt_utc = datetime.fromisoformat(raw_ts.replace("Z", "+00:00")).astimezone(timezone.utc)
                    else:
                        dt_naive = datetime.fromisoformat(raw_ts)
                        if dt_naive.tzinfo is None:
                            dt_utc = dt_naive.replace(tzinfo=tz).astimezone(timezone.utc)
                        else:
                            dt_utc = dt_naive.astimezone(timezone.utc)
                    ts_utc = dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
                except Exception as exc:
                    rejected += max(1, len(val_cols))
                    qc_events.append((
                        f"QC_{uuid.uuid4().hex[:10]}", "weather_observation", f"{station_id}_row{idx}",
                        "timestamp_parse", "ERROR", "BAD_TIMESTAMP", f"raw={raw_ts!r}; err={exc!r}", ing_id,
                    ))
                    continue

                for col in val_cols:
                    unit = v_units.get(col, "unknown")
                    if col in CANONICAL_UNITS and unit not in CANONICAL_UNITS[col]:
                        rejected += 1
                        qc_events.append((
                            f"QC_{uuid.uuid4().hex[:10]}", "weather_observation", f"{station_id}_{col}",
                            "unit_check", "ERROR", "UNIT_MISMATCH", f"Got {unit!r} for {col}", ing_id,
                        ))
                        continue

                    val = row[col]
                    if pd.isna(val):
                        obs_state = "MISSING"
                        num_val = None
                        q_flag = "MISSING_VALUE"
                    else:
                        try:
                            fval = float(val)
                            if not math.isfinite(fval):
                                raise ValueError(f"Non-finite value: {val!r}")
                        except (TypeError, ValueError, OverflowError) as exc:
                            rejected += 1
                            qc_events.append((
                                f"QC_{uuid.uuid4().hex[:10]}", "weather_observation", f"{station_id}_{col}_row{idx}",
                                "finite_check", "ERROR", "NON_FINITE_OR_INVALID_VALUE", f"raw={val!r}; err={exc!r}", ing_id,
                            ))
                            continue
                        obs_state = "OBSERVED"
                        num_val = fval
                        q_flag = "OK"

                    cur = conn.execute(
                        """
                        INSERT OR IGNORE INTO weather_observation (
                            weather_obs_id, station_id, timestamp_utc, variable_name,
                            value, unit, observation_state, qc_flag, provenance, ingestion_id
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            f"WX_{uuid.uuid4().hex[:14]}", station_id, ts_utc, col,
                            num_val, unit, obs_state, q_flag, provenance, ing_id,
                        ),
                    )
                    if cur.rowcount > 0:
                        inserted += 1
                    else:
                        skipped_dup += 1
    except Exception:
        for ev in qc_events:
            store.log_qc_event(*ev)
        store.complete_ingestion(ing_id, inserted, skipped_dup, rejected, status="FAILED")
        raise

    for ev in qc_events:
        store.log_qc_event(*ev)

    store.complete_ingestion(ing_id, inserted, skipped_dup, rejected)
    return {"ingestion_id": ing_id, "inserted": inserted, "skipped_dup": skipped_dup, "rejected": rejected}
