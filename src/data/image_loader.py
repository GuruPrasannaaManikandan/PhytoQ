"""Aspect-preserving leaf RGB image loader with runtime anti-leakage checks.

Enforces two Phase 3 audit requirements:
1. Never reads or exposes class-ID segmentation masks (`mask_path` or `raw_aligned_mask_path`).
2. Preserves elongated leaf geometry (`~4:1` aspect ratio) and provides an optional
   constrained neutral-chroma + outer-edge-band white-mark suppression (`Strategy S4`)
   to avoid masking sunlit specular leaf veins (`Phase 3 Issue 3`).
"""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image
from scipy import ndimage

from src.data.config import PROJECT_ROOT

IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def assert_non_mask_path(rel_path: str | Path) -> None:
    """Reject any path pointing into segmentation mask directories."""
    p_str = str(rel_path).replace("\\", "/").lower()
    if "/masks/" in p_str or "/mask_aligned/" in p_str or p_str.endswith(".png"):
        # Processed RGBs are .jpg under data/processed/rgb/images/
        if "/rgb/images/" not in p_str:
            raise ValueError(f"Runtime leakage guard blocked mask-like image path: {rel_path}")


def resize_aspect_preserve(
    rgb_arr: np.ndarray,
    target_hw: Tuple[int, int] = (96, 384),
) -> np.ndarray:
    """Resize RGB array to fit inside `target_hw` with zero padding on bottom/right/center."""
    th, tw = target_hw
    h, w = rgb_arr.shape[:2]
    scale = min(tw / max(w, 1), th / max(h, 1))
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))

    resized = Image.fromarray(rgb_arr, mode="RGB").resize((new_w, new_h), resample=Image.BILINEAR)
    canvas = np.zeros((th, tw, 3), dtype=np.uint8)
    y0 = (th - new_h) // 2
    x0 = (tw - new_w) // 2
    canvas[y0 : y0 + new_h, x0 : x0 + new_w] = np.asarray(resized, dtype=np.uint8)
    return canvas


def suppress_white_marks_constrained(
    rgb_arr: np.ndarray,
    chroma_max_diff: int = 25,
    min_channel_val: int = 180,
    min_mean_val: int = 200,
    edge_band_frac: float = 0.22,
    max_cc_area_frac: float = 0.015,
) -> Tuple[np.ndarray, int]:
    """Suppress white ink alignment dots without erasing sunlit vein glare (`Strategy S4`).

    Criteria applied simultaneously:
      - Foreground pixel (`max(R,G,B) > 12`)
      - Neutral white chroma (`max(R,G,B) - min(R,G,B) < chroma_max_diff` and bright)
      - Outer margin band (within top/bottom `edge_band_frac` of foreground vertical span)
      - Compact connected component (`area <= max_cc_area_frac * fg_area`)
    Detected pixels are smoothly replaced by the global non-mark leaf median color
    so no black cutout artifact is introduced.
    """
    arr = rgb_arr.copy()
    fg = arr.max(axis=-1) > 12
    fg_area = int(fg.sum())
    if fg_area == 0:
        return arr, 0

    cmax = arr.max(axis=-1).astype(np.int16)
    cmin = arr.min(axis=-1).astype(np.int16)
    cmean = arr.mean(axis=-1)
    bright_neutral = (
        fg
        & (cmin >= min_channel_val)
        & (cmean >= min_mean_val)
        & ((cmax - cmin) < chroma_max_diff)
    )
    if not np.any(bright_neutral):
        return arr, 0

    # Vertical foreground bounds per column -> top/bottom edge band
    h, w = fg.shape
    ys = np.arange(h, dtype=np.float32)[:, None]
    y_min = np.where(fg, ys, h).min(axis=0, keepdims=True)
    y_max = np.where(fg, ys, -1.0).max(axis=0, keepdims=True)
    span = np.maximum(y_max - y_min, 1.0)
    y_rel = (ys - y_min) / span
    in_edge_band = fg & ((y_rel <= edge_band_frac) | (y_rel >= (1.0 - edge_band_frac)))

    cand = bright_neutral & in_edge_band
    if not np.any(cand):
        return arr, 0

    # Dilate by 1 px to capture anti-aliased white-dot fringe, then filter compact blobs
    labeled, n_comp = ndimage.label(cand, structure=np.ones((3, 3), dtype=int))
    max_area = max(32, int(round(max_cc_area_frac * fg_area)))
    sizes = np.bincount(labeled.ravel())
    keep_ids = np.where((sizes > 0) & (sizes <= max_area))[0]
    keep_ids = keep_ids[keep_ids != 0]
    if len(keep_ids) == 0:
        return arr, 0

    dot_mask = np.isin(labeled, keep_ids)
    dot_mask = ndimage.binary_dilation(dot_mask, iterations=1) & fg
    clean_fg = fg & (~dot_mask)
    if np.any(clean_fg):
        fill_rgb = np.median(arr[clean_fg], axis=0).astype(np.uint8)
    else:
        fill_rgb = np.array([75, 102, 79], dtype=np.uint8)

    n_suppressed = int(dot_mask.sum())
    arr[dot_mask] = fill_rgb
    return arr, n_suppressed


