"""Stage 13: Reproducible feature extraction interfaces (separate from model training)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable, Dict, Optional

import numpy as np
import pandas as pd
from PIL import Image

from src.field_data.storage.store import utc_now_iso


def extract_rgb_features(
    image_path: Path,
    cnn_embedder: Optional[Callable[[np.ndarray], np.ndarray]] = None,
) -> Dict[str, Any]:
    """Extract classical color, foreground ExG greenness proxy, quality & optional CNN embedding."""
    with Image.open(image_path) as im:
        arr = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    exg = 2.0 * g - r - b
    leaf_fg_frac = float(np.mean(exg > 0.05))
    gray = arr.mean(axis=2)
    gx, gy = np.diff(gray, axis=1), np.diff(gray, axis=0)
    sharpness = float(np.mean(gx ** 2) + np.mean(gy ** 2)) if (gx.size and gy.size) else 0.0
    feats: Dict[str, Any] = {
        "rgb_mean_r": round(float(r.mean()), 5),
        "rgb_mean_g": round(float(g.mean()), 5),
        "rgb_mean_b": round(float(b.mean()), 5),
        "rgb_exg_mean": round(float(exg.mean()), 5),
        "rgb_leaf_fg_frac": round(leaf_fg_frac, 5),
        "rgb_sharpness": round(sharpness, 6),
    }
    if cnn_embedder is not None:
        emb = np.asarray(cnn_embedder(arr), dtype=np.float32).ravel()
        feats["cnn_embedding_dim"] = int(len(emb))
        feats["cnn_embedding_l2"] = round(float(np.linalg.norm(emb)), 5)
    return feats


def extract_temporal_modality_features(
    tensor_2d: np.ndarray,
    var_names: list[str],
    prefix: str,
) -> Dict[str, Any]:
    """Compute causal summary features + availability/confidence from (T, C) window."""
    out: Dict[str, Any] = {}
    for ci, vname in enumerate(var_names):
        col = tensor_2d[:, ci] if ci < tensor_2d.shape[1] else np.array([np.nan])
        valid = col[np.isfinite(col)]
        avail = float(len(valid) / max(1, len(col)))
        out[f"{prefix}_{vname}_avail"] = round(avail, 4)
        out[f"{prefix}_{vname}_mean"] = round(float(np.mean(valid)), 5) if len(valid) else np.nan
        out[f"{prefix}_{vname}_max"] = round(float(np.max(valid)), 5) if len(valid) else np.nan
        out[f"{prefix}_{vname}_min"] = round(float(np.min(valid)), 5) if len(valid) else np.nan
        if "precip" in vname or "rain" in vname:
            out[f"{prefix}_{vname}_sum"] = round(float(np.sum(valid)), 5) if len(valid) else np.nan
    return out


def build_feature_table_from_export(
    export_dir: Path,
    out_csv: Optional[Path] = None,
) -> Dict[str, Any]:
    """Extract model-ready feature table with SHA-256 provenance from an aligned 3-modality export."""
    export_dir = Path(export_dir)
    df_s = pd.read_csv(export_dir / "samples.csv")
    npz = np.load(export_dir / "sequences_raw.npz", allow_pickle=True)
    iot_arr = npz["iot_raw"]
    wx_arr = npz["weather_raw"]
    iot_vars = [str(v) for v in npz["iot_vars"].tolist()]
    wx_vars = [str(v) for v in npz["wx_vars"].tolist()]

    rows = []
    for i, r in df_s.iterrows():
        rgb_f = extract_rgb_features(Path(str(r["image_path"])))
        iot_f = extract_temporal_modality_features(iot_arr[i], iot_vars, "iot")
        wx_f = extract_temporal_modality_features(wx_arr[i], wx_vars, "wx")
        rows.append({
            "sample_id": r["sample_id"],
            "season_id": r["season_id"],
            "plot_id": r["plot_id"],
            "split": r["split"],
            "has_rgb": r["has_rgb"],
            "has_weather": r["has_weather"],
            "has_iot": r["has_iot"],
            **rgb_f,
            **iot_f,
            **wx_f,
        })
    df_feat = pd.DataFrame(rows)
    if out_csv is not None:
        out_csv = Path(out_csv)
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        df_feat.to_csv(out_csv, index=False)

    prov = {
        "generated_at_utc": utc_now_iso(),
        "n_samples": len(df_feat),
        "n_features": len(df_feat.columns),
        "export_samples_sha256": hashlib.sha256((export_dir / "samples.csv").read_bytes()).hexdigest(),
    }
    return {"features": df_feat, "provenance": prov}
