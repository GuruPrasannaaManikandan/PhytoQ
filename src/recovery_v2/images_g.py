"""Stage G (G1-E1): hand-crafted RGB features from pixels the segmenter classified as healthy leaf (class 42) only.

This describes segmenter-labelled healthy pixels. It does NOT claim biological health or pathogen-free tissue.

Historical pipeline (unchanged; src/recovery_v2/images.py + src/data/image_loader.extract_rgb_handcrafted_features):
  masked JPEG (mask > 0 kept, q95) -> resize_aspect_preserve to 96x384 (PIL bilinear, antialiased) -> white-mark
  suppression -> fg = max(RGB)/255 > 0.04 -> 14 statistics over fg pixels.

Healthy-pixel variant (this module), on the same masked JPEG and the same canvas:
  1. Read the aligned class mask at full resolution. Every value must be a documented class (doc 16 P1); else ValueError.
  2. Damage indicator = mask in DAMAGE_CLASSES = {85, 127, 170, 212, 255}; dilated by DILATE_PX = 8 px at full
     resolution (JPEG q95 works on 8x8 blocks, so damage colour can bleed into neighbouring healthy pixels).
  3. The dilated indicator is resized onto the canvas with the same geometry and PIL bilinear filter (float mode).
     Any canvas pixel with indicator > 0 has damage (or its JPEG bleed) inside its resampling footprint: EXCLUDED.
  4. Statistics use canvas pixels with fg & ~excluded. This is pixel SELECTION; no pixel value is changed or
     zeroed, so no shape artefact is introduced (contrast: Phase 4 DEC-03 for CNN inputs).
  5. rgb_fg_canvas_frac keeps its historical meaning (whole-leaf foreground fraction = leaf geometry), so it does not
     re-encode damage extent.
If a mask has no damage pixels the output equals the historical feature vector exactly (tested).
Empty healthy region -> NaN vector and flag (never zeros).
"""
from __future__ import annotations
from pathlib import Path
from typing import Tuple
import numpy as np
from PIL import Image
from scipy import ndimage
from src.data.image_loader import suppress_white_marks_constrained

ROOT = Path(__file__).resolve().parents[2]
CLASSES = {0: "background", 42: "healthy_leaf", 85: "lesion", 127: "insect_damage", 170: "powdery_mildew", 212: "pycnidia", 255: "rust"}
HEALTHY = 42
DAMAGE_CLASSES = (85, 127, 170, 212, 255)
DILATE_PX = 8
TARGET_HW = (96, 384)
NAMES = ("rgb_r_mean", "rgb_r_std", "rgb_g_mean", "rgb_g_std", "rgb_b_mean", "rgb_b_std",
         "rgb_exg_mean", "rgb_exg_std", "rgb_exg_p10", "rgb_vari_mean", "rgb_ngrdi_mean",
         "rgb_yellow_mean", "rgb_yellow_p90", "rgb_fg_canvas_frac")


def check_mask(msk: np.ndarray) -> np.ndarray:
    if msk.ndim == 3:
        msk = msk[:, :, 0]
    bad = np.setdiff1d(np.unique(msk), list(CLASSES))
    if bad.size:
        raise ValueError(f"undocumented mask values {bad.tolist()}")
    return msk


def canvas_geometry(h: int, w: int, target_hw=TARGET_HW):
    """Identical arithmetic to image_loader.resize_aspect_preserve."""
    th, tw = target_hw
    scale = min(tw / max(w, 1), th / max(h, 1))
    new_w, new_h = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    return new_w, new_h, (th - new_h) // 2, (tw - new_w) // 2


def resize_indicator(ind: np.ndarray, target_hw=TARGET_HW) -> np.ndarray:
    """Resize a full-resolution 0/1 indicator onto the canvas with the historical geometry and PIL bilinear filter."""
    h, w = ind.shape
    new_w, new_h, y0, x0 = canvas_geometry(h, w, target_hw)
    r = np.asarray(Image.fromarray(ind.astype(np.float32), mode="F").resize((new_w, new_h), resample=Image.BILINEAR))
    out = np.zeros(target_hw, np.float32); out[y0:y0 + new_h, x0:x0 + new_w] = r
    return out


