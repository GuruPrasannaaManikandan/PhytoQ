"""Training and evaluation runner for Track A deep & hybrid quantum-classical models."""

from __future__ import annotations

import json
import random
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.metrics import average_precision_score
from torch.utils.data import DataLoader, TensorDataset

from src.data.config import HORIZONS, PHASE4_RESULTS_DIR, PROJECT_ROOT
from src.data.image_loader import IMAGENET_MEAN, IMAGENET_STD, load_processed_rgb
from src.data.metadata_features import MetadataEncoder
from src.data.resnet_cache import extract_or_load_resnet18_features
from src.data.sequence_builder import build_causal_sequence_index, pad_sequence_metadata
from src.data.weather_loader import TrainOnlyScaler, load_weather_sequence_tensor
from src.evaluation.metrics import (
    compute_binary_metrics,
    evaluate_all_strata,
    paired_cluster_bootstrap_test,
    select_validation_threshold,
)
from src.models.deep_models import (
    MultimodalConcatNet,
    MultimodalTokenAttentionNet,
    RGBEndToEndCNNNet,
    RGBPrecomputedNet,
    WeatherOnlyNet,
)
from src.models.quantum_layers import count_trainable_params
from src.training.run_tabular_baselines import _prepare_protocol_masks
from src.validation.integrity import assert_feature_allowlist


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def make_seeded_loader(dataset, batch_size: int, seed: int) -> DataLoader:
    """Shuffling DataLoader with its own RNG, so batch order depends only on `seed`.

    Without this, E5 and E6 runs with the same seed see different batch orders, because
    their different parameter counts consume the global torch RNG differently at init.
    """
    gen = torch.Generator()
    gen.manual_seed(int(seed))
    return DataLoader(dataset, batch_size=batch_size, shuffle=True, generator=gen)


def _train_binary_model(
    model: nn.Module,
    tr_loader: DataLoader,
    va_tensors: Tuple[torch.Tensor, ...],
    te_tensors: Tuple[torch.Tensor, ...],
    y_tr: np.ndarray,
    y_va: np.ndarray,
    forward_fn: Callable[[nn.Module, Tuple[torch.Tensor, ...]], torch.Tensor],
    epochs: int = 32,
    patience: int = 8,
    lr: float = 1e-3,
    weight_decay: float = 5e-4,
    ckpt_path: Optional[Path] = None,
    shuffle_seed: Optional[int] = None,
) -> Dict[str, object]:
    if shuffle_seed is not None:
        tr_loader = make_seeded_loader(tr_loader.dataset, tr_loader.batch_size, shuffle_seed)
    pos = max(1, int((y_tr == 1).sum()))
    neg = max(1, int((y_tr == 0).sum()))
    pos_weight = torch.tensor([neg / pos], dtype=torch.float32)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)

    best_val_pr = -1.0
    best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    best_epoch = 0
    bad_epochs = 0
    history: List[Dict[str, float]] = []

    t0 = time.perf_counter()
    for ep in range(1, epochs + 1):
        model.train()
        tr_losses = []
        for batch in tr_loader:
            x_tuple = batch[:-1]
            yb = batch[-1].float()
            optimizer.zero_grad(set_to_none=True)
            logits = forward_fn(model, x_tuple)
            loss = criterion(logits, yb)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=2.0)
            optimizer.step()
            tr_losses.append(float(loss.item()))

        model.eval()
        with torch.no_grad():
            va_logits = forward_fn(model, va_tensors)
            va_loss = float(nn.functional.binary_cross_entropy_with_logits(va_logits, torch.tensor(y_va, dtype=torch.float32), pos_weight=pos_weight).item())
            p_va = torch.sigmoid(va_logits).numpy()
            val_pr = float(average_precision_score(y_va, p_va)) if len(np.unique(y_va)) > 1 else 0.0

        history.append({"epoch": ep, "tr_loss": float(np.mean(tr_losses)), "va_loss": va_loss, "va_pr_auc": val_pr})
        if val_pr > best_val_pr + 1e-5:
            best_val_pr = val_pr
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            best_epoch = ep
            bad_epochs = 0
        else:
            bad_epochs += 1
            if bad_epochs >= patience:
                break

    train_secs = time.perf_counter() - t0
    model.load_state_dict(best_state)
    model.eval()
    if ckpt_path is not None:
        ckpt_path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(best_state, ckpt_path)

    t_inf0 = time.perf_counter()
    with torch.no_grad():
        p_va_best = torch.sigmoid(forward_fn(model, va_tensors)).numpy()
        p_te_best = torch.sigmoid(forward_fn(model, te_tensors)).numpy()
    inf_ms = (time.perf_counter() - t_inf0) * 1000.0 / max(1, len(p_te_best))

    return {
        "p_val": p_va_best,
        "p_test": p_te_best,
        "best_val_pr_auc": best_val_pr,
        "best_epoch": best_epoch,
        "epochs_run": len(history),
        "train_secs": round(train_secs, 3),
        "inf_ms_per_sample": round(inf_ms, 4),
        "n_params": count_trainable_params(model),
        "history": history,
    }


