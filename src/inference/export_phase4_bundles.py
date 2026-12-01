"""Package all 69 existing Phase 4 .pt checkpoints into self-contained inference bundles
and export sample-level validation/test predictions with metric parity verification.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import torch

from src.data.config import PHASE4_RESULTS_DIR, PROJECT_ROOT
from src.data.image_loader import IMAGENET_MEAN, IMAGENET_STD, load_processed_rgb
from src.data.metadata_features import MetadataEncoder
from src.data.resnet_cache import extract_or_load_resnet18_features
from src.data.weather_loader import TrainOnlyScaler, load_weather_sequence_tensor
from src.evaluation.metrics import compute_binary_metrics, select_validation_threshold
from src.inference.checkpoint_bundle import load_torch_bundle, save_torch_bundle
from src.training.run_deep_and_quantum import _build_sequence_tensors
from src.training.run_tabular_baselines import _prepare_protocol_masks


def _parse_ckpt_spec(fname: str, meta_dim: int) -> Tuple[str, str, str, int, str, dict, str]:
    """Return (protocol, horizon, experiment_csv_name, seed, model_class, model_kwargs, input_mode)."""
    stem = fname[:-3]  # strip .pt
    if stem.startswith("primary_plot_grouped_"):
        protocol = "primary_plot_grouped"
        rest = stem[len("primary_plot_grouped_") :]
    elif stem.startswith("year_generalization_"):
        protocol = "year_generalization"
        rest = stem[len("year_generalization_") :]
    else:
        raise ValueError(f"Unrecognized protocol prefix in {fname}")

    horizon = rest[:2]
    body = rest[3:]  # after Hx_
    body_no_seed, seed_str = body.rsplit("_s", 1)
    seed = int(seed_str)

    if body_no_seed == "E1_weather_gru_14d":
        return protocol, horizon, "E1_weather_gru_14d", seed, "WeatherOnlyNet", {"in_channels": 11, "hidden_dim": 48, "dropout": 0.25}, "w14"
    if body_no_seed == "E1_weather_gru_7d":
        return protocol, horizon, "E1_weather_gru_7d", seed, "WeatherOnlyNet", {"in_channels": 11, "hidden_dim": 48, "dropout": 0.25}, "w7"
    if body_no_seed == "E2_rgb_resnet_t0":
        return protocol, horizon, "E2_rgb_resnet_t0", seed, "RGBPrecomputedNet", {"in_dim": 512, "hidden_dim": 48, "use_sequence": False, "dropout": 0.3}, "rgb_supp"
    if body_no_seed == "E2_rgb_resnet_seq4":
        return protocol, horizon, "E2_rgb_resnet_seq4", seed, "RGBPrecomputedNet", {"in_dim": 512, "hidden_dim": 48, "use_sequence": True, "dropout": 0.3}, "rgb_supp"
    if body_no_seed == "E2_rgb_resnet_seq4_unsupp":
        return protocol, horizon, "E2_rgb_resnet_seq4_unsupp", seed, "RGBPrecomputedNet", {"in_dim": 512, "hidden_dim": 48, "use_sequence": True, "dropout": 0.3}, "rgb_unsupp"
    if body_no_seed == "E2_lightcnn":
        return protocol, horizon, "E2_rgb_lightcnn_e2e", seed, "RGBEndToEndCNNNet", {"hidden_dim": 48, "dropout": 0.3}, "img_t0"
    if body_no_seed == "E4_concat":
        return protocol, horizon, "E4_multimodal_concat", seed, "MultimodalConcatNet", {"weather_channels": 11, "rgb_dim": 512, "meta_dim": meta_dim, "hidden_dim": 48, "dropout": 0.3}, "mm_supp"
    if body_no_seed == "E5_matched_cattn_4d":
        return protocol, horizon, "E5_matched_cattn_4d", seed, "MultimodalTokenAttentionNet", {
            "weather_channels": 11, "rgb_dim": 512, "meta_dim": meta_dim, "enc_hidden": 48,
            "d_bot": 4, "n_layers": 2, "use_quantum": False, "reupload": True, "dropout": 0.25, "entanglement": "ring",
        }, "mm_attn_supp"
    if body_no_seed == "E6_quantum_attn_4q":
        return protocol, horizon, "E6_quantum_attn_4q", seed, "MultimodalTokenAttentionNet", {
            "weather_channels": 11, "rgb_dim": 512, "meta_dim": meta_dim, "enc_hidden": 48,
            "d_bot": 4, "n_layers": 2, "use_quantum": True, "reupload": True, "dropout": 0.25, "entanglement": "ring",
        }, "mm_attn_supp"
    raise ValueError(f"Unknown body '{body_no_seed}' in {fname}")


def export_existing_phase4_bundles(base: Path = PROJECT_ROOT) -> Dict[str, object]:
    runs_dir = base / "runs/phase4"
    bundle_dir = runs_dir / "bundles"
    bundle_dir.mkdir(parents=True, exist_ok=True)
    pred_dir = base / "data/processed/phase4/predictions"
    pred_dir.mkdir(parents=True, exist_ok=True)

    manifest = pd.read_csv(
        base / "data/processed/phase4/phase4_sample_manifest.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    summary_df = pd.read_csv(base / "data/processed/phase4/results/deep_and_quantum_summary.csv")

    w14_raw = load_weather_sequence_tensor(manifest["weather_14d_path"].tolist(), base=base, expected_rows=336)
    rgb_emb_supp = extract_or_load_resnet18_features(manifest, base=base, suppress_marks=True)
    rgb_emb_unsupp = extract_or_load_resnet18_features(manifest, base=base, suppress_marks=False)
    rgb_seq_supp, dt_seq, mask_seq = _build_sequence_tensors(manifest, rgb_emb_supp, max_frames=4)
    rgb_seq_unsupp, _, _ = _build_sequence_tensors(manifest, rgb_emb_unsupp, max_frames=4)

    img_cache = PHASE4_RESULTS_DIR / "feature_cache/rgb_supp_96x384_f16.npy"
    if img_cache.exists():
        imgs_t0 = np.load(img_cache).astype(np.float32)
    else:
        mean_t = IMAGENET_MEAN.reshape(1, 3, 1, 1)
        std_t = IMAGENET_STD.reshape(1, 3, 1, 1)
        imgs_raw = np.stack([load_processed_rgb(p, base=base, target_hw=(96, 384), suppress_marks=True) for p in manifest["image_path"].tolist()], axis=0)
        imgs_t0 = ((imgs_raw - mean_t) / std_t).astype(np.float32)

    proto_cache = {}
    for proto in ("primary_plot_grouped", "year_generalization"):
        tr_b, va_b, te_b = _prepare_protocol_masks(manifest, proto)
        w_sc = TrainOnlyScaler.fit(w14_raw[tr_b])
        r_sc_s = TrainOnlyScaler.fit(rgb_emb_supp[tr_b])
        r_sc_u = TrainOnlyScaler.fit(rgb_emb_unsupp[tr_b])
        m_enc = MetadataEncoder.fit(manifest[tr_b])
        proto_cache[proto] = {
            "tr_b": tr_b, "va_b": va_b, "te_b": te_b,
            "w_scaler": w_sc, "w14_scaled": w_sc.transform(w14_raw),
            "r_scaler_s": r_sc_s, "r_seq_s": r_sc_s.transform(rgb_seq_supp),
            "r_scaler_u": r_sc_u, "r_seq_u": r_sc_u.transform(rgb_seq_unsupp),
            "meta_enc": m_enc, "meta_mat": m_enc.transform(manifest),
        }

    ckpts = sorted(runs_dir.glob("*.pt"))
    pred_rows: List[pd.DataFrame] = []
    max_pr_diff = 0.0
    max_roc_diff = 0.0
    verified_count = 0

    for ckpt_path in ckpts:
        # peek protocol to know meta_dim
        proto_guess = "primary_plot_grouped" if ckpt_path.name.startswith("primary_plot_grouped_") else "year_generalization"
        pc = proto_cache[proto_guess]
        meta_dim = len(pc["meta_enc"].feature_names)
        proto, horizon, exp_name, seed, m_cls, m_kwargs, mode = _parse_ckpt_spec(ckpt_path.name, meta_dim)

        y_ser = manifest[f"label_{horizon}"]
        valid = y_ser.notna().to_numpy()
        y_all = y_ser.fillna(-1).to_numpy(dtype=int)
        m_va = pc["va_b"] & valid
        m_te = pc["te_b"] & valid
        y_va, y_te = y_all[m_va], y_all[m_te]

        # Select scalers & encoder matching mode
        scalers: Dict[str, TrainOnlyScaler] = {}
        meta_enc_to_save: MetadataEncoder | None = None
        if mode in ("w14", "w7", "mm_supp", "mm_attn_supp"):
            scalers["weather"] = pc["w_scaler"]
        if mode in ("rgb_supp", "mm_supp", "mm_attn_supp"):
            scalers["rgb"] = pc["r_scaler_s"]
        if mode == "rgb_unsupp":
            scalers["rgb"] = pc["r_scaler_u"]
        if mode in ("mm_supp", "mm_attn_supp"):
            meta_enc_to_save = pc["meta_enc"]

        # Load state_dict cleanly through temporary bundle save -> load_torch_bundle round-trip
        bundle_path = bundle_dir / f"{ckpt_path.stem}.bundle.json"
        save_torch_bundle(
            bundle_path=bundle_path,
            weights_path=ckpt_path,
            model_class=m_cls,
            model_kwargs=m_kwargs,
            model=None,
            scalers=scalers,
            metadata_encoder=meta_enc_to_save,
            val_threshold=0.5,
            extra_meta={
                "track": "track_a",
                "protocol": proto,
                "horizon": horizon,
                "experiment": exp_name,
                "seed": seed,
                "input_mode": mode,
            },
            base=base,
            save_weights=False,
        )

        loaded = load_torch_bundle(bundle_path, base=base)
        mod = loaded["model"]

        def _predict_mask(mask_bool: np.ndarray) -> np.ndarray:
            with torch.no_grad():
                if mode == "w14":
                    logits = mod(torch.from_numpy(pc["w14_scaled"][mask_bool]))
                elif mode == "w7":
                    logits = mod(torch.from_numpy(pc["w14_scaled"][mask_bool, -168:, :]))
                elif mode == "rgb_supp":
                    logits = mod(torch.from_numpy(pc["r_seq_s"][mask_bool]), torch.from_numpy(dt_seq[mask_bool]), torch.from_numpy(mask_seq[mask_bool]))
                elif mode == "rgb_unsupp":
                    logits = mod(torch.from_numpy(pc["r_seq_u"][mask_bool]), torch.from_numpy(dt_seq[mask_bool]), torch.from_numpy(mask_seq[mask_bool]))
                elif mode == "img_t0":
                    logits = mod(torch.from_numpy(imgs_t0[mask_bool]))
                elif mode == "mm_supp":
                    logits = mod(
                        torch.from_numpy(pc["w14_scaled"][mask_bool]),
                        torch.from_numpy(pc["r_seq_s"][mask_bool]),
                        torch.from_numpy(dt_seq[mask_bool]),
                        torch.from_numpy(mask_seq[mask_bool]),
                        torch.from_numpy(pc["meta_mat"][mask_bool]),
                    )
                elif mode == "mm_attn_supp":
                    logits, _ = mod(
                        torch.from_numpy(pc["w14_scaled"][mask_bool]),
                        torch.from_numpy(pc["r_seq_s"][mask_bool]),
                        torch.from_numpy(dt_seq[mask_bool]),
                        torch.from_numpy(mask_seq[mask_bool]),
                        torch.from_numpy(pc["meta_mat"][mask_bool]),
                    )
                else:
                    raise ValueError(mode)
                return torch.sigmoid(logits).cpu().numpy()

        p_va = _predict_mask(m_va)
        p_te = _predict_mask(m_te)
        th = select_validation_threshold(y_va, p_va)
        va_met = compute_binary_metrics(y_va, p_va, threshold=th)
        te_met = compute_binary_metrics(y_te, p_te, threshold=th)

        # Verify against recorded summary_df
        ref = summary_df[
            (summary_df["protocol"] == proto)
            & (summary_df["horizon"] == horizon)
            & (summary_df["experiment"] == exp_name)
            & (summary_df["seed"] == seed)
            & (summary_df["split"] == "test")
            & (summary_df["stratum"] == "S0")
        ]
        if len(ref) == 1:
            d_pr = abs(float(ref.iloc[0]["pr_auc"]) - te_met["pr_auc"])
            d_roc = abs(float(ref.iloc[0]["roc_auc"]) - te_met["roc_auc"])
            max_pr_diff = max(max_pr_diff, d_pr)
            max_roc_diff = max(max_roc_diff, d_roc)

        # Update bundle JSON with exact calibrated threshold, n_params, and verified metrics
        save_torch_bundle(
            bundle_path=bundle_path,
            weights_path=ckpt_path,
            model_class=m_cls,
            model_kwargs=m_kwargs,
            model=mod,
            scalers=scalers,
            metadata_encoder=meta_enc_to_save,
            val_threshold=th,
            extra_meta={
                "track": "track_a",
                "protocol": proto,
                "horizon": horizon,
                "experiment": exp_name,
                "seed": seed,
                "input_mode": mode,
            },
            eval_metrics={"validation_S0": va_met, "test_S0": te_met},
            base=base,
            save_weights=False,
        )

        for sp_name, mask_sp, probs_sp, y_sp in (
            ("validation", m_va, p_va, y_va),
            ("test", m_te, p_te, y_te),
        ):
            sub_df = pd.DataFrame({
                "sample_id": manifest.loc[mask_sp, "sample_id"].tolist(),
                "plot_UID": manifest.loc[mask_sp, "plot_UID"].tolist(),
                "protocol": proto,
                "horizon": horizon,
                "experiment": exp_name,
                "seed": seed,
                "split": sp_name,
                "y_true": y_sp,
                "p_pred": probs_sp,
                "val_threshold": th,
                "pred_label": (probs_sp >= th).astype(int),
            })
            pred_rows.append(sub_df)
        verified_count += 1

    all_preds = pd.concat(pred_rows, ignore_index=True)
    pred_csv = pred_dir / "phase4_deep_quantum_predictions.csv"
    all_preds.to_csv(pred_csv, index=False)

    report = {
        "bundles_exported": verified_count,
        "predictions_rows": len(all_preds),
        "max_pr_auc_delta_vs_summary": round(max_pr_diff, 8),
        "max_roc_auc_delta_vs_summary": round(max_roc_diff, 8),
        "predictions_csv": str(pred_csv.relative_to(base)).replace("\\", "/"),
    }
    (bundle_dir / "phase4_bundle_verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    assert max_pr_diff < 1e-5 and max_roc_diff < 1e-5, f"Parity mismatch: {report}"
    return report


if __name__ == "__main__":
    export_existing_phase4_bundles()
