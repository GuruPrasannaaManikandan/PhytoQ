"""Biological sample & qPCR assay ingestion adapter preserving technical replicates & controls."""

from __future__ import annotations

import json
import uuid
from typing import Any, Dict, Iterable

from src.field_data.schema import assert_required_keys, validate_non_empty_id, validate_utc_timestamp
from src.field_data.storage.store import FieldDataStore


def ingest_biological_assays(
    store: FieldDataStore,
    records: Iterable[Dict[str, Any]],
    source_label: str = "qpcr_plate_export",
) -> Dict[str, Any]:
    """Ingest biological samples and technical qPCR replicates without collapsing replicates."""
    ing_id = f"ING_BIO_{uuid.uuid4().hex[:12]}"
    store.start_ingestion(ing_id, "biology_qpcr_adapter", source_label)

    inserted = 0
    skipped_dup = 0
    rejected = 0

    for rec in records:
        try:
            assert_required_keys(
                rec,
                ("sample_id", "plot_id", "sampling_timestamp_utc", "sampling_location", "assay_id", "technical_replicate_id", "target_pathogen", "detection_status"),
                "biological qPCR record",
            )
            sample_id = validate_non_empty_id(rec["sample_id"], "sample_id")
            plot_id = validate_non_empty_id(rec["plot_id"], "plot_id")
            ts_utc = validate_utc_timestamp(rec["sampling_timestamp_utc"])
            loc = validate_non_empty_id(rec["sampling_location"], "sampling_location")
            assay_id = validate_non_empty_id(rec["assay_id"], "assay_id")
            rep_id = validate_non_empty_id(rec["technical_replicate_id"], "technical_replicate_id")
            pathogen = validate_non_empty_id(rec["target_pathogen"], "target_pathogen")
            det_status = str(rec["detection_status"]).upper()
            if det_status not in {"POSITIVE", "NEGATIVE", "INDETERMINATE", "FAILED_QC"}:
                raise ValueError(f"Invalid detection_status: {det_status}")

            ntc_ok = bool(rec.get("ntc_passed", False))
            pos_ok = bool(rec.get("positive_ctrl_passed", False))
            int_ct = rec.get("internal_ctrl_ct")
            q_flag = "OK"
            if not ntc_ok or not pos_ok:
                q_flag = "PLATE_CONTROL_FAILED"
            elif int_ct is None or float(int_ct) > 32.0:
                q_flag = "INTERNAL_CTRL_WEAK_OR_MISSING"

            with store.connect() as conn:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO biological_sample (
                        sample_id, plot_id, plant_id, leaf_id, sampling_timestamp_utc,
                        sampling_location, surface_sterilized, dpi, collector_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        sample_id, plot_id, rec.get("plant_id"), rec.get("leaf_id"), ts_utc,
                        loc, 1 if rec.get("surface_sterilized", False) else 0,
                        rec.get("dpi"), rec.get("collector_id"),
                    ),
                )
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO qpcr_assay (
                        assay_record_id, sample_id, assay_id, technical_replicate_id,
                        target_pathogen, ct_value, internal_ctrl_ct, ntc_passed,
                        positive_ctrl_passed, detection_status, assay_quality_flag,
                        lab_metadata_json, ingestion_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"QPCR_{uuid.uuid4().hex[:14]}", sample_id, assay_id, rep_id,
                        pathogen, rec.get("ct_value"), int_ct,
                        1 if ntc_ok else 0, 1 if pos_ok else 0,
                        det_status, q_flag, json.dumps(rec.get("lab_metadata", {})), ing_id,
                    ),
                )
                if cur.rowcount > 0:
                    inserted += 1
                else:
                    skipped_dup += 1
        except Exception as exc:
            rejected += 1
            store.log_qc_event(
                f"QC_{uuid.uuid4().hex[:10]}", "qpcr_assay", str(rec.get("sample_id", "UNKNOWN")),
                "biology_ingestion_validation", "ERROR", "INVALID_BIOLOGY_RECORD", repr(exc), ing_id,
            )

    store.complete_ingestion(ing_id, inserted, skipped_dup, rejected)
    return {"ingestion_id": ing_id, "inserted": inserted, "skipped_dup": skipped_dup, "rejected": rejected}
