"""Run remaining multi-seed pairs (seeds 1337, 2026) for E5 vs E6 on year_generalization."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, TensorDataset

from src.data.config import HORIZONS, PHASE4_RESULTS_DIR, PROJECT_ROOT
from src.data.metadata_features import MetadataEncoder
from src.data.resnet_cache import extract_or_load_resnet18_features
from src.data.weather_loader import TrainOnlyScaler, load_weather_sequence_tensor
from src.evaluation.metrics import paired_cluster_bootstrap_test
from src.models.deep_models import MultimodalTokenAttentionNet
from src.training.run_deep_and_quantum import (
    _build_sequence_tensors,
    _record_experiment,
    _train_binary_model,
    set_seed,
)
from src.training.run_tabular_baselines import _prepare_protocol_masks
from src.validation.integrity import assert_feature_allowlist


def main(base: Path = PROJECT_ROOT) -> None:
    torch.set_num_threads(min(8, torch.get_num_threads()))
    runs_dir = base / "runs/phase4"
    manifest = pd.read_csv(
        base / "data/processed/phase4/phase4_sample_manifest.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    w14_raw = load_weather_sequence_tensor(manifest["weather_14d_path"].tolist(), base=base, expected_rows=336)
    rgb_emb = extract_or_load_resnet18_features(manifest, base=base, suppress_marks=True)
    rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(manifest, rgb_emb, max_frames=4)

    protocol = "year_generalization"
    tr_base, va_base, te_base = _prepare_protocol_masks(manifest, protocol)
    w14_scaled = TrainOnlyScaler.fit(w14_raw[tr_base]).transform(w14_raw)
    rgb_sc = TrainOnlyScaler.fit(rgb_emb[tr_base]).transform(rgb_seq)
    meta_enc = MetadataEncoder.fit(manifest[tr_base])
    assert_feature_allowlist(meta_enc.feature_names)
    meta_mat = meta_enc.transform(manifest)
    meta_dim = meta_mat.shape[1]

    summary_path = PHASE4_RESULTS_DIR / "deep_and_quantum_summary.csv"
    comp_path = PHASE4_RESULTS_DIR / "deep_and_quantum_comparisons.csv"
    existing_df = pd.read_csv(summary_path)
    existing_cmp = pd.read_csv(comp_path)

    new_records = []
    new_comp_rows = []

    for horizon in HORIZONS:
        y_ser = manifest[f"label_{horizon}"]
        valid_y = y_ser.notna().to_numpy()
        y_all = y_ser.fillna(-1).to_numpy(dtype=np.int64)
        m_tr = tr_base & valid_y
        m_va = va_base & valid_y
        m_te = te_base & valid_y
        y_tr, y_va, y_te = y_all[m_tr], y_all[m_va], y_all[m_te]
        va_manifest = manifest[m_va].reset_index(drop=True)
        te_manifest = manifest[m_te].reset_index(drop=True)
        te_clusters = te_manifest["plot_UID"].to_numpy()

        dl_tr = DataLoader(
            TensorDataset(
                torch.from_numpy(w14_scaled[m_tr]),
                torch.from_numpy(rgb_sc[m_tr]),
                torch.from_numpy(dt_seq[m_tr]),
                torch.from_numpy(mask_seq[m_tr]),
                torch.from_numpy(meta_mat[m_tr]),
                torch.from_numpy(y_tr),
            ),
            batch_size=64,
            shuffle=True,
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

        # Evaluate all 3 seeds (reload s42 checkpoint cleanly so ensemble compares all 3 seeds!)
        preds_e5, preds_e6 = [], []
        for seed in (42, 1337, 2026):
            for exp_tag, use_q in (("E5_matched_cattn_4d", False), ("E6_quantum_attn_4q", True)):
                ckpt = runs_dir / f"{protocol}_{horizon}_{exp_tag}_s{seed}.pt"
                mod = MultimodalTokenAttentionNet(
                    weather_channels=11, rgb_dim=512, meta_dim=meta_dim,
                    enc_hidden=48, d_bot=4, n_layers=2, use_quantum=use_q, reupload=True, dropout=0.25,
                )
                if seed == 42 and ckpt.exists():
                    mod.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True))
                    mod.eval()
                    with torch.no_grad():
                        p_te = torch.sigmoid(mod(*te_tup)[0]).numpy()
                else:
                    set_seed(seed)
                    out = _train_binary_model(
                        mod, dl_tr, va_tup, te_tup, y_tr, y_va,
                        lambda m, xs: m(xs[0], xs[1], xs[2], xs[3], xs[4])[0],
                        epochs=28, patience=7, lr=1e-3, ckpt_path=ckpt, shuffle_seed=seed,
                    )
                    p_te = out["p_test"]
                    _record_experiment(
                        new_records, protocol, horizon, exp_tag,
                        "QuantumAttn4Q" if use_q else "ClassicalAttn4D",
                        seed, out, va_manifest, te_manifest, y_va, y_te,
                    )
                    print(f"[YearGen MultiSeed] {horizon} {exp_tag} s{seed}: val={out['best_val_pr_auc']:.4f}", flush=True)

                if use_q:
                    preds_e6.append(p_te)
                else:
                    preds_e5.append(p_te)

        tst = paired_cluster_bootstrap_test(
            y_te, np.mean(preds_e6, axis=0), np.mean(preds_e5, axis=0),
            clusters=te_clusters, n_boot=800, seed=42,
        )
        new_comp_rows.append({
            "protocol": protocol,
            "horizon": horizon,
            "comparison": "E6_quantum_4q_vs_E5_classical_4d_mean_3seeds",
            **tst,
        })

    if new_records:
        new_df = pd.DataFrame(new_records)
        merged = pd.concat([existing_df, new_df], ignore_index=True)
        merged = merged.drop_duplicates(
            subset=["protocol", "horizon", "experiment", "model", "seed", "stratum", "split"],
            keep="last",
        )
        merged.to_csv(summary_path, index=False)

    if new_comp_rows:
        nc_df = pd.DataFrame(new_comp_rows)
        merged_c = pd.concat([existing_cmp, nc_df], ignore_index=True)
        merged_c = merged_c.drop_duplicates(subset=["protocol", "horizon", "comparison"], keep="last")
        merged_c.to_csv(comp_path, index=False)

    print(f"Updated summary ({len(merged)} rows) & comparisons ({len(merged_c)} rows)")


if __name__ == "__main__":
    main()
