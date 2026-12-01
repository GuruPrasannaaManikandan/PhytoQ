"""Experiment governance, protocol versioning, deviations, approvals, and plot replacements.

Extends `FieldDataStore` with operational governance tables without altering
`config/phase11/field_data_schema.json`.
"""

from __future__ import annotations

import json
import uuid
from typing import Any, Dict, List, Optional

from src.field_data.schema import validate_non_empty_id, validate_utc_timestamp
from src.field_data.storage.store import FieldDataStore, utc_now_iso

GOVERNANCE_DDL = """
CREATE TABLE IF NOT EXISTS experiment_design (
    experiment_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    protocol_version TEXT NOT NULL,
    n_blocks INTEGER NOT NULL,
    n_cultivars INTEGER NOT NULL,
    n_treatments INTEGER NOT NULL,
    plots_per_season INTEGER NOT NULL,
    n_seasons INTEGER NOT NULL,
    statistical_status TEXT NOT NULL DEFAULT 'PROVISIONAL_PENDING_APPROVAL',
    locked INTEGER NOT NULL DEFAULT 0,
    locked_at_utc TEXT,
    design_json TEXT NOT NULL,
    created_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS experimental_deviation (
    deviation_id TEXT PRIMARY KEY,
    experiment_id TEXT NOT NULL REFERENCES experiment_design(experiment_id),
    season_id TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    authorized_by TEXT NOT NULL,
    authorized_at_utc TEXT NOT NULL,
    reason TEXT NOT NULL,
    affected_observations_note TEXT NOT NULL,
    protocol_version TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS approval_record (
    approval_id TEXT PRIMARY KEY,
    experiment_id TEXT NOT NULL REFERENCES experiment_design(experiment_id),
    gate_name TEXT NOT NULL,
    approver_role TEXT NOT NULL,
    approver_name TEXT NOT NULL,
    status TEXT NOT NULL,
    signed_at_utc TEXT NOT NULL,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS plot_replacement (
    replacement_id TEXT PRIMARY KEY,
    experiment_id TEXT NOT NULL REFERENCES experiment_design(experiment_id),
    season_id TEXT NOT NULL,
    excluded_plot_id TEXT NOT NULL,
    replacement_plot_id TEXT NOT NULL,
    authorized_by TEXT NOT NULL,
    authorized_at_utc TEXT NOT NULL,
    reason TEXT NOT NULL
);
"""


def ensure_governance_tables(store: FieldDataStore) -> None:
    with store.connect() as conn:
        conn.executescript(GOVERNANCE_DDL)


def register_experiment_design(
    store: FieldDataStore,
    experiment_id: str,
    project_id: str,
    protocol_version: str = "1.0.0-provisional",
    n_blocks: int = 5,
    n_cultivars: int = 6,
    n_treatments: int = 3,
    n_seasons: int = 2,
    design_metadata: Optional[Dict[str, Any]] = None,
    lock: bool = True,
) -> Dict[str, Any]:
    """Register and optionally lock an experiment design (remains PROVISIONAL until approvals)."""
    ensure_governance_tables(store)
    exp_id = validate_non_empty_id(experiment_id, "experiment_id")
    prj_id = validate_non_empty_id(project_id, "project_id")
    ver = validate_non_empty_id(protocol_version, "protocol_version")
    now = utc_now_iso()
    plots_per_season = n_blocks * n_cultivars * n_treatments
    payload = design_metadata or {
        "cultivars": ["CH_CLARO", "RIBAND", "ARINA", "MONTALBANO", "EXTASE", "CELLULE"],
        "treatments": ["T0_F0I", "T1_0F0I", "T2_0FI1"],
    }
    with store.connect() as conn:
        existing = conn.execute("SELECT locked, protocol_version FROM experiment_design WHERE experiment_id=?", (exp_id,)).fetchone()
        if existing is not None and existing["locked"]:
            raise ValueError(
                f"Experiment '{exp_id}' is locked at protocol {existing['protocol_version']}; "
                "use record_deviation() instead of silently mutating a locked protocol."
            )
        conn.execute(
            """
            INSERT OR REPLACE INTO experiment_design (
                experiment_id, project_id, protocol_version, n_blocks, n_cultivars,
                n_treatments, plots_per_season, n_seasons, statistical_status,
                locked, locked_at_utc, design_json, created_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PROVISIONAL_PENDING_APPROVAL', ?, ?, ?, ?)
            """,
            (
                exp_id, prj_id, ver, n_blocks, n_cultivars, n_treatments,
                plots_per_season, n_seasons, 1 if lock else 0, now if lock else None,
                json.dumps(payload), now,
            ),
        )
    return {
        "experiment_id": exp_id,
        "protocol_version": ver,
        "plots_per_season": plots_per_season,
        "statistical_status": "PROVISIONAL_PENDING_APPROVAL",
        "locked": lock,
    }


