"""Per-cultivar, per-treatment, lead-time, and FP/FN error analysis from saved Phase 4 models."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import torch

from src.data.config import PHASE4_RESULTS_DIR, PROJECT_ROOT
from src.data.metadata_features import MetadataEncoder
from src.data.resnet_cache import extract_or_load_resnet18_features
from src.data.weather_loader import TrainOnlyScaler, load_weather_sequence_tensor
from src.evaluation.metrics import compute_binary_metrics, select_validation_threshold
from src.models.deep_models import MultimodalTokenAttentionNet
from src.training.run_deep_and_quantum import _build_sequence_tensors
from src.training.run_tabular_baselines import _prepare_protocol_masks


def run_subgroup_and_error_analysis(base: Path = PROJECT_ROOT) -> None:
    manifest = pd.read_csv(
        base / "data/processed/phase4/phase4_sample_manifest.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    tr_base, va_base, te_base = _prepare_protocol_masks(manifest, "primary_plot_grouped")

    w14_raw = load_weather_sequence_tensor(manifest["weather_14d_path"].tolist(), base=base, expected_rows=336)
    w_scaler = TrainOnlyScaler.fit(w14_raw[tr_base])
    w14_scaled = w_scaler.transform(w14_raw)

    rgb_emb = extract_or_load_resnet18_features(manifest, base=base, suppress_marks=True)
    rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(manifest, rgb_emb, max_frames=4)
    rgb_sc = TrainOnlyScaler.fit(rgb_emb[tr_base]).transform(rgb_seq)

    meta_enc = MetadataEncoder.fit(manifest[tr_base])
    meta_mat = meta_enc.transform(manifest)

    rows: List[dict] = []
    error_cases: Dict[str, List[dict]] = {}

    for horizon in ("H3", "H5", "H7"):
        y_ser = manifest[f"label_{horizon}"]
        valid_y = y_ser.notna().to_numpy()
        y_all = y_ser.fillna(-1).to_numpy(dtype=int)
        m_va = va_base & valid_y
        m_te = te_base & valid_y
        y_va, y_te = y_all[m_va], y_all[m_te]
        te_df = manifest[m_te].reset_index(drop=True)

        for tag, use_q in (("E5_matched_cattn_4d", False), ("E6_quantum_attn_4q", True)):
            ckpt = base / f"runs/phase4/primary_plot_grouped_{horizon}_{tag}_s42.pt"
            if not ckpt.exists():
                continue
            mod = MultimodalTokenAttentionNet(
                weather_channels=11,
                rgb_dim=512,
                meta_dim=meta_mat.shape[1],
                enc_hidden=48,
                d_bot=4,
                n_layers=2,
                use_quantum=use_q,
                reupload=True,
                dropout=0.25,
            )
            mod.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True))
            mod.eval()
            with torch.no_grad():
                p_va = torch.sigmoid(
                    mod(
                        torch.from_numpy(w14_scaled[m_va]),
                        torch.from_numpy(rgb_sc[m_va]),
                        torch.from_numpy(dt_seq[m_va]),
                        torch.from_numpy(mask_seq[m_va]),
                        torch.from_numpy(meta_mat[m_va]),
                    )[0]
                ).numpy()
                p_te = torch.sigmoid(
                    mod(
                        torch.from_numpy(w14_scaled[m_te]),
                        torch.from_numpy(rgb_sc[m_te]),
                        torch.from_numpy(dt_seq[m_te]),
                        torch.from_numpy(mask_seq[m_te]),
                        torch.from_numpy(meta_mat[m_te]),
                    )[0]
                ).numpy()

            th = select_validation_threshold(y_va, p_va)
            dt_te = pd.to_numeric(te_df["days_until_first_lesion"], errors="coerce").to_numpy()

            # Per cultivar breakdown
            for geno, idx_list in te_df.groupby("genotype_name").groups.items():
                idx = np.array(list(idx_list), dtype=int)
                if len(idx) < 5:
                    continue
                met = compute_binary_metrics(y_te[idx], p_te[idx], threshold=th, days_until_lesion=dt_te[idx])
                rows.append({"horizon": horizon, "model": tag, "group_type": "genotype", "group": str(geno), **met})

            # Per treatment breakdown
            for trt, idx_list in te_df.groupby("trt").groups.items():
                idx = np.array(list(idx_list), dtype=int)
                met = compute_binary_metrics(y_te[idx], p_te[idx], threshold=th, days_until_lesion=dt_te[idx])
                rows.append({"horizon": horizon, "model": tag, "group_type": "treatment", "group": str(trt), **met})

            # Collect confident False Positives & False Negatives on H3 for inspection
            if horizon == "H3":
                pred_te = (p_te >= th).astype(int)
                te_aug = te_df.copy()
                te_aug["pred_prob"] = p_te
                te_aug["pred_cls"] = pred_te
                te_aug["y_true"] = y_te
                fps = te_aug[(te_aug["y_true"] == 0) & (te_aug["pred_cls"] == 1)].sort_values("pred_prob", ascending=False).head(5)
                fns = te_aug[(te_aug["y_true"] == 1) & (te_aug["pred_cls"] == 0)].sort_values("pred_prob", ascending=True).head(5)
                cols_keep = ["sample_id", "year", "genotype_name", "trt", "days_until_first_lesion", "n85", "n127", "n_rust_at_t0", "n_pycn_at_t0", "pred_prob"]
                error_cases[f"{tag}_top_FP"] = fps[cols_keep].to_dict("records")
                error_cases[f"{tag}_top_FN"] = fns[cols_keep].to_dict("records")

    PHASE4_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(PHASE4_RESULTS_DIR / "subgroup_breakdown.csv", index=False)
    (PHASE4_RESULTS_DIR / "error_analysis_fp_fn.json").write_text(json.dumps(error_cases, indent=2, default=str), encoding="utf-8")
    print(f"Saved subgroup breakdown ({len(rows)} rows) and FP/FN JSON.")


if __name__ == "__main__":
    run_subgroup_and_error_analysis()