def load_processed_rgb(
    rel_path: str,
    base: Path = PROJECT_ROOT,
    target_hw: Tuple[int, int] = (96, 384),
    suppress_marks: bool = False,
) -> np.ndarray:
    """Load leaf-masked RGB image resized to `target_hw` in float32 CHW [0, 1] scale."""
    assert_non_mask_path(rel_path)
    full_path = base / rel_path
    with Image.open(full_path) as im:
        rgb = np.asarray(im.convert("RGB"), dtype=np.uint8)

    # Downsample to target_hw first when suppressing compact marks for fast & uniform morphology
    canvas = resize_aspect_preserve(rgb, target_hw=target_hw)
    if suppress_marks:
        canvas, _ = suppress_white_marks_constrained(canvas)

    chw = np.transpose(canvas.astype(np.float32) / 255.0, (2, 0, 1))
    return chw


def extract_rgb_handcrafted_features(
    rel_path: str,
    base: Path = PROJECT_ROOT,
    target_hw: Tuple[int, int] = (96, 384),
    suppress_marks: bool = False,
) -> Tuple[np.ndarray, Tuple[str, ...]]:
    """Extract low-level vegetation color/texture descriptors from leaf-masked RGB."""
    chw = load_processed_rgb(rel_path, base=base, target_hw=target_hw, suppress_marks=suppress_marks)
    hwc = np.transpose(chw, (1, 2, 0))
    fg = hwc.max(axis=-1) > 0.04
    if not np.any(fg):
        vec = np.zeros(14, dtype=np.float32)
    else:
        px = hwc[fg]
        r, g, b = px[:, 0], px[:, 1], px[:, 2]
        exg = 2.0 * g - r - b
        vari = (g - r) / np.maximum(g + r - b, 1e-4)
        ngrdi = (g - r) / np.maximum(g + r, 1e-4)
        yellow_idx = (r + g) * 0.5 - b
        vec = np.array([
            float(np.mean(r)), float(np.std(r)),
            float(np.mean(g)), float(np.std(g)),
            float(np.mean(b)), float(np.std(b)),
            float(np.mean(exg)), float(np.std(exg)),
            float(np.percentile(exg, 10)),
            float(np.mean(vari)),
            float(np.mean(ngrdi)),
            float(np.mean(yellow_idx)),
            float(np.percentile(yellow_idx, 90)),
            float(np.mean(fg)),
        ], dtype=np.float32)

    names = (
        "rgb_r_mean", "rgb_r_std", "rgb_g_mean", "rgb_g_std", "rgb_b_mean", "rgb_b_std",
        "rgb_exg_mean", "rgb_exg_std", "rgb_exg_p10", "rgb_vari_mean", "rgb_ngrdi_mean",
        "rgb_yellow_mean", "rgb_yellow_p90", "rgb_fg_canvas_frac",
    )
    return vec, names