def record_deviation(
    store: FieldDataStore,
    experiment_id: str,
    season_id: str,
    entity_type: str,
    entity_id: str,
    authorized_by: str,
    reason: str,
    affected_observations_note: str,
    protocol_version: str = "1.0.0-provisional",
    authorized_at_utc: Optional[str] = None,
) -> str:
    """Log an authorized experimental deviation without altering raw observations."""
    ensure_governance_tables(store)
    dev_id = f"DEV_{uuid.uuid4().hex[:12]}"
    ts = validate_utc_timestamp(authorized_at_utc) if authorized_at_utc else utc_now_iso()
    with store.connect() as conn:
        conn.execute(
            """
            INSERT INTO experimental_deviation (
                deviation_id, experiment_id, season_id, entity_type, entity_id,
                authorized_by, authorized_at_utc, reason, affected_observations_note, protocol_version
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                dev_id,
                validate_non_empty_id(experiment_id, "experiment_id"),
                validate_non_empty_id(season_id, "season_id"),
                validate_non_empty_id(entity_type, "entity_type"),
                validate_non_empty_id(entity_id, "entity_id"),
                validate_non_empty_id(authorized_by, "authorized_by"),
                ts,
                validate_non_empty_id(reason, "reason"),
                validate_non_empty_id(affected_observations_note, "affected_observations_note"),
                validate_non_empty_id(protocol_version, "protocol_version"),
            ),
        )
    return dev_id


def record_approval(
    store: FieldDataStore,
    experiment_id: str,
    gate_name: str,
    approver_role: str,
    approver_name: str,
    status: str = "APPROVED",
    notes: str = "",
) -> str:
    """Record a formal sign-off gate (e.g., PI, Biostatistician, Plant Pathologist, qPCR Lab)."""
    ensure_governance_tables(store)
    app_id = f"APP_{uuid.uuid4().hex[:12]}"
    st_upper = status.upper()
    if st_upper not in {"APPROVED", "NOT_APPROVED", "CONDITIONAL"}:
        raise ValueError(f"Invalid approval status: {status!r}")
    with store.connect() as conn:
        conn.execute(
            """
            INSERT INTO approval_record (
                approval_id, experiment_id, gate_name, approver_role,
                approver_name, status, signed_at_utc, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                app_id,
                validate_non_empty_id(experiment_id, "experiment_id"),
                validate_non_empty_id(gate_name, "gate_name"),
                validate_non_empty_id(approver_role, "approver_role"),
                validate_non_empty_id(approver_name, "approver_name"),
                st_upper,
                utc_now_iso(),
                notes,
            ),
        )
    return app_id


def record_plot_replacement(
    store: FieldDataStore,
    experiment_id: str,
    season_id: str,
    excluded_plot_id: str,
    replacement_plot_id: str,
    authorized_by: str,
    reason: str,
) -> str:
    """Explicitly record a formally authorized plot replacement (never silent)."""
    ensure_governance_tables(store)
    rep_id = f"REP_{uuid.uuid4().hex[:12]}"
    with store.connect() as conn:
        conn.execute(
            """
            INSERT INTO plot_replacement (
                replacement_id, experiment_id, season_id, excluded_plot_id,
                replacement_plot_id, authorized_by, authorized_at_utc, reason
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rep_id, experiment_id, season_id,
                validate_non_empty_id(excluded_plot_id, "excluded_plot_id"),
                validate_non_empty_id(replacement_plot_id, "replacement_plot_id"),
                validate_non_empty_id(authorized_by, "authorized_by"),
                utc_now_iso(),
                validate_non_empty_id(reason, "reason"),
            ),
        )
    return rep_id
