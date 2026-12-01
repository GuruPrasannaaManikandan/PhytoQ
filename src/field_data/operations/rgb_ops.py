"""Stage 3: RGB image quality assessment, camera profiles, clock correction & operator batch workflow."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List

import numpy as np
from PIL import Image

from src.field_data.ingestion.rgb import ingest_rgb_records
from src.field_data.storage.store import FieldDataStore
from src.field_data.temporal.sync import apply_clock_drift_correction


@dataclass(frozen=True)
class CameraProfile:
    camera_id: str
    model: str
    min_width_px: int = 24
    min_height_px: int = 24
    min_sharpness: float = 0.5
    max_clipped_frac: float = 0.15
    clock_drift_seconds: float = 0.0
    require_colorchecker: bool = False


def assess_image_quality(
    image_path: Path,
    profile: CameraProfile,
    colorchecker_detected: bool = False,
    scale_ref_detected: bool = False,
) -> Dict[str, Any]:
    """Compute non-destructive RGB quality metrics without altering the raw image."""
    with Image.open(image_path) as im:
        rgb = im.convert("RGB")
        arr = np.asarray(rgb, dtype=np.float32)
    h, w, _ = arr.shape
    gray = arr.mean(axis=2)
    gx = np.diff(gray, axis=1)
    gy = np.diff(gray, axis=0)
    sharpness = float(np.mean(gx ** 2) + np.mean(gy ** 2)) if (gx.size and gy.size) else 0.0
    mean_luma = float(gray.mean())
    clipped_hi = float(np.mean(gray >= 253.0))
    clipped_lo = float(np.mean(gray <= 2.0))

    flags: List[str] = []
    if w < profile.min_width_px or h < profile.min_height_px:
        flags.append("LOW_RESOLUTION")
    if sharpness < profile.min_sharpness:
        flags.append("BLUR_OR_FLAT_IMAGE")
    if clipped_hi > profile.max_clipped_frac or clipped_lo > profile.max_clipped_frac:
        flags.append("EXPOSURE_CLIPPING")
    if profile.require_colorchecker and not colorchecker_detected:
        flags.append("MISSING_COLORCHECKER")

    qc_status = "OK" if not flags else ";".join(flags)
    return {
        "width_px": int(w),
        "height_px": int(h),
        "sharpness_score": round(sharpness, 4),
        "mean_luma": round(mean_luma, 2),
        "clipped_high_frac": round(clipped_hi, 4),
        "clipped_low_frac": round(clipped_lo, 4),
        "colorchecker_ok": bool(colorchecker_detected),
        "scale_ref_ok": bool(scale_ref_detected),
        "qc_status": qc_status,
    }


def ingest_daily_rgb_batch(
    store: FieldDataStore,
    records: Iterable[Dict[str, Any]],
    profile: CameraProfile,
    base_dir: Path | None = None,
    source_label: str = "daily_rgb_upload",
) -> Dict[str, Any]:
    """Operator workflow: apply camera clock correction, assess quality, preserve & ingest all images."""
    prepared: List[Dict[str, Any]] = []
    quality_flagged = 0
    for rec in records:
        r = dict(rec)
        if profile.clock_drift_seconds != 0.0 and isinstance(r.get("capture_timestamp_utc"), str) and r["capture_timestamp_utc"].endswith("Z"):
            r["capture_timestamp_utc"] = apply_clock_drift_correction(r["capture_timestamp_utc"], profile.clock_drift_seconds)
        raw_p = Path(str(r.get("file_path", "")))
        fpath = raw_p if raw_p.is_absolute() or base_dir is None else (base_dir / raw_p)
        if fpath.exists() and fpath.is_file():
            try:
                q = assess_image_quality(
                    fpath, profile,
                    colorchecker_detected=bool(r.get("colorchecker_ok", False)),
                    scale_ref_detected=bool(r.get("scale_ref_ok", False)),
                )
                r["sharpness_score"] = q["sharpness_score"]
                r["qc_status"] = q["qc_status"]
                meta = dict(r.get("capture_metadata", {}))
                meta.update({"mean_luma": q["mean_luma"], "clipped_high_frac": q["clipped_high_frac"], "scale_ref_ok": q["scale_ref_ok"]})
                r["capture_metadata"] = meta
                if q["qc_status"] != "OK":
                    quality_flagged += 1
            except Exception:
                pass  # Corrupt files are handled and logged by ingest_rgb_records
        prepared.append(r)

    res = ingest_rgb_records(store, prepared, base_dir=base_dir, source_label=source_label)
    res["quality_flagged"] = quality_flagged
    return res
