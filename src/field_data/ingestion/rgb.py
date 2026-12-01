"""RGB leaf image ingestion adapter with integrity, checksum, and metadata enforcement."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any, Dict, Iterable, List

from PIL import Image

from src.field_data.schema import assert_required_keys, validate_non_empty_id, validate_utc_timestamp
from src.field_data.storage.store import FieldDataStore, sha256_file

SUPPORTED_FORMATS = {"JPEG", "JPG", "PNG"}
REQUIRED_IMAGE_KEYS = ("image_id", "camera_id", "plot_id", "plant_id", "leaf_id", "capture_timestamp_utc", "local_timezone", "file_path")


def ingest_rgb_records(
    store: FieldDataStore,
    records: Iterable[Dict[str, Any]],
    base_dir: Path | None = None,
    source_label: str = "rgb_manifest",
) -> Dict[str, int]:
    """Validate and ingest RGB leaf image metadata without modifying source image files."""
    ing_id = f"ING_RGB_{uuid.uuid4().hex[:12]}"
    store.start_ingestion(ing_id, "rgb_adapter", source_label)

    inserted = 0
    skipped_dup = 0
    rejected = 0

    for rec in records:
        try:
            assert_required_keys(rec, REQUIRED_IMAGE_KEYS, "RGB record")
            img_id = validate_non_empty_id(rec["image_id"], "image_id")
            cam_id = validate_non_empty_id(rec["camera_id"], "camera_id")
            plot_id = validate_non_empty_id(rec["plot_id"], "plot_id")
            plant_id = validate_non_empty_id(rec["plant_id"], "plant_id")
            leaf_id = validate_non_empty_id(rec["leaf_id"], "leaf_id")
            ts_utc = validate_utc_timestamp(rec["capture_timestamp_utc"])
            tz_str = validate_non_empty_id(rec["local_timezone"], "local_timezone")

            raw_path = Path(rec["file_path"])
            fpath = raw_path if raw_path.is_absolute() or base_dir is None else (base_dir / raw_path)
            if not fpath.exists():
                raise FileNotFoundError(f"Image file missing: {fpath}")

            file_sha = sha256_file(fpath)

            # Verify image integrity without altering original bytes
            with Image.open(fpath) as im:
                fmt = (im.format or "").upper()
                if fmt not in SUPPORTED_FORMATS:
                    raise ValueError(f"Unsupported image format '{fmt}' for {fpath}")
                im.verify()
            with Image.open(fpath) as im2:
                im2.load()
                width_px, height_px = im2.size

            with store.connect() as conn:
                dup = conn.execute("SELECT image_id FROM image WHERE sha256=?", (file_sha,)).fetchone()
                if dup is not None:
                    skipped_dup += 1
                    store.log_qc_event(
                        f"QC_{uuid.uuid4().hex[:10]}", "image", img_id, "duplicate_sha256",
                        "INFO", "DUPLICATE_IMAGE", f"Matches existing image {dup['image_id']}", ing_id,
                    )
                    continue

                conn.execute(
                    """
                    INSERT INTO image (
                        image_id, camera_id, plot_id, plant_id, leaf_id,
                        capture_timestamp_utc, local_timezone, file_path, sha256,
                        width_px, height_px, file_format, colorchecker_ok,
                        sharpness_score, metadata_json, qc_status, ingestion_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        img_id, cam_id, plot_id, plant_id, leaf_id,
                        ts_utc, tz_str, str(rec["file_path"]), file_sha,
                        int(width_px), int(height_px), fmt,
                        1 if rec.get("colorchecker_ok", False) else 0,
                        rec.get("sharpness_score"),
                        json.dumps(rec.get("capture_metadata", {})),
                        str(rec.get("qc_status", "OK")),
                        ing_id,
                    ),
                )
                inserted += 1
        except Exception as exc:
            rejected += 1
            ent_id = str(rec.get("image_id", f"UNKNOWN_{rejected}"))
            store.log_qc_event(
                f"QC_{uuid.uuid4().hex[:10]}", "image", ent_id, "rgb_ingestion_validation",
                "ERROR", "CORRUPT_OR_INVALID_IMAGE", repr(exc), ing_id,
            )

    store.complete_ingestion(ing_id, inserted, skipped_dup, rejected)
    return {"ingestion_id": ing_id, "inserted": inserted, "skipped_dup": skipped_dup, "rejected": rejected}