def _build_sequence_tensors(
    manifest: pd.DataFrame,
    frame_embs: np.ndarray,
    max_frames: int = 4,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Assemble `(N, K, D)`, `(N, K)` dt_days, `(N, K)` valid_mask strictly causally."""
    sid_to_idx = {sid: i for i, sid in enumerate(manifest["sample_id"].tolist())}
    seq_idx = build_causal_sequence_index(manifest, max_frames=max_frames)
    n = len(manifest)
    d = frame_embs.shape[1]
    seq_arr = np.zeros((n, max_frames, d), dtype=np.float32)
    dt_arr = np.zeros((n, max_frames), dtype=np.float32)
    mask_arr = np.zeros((n, max_frames), dtype=np.float32)

    for i, sid in enumerate(manifest["sample_id"].tolist()):
        item = seq_idx[sid]
        k_len = min(len(item.frame_sample_ids), max_frames)
        f_sids = item.frame_sample_ids[-k_len:]
        f_dts = item.dt_hours_before_t0[-k_len:]
        pad = max_frames - k_len
        for j in range(k_len):
            seq_arr[i, pad + j] = frame_embs[sid_to_idx[f_sids[j]]]
            dt_arr[i, pad + j] = f_dts[j] / 24.0
            mask_arr[i, pad + j] = 1.0
        if pad > 0:
            seq_arr[i, :pad] = seq_arr[i, pad : pad + 1]
    return seq_arr, dt_arr, mask_arr


def _record_experiment(
    records: List[dict],
    protocol: str,
    horizon: str,
    experiment: str,
    model_name: str,
    seed: int,
    out: Dict[str, object],
    va_manifest: pd.DataFrame,
    te_manifest: pd.DataFrame,
    y_va: np.ndarray,
    y_te: np.ndarray,
) -> None:
    p_va = out["p_val"]
    p_te = out["p_test"]
    th = select_validation_threshold(y_va, p_va)
    va_m = compute_binary_metrics(
        y_va,
        p_va,
        threshold=th,
        days_until_lesion=pd.to_numeric(va_manifest["days_until_first_lesion"], errors="coerce").to_numpy(),
    )
    meta_info = {
        "protocol": protocol,
        "horizon": horizon,
        "experiment": experiment,
        "model": model_name,
        "seed": seed,
        "n_params": out["n_params"],
        "train_secs": out["train_secs"],
        "inf_ms_per_sample": out["inf_ms_per_sample"],
        "best_epoch": out["best_epoch"],
        "epochs_run": out["epochs_run"],
        "val_pr_auc": out["best_val_pr_auc"],
    }
    records.append({**meta_info, "stratum": "S0", "split": "validation", **va_m})

    strata_res = evaluate_all_strata(te_manifest, y_te, p_te, threshold=th)
    for stratum_name, metrics in strata_res.items():
        records.append({**meta_info, "stratum": stratum_name, "split": "test", **metrics})


def run_deep_and_quantum_suite(base: Path = PROJECT_ROOT) -> None:
    t_all = time.perf_counter()
    torch.set_num_threads(min(8, torch.get_num_threads()))
    PHASE4_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    runs_dir = base / "runs/phase4"
    runs_dir.mkdir(parents=True, exist_ok=True)

    manifest = pd.read_csv(
        base / "data/processed/phase4/phase4_sample_manifest.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )

    print("Loading causal 14d weather tensors (N=1,628)...")
    w14_raw = load_weather_sequence_tensor(manifest["weather_14d_path"].tolist(), base=base, expected_rows=336)
    print("Extracting/loading ResNet-18 embeddings (suppressed & unsuppressed)...")
    rgb_emb_supp = extract_or_load_resnet18_features(manifest, base=base, suppress_marks=True)
    rgb_emb_unsupp = extract_or_load_resnet18_features(manifest, base=base, suppress_marks=False)

    rgb_seq_supp, dt_seq, mask_seq = _build_sequence_tensors(manifest, rgb_emb_supp, max_frames=4)
    rgb_seq_unsupp, _, _ = _build_sequence_tensors(manifest, rgb_emb_unsupp, max_frames=4)

    # Also load raw normalized (96, 384) t0 images for End-to-End LightLeafCNN + Grad-CAM on primary protocol
    print("Loading/caching aspect-preserving (96, 384) RGB crops for LightLeafCNN...", flush=True)
    img_cache = PHASE4_RESULTS_DIR / "feature_cache/rgb_supp_96x384_f16.npy"
    mean_t = IMAGENET_MEAN.reshape(1, 3, 1, 1)
    std_t = IMAGENET_STD.reshape(1, 3, 1, 1)
    if img_cache.exists():
        imgs_t0 = np.load(img_cache).astype(np.float32)
    else:
        from concurrent.futures import ThreadPoolExecutor
        def _load_one_img(p: str) -> np.ndarray:
            return load_processed_rgb(p, base=base, target_hw=(96, 384), suppress_marks=True)
        with ThreadPoolExecutor(max_workers=8) as ex:
            imgs_raw = np.stack(list(ex.map(_load_one_img, manifest["image_path"].tolist())), axis=0)
        imgs_t0 = ((imgs_raw - mean_t) / std_t).astype(np.float32)
        np.save(img_cache, imgs_t0.astype(np.float16))

    records: List[dict] = []
    comparisons: List[dict] = []

    for protocol in ("primary_plot_grouped", "year_generalization"):
        tr_base, va_base, te_base = _prepare_protocol_masks(manifest, protocol)

        # Fit scalers and metadata encoders strictly on protocol training rows
        w_scaler = TrainOnlyScaler.fit(w14_raw[tr_base])
        w14_scaled = w_scaler.transform(w14_raw)
        w7_scaled = w14_scaled[:, -168:, :]

        rgb_scaler_s = TrainOnlyScaler.fit(rgb_emb_supp[tr_base])
        # Apply same train scaler to each step in sequence
        rgb_seq_s_sc = rgb_scaler_s.transform(rgb_seq_supp)

        rgb_scaler_u = TrainOnlyScaler.fit(rgb_emb_unsupp[tr_base])
        rgb_seq_u_sc = rgb_scaler_u.transform(rgb_seq_unsupp)

        meta_enc = MetadataEncoder.fit(manifest[tr_base])
        assert_feature_allowlist(meta_enc.feature_names)
        meta_mat = meta_enc.transform(manifest)
        meta_dim = meta_mat.shape[1]

        for horizon in HORIZONS:
            print(f"[DL/QML] Starting {protocol} / {horizon} ...", flush=True)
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

            seed_preds_e5: List[np.ndarray] = []
            seed_preds_e6: List[np.ndarray] = []
            last_e1_pred: Optional[np.ndarray] = None
            last_e2_t0_pred: Optional[np.ndarray] = None
            last_e2_seq_pred: Optional[np.ndarray] = None

            # 1. Single-seed baselines & ablations (seed=42)
            set_seed(42)

            # E1 Weather GRU 14d (and 7d ablation on primary)
            for w_tag, w_arr in (("E1_weather_gru_14d", w14_scaled), ("E1_weather_gru_7d", w7_scaled)):
                if w_tag == "E1_weather_gru_7d" and protocol != "primary_plot_grouped":
                    continue
                set_seed(42)
                ds_tr = TensorDataset(torch.from_numpy(w_arr[m_tr]), torch.from_numpy(y_tr))
                dl_tr = DataLoader(ds_tr, batch_size=64, shuffle=True)
                mod = WeatherOnlyNet(in_channels=11, hidden_dim=48, dropout=0.25)
                out = _train_binary_model(
                    mod, dl_tr, (torch.from_numpy(w_arr[m_va]),), (torch.from_numpy(w_arr[m_te]),),
                    y_tr, y_va, lambda m, xs: m(xs[0]),
                    epochs=30, patience=7, lr=1e-3,
                    ckpt_path=runs_dir / f"{protocol}_{horizon}_{w_tag}_s42.pt",
                )
                if w_tag == "E1_weather_gru_14d":
                    last_e1_pred = out["p_test"]
                _record_experiment(records, protocol, horizon, w_tag, "WeatherGRU", 42, out, va_manifest, te_manifest, y_va, y_te)

            # E2 ResNet-18 RGB t0 vs seq4 (+ unsuppressed ablation on primary)
            e2_variants = [
                ("E2_rgb_resnet_t0", rgb_seq_s_sc, False),
                ("E2_rgb_resnet_seq4", rgb_seq_s_sc, True),
            ]
            if protocol == "primary_plot_grouped":
                e2_variants.append(("E2_rgb_resnet_seq4_unsupp", rgb_seq_u_sc, True))

            for e2_tag, r_arr, use_seq in e2_variants:
                set_seed(42)
                ds_tr = TensorDataset(
                    torch.from_numpy(r_arr[m_tr]),
                    torch.from_numpy(dt_seq[m_tr]),
                    torch.from_numpy(mask_seq[m_tr]),
                    torch.from_numpy(y_tr),
                )
                dl_tr = DataLoader(ds_tr, batch_size=64, shuffle=True)
                mod = RGBPrecomputedNet(in_dim=512, hidden_dim=48, use_sequence=use_seq, dropout=0.3)
                out = _train_binary_model(
                    mod, dl_tr,
                    (torch.from_numpy(r_arr[m_va]), torch.from_numpy(dt_seq[m_va]), torch.from_numpy(mask_seq[m_va])),
                    (torch.from_numpy(r_arr[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mask_seq[m_te])),
                    y_tr, y_va, lambda m, xs: m(xs[0], xs[1], xs[2]),
                    epochs=30, patience=7, lr=8e-4,
                    ckpt_path=runs_dir / f"{protocol}_{horizon}_{e2_tag}_s42.pt",
                )
                if e2_tag == "E2_rgb_resnet_t0":
                    last_e2_t0_pred = out["p_test"]
                elif e2_tag == "E2_rgb_resnet_seq4":
                    last_e2_seq_pred = out["p_test"]
                _record_experiment(records, protocol, horizon, e2_tag, "ResNet18Seq", 42, out, va_manifest, te_manifest, y_va, y_te)

            # E2 End-to-End LightLeafCNN on primary protocol (also used for Grad-CAM)
            if protocol == "primary_plot_grouped":
                set_seed(42)
                ds_tr = TensorDataset(torch.from_numpy(imgs_t0[m_tr]), torch.from_numpy(y_tr))
                dl_tr = DataLoader(ds_tr, batch_size=64, shuffle=True)
                mod = RGBEndToEndCNNNet(hidden_dim=48, dropout=0.3)
                out = _train_binary_model(
                    mod, dl_tr, (torch.from_numpy(imgs_t0[m_va]),), (torch.from_numpy(imgs_t0[m_te]),),
                    y_tr, y_va, lambda m, xs: m(xs[0]),
                    epochs=18, patience=6, lr=5e-4,
                    ckpt_path=runs_dir / f"{protocol}_{horizon}_E2_lightcnn_s42.pt",
                )
                _record_experiment(records, protocol, horizon, "E2_rgb_lightcnn_e2e", "LightLeafCNN", 42, out, va_manifest, te_manifest, y_va, y_te)

            # E4 Multimodal Concat Fusion
            set_seed(42)
            ds_tr = TensorDataset(
                torch.from_numpy(w14_scaled[m_tr]),
                torch.from_numpy(rgb_seq_s_sc[m_tr]),
                torch.from_numpy(dt_seq[m_tr]),
                torch.from_numpy(mask_seq[m_tr]),
                torch.from_numpy(meta_mat[m_tr]),
                torch.from_numpy(y_tr),
            )
            dl_tr = DataLoader(ds_tr, batch_size=64, shuffle=True)
            va_tup = (
                torch.from_numpy(w14_scaled[m_va]),
                torch.from_numpy(rgb_seq_s_sc[m_va]),
                torch.from_numpy(dt_seq[m_va]),
                torch.from_numpy(mask_seq[m_va]),
                torch.from_numpy(meta_mat[m_va]),
            )
            te_tup = (
                torch.from_numpy(w14_scaled[m_te]),
                torch.from_numpy(rgb_seq_s_sc[m_te]),
                torch.from_numpy(dt_seq[m_te]),
                torch.from_numpy(mask_seq[m_te]),
                torch.from_numpy(meta_mat[m_te]),
            )
            mod = MultimodalConcatNet(weather_channels=11, rgb_dim=512, meta_dim=meta_dim, hidden_dim=48, dropout=0.3)
            out = _train_binary_model(
                mod, dl_tr, va_tup, te_tup, y_tr, y_va,
                lambda m, xs: m(xs[0], xs[1], xs[2], xs[3], xs[4]),
                epochs=30, patience=7, lr=8e-4,
                ckpt_path=runs_dir / f"{protocol}_{horizon}_E4_concat_s42.pt",
            )
            _record_experiment(records, protocol, horizon, "E4_multimodal_concat", "MultimodalConcat", 42, out, va_manifest, te_manifest, y_va, y_te)

            # 2. Matched E5 (Classical Attention) vs E6 (Quantum Variational Attention, 4-qubit) across 3 seeds
            seeds = (42, 1337, 2026) if protocol == "primary_plot_grouped" else (42,)
            for seed in seeds:
                for exp_tag, use_q, n_q, reup in (
                    ("E5_matched_cattn_4d", False, 4, True),
                    ("E6_quantum_attn_4q", True, 4, True),
                ):
                    set_seed(seed)
                    mod = MultimodalTokenAttentionNet(
                        weather_channels=11,
                        rgb_dim=512,
                        meta_dim=meta_dim,
                        enc_hidden=48,
                        d_bot=n_q,
                        n_layers=2,
                        use_quantum=use_q,
                        reupload=reup,
                        dropout=0.25,
                    )
                    out = _train_binary_model(
                        mod, dl_tr, va_tup, te_tup, y_tr, y_va,
                        lambda m, xs: m(xs[0], xs[1], xs[2], xs[3], xs[4])[0],
                        epochs=28, patience=7, lr=1e-3,
                        ckpt_path=runs_dir / f"{protocol}_{horizon}_{exp_tag}_s{seed}.pt",
                        shuffle_seed=seed,
                    )
                    if exp_tag == "E5_matched_cattn_4d":
                        seed_preds_e5.append(out["p_test"])
                    else:
                        seed_preds_e6.append(out["p_test"])
                    _record_experiment(
                        records, protocol, horizon, exp_tag,
                        "QuantumAttn4Q" if use_q else "ClassicalAttn4D",
                        seed, out, va_manifest, te_manifest, y_va, y_te,
                    )

            # 6-qubit capacity scaling + no-reupload quantum ablations on primary H3 & H5
            if protocol == "primary_plot_grouped" and horizon in ("H3", "H5"):
                for exp_tag, use_q, d_b, reup in (
                    ("E5_matched_cattn_6d", False, 6, True),
                    ("E6_quantum_attn_6q", True, 6, True),
                    ("E6_quantum_attn_4q_noreupload", True, 4, False),
                ):
                    set_seed(42)
                    mod = MultimodalTokenAttentionNet(
                        weather_channels=11, rgb_dim=512, meta_dim=meta_dim,
                        enc_hidden=48, d_bot=d_b, n_layers=2,
                        use_quantum=use_q, reupload=reup, dropout=0.25,
                    )
                    out = _train_binary_model(
                        mod, dl_tr, va_tup, te_tup, y_tr, y_va,
                        lambda m, xs: m(xs[0], xs[1], xs[2], xs[3], xs[4])[0],
                        epochs=26, patience=7, lr=1e-3,
                        shuffle_seed=42,
                    )
                    _record_experiment(records, protocol, horizon, exp_tag, exp_tag, 42, out, va_manifest, te_manifest, y_va, y_te)

            # Paired cluster bootstrap comparisons on seed=42 + ensemble mean over seeds
            e5_mean = np.mean(seed_preds_e5, axis=0)
            e6_mean = np.mean(seed_preds_e6, axis=0)
            for cname, pa, pb in (
                ("E6_quantum_4q_vs_E5_classical_4d_mean_seeds", e6_mean, e5_mean),
                ("E6_quantum_4q_vs_E1_weather_gru_14d", seed_preds_e6[0], last_e1_pred),
                ("E2_resnet_seq4_vs_E2_resnet_t0", last_e2_seq_pred, last_e2_t0_pred),
            ):
                tst = paired_cluster_bootstrap_test(y_te, pa, pb, clusters=te_clusters, n_boot=800, seed=42)
                comparisons.append({"protocol": protocol, "horizon": horizon, "comparison": cname, **tst})

            pd.DataFrame(records).to_csv(PHASE4_RESULTS_DIR / "deep_and_quantum_summary.csv", index=False)
            pd.DataFrame(comparisons).to_csv(PHASE4_RESULTS_DIR / "deep_and_quantum_comparisons.csv", index=False)
            print(f"[DL/QML] Flushed partial results after {protocol} / {horizon} ({len(records)} rows)", flush=True)

    res_df = pd.DataFrame(records)
    comp_df = pd.DataFrame(comparisons)
    res_df.to_csv(PHASE4_RESULTS_DIR / "deep_and_quantum_summary.csv", index=False)
    comp_df.to_csv(PHASE4_RESULTS_DIR / "deep_and_quantum_comparisons.csv", index=False)
    elapsed = time.perf_counter() - t_all
    print(f"Completed deep & quantum suite ({len(res_df)} rows) in {elapsed:.1f}s")


if __name__ == "__main__":
    run_deep_and_quantum_suite()
