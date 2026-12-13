"""Checks for src/recovery_v2/images_g.py. Images and masks are SYNTHETIC unless a test says it reads the real cohort."""
from pathlib import Path
import numpy as np, pandas as pd, pytest
from PIL import Image
from src.recovery_v2.images_g import (healthy_features_arrays, check_mask, CLASSES, DAMAGE_CLASSES, HEALTHY, NAMES,
                                      resize_indicator, canvas_geometry)
from src.data.image_loader import extract_rgb_handcrafted_features, resize_aspect_preserve

ROOT = Path(__file__).resolve().parents[2]


def _leaf(h=300, w=1800, seed=0):
    rng = np.random.default_rng(seed)
    msk = np.zeros((h, w), np.uint8); msk[60:240, 100:1700] = HEALTHY
    rgb = np.zeros((h, w, 3), np.uint8)
    base = np.array([70, 120, 60]) + rng.integers(-15, 15, (h, w, 3))
    rgb[msk > 0] = np.clip(base[msk > 0], 0, 255)
    return rgb, msk


def test_documented_classes():
    assert CLASSES == {0: "background", 42: "healthy_leaf", 85: "lesion", 127: "insect_damage",
                       170: "powdery_mildew", 212: "pycnidia", 255: "rust"}
    assert set(DAMAGE_CLASSES) == {85, 127, 170, 212, 255} and HEALTHY not in DAMAGE_CLASSES


def test_unknown_mask_value_raises():
    _, msk = _leaf(); msk[100, 500] = 99
    with pytest.raises(ValueError):
        check_mask(msk)


def test_empty_healthy_region_gives_nan_and_flag():
    rgb, msk = _leaf(); msk[msk == HEALTHY] = 85
    v, info = healthy_features_arrays(rgb, msk, suppress_marks=False)
    assert np.isnan(v).all() and info["empty_healthy"] and info["canvas_selected"] == 0


def test_invariant_to_colours_of_excluded_pixels():
    rgb, msk = _leaf()
    for c, (y0, x0) in zip(DAMAGE_CLASSES, [(100, 300), (120, 600), (150, 900), (180, 1200), (90, 1500)]):
        msk[y0:y0 + 25, x0:x0 + 40] = c
    v1, i1 = healthy_features_arrays(rgb, msk, suppress_marks=True)
    rgb2 = rgb.copy(); dmg = np.isin(msk, DAMAGE_CLASSES)
    rgb2[dmg] = np.random.default_rng(9).integers(1, 255, (int(dmg.sum()), 3))
    v2, i2 = healthy_features_arrays(rgb2, msk, suppress_marks=True)
    assert np.array_equal(v1, v2) and i1 == i2 and i1["canvas_excluded"] > 0


def test_equals_historical_features_when_mask_has_only_healthy_class(tmp_path):
    rgb, msk = _leaf()
    rel = "rgb/images/syn.jpg"; (tmp_path / "rgb/images").mkdir(parents=True)
    Image.fromarray(rgb).save(tmp_path / rel, format="JPEG", quality=95)
    with Image.open(tmp_path / rel) as im:
        rgb_j = np.asarray(im.convert("RGB"), dtype=np.uint8)
    hist, names = extract_rgb_handcrafted_features(rel, base=tmp_path, target_hw=(96, 384), suppress_marks=True)
    v, info = healthy_features_arrays(rgb_j, msk, suppress_marks=True)
    assert tuple(names) == NAMES and np.array_equal(v, hist) and info["canvas_excluded"] == 0


def test_excluded_pixel_accounting():
    rgb, msk = _leaf(); msk[100:140, 400:480] = 85
    v, info = healthy_features_arrays(rgb, msk, suppress_marks=False)
    assert info["full_px_damage"] == 40 * 80
    assert info["full_px_damage_dilated"] > info["full_px_damage"]
    assert info["canvas_excluded"] + info["canvas_selected"] == info["canvas_fg"]
    assert np.isclose(info["canvas_excluded_frac"], info["canvas_excluded"] / info["canvas_fg"])
    assert np.isfinite(v).all()


def test_indicator_geometry_matches_historical_resize():
    ind = np.zeros((300, 1800), np.uint8); ind[60:240, 100:1700] = 1
    a = resize_indicator(ind) > 0
    b = resize_aspect_preserve(np.repeat(ind[:, :, None] * 255, 3, 2)).max(-1) > 0
    assert (b & ~a).sum() == 0  # float-mode support covers every canvas pixel the uint8 RGB resize touches
    nw, nh, y0, x0 = canvas_geometry(300, 1800)
    assert a[:y0].sum() == 0 and a[y0 + nh:].sum() == 0


@pytest.mark.skipif(not (ROOT / "runs/recovery_v2/stageG/diag/origin_mask_classes.csv").exists(), reason="real cohort data absent")
def test_real_undamaged_origins_reproduce_historical_features():
    """Reads the REAL cohort: origins with no damage pixels must reproduce the cached historical features exactly."""
    from src.recovery_v2.images_g import healthy_features
    M = pd.read_csv(ROOT / "runs/recovery_v2/data_quality/image_mask_reconciliation.csv")
    P = pd.read_csv(ROOT / "runs/recovery_v2/data_quality/preprocess_manifest.csv")
    D = pd.read_csv(ROOT / "runs/recovery_v2/stageG/diag/origin_mask_classes.csv")
    X = np.load(ROOT / "runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz", allow_pickle=True)["X"]
    clean = np.flatnonzero((D.px_lesion + D.px_insect + D.px_pycnidia + D.px_rust + D.px_mildew).values == 0)[:8]
    for i in clean:
        v, info = healthy_features(P.image_path[i], M.mask_path[i].replace("\\", "/"))
        assert np.array_equal(v, X[i, :14].astype(np.float32)) and info["canvas_excluded"] == 0