def _stats(px: np.ndarray, fg_frac: float) -> np.ndarray:
    """Same 14 statistics and formulas as image_loader.extract_rgb_handcrafted_features (px in [0, 1], float32)."""
    r, g, b = px[:, 0], px[:, 1], px[:, 2]
    exg = 2.0 * g - r - b
    vari = (g - r) / np.maximum(g + r - b, 1e-4)
    ngrdi = (g - r) / np.maximum(g + r, 1e-4)
    yellow_idx = (r + g) * 0.5 - b
    return np.array([float(np.mean(r)), float(np.std(r)), float(np.mean(g)), float(np.std(g)),
                     float(np.mean(b)), float(np.std(b)), float(np.mean(exg)), float(np.std(exg)),
                     float(np.percentile(exg, 10)), float(np.mean(vari)), float(np.mean(ngrdi)),
                     float(np.mean(yellow_idx)), float(np.percentile(yellow_idx, 90)), float(fg_frac)], dtype=np.float32)


def healthy_features_arrays(rgb: np.ndarray, msk: np.ndarray, target_hw=TARGET_HW, suppress_marks: bool = True,
                            dilate_px: int = DILATE_PX) -> Tuple[np.ndarray, dict]:
    """rgb: masked full-resolution image (uint8 HxWx3, as stored by the historical preprocessing); msk: class mask."""
    msk = check_mask(msk)
    if rgb.shape[:2] != msk.shape:
        raise ValueError("image / mask dimension mismatch")
    dmg = np.isin(msk, DAMAGE_CLASSES)
    dmg_d = ndimage.binary_dilation(dmg, iterations=dilate_px) if (dilate_px and dmg.any()) else dmg
    from src.data.image_loader import resize_aspect_preserve
    canvas = resize_aspect_preserve(rgb, target_hw=target_hw)
    if suppress_marks:
        canvas, _ = suppress_white_marks_constrained(canvas)
    hwc = canvas.astype(np.float32) / 255.0
    fg = hwc.max(axis=-1) > 0.04
    excl = resize_indicator(dmg_d, target_hw) > 0 if dmg_d.any() else np.zeros(fg.shape, bool)
    sel = fg & ~excl
    info = dict(full_px_leaf=int((msk > 0).sum()), full_px_damage=int(dmg.sum()), full_px_damage_dilated=int((dmg_d & (msk > 0)).sum()),
                canvas_fg=int(fg.sum()), canvas_excluded=int((fg & excl).sum()), canvas_selected=int(sel.sum()))
    info["canvas_excluded_frac"] = info["canvas_excluded"] / max(info["canvas_fg"], 1)
    info["empty_healthy"] = bool(not sel.any())
    if not sel.any():
        return np.full(len(NAMES), np.nan, np.float32), info
    return _stats(hwc[sel], float(np.mean(fg))), info


def healthy_features(img_rel: str, mask_rel: str, base: Path = ROOT, **kw) -> Tuple[np.ndarray, dict]:
    with Image.open(base / img_rel) as im:
        rgb = np.asarray(im.convert("RGB"), dtype=np.uint8)   # same read as image_loader.load_processed_rgb
    with Image.open(base / mask_rel) as mk:
        msk = np.asarray(mk)
    return healthy_features_arrays(rgb, msk, **kw)


def add_causal_deltas(X: np.ndarray, samples) -> Tuple[np.ndarray, list]:
    """Same causal delta construction as images.rgb_features (previous origin of the same leaf; 0 and has_hist=0 if none)."""
    import pandas as pd
    s = samples.reset_index(drop=True).assign(_i=np.arange(len(samples)))
    s["_t"] = pd.to_datetime(s.t0)
    prev = s.sort_values(["leaf_UID", "_t"]).groupby("leaf_UID")._i.shift(1)
    D = np.zeros_like(X); H = np.zeros((len(s), 1), np.float32)
    for i, p in prev.items():
        if pd.notna(p):
            D[s.loc[i, "_i"]] = X[s.loc[i, "_i"]] - X[int(p)]; H[s.loc[i, "_i"]] = 1
    return np.hstack([X, D, H]), [f"rgb_{n}" for n in NAMES] + [f"rgbd_{n}" for n in NAMES] + ["rgb_has_hist"]
