"""
RGB Image & Mask Inventory, Integrity Verification, and Contact Sheet Generator
Project: Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction
"""

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image, ImageOps


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


def scan_images(root_dir: Path, dataset_name: str, role: str) -> tuple[pd.DataFrame, list[dict]]:
    """Scan a directory recursively for images, verify integrity, dimensions, and SHA-256 duplicates."""
    rows = []
    corrupted = []
    if not root_dir.exists():
        return pd.DataFrame(), corrupted

    for p in sorted(root_dir.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in IMAGE_EXTS:
            continue
        if ".git" in p.parts:
            continue
        rel = p.relative_to(root_dir)
        size_bytes = p.stat().st_size
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        sha = h.hexdigest()

        width = height = None
        mode = fmt = None
        exif_dt = None
        is_corrupt = False
        err_msg = ""

        try:
            with Image.open(p) as im:
                im.verify()
            with Image.open(p) as im:
                width, height = im.size
                mode = im.mode
                fmt = im.format
                exif = im.getexif()
                if exif:
                    exif_dt = exif.get(36867) or exif.get(306)
        except Exception as exc:
            is_corrupt = True
            err_msg = str(exc)
            corrupted.append({"dataset": dataset_name, "path": str(p), "error": err_msg})

        # Naming consistency check for ETH files: YYYYMMDD_HHMMSS_ESWW00X_N.{JPG|png}
        naming_ok = True
        if dataset_name.startswith("ETH_"):
            naming_ok = bool(re.match(r"^\d{8}_\d{6}_ESWW\d+_\d+\.(JPG|jpg|png)$", p.name))

        rows.append({
            "dataset": dataset_name,
            "role": role,
            "rel_path": str(rel).replace("\\", "/"),
            "filename": p.name,
            "ext": p.suffix.lower(),
            "format": fmt,
            "mode": mode,
            "width": width,
            "height": height,
            "size_bytes": size_bytes,
            "sha256": sha,
            "exif_datetime": str(exif_dt) if exif_dt else None,
            "naming_consistent": naming_ok,
            "is_corrupt": is_corrupt,
            "label_folder": rel.parts[-2] if len(rel.parts) >= 2 else "",
        })

    return pd.DataFrame(rows), corrupted


def make_contact_sheet(image_paths: list[Path], titles: list[str], out_path: Path, ncols: int = 4, thumb_size=(360, 240), suptitle: str = ""):
    """Generate a clean contact sheet PNG for visual verification."""
    if not image_paths:
        return
    n = len(image_paths)
    nrows = (n + ncols - 1) // ncols
    fig, axes = plt.subplots(nrows, ncols, figsize=(ncols * 3.6, nrows * 2.6))
    if nrows == 1 and ncols == 1:
        axes = [[axes]]
    elif nrows == 1:
        axes = [axes]
    elif ncols == 1:
        axes = [[ax] for ax in axes]

    for idx in range(nrows * ncols):
        r, c = divmod(idx, ncols)
        ax = axes[r][c]
        ax.axis("off")
        if idx < n:
            try:
                with Image.open(image_paths[idx]) as im:
                    im = ImageOps.exif_transpose(im).convert("RGB")
                    im.thumbnail(thumb_size)
                    ax.imshow(im)
                ax.set_title(titles[idx], fontsize=8)
            except Exception as exc:
                ax.set_title(f"ERR: {exc}", fontsize=7)

    if suptitle:
        fig.suptitle(suptitle, fontsize=11, fontweight="bold")
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main():
    base = Path(__file__).resolve().parent.parent
    eth_root = base / "data/raw/longitudinal/eth_739194"
    pdoc_root = base / "data/extracted/rgb/PlantDoc-Dataset-master"
    if not pdoc_root.exists():
        pdoc_root = base / "data/raw/rgb/PlantDoc-Dataset"
    out_proc = base / "data/processed/images"
    out_proc.mkdir(parents=True, exist_ok=True)

    dfs = []
    all_corrupted = []

    # 1. ETH raw 45MP images
    df_raw, corr = scan_images(eth_root / "raw", "ETH_739194_raw", "raw_full_frame_rgb")
    dfs.append(df_raw); all_corrupted.extend(corr)

    # 2. ETH aligned piecewise RGB crops (result/piecewise)
    reg_imgs = []
    for p in sorted((eth_root / "processed/reg").glob("*/result/piecewise/*.JPG")):
        reg_imgs.append(p)
    df_reg, corr = scan_images(eth_root / "processed/reg", "ETH_739194_reg", "aligned_rgb_and_masks")
    dfs.append(df_reg); all_corrupted.extend(corr)

    # 3. ETH ts instance masks
    df_ts, corr = scan_images(eth_root / "processed/ts", "ETH_739194_ts", "instance_masks")
    dfs.append(df_ts); all_corrupted.extend(corr)

    # 4. PlantDoc supplementary RGB
    df_pdoc, corr = scan_images(pdoc_root, "PlantDoc_RGB", "supplementary_classification_detection")
    dfs.append(df_pdoc); all_corrupted.extend(corr)

    full_df = pd.concat([d for d in dfs if not d.empty], ignore_index=True)
    full_df.to_csv(out_proc / "image_inventory.csv", index=False)

    # Compute exact summary stats per dataset + subcategory
    summary = {}
    for ds_name, sub in full_df.groupby("dataset"):
        # For ETH_739194_reg separate RGB (.JPG) vs masks (.png)
        dup_groups = sub.groupby("sha256").size()
        exact_dups = int((dup_groups > 1).sum())
        dup_extra_files = int((dup_groups[dup_groups > 1] - 1).sum())
        summary[ds_name] = {
            "total_files": int(len(sub)),
            "corrupted": int(sub["is_corrupt"].sum()),
            "extensions": {k: int(v) for k, v in sub["ext"].value_counts().items()},
            "formats": {str(k): int(v) for k, v in sub["format"].value_counts(dropna=False).items()},
            "modes": {str(k): int(v) for k, v in sub["mode"].value_counts(dropna=False).items()},
            "unique_dimensions": [f"{int(w)}x{int(h)} ({c})" for (w, h), c in sub.groupby(["width", "height"]).size().sort_values(ascending=False).head(8).items()],
            "duplicate_sha256_groups": exact_dups,
            "duplicate_extra_copies": dup_extra_files,
            "naming_inconsistent_count": int((~sub["naming_consistent"]).sum()),
            "total_size_mb": round(float(sub["size_bytes"].sum()) / 1e6, 2),
        }
        if ds_name == "ETH_739194_reg":
            rgb_sub = sub[sub["ext"] == ".jpg"]
            msk_sub = sub[sub["ext"] == ".png"]
            summary["ETH_739194_reg_aligned_rgb"] = {
                "count": int(len(rgb_sub)),
                "unique_dimensions": [f"{int(w)}x{int(h)} ({c})" for (w, h), c in rgb_sub.groupby(["width", "height"]).size().sort_values(ascending=False).head(8).items()],
                "exif_present": int(rgb_sub["exif_datetime"].notna().sum()),
            }
            summary["ETH_739194_reg_aligned_masks"] = {
                "count": int(len(msk_sub)),
                "unique_dimensions": [f"{int(w)}x{int(h)} ({c})" for (w, h), c in msk_sub.groupby(["width", "height"]).size().sort_values(ascending=False).head(8).items()],
            }
        if ds_name == "PlantDoc_RGB":
            summary["PlantDoc_classes"] = {str(k): int(v) for k, v in sub["label_folder"].value_counts().items()}

    # Generate contact sheets
    # A. Longitudinal progression contact sheet for ESWW0070173_4 (pre-lesion -> symptomatic)
    seq1 = sorted((eth_root / "processed/reg/ESWW0070173_4/result/piecewise").glob("*.JPG"))
    if seq1:
        step = max(1, len(seq1) // 8)
        picks = seq1[::step][:8]
        make_contact_sheet(
            picks,
            [p.name[:15] for p in picks],
            out_proc / "contact_sheet_eth_ESWW0070173_4_progression.png",
            ncols=4,
            suptitle="ETH 739194 Longitudinal Progression: ESWW0070173_4 (TAIFUN, 0FI1, 2023)",
        )

    # B. Longitudinal progression contact sheet for ESWW0090025_4 (2024)
    seq2 = sorted((eth_root / "processed/reg/ESWW0090025_4/result/piecewise").glob("*.JPG"))
    if seq2:
        step = max(1, len(seq2) // 8)
        picks2 = seq2[::step][:8]
        make_contact_sheet(
            picks2,
            [p.name[:15] for p in picks2],
            out_proc / "contact_sheet_eth_ESWW0090025_4_progression.png",
            ncols=4,
            suptitle="ETH 739194 Longitudinal Progression: ESWW0090025_4 (ARINA, 0FI1, 2024)",
        )

    # C. PlantDoc supplementary sample contact sheet
    pdoc_train = pdoc_root / "train"
    if pdoc_train.exists():
        picks_pd = []
        titles_pd = []
        for cls_dir in sorted(pdoc_train.iterdir()):
            if cls_dir.is_dir():
                imgs = [x for x in cls_dir.iterdir() if x.suffix.lower() in IMAGE_EXTS]
                if imgs and len(picks_pd) < 12:
                    picks_pd.append(imgs[0])
                    titles_pd.append(cls_dir.name[:24])
        make_contact_sheet(
            picks_pd,
            titles_pd,
            out_proc / "contact_sheet_plantdoc_samples.png",
            ncols=4,
            suptitle="PlantDoc Supplementary Field RGB Samples",
        )

    report = {"summary": summary, "corrupted_files": all_corrupted}
    (out_proc / "image_audit_summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
