"""ResNet-18 feature extraction & caching utility for aspect-preserving leaf RGB crops."""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torchvision import models

from src.data.config import PHASE4_RESULTS_DIR, PROJECT_ROOT
from src.data.image_loader import IMAGENET_MEAN, IMAGENET_STD, load_processed_rgb


def extract_or_load_resnet18_features(
    manifest: pd.DataFrame,
    base: Path = PROJECT_ROOT,
    suppress_marks: bool = True,
    target_hw: Tuple[int, int] = (96, 384),
    batch_size: int = 64,
) -> np.ndarray:
    """Extract (N, 512) ResNet-18 embeddings for every sample RGB crop (cached to disk)."""
    cache_dir = PHASE4_RESULTS_DIR / "feature_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    tag = "supp" if suppress_marks else "unsupp"
    cache_path = cache_dir / f"resnet18_{tag}_{target_hw[0]}x{target_hw[1]}.npy"
    if cache_path.exists():
        arr = np.load(cache_path)
        if arr.shape[0] == len(manifest):
            return arr

    weights = models.ResNet18_Weights.DEFAULT
    backbone = models.resnet18(weights=weights)
    backbone.fc = nn.Identity()
    backbone.eval()

    mean_t = torch.from_numpy(IMAGENET_MEAN).view(1, 3, 1, 1)
    std_t = torch.from_numpy(IMAGENET_STD).view(1, 3, 1, 1)

    paths = manifest["image_path"].tolist()
    embs = []
    with torch.no_grad():
        for start in range(0, len(paths), batch_size):
            batch_paths = paths[start : start + batch_size]
            imgs = np.stack(
                [load_processed_rgb(p, base=base, target_hw=target_hw, suppress_marks=suppress_marks) for p in batch_paths],
                axis=0,
            )
            t_imgs = (torch.from_numpy(imgs) - mean_t) / std_t
            feat = backbone(t_imgs).cpu().numpy().astype(np.float32)
            embs.append(feat)

    full = np.concatenate(embs, axis=0)
    np.save(cache_path, full)
    return full
