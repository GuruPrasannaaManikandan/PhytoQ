"""Error analysis, cultivar/year breakdown, and LightLeafCNN Grad-CAM audit (Part 9 & 10)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from PIL import Image

from src.data.config import PHASE4_RESULTS_DIR, PROJECT_ROOT
from src.data.image_loader import IMAGENET_MEAN, IMAGENET_STD, load_processed_rgb, resize_aspect_preserve
from src.evaluation.metrics import compute_binary_metrics
from src.models.deep_models import RGBEndToEndCNNNet


def generate_gradcam_audit(base: Path = PROJECT_ROOT) -> None:
    """Compute Grad-CAM saliency panels on representative test & Phase-3 flagged samples."""
    manifest = pd.read_csv(
        base / "data/processed/phase4/phase4_sample_manifest.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    ckpt = base / "runs/phase4/primary_plot_grouped_H3_E2_lightcnn_s42.pt"
    if not ckpt.exists():
        print(f"Skipping Grad-CAM audit; checkpoint missing: {ckpt}")
        return

    model = RGBEndToEndCNNNet(hidden_dim=48, dropout=0.3)
    model.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True))
    model.eval()

    # Representative samples: margin lesion (>=1000 px), incipient sym0, insect halo, pure n85==0 TP/FP
    target_prefixes = [
        "ESWW0070105_7__20230530_131045",  # margin lesion >= 1000 px
        "ESWW0090053_3__20240618_135545",  # incipient sym0 max_cc=888
        "ESWW0070250_2__20230620_154350",  # insect halo
    ]
    chosen = manifest[manifest["sample_id"].isin(target_prefixes)].copy()
    # Add first pure n85 == 0 H3 positive from test split
    pure_test_pos = manifest[(manifest["split"] == "test") & manifest["in_S3b"] & (manifest["label_H3"] == 1)].head(1)
    chosen = pd.concat([chosen, pure_test_pos], ignore_index=True)

    mean_t = torch.from_numpy(IMAGENET_MEAN).view(1, 3, 1, 1)
    std_t = torch.from_numpy(IMAGENET_STD).view(1, 3, 1, 1)

    fig_dir = base / "docs/phase4/figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(len(chosen), 2, figsize=(13, 3.0 * len(chosen)), dpi=150)
    if len(chosen) == 1:
        axes = axes[None, :]

    summary_rows: List[dict] = []
    for idx, row in chosen.iterrows():
        chw = load_processed_rgb(row["image_path"], base=base, target_hw=(96, 384), suppress_marks=True)
        img_vis = np.transpose(chw, (1, 2, 0))
        x_in = ((torch.from_numpy(chw).unsqueeze(0) - mean_t) / std_t).requires_grad_(True)

        # Forward through LightLeafCNN retaining fmap gradient
        h1 = model.cnn.block1(x_in)
        h2 = model.cnn.block2(h1)
        h3 = model.cnn.block3(h2)
        fmap = model.cnn.block4(h3)
        fmap.retain_grad()
        emb = 0.5 * (fmap.mean(dim=(-2, -1)) + fmap.amax(dim=(-2, -1)))
        logit = model.head(emb).squeeze()
        prob = float(torch.sigmoid(logit).item())

        model.zero_grad()
        logit.backward()
        grads = fmap.grad.detach()[0]  # (D, 6, 24)
        acts = fmap.detach()[0]
        weights = grads.mean(dim=(-2, -1), keepdim=True)
        cam = torch.relu((weights * acts).sum(dim=0)).unsqueeze(0).unsqueeze(0)
        cam_up = F.interpolate(cam, size=(96, 384), mode="bilinear", align_corners=False)[0, 0].numpy()
        cam_up = cam_up / max(cam_up.max(), 1e-6)

        # Check overlap of top-20% Grad-CAM saliency against mask==85 and mask==127 (offline audit only!)
        with Image.open(base / row["mask_path"]) as mk:
            m_arr = np.asarray(mk)
            if m_arr.ndim == 3:
                m_arr = m_arr[:, :, 0]
        # Resize mask with NEAREST interpolation so integer class IDs (85, 127) stay exact
        mh, mw = m_arr.shape[:2]
        scale = min(384 / max(mw, 1), 96 / max(mh, 1))
        nw, nh = max(1, int(round(mw * scale))), max(1, int(round(mh * scale)))
        m_small = Image.fromarray(m_arr.astype(np.uint8), mode="L").resize((nw, nh), resample=Image.NEAREST)
        m_res = np.zeros((96, 384), dtype=np.uint8)
        y0, x0 = (96 - nh) // 2, (384 - nw) // 2
        m_res[y0 : y0 + nh, x0 : x0 + nw] = np.asarray(m_small, dtype=np.uint8)
        hot = cam_up >= np.percentile(cam_up, 80)
        hot_85_overlap = float((m_res == 85)[hot].mean()) if hot.any() else 0.0
        hot_127_overlap = float((m_res == 127)[hot].mean()) if hot.any() else 0.0

        summary_rows.append({
            "sample_id": row["sample_id"],
            "split": row["split"],
            "label_H3": None if pd.isna(row["label_H3"]) else int(row["label_H3"]),
            "pred_prob_H3": round(prob, 4),
            "n85": int(row["n85"]),
            "n127": int(row["n127"]),
            "top20pct_cam_on_mask85": round(hot_85_overlap, 4),
            "top20pct_cam_on_mask127": round(hot_127_overlap, 4),
        })

        axes[idx, 0].imshow(img_vis)
        axes[idx, 0].set_title(f"{row['sample_id']} | H3={row['label_H3']} | n85={row['n85']}, n127={row['n127']}", fontsize=9)
        axes[idx, 0].axis("off")

        axes[idx, 1].imshow(img_vis)
        axes[idx, 1].imshow(cam_up, cmap="jet", alpha=0.48)
        axes[idx, 1].set_title(f"LightLeafCNN Grad-CAM (p={prob:.3f}) | Hot on 85={hot_85_overlap:.3f}, 127={hot_127_overlap:.3f}", fontsize=9)
        axes[idx, 1].axis("off")

    plt.tight_layout()
    fig.savefig(fig_dir / "phase4_gradcam_audit.png", dpi=150)
    plt.close(fig)
    (PHASE4_RESULTS_DIR / "gradcam_audit_summary.json").write_text(json.dumps(summary_rows, indent=2), encoding="utf-8")
    print(f"Saved Grad-CAM audit figure and JSON summary ({len(summary_rows)} cases)")


if __name__ == "__main__":
    generate_gradcam_audit()
