"""recovery_v2 image preprocessing and hand-crafted RGB features for the full 461-leaf cohort.

Preprocessing is the historical rule (scripts/preprocess_images.py::process_one): mask background to 0 using the
aligned segmentation mask, JPEG q95. Outputs go to data/processed/recovery_v2/rgb/ (separate from historical files).
Features: src/data/image_loader.extract_rgb_handcrafted_features at 96x384 with mark suppression (as in v1 R2),
plus a causal delta to the leaf's previous lesion-free origin (0 and has_hist=0 when there is none).
"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from src.data.image_loader import extract_rgb_handcrafted_features

ROOT = Path(__file__).resolve().parents[2]
OUT_REL = Path("data/processed/recovery_v2/rgb")


def preprocess_one(sid: str, rgb_rel: str, msk_rel: str) -> dict:
    out_img = OUT_REL / "images" / f"{sid}.jpg"
    if (ROOT / out_img).exists():
        return {"sample_id": sid, "image_path": str(out_img).replace("\\", "/"), "status": "exists"}
    with Image.open(ROOT / rgb_rel) as im:
        rgb = np.asarray(ImageOps.exif_transpose(im).convert("RGB"), dtype=np.uint8)
    with Image.open(ROOT / msk_rel) as mk:
        msk = np.asarray(mk)
    if msk.ndim == 3:
        msk = msk[:, :, 0]
    if rgb.shape[:2] != msk.shape[:2]:
        raise ValueError(f"dimension mismatch {sid}")
    fg = msk > 0
    out = rgb.copy(); out[~fg] = 0
    Image.fromarray(out, mode="RGB").save(ROOT / out_img, format="JPEG", quality=95)
    return {"sample_id": sid, "image_path": str(out_img).replace("\\", "/"), "status": "written",
            "leaf_foreground_pct": round(float(fg.mean() * 100), 3)}


def preprocess(manifest: pd.DataFrame, workers: int = 8) -> pd.DataFrame:
    (ROOT / OUT_REL / "images").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(preprocess_one, manifest.sample_id, manifest.img_path, manifest.mask_path))
    return pd.DataFrame(res)


def rgb_features(samples: pd.DataFrame, image_paths: pd.Series, workers: int = 8):
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(lambda p: extract_rgb_handcrafted_features(p, target_hw=(96, 384), suppress_marks=True), image_paths))
    X = np.stack([r[0] for r in res]); names = list(res[0][1])
    s = samples.reset_index(drop=True).assign(_i=np.arange(len(samples)))
    s["_t"] = pd.to_datetime(s.t0)
    prev = s.sort_values(["leaf_UID", "_t"]).groupby("leaf_UID")._i.shift(1)
    D = np.zeros_like(X); H = np.zeros((len(s), 1), np.float32)
    for i, p in prev.items():
        if pd.notna(p):
            D[s.loc[i, "_i"]] = X[s.loc[i, "_i"]] - X[int(p)]; H[s.loc[i, "_i"]] = 1
    feats = np.hstack([X, D, H]); fnames = [f"rgb_{n}" for n in names] + [f"rgbd_{n}" for n in names] + ["rgb_has_hist"]
    return feats, fnames
