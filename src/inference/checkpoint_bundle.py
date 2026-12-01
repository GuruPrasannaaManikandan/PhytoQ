"""Self-contained checkpoint bundle serialization & deserialization for PhytoQ models."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import torch
import torch.nn as nn

from src.data.config import PROJECT_ROOT
from src.data.metadata_features import MetadataEncoder
from src.data.weather_loader import TrainOnlyScaler
from src.models.deep_models import (
    MultimodalConcatNet,
    MultimodalTokenAttentionNet,
    RGBEndToEndCNNNet,
    RGBPrecomputedNet,
    TrackBSequenceAttentionNet,
    WeatherOnlyNet,
)
from src.models.quantum_layers import count_trainable_params

MODEL_REGISTRY = {
    "WeatherOnlyNet": WeatherOnlyNet,
    "RGBPrecomputedNet": RGBPrecomputedNet,
    "RGBEndToEndCNNNet": RGBEndToEndCNNNet,
    "MultimodalConcatNet": MultimodalConcatNet,
    "MultimodalTokenAttentionNet": MultimodalTokenAttentionNet,
    "TrackBSequenceAttentionNet": TrackBSequenceAttentionNet,
}


def build_model_from_spec(model_class: str, model_kwargs: Dict[str, Any]) -> nn.Module:
    """Instantiate any PhytoQ PyTorch model from its class name and constructor kwargs."""
    if model_class not in MODEL_REGISTRY:
        raise ValueError(f"Unknown PhytoQ model_class '{model_class}'. Valid: {sorted(MODEL_REGISTRY)}")
    cls = MODEL_REGISTRY[model_class]
    return cls(**model_kwargs)


def save_torch_bundle(
    bundle_path: Path,
    weights_path: Path,
    model_class: str,
    model_kwargs: Dict[str, Any],
    model: Optional[nn.Module] = None,
    scalers: Optional[Dict[str, TrainOnlyScaler]] = None,
    metadata_encoder: Optional[MetadataEncoder] = None,
    val_threshold: float = 0.5,
    extra_meta: Optional[Dict[str, Any]] = None,
    history: Optional[List[Dict[str, float]]] = None,
    eval_metrics: Optional[Dict[str, Any]] = None,
    base: Path = PROJECT_ROOT,
    save_weights: bool = True,
) -> Path:
    """Save or link model weights plus full preprocessing, hyperparameters, and history JSON."""
    bundle_path.parent.mkdir(parents=True, exist_ok=True)
    if save_weights and model is not None:
        weights_path.parent.mkdir(parents=True, exist_ok=True)
        state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        torch.save(state, weights_path)

    try:
        rel_weights = str(weights_path.resolve().relative_to(base.resolve())).replace("\\", "/")
    except ValueError:
        rel_weights = str(weights_path).replace("\\", "/")

    payload: Dict[str, Any] = {
        "bundle_format": "phytoq_torch_v1",
        "model_class": model_class,
        "model_kwargs": model_kwargs,
        "weights_path": rel_weights,
        "n_params": count_trainable_params(model) if model is not None else None,
        "val_threshold": float(val_threshold),
        "scalers": {k: v.to_dict() for k, v in (scalers or {}).items()},
        "metadata_encoder": metadata_encoder.to_dict() if metadata_encoder is not None else None,
        "meta": extra_meta or {},
        "eval_metrics": eval_metrics or {},
        "history": history or [],
    }
    bundle_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return bundle_path


def load_torch_bundle(
    bundle_path: Path,
    base: Path = PROJECT_ROOT,
    map_location: str = "cpu",
) -> Dict[str, Any]:
    """Load a self-contained PyTorch checkpoint bundle with scalers and metadata encoder."""
    payload = json.loads(bundle_path.read_text(encoding="utf-8"))
    model = build_model_from_spec(payload["model_class"], payload["model_kwargs"])

    w_rel = Path(payload["weights_path"])
    w_path = w_rel if w_rel.is_absolute() else (base / w_rel)
    if not w_path.exists():
        raise FileNotFoundError(f"Checkpoint weights file missing for bundle {bundle_path}: {w_path}")

    state = torch.load(w_path, map_location=map_location, weights_only=True)
    model.load_state_dict(state)
    model.eval()

    scalers = {k: TrainOnlyScaler.from_dict(v) for k, v in payload.get("scalers", {}).items()}
    meta_dict = payload.get("metadata_encoder")
    meta_enc = MetadataEncoder.from_dict(meta_dict) if meta_dict is not None else None

    return {
        "model": model,
        "model_class": payload["model_class"],
        "model_kwargs": payload["model_kwargs"],
        "val_threshold": float(payload.get("val_threshold", 0.5)),
        "scalers": scalers,
        "metadata_encoder": meta_enc,
        "meta": payload.get("meta", {}),
        "eval_metrics": payload.get("eval_metrics", {}),
        "history": payload.get("history", []),
        "weights_path": w_path,
    }


def save_sklearn_bundle(
    bundle_path: Path,
    model_path: Path,
    estimator: Any,
    model_family: str,
    feature_names: List[str],
    scaler: Optional[TrainOnlyScaler] = None,
    metadata_encoder: Optional[MetadataEncoder] = None,
    val_threshold: float = 0.5,
    best_params: Optional[Dict[str, Any]] = None,
    extra_meta: Optional[Dict[str, Any]] = None,
    eval_metrics: Optional[Dict[str, Any]] = None,
    base: Path = PROJECT_ROOT,
) -> Path:
    """Persist a scikit-learn / LightGBM estimator + TrainOnlyScaler + metadata bundle."""
    bundle_path.parent.mkdir(parents=True, exist_ok=True)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(estimator, model_path)

    try:
        rel_model = str(model_path.resolve().relative_to(base.resolve())).replace("\\", "/")
    except ValueError:
        rel_model = str(model_path).replace("\\", "/")

    payload = {
        "bundle_format": "phytoq_sklearn_v1",
        "model_family": model_family,
        "model_path": rel_model,
        "feature_names": feature_names,
        "best_params": best_params or {},
        "val_threshold": float(val_threshold),
        "scaler": scaler.to_dict() if scaler is not None else None,
        "metadata_encoder": metadata_encoder.to_dict() if metadata_encoder is not None else None,
        "meta": extra_meta or {},
        "eval_metrics": eval_metrics or {},
    }
    bundle_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return bundle_path


def load_sklearn_bundle(
    bundle_path: Path,
    base: Path = PROJECT_ROOT,
) -> Dict[str, Any]:
    """Reload a serialized scikit-learn / LightGBM bundle cleanly."""
    payload = json.loads(bundle_path.read_text(encoding="utf-8"))
    m_rel = Path(payload["model_path"])
    m_path = m_rel if m_rel.is_absolute() else (base / m_rel)
    if not m_path.exists():
        raise FileNotFoundError(f"Estimator joblib file missing for bundle {bundle_path}: {m_path}")

    estimator = joblib.load(m_path)
    scaler = TrainOnlyScaler.from_dict(payload["scaler"]) if payload.get("scaler") is not None else None
    meta_enc = (
        MetadataEncoder.from_dict(payload["metadata_encoder"])
        if payload.get("metadata_encoder") is not None
        else None
    )
    return {
        "estimator": estimator,
        "model_family": payload["model_family"],
        "feature_names": payload["feature_names"],
        "best_params": payload.get("best_params", {}),
        "val_threshold": float(payload.get("val_threshold", 0.5)),
        "scaler": scaler,
        "metadata_encoder": meta_enc,
        "meta": payload.get("meta", {}),
        "eval_metrics": payload.get("eval_metrics", {}),
        "model_path": m_path,
    }
