"""
Image Verification, Leaf-Masking, and Preprocessing Script (Work 02)
Project: Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Risk Forecasting

For every pre-lesion sample in samples_labeled.csv:
1. Verifies raw aligned RGB and segmentation mask integrity and dimension parity.
2. Applies leaf mask (mask > 0) to zero out background pixels, eliminating the 2024 Frame-1
   blue-plate vs. Frame-2+ black-background shortcut artifact while preserving aspect ratio
   and native 0.03 mm/px spatial resolution.
3. Quantifies background artifact pixels removed and white-ink reference marker pixel fraction.
4. Saves processed copies to data/processed/rgb/images/ and data/processed/rgb/masks/
   without modifying original raw files.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageOps


def process_one(row_dict: dict, base: Path, out_img_dir: Path, out_msk_dir: Path) -> dict:
    sid = row_dict["sample_id"]
    rgb_src = base / row_dict["raw_aligned_rgb_path"]
    msk_src = base / row_dict["raw_aligned_mask_path"]

    with Image.open(rgb_src) as im:
        im.verify()
    with Image.open(msk_src) as mk:
        mk.verify()

    with Image.open(rgb_src) as im:
        rgb_im = ImageOps.exif_transpose(im).convert("RGB")
        rgb_arr = np.asarray(rgb_im, dtype=np.uint8)

    with Image.open(msk_src) as mk:
        msk_arr = np.asarray(mk)
        if msk_arr.ndim == 3:
            msk_arr = msk_arr[:, :, 0]

    h, w = rgb_arr.shape[:2]
    mh, mw = msk_arr.shape[:2]
    dim_match = (h == mh and w == mw)
    if not dim_match:
        raise ValueError(f"Dimension mismatch for {sid}: RGB {(w, h)} vs Mask {(mw, mh)}")

    leaf_fg = msk_arr > 0
    bg = ~leaf_fg
    # Measure non-black background (blue acrylic plate in 2024 Frame 1 or border artifacts)
    bg_nonblack_pct = float((rgb_arr[bg].mean(axis=1) > 15).mean() * 100.0) if bg.any() else 0.0

    # Zero out background pixels cleanly
    masked_rgb = rgb_arr.copy()
    masked_rgb[bg] = 0

    # Quantify bright white reference ink marks inside leaf region (documented, not destroyed)
    white_marks = leaf_fg & (masked_rgb[:, :, 0] > 210) & (masked_rgb[:, :, 1] > 210) & (masked_rgb[:, :, 2] > 210)
    white_mark_pct = float(white_marks.sum() / max(int(leaf_fg.sum()), 1) * 100.0)

    out_img_rel = f"data/processed/rgb/images/{sid}.jpg"
    out_msk_rel = f"data/processed/rgb/masks/{sid}.png"

    Image.fromarray(masked_rgb, mode="RGB").save(base / out_img_rel, format="JPEG", quality=95)
    Image.fromarray(msk_arr.astype(np.uint8), mode="L").save(base / out_msk_rel, format="PNG")

    return {
        "sample_id": sid,
        "image_path": out_img_rel,
        "mask_path": out_msk_rel,
        "img_width": w,
        "img_height": h,
        "aspect_ratio": round(w / max(h, 1), 4),
        "leaf_foreground_pct": round(float(leaf_fg.mean() * 100.0), 3),
        "bg_nonblack_removed_pct": round(bg_nonblack_pct, 3),
        "white_mark_pixel_pct": round(white_mark_pct, 4),
        "dim_match": dim_match,
    }


def make_qc_contact_sheet(df: pd.DataFrame, base: Path, out_path: Path):
    """Create a 4-sample QC sheet comparing Raw RGB, Processed Leaf-Masked RGB, and Mask."""
    # Pick samples where bg_nonblack_removed_pct > 5 (2024 Frame-1 blue plate) + 2023 samples
    blue_picks = df[df["bg_nonblack_removed_pct"] > 5.0].head(2)
    other_picks = df[df["bg_nonblack_removed_pct"] <= 5.0].head(4 - len(blue_picks))
    picks = pd.concat([blue_picks, other_picks]).head(4)

    fig, axes = plt.subplots(len(picks), 3, figsize=(15, 2.5 * len(picks)))
    if len(picks) == 1:
        axes = [axes]

    for idx, (_, r) in enumerate(picks.iterrows()):
        raw_im = Image.open(base / r["raw_aligned_rgb_path"]).convert("RGB")
        proc_im = Image.open(base / r["image_path"]).convert("RGB")
        msk_im = Image.open(base / r["mask_path"])
        raw_im.thumbnail((720, 240))
        proc_im.thumbnail((720, 240))
        msk_im.thumbnail((720, 240))

        axes[idx][0].imshow(raw_im)
        axes[idx][0].set_title(f"Raw Aligned: {r['sample_id']} (bg={r['bg_nonblack_removed_pct']:.1f}%)", fontsize=8)
        axes[idx][1].imshow(proc_im)
        axes[idx][1].set_title(f"Leaf-Masked RGB (marks={r['white_mark_pixel_pct']:.2f}%)", fontsize=8)
        axes[idx][2].imshow(msk_im, cmap="viridis", vmin=0, vmax=255)
        axes[idx][2].set_title(f"Mask (H3={r['label_H3']}, H5={r['label_H5']}, H7={r['label_H7']})", fontsize=8)
        for c in range(3):
            axes[idx][c].axis("off")

    fig.suptitle("Image Preprocessing QC: Raw Aligned vs. Leaf-Masked RGB vs. Segmentation Mask", fontsize=11, fontweight="bold")
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    base = args.project_dir
    out_img_dir = base / "data/processed/rgb/images"
    out_msk_dir = base / "data/processed/rgb/masks"
    out_img_dir.mkdir(parents=True, exist_ok=True)
    out_msk_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(base / "data/processed/metadata/samples_labeled.csv")
    records = df.to_dict(orient="records")

    results = []
    errors = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        fut_map = {ex.submit(process_one, r, base, out_img_dir, out_msk_dir): r["sample_id"] for r in records}
        for idx, fut in enumerate(as_completed(fut_map), 1):
            sid = fut_map[fut]
            try:
                results.append(fut.result())
            except Exception as exc:
                errors.append({"sample_id": sid, "error": str(exc)})
            if idx % 200 == 0 or idx == len(records):
                print(f"Preprocessed {idx}/{len(records)} images (errors={len(errors)})", flush=True)

    if errors:
        raise RuntimeError(f"Image preprocessing errors: {errors[:5]}")

    res_df = pd.DataFrame(results)
    merged = df.merge(res_df, on="sample_id", how="left")
    merged.to_csv(base / "data/processed/metadata/samples_images.csv", index=False)

    make_qc_contact_sheet(merged, base, base / "data/processed/images/qc_preprocessing_contact_sheet.png")
    print(f"Preprocessed {len(merged)} RGB+Mask pairs. Mean white mark %: {merged['white_mark_pixel_pct'].mean():.3f}%. Samples with >5% blue/non-black bg removed: {int((merged['bg_nonblack_removed_pct']>5).sum())}")


if __name__ == "__main__":
    main()
