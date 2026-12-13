"""Stage G read-only diagnostic: resizing boundary effect of the healthy-pixel (class-42) features (G1-E1).

For each of the 2,023 origins, on the historical 96x384 canvas:
  * NN mask: the class mask resized with PIL NEAREST using the identical geometry as the RGB canvas (valid classes only).
  * Alignment: IoU of (NN mask > 0) with the historical RGB foreground (max(RGB)/255 > 0.04).
  * Bilinear mixing: canvas pixels labelled class 42 in the NN mask whose bilinear RGB resampling footprint contains
    damage pixels (undilated damage indicator resized with the same bilinear filter > 0). These are "class-42" pixels
    whose resized colour mixes in damaged-pixel colour.
  * JPEG + footprint: the same with the damage indicator dilated by 8 px (the exclusion rule used by images_g).
  * Features from NN class-42 pixels (naive rule) vs the images_g rule vs the historical whole-leaf features.
Writes runs/recovery_v2/stageG/diag/resize_boundary.csv and resize_boundary_summary.json. No model fitting.
"""
from pathlib import Path
import sys, json
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
from PIL import Image
from scipy import ndimage
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from src.data.image_loader import resize_aspect_preserve, suppress_white_marks_constrained
from src.recovery_v2.images_g import check_mask, canvas_geometry, resize_indicator, _stats, DAMAGE_CLASSES, HEALTHY, DILATE_PX, TARGET_HW

OUT = ROOT / "runs/recovery_v2/stageG/diag"
M = pd.read_csv(ROOT / "runs/recovery_v2/data_quality/image_mask_reconciliation.csv")
P = pd.read_csv(ROOT / "runs/recovery_v2/data_quality/preprocess_manifest.csv")
H = np.load(ROOT / "runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz", allow_pickle=True)["X"]
R42 = np.load(ROOT / "runs/recovery_v2/stageG/features/rgb_healthy42_full_cohort.npz", allow_pickle=True)["X"]


def nn_mask(msk):
    h, w = msk.shape; nw, nh, y0, x0 = canvas_geometry(h, w)
    r = np.asarray(Image.fromarray(msk).resize((nw, nh), resample=Image.NEAREST))
    out = np.zeros(TARGET_HW, np.uint8); out[y0:y0 + nh, x0:x0 + nw] = r
    return out


def one(i):
    with Image.open(ROOT / P.image_path[i]) as im: rgb = np.asarray(im.convert("RGB"), dtype=np.uint8)
    with Image.open(ROOT / M.mask_path[i].replace("\\", "/")) as mk: msk = check_mask(np.asarray(mk))
    canvas, _ = suppress_white_marks_constrained(resize_aspect_preserve(rgb))
    hwc = canvas.astype(np.float32) / 255; fg = hwc.max(-1) > 0.04
    nm = nn_mask(msk); valid = set(np.unique(nm).tolist()) <= {0, 42, 85, 127, 170, 212, 255}
    dmg = np.isin(msk, DAMAGE_CLASSES)
    mix = resize_indicator(dmg) > 0 if dmg.any() else np.zeros(fg.shape, bool)
    excl = resize_indicator(ndimage.binary_dilation(dmg, iterations=DILATE_PX)) > 0 if dmg.any() else np.zeros(fg.shape, bool)
    c42 = (nm == HEALTHY) & fg
    iou = (fg & (nm > 0)).sum() / max((fg | (nm > 0)).sum(), 1)
    v_nn = _stats(hwc[c42], float(fg.mean())) if c42.any() else np.full(14, np.nan)
    return dict(row=i, nn_classes_valid=valid, iou_fg_vs_nnmask=float(iou), canvas_fg=int(fg.sum()), nn_class42_fg=int(c42.sum()),
                nn_damage_fg=int((np.isin(nm, DAMAGE_CLASSES) & fg).sum()),
                nn42_mixed_bilinear=int((c42 & mix).sum()), nn42_mixed_dilated=int((c42 & excl).sum()),
                **{f"nn_{j}": float(v_nn[j]) for j in range(13)})


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex: R = pd.DataFrame(list(ex.map(one, range(len(M)))))
    R["frac42_mixed_bilinear"] = R.nn42_mixed_bilinear / R.nn_class42_fg
    R["frac42_mixed_dilated"] = R.nn42_mixed_dilated / R.nn_class42_fg
    nn = R[[f"nn_{j}" for j in range(13)]].values
    R["maxabs_nn42_minus_r42"] = np.abs(nn - R42[:, :13]).max(1); R["maxabs_nn42_minus_hist"] = np.abs(nn - H[:, :13]).max(1)
    R["maxabs_r42_minus_hist"] = np.abs(R42[:, :13] - H[:, :13]).max(1)
    R.to_csv(OUT / "resize_boundary.csv", index=False)
    dam = R.nn_damage_fg > 0
    q = lambda s: dict(mean=float(s.mean()), median=float(s.median()), p90=float(s.quantile(.9)), max=float(s.max()))
    names = ["r_mean", "r_std", "g_mean", "g_std", "b_mean", "b_std", "exg_mean", "exg_std", "exg_p10", "vari_mean", "ngrdi_mean", "yellow_mean", "yellow_p90"]
    sd = H[:, :13].std(0)
    shift = {n: dict(nn42_minus_hist_sd_units=float(np.abs(nn[:, j] - H[:, j]).mean() / sd[j]), r42_minus_hist_sd_units=float(np.abs(R42[:, j] - H[:, j]).mean() / sd[j]),
                     nn42_minus_r42_sd_units=float(np.abs(nn[:, j] - R42[:, j]).mean() / sd[j])) for j, n in enumerate(names)}
    summ = dict(n=len(R), all_nn_classes_valid=bool(R.nn_classes_valid.all()), iou_fg_vs_nnmask=q(R.iou_fg_vs_nnmask),
                origins_with_damage_on_canvas_nn=int(dam.sum()),
                frac_class42_pixels_mixed_by_bilinear=q(R.frac42_mixed_bilinear), frac_class42_pixels_mixed_incl_jpeg_margin=q(R.frac42_mixed_dilated),
                origins_with_any_mixed_class42=int((R.nn42_mixed_bilinear > 0).sum()),
                mean_abs_feature_shift_in_sd_units=shift)
    json.dump(summ, open(OUT / "resize_boundary_summary.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in summ.items() if k != "mean_abs_feature_shift_in_sd_units"}, indent=1))
    print(pd.DataFrame(shift).T.round(4))
