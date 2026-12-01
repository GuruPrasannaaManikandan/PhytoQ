"""Stage 6: Biological sample chain-of-custody, extraction/assay batches & lab QC reports."""

from __future__ import annotations

import uuid
from typing import Any, Dict, Optional

import pandas as pd

from src.field_data.biology.ground_truth import evaluate_qpcr_sample
from src.field_data.storage.store import FieldDataStore, utc_now_iso

BIOLOGY_OPS_DDL = """
CREATE TABLE IF NOT EXISTS biological_workflow (
    workflow_id TEXT PRIMARY KEY,
    sample_id TEXT NOT NULL REFERENCES biological_sample(sample_id),
    barcode TEXT NOT NULL,
    storage_location TEXT NOT NULL,
    transport_status TEXT NOT NULL,
    lab_received_at_utc TEXT,
    extraction_batch_id TEXT,
    assay_batch_id TEXT,
    repeat_assay_of TEXT,
    sample_status TEXT NOT NULL DEFAULT 'COLLECTED',
    degradation_note TEXT
);
"""


def ensure_biology_ops_tables(store: FieldDataStore) -> None:
    with store.connect() as conn:
        conn.executescript(BIOLOGY_OPS_DDL)


def register_sample_workflow(
    store: FieldDataStore,
    sample_id: str,
    barcode: str,
    storage_location: str,
    transport_status: str = "ON_ICE_TRANSIT",
    lab_received_at_utc: Optional[str] = None,
    extraction_batch_id: Optional[str] = None,
    assay_batch_id: Optional[str] = None,
    repeat_assay_of: Optional[str] = None,
    sample_status: str = "COLLECTED",
    degradation_note: str = "",
) -> str:
    ensure_biology_ops_tables(store)
    wid = f"BIO_WF_{uuid.uuid4().hex[:10]}"
    with store.connect() as conn:
        conn.execute(
            """
            INSERT INTO biological_workflow (
                workflow_id, sample_id, barcode, storage_location, transport_status,
                lab_received_at_utc, extraction_batch_id, assay_batch_id,
                repeat_assay_of, sample_status, degradation_note
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                wid, sample_id, barcode, storage_location, transport_status,
                lab_received_at_utc or utc_now_iso(), extraction_batch_id,
                assay_batch_id, repeat_assay_of, sample_status, degradation_note,
            ),
        )
    return wid


def generate_lab_qc_report(store: FieldDataStore) -> Dict[str, Any]:
    """Summarize qPCR assay validity, technical replicate aggregation & control failures."""
    with store.connect() as conn:
        assays = pd.read_sql_query("SELECT * FROM qpcr_assay", conn)
    if len(assays) == 0:
        return {"n_samples": 0, "n_replicates": 0, "valid_control_samples": 0, "failed_qc_samples": 0, "positive_samples": 0}

    n_valid = 0
    n_failed = 0
    n_pos = 0
    for _, grp in assays.groupby("sample_id"):
        agg = evaluate_qpcr_sample(grp.to_dict("records"))
        if agg["valid_controls"]:
            n_valid += 1
        if agg["status"] == "FAILED_QC":
            n_failed += 1
        if agg["status"] == "POSITIVE":
            n_pos += 1
    return {
        "n_samples": int(assays["sample_id"].nunique()),
        "n_replicates": int(len(assays)),
        "valid_control_samples": n_valid,
        "failed_qc_samples": n_failed,
        "positive_samples": n_pos,
    }
