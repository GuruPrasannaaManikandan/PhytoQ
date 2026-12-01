"""Standalone reproducible inference CLI and Python API for PhytoQ Track A & Track B models.

Enforces runtime mask-exclusion (`assert_non_mask_path`) and causal meteorology (`hours_before_t0 < 0`)
for every prediction using serialized self-contained `.bundle.json` artifacts.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd
import torch
from torchvision import models
import torch.nn as nn

from src.data.config import PROJECT_ROOT
from src.data.image_loader import (
    IMAGENET_MEAN,
    IMAGENET_STD,
    extract_rgb_handcrafted_features,
    load_processed_rgb,
)
from src.data.sequence_builder import build_causal_sequence_index
from src.data.weather_loader import (
    extract_weather_summary_features,
    load_weather_window,
)
from src.inference.checkpoint_bundle import load_sklearn_bundle, load_torch_bundle
from src.validation.integrity import assert_feature_allowlist


_RESNET_BACKBONE: Optional[nn.Module] = None


def _get_frozen_resnet18() -> nn.Module:
    global _RESNET_BACKBONE
    if _RESNET_BACKBONE is None:
        m = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
        m.fc = nn.Identity()
        m.eval()
        _RESNET_BACKBONE = m
    return _RESNET_BACKBONE


def _encode_rgb_frames_resnet18(
    frame_paths: Sequence[str],
    base: Path = PROJECT_ROOT,
    suppress_marks: bool = True,
    target_hw: tuple[int, int] = (96, 384),
) -> np.ndarray:
    """Compute (K, 512) ResNet-18 embeddings from image paths with anti-leakage guard."""
    mean_t = torch.from_numpy(IMAGENET_MEAN).view(1, 3, 1, 1)
    std_t = torch.from_numpy(IMAGENET_STD).view(1, 3, 1, 1)
    imgs = np.stack(
        [load_processed_rgb(p, base=base, target_hw=target_hw, suppress_marks=suppress_marks) for p in frame_paths],
        axis=0,
    )
    t_imgs = (torch.from_numpy(imgs) - mean_t) / std_t
    backbone = _get_frozen_resnet18()
    with torch.no_grad():
        feats = backbone(t_imgs).cpu().numpy().astype(np.float32)
    return feats


def _build_single_track_a_inputs(
    weather_csv_path: str,
    frame_image_paths: Sequence[str],
    dt_days: Sequence[float],
    meta_row: Dict[str, Any],
    base: Path = PROJECT_ROOT,
    suppress_marks: bool = True,
    max_frames: int = 4,
) -> Dict[str, Any]:
    """Validate and tensorize raw Track A single-sample inputs strictly causally."""
    # 1. Causal weather window (verifies hours_before_t0 < 0 and strictly increasing)
    w_vals, _ = load_weather_window(weather_csv_path, base=base, expected_rows=None, use_missing_flags=True)
    # Fill sporadic ETH NaNs using KLO while retaining missingness flags
    w_seq = w_vals.copy()
    m_t = np.isnan(w_seq[:, 0])
    m_r = np.isnan(w_seq[:, 1])
    if np.any(m_t):
        w_seq[m_t, 0] = w_seq[m_t, 2]
    if np.any(m_r):
        w_seq[m_r, 1] = w_seq[m_r, 3]

    # 2. Longitudinal RGB frames (verifies assert_non_mask_path on every image)
    k_len = min(len(frame_image_paths), max_frames)
    paths_k = list(frame_image_paths)[-k_len:]
    dts_k = list(dt_days)[-k_len:]
    if any(float(dt) > 0.0 for dt in dts_k):
        raise ValueError(f"Causal RGB violation: dt_days contains future delta > 0: {dts_k}")

    frame_embs = _encode_rgb_frames_resnet18(paths_k, base=base, suppress_marks=suppress_marks)
    pad = max_frames - k_len
    seq_arr = np.zeros((1, max_frames, 512), dtype=np.float32)
    dt_arr = np.zeros((1, max_frames), dtype=np.float32)
    mask_arr = np.zeros((1, max_frames), dtype=np.float32)
    seq_arr[0, pad:] = frame_embs
    if pad > 0:
        seq_arr[0, :pad] = frame_embs[0:1]
    dt_arr[0, pad:] = np.asarray(dts_k, dtype=np.float32)
    mask_arr[0, pad:] = 1.0

    # Also compute t0 raw image tensor for LightLeafCNN
    t0_chw = load_processed_rgb(paths_k[-1], base=base, target_hw=(96, 384), suppress_marks=suppress_marks)
    t0_norm = ((t0_chw - IMAGENET_MEAN.reshape(3, 1, 1)) / IMAGENET_STD.reshape(3, 1, 1)).astype(np.float32)

    meta_df = pd.DataFrame([meta_row])
    return {
        "w_raw": w_seq[None, :, :],  # (1, T, 11)
        "w_vals_2d": w_vals,
        "rgb_seq_raw": seq_arr,      # (1, K, 512)
        "dt_seq": dt_arr,            # (1, K)
        "mask_seq": mask_arr,        # (1, K)
        "img_t0": t0_norm[None, ...],  # (1, 3, 96, 384)
        "frame_paths": paths_k,
        "meta_df": meta_df,
    }


def predict_track_a_sample(
    bundle_path: Path,
    weather_csv_path: str,
    frame_image_paths: Sequence[str],
    dt_days: Sequence[float],
    meta_row: Dict[str, Any],
    base: Path = PROJECT_ROOT,
) -> Dict[str, Any]:
    """Run standalone Track A inference from raw files using a saved `.bundle.json`."""
    is_sklearn = bundle_path.name.endswith(".bundle.json") and "sklearn" in bundle_path.read_text(encoding="utf-8")[:300]
    suppress = "unsupp" not in bundle_path.stem.lower()
    raw = _build_single_track_a_inputs(weather_csv_path, frame_image_paths, dt_days, meta_row, base=base, suppress_marks=suppress)

    if is_sklearn:
        loaded = load_sklearn_bundle(bundle_path, base=base)
        assert_feature_allowlist(loaded["feature_names"])
        w_vec, w_names = extract_weather_summary_features(raw["w_vals_2d"])
        r_t0, r_base = extract_rgb_handcrafted_features(raw["frame_paths"][-1], base=base, suppress_marks=suppress)
        if len(raw["frame_paths"]) >= 2:
            r_prev, _ = extract_rgb_handcrafted_features(raw["frame_paths"][-2], base=base, suppress_marks=suppress)
            r_delta = r_t0 - r_prev
            has_prev = np.array([1.0], dtype=np.float32)
        else:
            r_delta = np.zeros_like(r_t0)
            has_prev = np.array([0.0], dtype=np.float32)
        tag = "supp" if suppress else "raw"
        r_names = [f"{tag}_{n}" for n in r_base] + [f"{tag}_delta_{n}" for n in r_base] + [f"{tag}_has_prev_frame"]
        r_vec = np.concatenate([r_t0, r_delta, has_prev])

        feat_map = dict(zip(w_names, w_vec))
        feat_map.update(dict(zip(r_names, r_vec)))
        if loaded["metadata_encoder"] is not None:
            m_vec = loaded["metadata_encoder"].transform(raw["meta_df"])[0]
            feat_map.update(dict(zip(loaded["metadata_encoder"].feature_names, m_vec)))

        x_vec = np.array([[feat_map[name] for name in loaded["feature_names"]]], dtype=np.float32)
        if loaded["scaler"] is not None:
            x_vec = loaded["scaler"].transform(x_vec)
        prob = float(loaded["estimator"].predict_proba(x_vec)[0, 1])
        th = loaded["val_threshold"]
        return {
            "bundle": str(bundle_path),
            "model_family": loaded["model_family"],
            "probability": round(prob, 6),
            "val_threshold": round(th, 6),
            "predicted_alert": int(prob >= th),
        }

    loaded = load_torch_bundle(bundle_path, base=base)
    mod = loaded["model"]
    m_cls = loaded["model_class"]
    scalers = loaded["scalers"]
    th = loaded["val_threshold"]

    w_in = raw["w_raw"]
    if "weather" in scalers:
        w_in = scalers["weather"].transform(w_in)
    r_in = raw["rgb_seq_raw"]
    if "rgb" in scalers:
        r_in = scalers["rgb"].transform(r_in)

    attn_weights: Optional[List[List[float]]] = None
    with torch.no_grad():
        if m_cls == "WeatherOnlyNet":
            win_h = 168 if "_7d_" in bundle_path.stem or loaded["meta"].get("window_h") == 168 else (
                72 if loaded["meta"].get("window_h") == 72 else 336
            )
            logits = mod(torch.from_numpy(w_in[:, -win_h:, :]))
        elif m_cls == "RGBPrecomputedNet":
            logits = mod(torch.from_numpy(r_in), torch.from_numpy(raw["dt_seq"]), torch.from_numpy(raw["mask_seq"]))
        elif m_cls == "RGBEndToEndCNNNet":
            logits = mod(torch.from_numpy(raw["img_t0"]))
        elif m_cls == "MultimodalConcatNet":
            m_mat = loaded["metadata_encoder"].transform(raw["meta_df"])
            logits = mod(torch.from_numpy(w_in), torch.from_numpy(r_in), torch.from_numpy(raw["dt_seq"]), torch.from_numpy(raw["mask_seq"]), torch.from_numpy(m_mat))
        elif m_cls == "MultimodalTokenAttentionNet":
            m_mat = loaded["metadata_encoder"].transform(raw["meta_df"])
            logits, attn = mod(torch.from_numpy(w_in), torch.from_numpy(r_in), torch.from_numpy(raw["dt_seq"]), torch.from_numpy(raw["mask_seq"]), torch.from_numpy(m_mat))
            attn_weights = np.round(attn[0].cpu().numpy(), 4).tolist()
        else:
            raise ValueError(f"Unsupported Track A model_class: {m_cls}")

        prob = float(torch.sigmoid(logits).item())

    return {
        "bundle": str(bundle_path),
        "model_class": m_cls,
        "meta": loaded["meta"],
        "probability": round(prob, 6),
        "val_threshold": round(th, 6),
        "predicted_alert": int(prob >= th),
        "token_attention_weights": attn_weights,
    }


def predict_from_manifest_sample_ids(
    bundle_path: Path,
    sample_ids: Sequence[str],
    manifest_path: Path = PROJECT_ROOT / "data/processed/phase4/phase4_sample_manifest.csv",
    base: Path = PROJECT_ROOT,
) -> pd.DataFrame:
    """Run reproducible end-to-end raw inference for selected Track A sample_ids."""
    df = pd.read_csv(manifest_path, dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"})
    seq_idx = build_causal_sequence_index(df, max_frames=4)
    sub = df[df["sample_id"].isin(sample_ids)].copy()
    if len(sub) == 0:
        raise ValueError(f"None of sample_ids {list(sample_ids)} found in {manifest_path}")

    results: List[dict] = []
    for _, row in sub.iterrows():
        sid = str(row["sample_id"])
        sitem = seq_idx[sid]
        dts_days = [h / 24.0 for h in sitem.dt_hours_before_t0]
        meta_row = {
            "trt": row["trt"],
            "genotype_name": row["genotype_name"],
            "t0": row["t0"],
            "obs_index_in_seq": int(row["obs_index_in_seq"]),
            "leaf_foreground_pct": float(row["leaf_foreground_pct"]),
        }
        res = predict_track_a_sample(
            bundle_path=bundle_path,
            weather_csv_path=str(row["weather_14d_path"]),
            frame_image_paths=sitem.frame_image_paths,
            dt_days=dts_days,
            meta_row=meta_row,
            base=base,
        )
        results.append({
            "sample_id": sid,
            "plot_UID": row["plot_UID"],
            "year": int(row["year"]),
            "split": row["split"],
            "probability": res["probability"],
            "val_threshold": res["val_threshold"],
            "predicted_alert": res["predicted_alert"],
            "label_H3": None if pd.isna(row["label_H3"]) else int(row["label_H3"]),
            "label_H5": None if pd.isna(row["label_H5"]) else int(row["label_H5"]),
            "label_H7": None if pd.isna(row["label_H7"]) else int(row["label_H7"]),
        })
    return pd.DataFrame(results)


def predict_track_b_sample(
    bundle_path: Path,
    seq_window: np.ndarray,
    base: Path = PROJECT_ROOT,
    already_scaled: bool = False,
) -> Dict[str, Any]:
    """Run Track B standalone inference on a sequence window `(T, C)` or `(1, T, C)`."""
    loaded = load_torch_bundle(bundle_path, base=base)
    x = np.asarray(seq_window, dtype=np.float32)
    if x.ndim == 2:
        x = x[None, :, :]
    if (not already_scaled) and ("seq" in loaded["scalers"]):
        x = loaded["scalers"]["seq"].transform(x)
    with torch.no_grad():
        raw_out, attn = loaded["model"](torch.from_numpy(x))
    meta = loaded["meta"]
    if meta.get("task_type") == "regression":
        y_pred = float(raw_out.item() * float(meta["y_std"]) + float(meta["y_mean"]))
        return {"bundle": str(bundle_path), "task_type": "regression", "prediction": round(y_pred, 4)}
    prob = float(torch.sigmoid(raw_out).item())
    th = loaded["val_threshold"]
    return {
        "bundle": str(bundle_path),
        "task_type": "binary_classification",
        "probability": round(prob, 6),
        "val_threshold": round(th, 6),
        "predicted_alert": int(prob >= th),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="PhytoQ Standalone Inference CLI")
    parser.add_argument("--bundle", type=Path, required=True, help="Path to saved .bundle.json artifact")
    parser.add_argument("--sample-ids", nargs="+", help="One or more Track A sample_ids from manifest")
    parser.add_argument("--weather-csv", type=str, help="Custom raw causal weather CSV path")
    parser.add_argument("--rgb-images", nargs="+", help="Custom causal RGB image paths ordered oldest->t0")
    parser.add_argument("--dt-days", nargs="+", type=float, help="Relative days <= 0 ending at 0.0")
    parser.add_argument("--trt", type=str, default="C")
    parser.add_argument("--genotype", type=str, default="CH_CLARO")
    parser.add_argument("--t0", type=str, default="2023-06-01 12:00:00")
    parser.add_argument("--obs-index", type=int, default=0)
    parser.add_argument("--leaf-fg-pct", type=float, default=35.0)
    parser.add_argument("--output-csv", type=Path, help="Optional CSV output path")
    args = parser.parse_args()

    bundle_path = args.bundle if args.bundle.is_absolute() else (PROJECT_ROOT / args.bundle)
    if args.sample_ids:
        df_out = predict_from_manifest_sample_ids(bundle_path, args.sample_ids)
        if args.output_csv:
            args.output_csv.parent.mkdir(parents=True, exist_ok=True)
            df_out.to_csv(args.output_csv, index=False)
        print(df_out.to_string(index=False))
    elif args.weather_csv and args.rgb_images:
        dts = args.dt_days if args.dt_days else [0.0] * len(args.rgb_images)
        res = predict_track_a_sample(
            bundle_path=bundle_path,
            weather_csv_path=args.weather_csv,
            frame_image_paths=args.rgb_images,
            dt_days=dts,
            meta_row={
                "trt": args.trt, "genotype_name": args.genotype,
                "t0": args.t0, "obs_index_in_seq": args.obs_index,
                "leaf_foreground_pct": args.leaf_fg_pct,
            },
        )
        print(json.dumps(res, indent=2))
    else:
        raise SystemExit("Provide either --sample-ids or (--weather-csv and --rgb-images).")


if __name__ == "__main__":
    main()
