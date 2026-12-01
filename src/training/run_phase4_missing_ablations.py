"""Train and persist missing Phase 4 ablation checkpoints (6d/6q/noreupload on H3/H5)
plus full training histories and self-contained inference bundles.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, TensorDataset

from src.data.config import PHASE4_RESULTS_DIR, PROJECT_ROOT
from src.data.metadata_features import MetadataEncoder
from src.data.resnet_cache import extract_or_load_resnet18_features
from src.data.weather_loader import TrainOnlyScaler, load_weather_sequence_tensor
from src.evaluation.metrics import compute_binary_metrics, select_validation_threshold
from src.inference.checkpoint_bundle import load_torch_bundle, save_torch_bundle
from src.models.deep_models import MultimodalTokenAttentionNet
from src.training.run_deep_and_quantum import _build_sequence_tensors, _train_binary_model, set_seed
from src.training.run_tabular_baselines import _prepare_protocol_masks
from src.validation.integrity import assert_feature_allowlist


def run_missing_phase4_ablations(base: Path = PROJECT_ROOT) -> Dict[str, object]:
    torch.set_num_threads(min(8, torch.get_num_threads()))
    abl_dir = base / "runs/phase4/ablations"
    abl_dir.mkdir(parents=True, exist_ok=True)
    pred_dir = base / "data/processed/phase4/predictions"
    pred_dir.mkdir(parents=True, exist_ok=True)

    manifest = pd.read_csv(
        base / "data/processed/phase4/phase4_sample_manifest.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    w14_raw = load_weather_sequence_tensor(manifest["weather_14d_path"].tolist(), base=base, expected_rows=336)
    rgb_emb = extract_or_load_resnet18_features(manifest, base=base, suppress_marks=True)
    rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(manifest, rgb_emb, max_frames=4)

    protocol = "primary_plot_grouped"
    tr_base, va_base, te_base = _prepare_protocol_masks(manifest, protocol)
    w_scaler = TrainOnlyScaler.fit(w14_raw[tr_base])
    w14_scaled = w_scaler.transform(w14_raw)
    rgb_scaler = TrainOnlyScaler.fit(rgb_emb[tr_base])
    rgb_sc = rgb_scaler.transform(rgb_seq)
    meta_enc = MetadataEncoder.fit(manifest[tr_base])
    assert_feature_allowlist(meta_enc.feature_names)
    meta_mat = meta_enc.transform(manifest)
    meta_dim = meta_mat.shape[1]

    ref_df = pd.read_csv(PHASE4_RESULTS_DIR / "deep_and_quantum_summary.csv")
    pred_dfs: List[pd.DataFrame] = []
    hist_records: List[dict] = []
    saved_count = 0

    for horizon in ("H3", "H5"):
        y_ser = manifest[f"label_{horizon}"]
        valid_y = y_ser.notna().to_numpy()
        y_all = y_ser.fillna(-1).to_numpy(dtype=np.int64)
        m_tr, m_va, m_te = tr_base & valid_y, va_base & valid_y, te_base & valid_y
        y_tr, y_va, y_te = y_all[m_tr], y_all[m_va], y_all[m_te]

        dl_tr = DataLoader(
            TensorDataset(
                torch.from_numpy(w14_scaled[m_tr]),
                torch.from_numpy(rgb_sc[m_tr]),
                torch.from_numpy(dt_seq[m_tr]),
                torch.from_numpy(mask_seq[m_tr]),
                torch.from_numpy(meta_mat[m_tr]),
                torch.from_numpy(y_tr),
            ),
            batch_size=64, shuffle=True,
        )
        va_tup = (
            torch.from_numpy(w14_scaled[m_va]),
            torch.from_numpy(rgb_sc[m_va]),
            torch.from_numpy(dt_seq[m_va]),
            torch.from_numpy(mask_seq[m_va]),
            torch.from_numpy(meta_mat[m_va]),
        )
        te_tup = (
            torch.from_numpy(w14_scaled[m_te]),
            torch.from_numpy(rgb_sc[m_te]),
            torch.from_numpy(dt_seq[m_te]),
            torch.from_numpy(mask_seq[m_te]),
            torch.from_numpy(meta_mat[m_te]),
        )

        for exp_tag, use_q, d_b, reup in (
            ("E5_matched_cattn_6d", False, 6, True),
            ("E6_quantum_attn_6q", True, 6, True),
            ("E6_quantum_attn_4q_noreupload", True, 4, False),
        ):
            set_seed(42)
            kwargs = {
                "weather_channels": 11, "rgb_dim": 512, "meta_dim": meta_dim,
                "enc_hidden": 48, "d_bot": d_b, "n_layers": 2,
                "use_quantum": use_q, "reupload": reup, "dropout": 0.25, "entanglement": "ring",
            }
            mod = MultimodalTokenAttentionNet(**kwargs)
            ckpt_path = abl_dir / f"{protocol}_{horizon}_{exp_tag}_s42.pt"
            bundle_path = abl_dir / f"{protocol}_{horizon}_{exp_tag}_s42.bundle.json"

            out = _train_binary_model(
                mod, dl_tr, va_tup, te_tup, y_tr, y_va,
                lambda m, xs: m(xs[0], xs[1], xs[2], xs[3], xs[4])[0],
                epochs=26, patience=7, lr=1e-3, ckpt_path=ckpt_path,
            )
            th = select_validation_threshold(y_va, out["p_val"])
            va_m = compute_binary_metrics(y_va, out["p_val"], threshold=th)
            te_m = compute_binary_metrics(y_te, out["p_test"], threshold=th)

            save_torch_bundle(
                bundle_path=bundle_path,
                weights_path=ckpt_path,
                model_class="MultimodalTokenAttentionNet",
                model_kwargs=kwargs,
                model=mod,
                scalers={"weather": w_scaler, "rgb": rgb_scaler},
                metadata_encoder=meta_enc,
                val_threshold=th,
                extra_meta={"track": "track_a_ablation", "protocol": protocol, "horizon": horizon, "experiment": exp_tag, "seed": 42},
                history=out["history"],
                eval_metrics={"validation_S0": va_m, "test_S0": te_m},
                base=base,
                save_weights=False,
            )

            # Verify load_torch_bundle
            loaded = load_torch_bundle(bundle_path, base=base)
            with torch.no_grad():
                p_reload = torch.sigmoid(loaded["model"](*te_tup)[0]).numpy()
            assert np.allclose(p_reload, out["p_test"], atol=1e-6)

            for hrow in out["history"]:
                hist_records.append({"protocol": protocol, "horizon": horizon, "experiment": exp_tag, "seed": 42, **hrow})
            for sp_name, mask_sp, probs_sp, y_sp in (("validation", m_va, out["p_val"], y_va), ("test", m_te, out["p_test"], y_te)):
                pred_dfs.append(pd.DataFrame({
                    "sample_id": manifest.loc[mask_sp, "sample_id"].tolist(),
                    "plot_UID": manifest.loc[mask_sp, "plot_UID"].tolist(),
                    "protocol": protocol, "horizon": horizon, "experiment": exp_tag, "seed": 42,
                    "split": sp_name, "y_true": y_sp, "p_pred": probs_sp, "val_threshold": th,
                    "pred_label": (probs_sp >= th).astype(int),
                }))
            saved_count += 1
            print(f"[Ablations] {horizon} {exp_tag}: test PR={te_m['pr_auc']:.4f}, epochs={out['epochs_run']}", flush=True)

    pd.DataFrame(pred_dfs[0] if len(pred_dfs) == 1 else pd.concat(pred_dfs, ignore_index=True)).to_csv(
        pred_dir / "phase4_ablation_predictions.csv", index=False
    )
    pd.DataFrame(hist_records).to_csv(abl_dir / "phase4_ablation_histories.csv", index=False)
    rep = {"ablation_bundles_saved": saved_count, "history_rows": len(hist_records)}
    print(json.dumps(rep, indent=2))
    return rep


if __name__ == "__main__":
    run_missing_phase4_ablations()
