"""Persist all missing Phase 5 model checkpoints, scalers, training histories, and OOF predictions
into `runs/phase5/` and `data/processed/phase5/predictions/` without altering original Phase 5 CSVs.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedGroupKFold
from torch.utils.data import DataLoader, TensorDataset

from src.data.config import HORIZONS, PROJECT_ROOT
from src.data.image_loader import IMAGENET_MEAN, IMAGENET_STD, load_processed_rgb
from src.data.metadata_features import MetadataEncoder
from src.data.resnet_cache import extract_or_load_resnet18_features
from src.data.weather_loader import TrainOnlyScaler, load_weather_sequence_tensor
from src.evaluation.metrics import compute_binary_metrics, select_validation_threshold
from src.inference.checkpoint_bundle import save_sklearn_bundle, save_torch_bundle
from src.models.classical_tabular import fit_tabular_model
from src.models.deep_models import (
    MultimodalConcatNet,
    MultimodalTokenAttentionNet,
    RGBPrecomputedNet,
    TrackBSequenceAttentionNet,
    WeatherOnlyNet,
)
from src.phase5.run_external_zenodo_wheat import load_zenodo_longitudinal
from src.training.run_deep_and_quantum import _build_sequence_tensors, _train_binary_model, set_seed
from src.training.run_tabular_baselines import _prepare_protocol_masks
from src.validation.integrity import assert_feature_allowlist


def export_zenodo_artifacts(base: Path = PROJECT_ROOT) -> Dict[str, object]:
    """Run P5-EXT-01 Zenodo 5-fold GroupKFold saving all fold checkpoints, scalers, histories & OOF predictions."""
    torch.set_num_threads(min(8, torch.get_num_threads()))
    out_dir = base / "runs/phase5/external_zenodo"
    out_dir.mkdir(parents=True, exist_ok=True)
    pred_dir = base / "data/processed/phase5/predictions"
    pred_dir.mkdir(parents=True, exist_ok=True)

    seq_arr, tab_arr, y, fold_ids, tab_names, meta = load_zenodo_longitudinal(base=base)
    uniq_folds = sorted(np.unique(fold_ids).tolist())

    oof_rows: List[pd.DataFrame] = []
    hist_rows: List[dict] = []
    n_bundles = 0

    for f in uniq_folds:
        te_m = fold_ids == f
        va_f = uniq_folds[(uniq_folds.index(f) + 1) % len(uniq_folds)]
        va_m = fold_ids == va_f
        tr_m = (~te_m) & (~va_m)

        # Classical fold models
        for mf in ("logreg", "rf", "lgbm"):
            res = fit_tabular_model(mf, tab_arr[tr_m], y[tr_m], tab_arr[va_m], y[va_m], tab_arr[te_m], tab_names, seed=42)
            th = select_validation_threshold(y[va_m], res.p_val)
            stem = f"zenodo_fold{f}_{mf}_s42"
            save_sklearn_bundle(
                bundle_path=out_dir / f"{stem}.bundle.json",
                model_path=out_dir / f"{stem}.joblib",
                estimator=res.estimator, model_family=mf, feature_names=tab_names,
                scaler=res.scaler, val_threshold=th, best_params=res.best_params,
                extra_meta={"p5_id": "P5-EXT-01", "dataset": "Zenodo_22769969", "fold": int(f), "seed": 42},
                eval_metrics={"test_fold": compute_binary_metrics(y[te_m], res.p_test, threshold=th)},
                base=base,
            )
            oof_rows.append(pd.DataFrame({
                "tile_group_id": meta.loc[te_m, "tile_group_id"].tolist(),
                "fold": int(f), "model": mf, "seed": 42,
                "y_true": y[te_m], "p_pred": res.p_test, "val_threshold": th,
            }))
            n_bundles += 1

        sc = TrainOnlyScaler.fit(seq_arr[tr_m])
        s_tr, s_va, s_te = sc.transform(seq_arr[tr_m]), sc.transform(seq_arr[va_m]), sc.transform(seq_arr[te_m])

        for sd in (42, 1337, 2026):
            for tag, use_q in (("E5_ClassicalAttn_4d", False), ("E6_QuantumAttn_4q", True)):
                set_seed(sd)
                kwargs = {
                    "in_channels": int(s_tr.shape[-1]), "seq_len": 3, "d_bot": 4,
                    "n_layers": 2, "use_quantum": use_q, "dropout": 0.2, "token_stride": 1,
                }
                mod = TrackBSequenceAttentionNet(**kwargs)
                dl = DataLoader(TensorDataset(torch.from_numpy(s_tr), torch.from_numpy(y[tr_m])), batch_size=32, shuffle=True)
                out = _train_binary_model(
                    mod, dl, (torch.from_numpy(s_va),), (torch.from_numpy(s_te),),
                    y[tr_m], y[va_m], lambda m, xs: m(xs[0])[0],
                    epochs=36, patience=9, lr=2e-3, weight_decay=5e-4,
                    ckpt_path=out_dir / f"zenodo_fold{f}_{tag}_s{sd}.pt",
                )
                th = select_validation_threshold(y[va_m], out["p_val"])
                save_torch_bundle(
                    bundle_path=out_dir / f"zenodo_fold{f}_{tag}_s{sd}.bundle.json",
                    weights_path=out_dir / f"zenodo_fold{f}_{tag}_s{sd}.pt",
                    model_class="TrackBSequenceAttentionNet", model_kwargs=kwargs, model=mod,
                    scalers={"seq": sc}, val_threshold=th,
                    extra_meta={"p5_id": "P5-EXT-01", "dataset": "Zenodo_22769969", "fold": int(f), "model": tag, "seed": sd},
                    history=out["history"],
                    eval_metrics={"test_fold": compute_binary_metrics(y[te_m], out["p_test"], threshold=th)},
                    base=base, save_weights=False,
                )
                for hr in out["history"]:
                    hist_rows.append({"fold": int(f), "model": tag, "seed": sd, **hr})
                oof_rows.append(pd.DataFrame({
                    "tile_group_id": meta.loc[te_m, "tile_group_id"].tolist(),
                    "fold": int(f), "model": tag, "seed": sd,
                    "y_true": y[te_m], "p_pred": out["p_test"], "val_threshold": th,
                }))
                n_bundles += 1
        print(f"[Phase5 Zenodo] Fold {f} saved ({n_bundles} total bundles)", flush=True)

    pd.concat(oof_rows, ignore_index=True).to_csv(pred_dir / "zenodo_oof_predictions.csv", index=False)
    pd.DataFrame(hist_rows).to_csv(out_dir / "zenodo_training_histories.csv", index=False)
    return {"zenodo_bundles": n_bundles, "history_rows": len(hist_rows)}


def export_strict_cv_artifacts(base: Path = PROJECT_ROOT) -> Dict[str, object]:
    """Persist P5-STR-02 & P5-STR-03 fold checkpoints, scalers, histories & OOF predictions."""
    torch.set_num_threads(min(8, torch.get_num_threads()))
    out_dir = base / "runs/phase5/strict_cv"
    out_dir.mkdir(parents=True, exist_ok=True)
    pred_dir = base / "data/processed/phase5/predictions"
    pred_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(
        base / "data/processed/phase5/phase5_cohort_manifest.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    cache_dir = base / "data/processed/phase4/results/feature_cache"
    wz = np.load(cache_dir / "weather_summary_14d.npz", allow_pickle=True)
    w_tab, w_names = wz["x"], wz["names"].tolist()
    rz1 = np.load(cache_dir / "rgb_handcrafted_supp.npz", allow_pickle=True)
    rgb_tab, rgb_names = rz1["x"], rz1["names"].tolist()

    w14_raw = load_weather_sequence_tensor(df["weather_14d_path"].tolist(), base=base, expected_rows=336)
    rgb_emb = extract_or_load_resnet18_features(df, base=base, suppress_marks=True)
    rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(df, rgb_emb, max_frames=4)

    cv_configs = [
        ("P5-STR-02", "Cohort_B", "cohort_B", "label"),
        ("P5-STR-02", "Cohort_C_strict", "cohort_C2_zero_damage", "label"),
        ("P5-STR-03", "Cohort_B_strict_target", "cohort_B", "strict_label"),
    ]

    oof_rows: List[pd.DataFrame] = []
    hist_rows: List[dict] = []
    n_bundles = 0

    for p5_id, c_name, c_col, lbl_prefix in cv_configs:
        sub_mask = df[c_col].to_numpy(dtype=bool)
        for hor in HORIZONS:
            y_ser = df[f"{lbl_prefix}_{hor}"]
            valid = sub_mask & y_ser.notna().to_numpy()
            idx_sub = np.where(valid)[0]
            y_sub = y_ser.iloc[idx_sub].to_numpy(dtype=int)
            groups = df["plot_UID"].iloc[idx_sub].to_numpy()
            if len(np.unique(groups)) < 5 or (y_sub == 1).sum() < 10 or (y_sub == 0).sum() < 10:
                continue

            sgkf = StratifiedGroupKFold(n_splits=5)
            for fold_i, (tr_rel, te_rel) in enumerate(sgkf.split(idx_sub, y_sub, groups)):
                tr_idx = idx_sub[tr_rel]
                te_idx = idx_sub[te_rel]
                y_tr, y_te = y_sub[tr_rel], y_sub[te_rel]
                if len(np.unique(y_te)) < 2 or len(np.unique(y_tr)) < 2:
                    continue

                tr_plots = np.unique(df["plot_UID"].iloc[tr_idx].to_numpy())
                rng = np.random.default_rng(42 + fold_i)
                perm_p = rng.permutation(len(tr_plots))
                va_p = set(tr_plots[perm_p[: max(2, int(round(0.2 * len(tr_plots))))]].tolist())
                is_va_f = df["plot_UID"].iloc[tr_idx].isin(va_p).to_numpy()
                ftr_idx, fva_idx = tr_idx[~is_va_f], tr_idx[is_va_f]
                yf_tr, yf_va = y_ser.iloc[ftr_idx].to_numpy(dtype=int), y_ser.iloc[fva_idx].to_numpy(dtype=int)
                if len(np.unique(yf_tr)) < 2 or len(np.unique(yf_va)) < 2:
                    ftr_idx, fva_idx = tr_idx, te_idx
                    yf_tr, yf_va = y_tr, y_te

                m_enc = MetadataEncoder.fit(df.iloc[ftr_idx])
                assert_feature_allowlist(m_enc.feature_names)
                meta_all = m_enc.transform(df)
                meta_dim = meta_all.shape[1]

                # Tabular fold models
                for key, feat_mat, f_names, fam, uses_meta in (
                    ("E1_weather_logreg", w_tab, w_names, "logreg", False),
                    ("E1_weather_lgbm", w_tab, w_names, "lgbm", False),
                    ("E2_rgb_handcrafted_logreg", rgb_tab, rgb_names, "logreg", False),
                    ("E3_metadata_logreg", meta_all, m_enc.feature_names, "logreg", True),
                    ("E4_tab_weather_rgb_logreg", np.concatenate([w_tab, rgb_tab], axis=1), w_names + rgb_names, "logreg", False),
                ):
                    res = fit_tabular_model(fam, feat_mat[ftr_idx], yf_tr, feat_mat[fva_idx], yf_va, feat_mat[te_idx], f_names, seed=42)
                    th = select_validation_threshold(yf_va, res.p_val)
                    stem = f"{c_name}_{hor}_fold{fold_i}_{key}"
                    save_sklearn_bundle(
                        bundle_path=out_dir / f"{stem}.bundle.json",
                        model_path=out_dir / f"{stem}.joblib",
                        estimator=res.estimator, model_family=fam, feature_names=f_names,
                        scaler=res.scaler, metadata_encoder=m_enc if uses_meta else None,
                        val_threshold=th, best_params=res.best_params,
                        extra_meta={"p5_id": p5_id, "cohort": c_name, "horizon": hor, "fold": fold_i, "model": key},
                        base=base,
                    )
                    oof_rows.append(pd.DataFrame({
                        "sample_id": df.iloc[te_idx]["sample_id"].tolist(), "p5_id": p5_id,
                        "cohort": c_name, "horizon": hor, "fold": fold_i, "model": key,
                        "y_true": y_te, "p_pred": res.p_test, "val_threshold": th,
                    }))
                    n_bundles += 1

                # Deep & Quantum fold models
                ws = TrainOnlyScaler.fit(w14_raw[ftr_idx])
                w_tr, w_va, w_te = torch.from_numpy(ws.transform(w14_raw[ftr_idx])), torch.from_numpy(ws.transform(w14_raw[fva_idx])), torch.from_numpy(ws.transform(w14_raw[te_idx]))
                rs = TrainOnlyScaler.fit(rgb_emb[ftr_idx])
                r_tr, r_va, r_te = torch.from_numpy(rs.transform(rgb_seq[ftr_idx])), torch.from_numpy(rs.transform(rgb_seq[fva_idx])), torch.from_numpy(rs.transform(rgb_seq[te_idx]))
                dt_tr, dt_va, dt_te = torch.from_numpy(dt_seq[ftr_idx]), torch.from_numpy(dt_seq[fva_idx]), torch.from_numpy(dt_seq[te_idx])
                mk_tr, mk_va, mk_te = torch.from_numpy(mask_seq[ftr_idx]), torch.from_numpy(mask_seq[fva_idx]), torch.from_numpy(mask_seq[te_idx])
                mt_tr, mt_va, mt_te = torch.from_numpy(meta_all[ftr_idx]), torch.from_numpy(meta_all[fva_idx]), torch.from_numpy(meta_all[te_idx])
                yt_tr = torch.from_numpy(yf_tr.astype(np.int64))

                dl_w = DataLoader(TensorDataset(w_tr, yt_tr), batch_size=64, shuffle=True)
                dl_r = DataLoader(TensorDataset(r_tr, dt_tr, mk_tr, yt_tr), batch_size=64, shuffle=True)
                dl_mm = DataLoader(TensorDataset(w_tr, r_tr, dt_tr, mk_tr, mt_tr, yt_tr), batch_size=64, shuffle=True)

                specs = [
                    ("E1_weather_gru_14d", "WeatherOnlyNet", {"in_channels": 11, "hidden_dim": 48, "dropout": 0.25}, dl_w, (w_va,), (w_te,), lambda m, x: m(x[0]), 24, 1e-3, {"weather": ws}, None),
                    ("E2_rgb_resnet_t0", "RGBPrecomputedNet", {"in_dim": 512, "hidden_dim": 48, "use_sequence": False, "dropout": 0.3}, dl_r, (r_va, dt_va, mk_va), (r_te, dt_te, mk_te), lambda m, x: m(x[0], x[1], x[2]), 24, 8e-4, {"rgb": rs}, None),
                    ("E2_rgb_resnet_seq4", "RGBPrecomputedNet", {"in_dim": 512, "hidden_dim": 48, "use_sequence": True, "dropout": 0.3}, dl_r, (r_va, dt_va, mk_va), (r_te, dt_te, mk_te), lambda m, x: m(x[0], x[1], x[2]), 24, 8e-4, {"rgb": rs}, None),
                    ("E4_multimodal_concat", "MultimodalConcatNet", {"weather_channels": 11, "rgb_dim": 512, "meta_dim": meta_dim, "hidden_dim": 48, "dropout": 0.3}, dl_mm, (w_va, r_va, dt_va, mk_va, mt_va), (w_te, r_te, dt_te, mk_te, mt_te), lambda m, x: m(x[0], x[1], x[2], x[3], x[4]), 24, 8e-4, {"weather": ws, "rgb": rs}, m_enc),
                    ("E5_matched_cattn_4d", "MultimodalTokenAttentionNet", {"weather_channels": 11, "rgb_dim": 512, "meta_dim": meta_dim, "enc_hidden": 48, "d_bot": 4, "n_layers": 2, "use_quantum": False, "reupload": True, "dropout": 0.25, "entanglement": "ring"}, dl_mm, (w_va, r_va, dt_va, mk_va, mt_va), (w_te, r_te, dt_te, mk_te, mt_te), lambda m, x: m(x[0], x[1], x[2], x[3], x[4])[0], 22, 1e-3, {"weather": ws, "rgb": rs}, m_enc),
                    ("E6_quantum_attn_4q", "MultimodalTokenAttentionNet", {"weather_channels": 11, "rgb_dim": 512, "meta_dim": meta_dim, "enc_hidden": 48, "d_bot": 4, "n_layers": 2, "use_quantum": True, "reupload": True, "dropout": 0.25, "entanglement": "ring"}, dl_mm, (w_va, r_va, dt_va, mk_va, mt_va), (w_te, r_te, dt_te, mk_te, mt_te), lambda m, x: m(x[0], x[1], x[2], x[3], x[4])[0], 22, 1e-3, {"weather": ws, "rgb": rs}, m_enc),
                ]
                for key, mcls, mkw, dl_i, va_i, te_i, fn, ep, lr_v, scl_map, me in specs:
                    set_seed(42)
                    from src.inference.checkpoint_bundle import build_model_from_spec
                    mod = build_model_from_spec(mcls, mkw)
                    ckpt_p = out_dir / f"{c_name}_{hor}_fold{fold_i}_{key}.pt"
                    out = _train_binary_model(mod, dl_i, va_i, te_i, yf_tr, yf_va, fn, epochs=ep, patience=6, lr=lr_v, ckpt_path=ckpt_p)
                    th = select_validation_threshold(yf_va, out["p_val"])
                    save_torch_bundle(
                        bundle_path=out_dir / f"{c_name}_{hor}_fold{fold_i}_{key}.bundle.json",
                        weights_path=ckpt_p, model_class=mcls, model_kwargs=mkw, model=mod,
                        scalers=scl_map, metadata_encoder=me, val_threshold=th,
                        extra_meta={"p5_id": p5_id, "cohort": c_name, "horizon": hor, "fold": fold_i, "model": key},
                        history=out["history"], base=base, save_weights=False,
                    )
                    for hr in out["history"]:
                        hist_rows.append({"p5_id": p5_id, "cohort": c_name, "horizon": hor, "fold": fold_i, "model": key, **hr})
                    oof_rows.append(pd.DataFrame({
                        "sample_id": df.iloc[te_idx]["sample_id"].tolist(), "p5_id": p5_id,
                        "cohort": c_name, "horizon": hor, "fold": fold_i, "model": key,
                        "y_true": y_te, "p_pred": out["p_test"], "val_threshold": th,
                    }))
                    n_bundles += 1
            print(f"[Phase5 StrictCV] {c_name} / {hor} saved ({n_bundles} bundles total)", flush=True)

    pd.concat(oof_rows, ignore_index=True).to_csv(pred_dir / "strict_cv_oof_predictions.csv", index=False)
    pd.DataFrame(hist_rows).to_csv(out_dir / "strict_cv_training_histories.csv", index=False)
    return {"strict_cv_bundles": n_bundles, "history_rows": len(hist_rows)}


def export_qml_ablation_artifacts(base: Path = PROJECT_ROOT) -> Dict[str, object]:
    """Persist P5-QML-01/02 weights, bundles, training histories & predictions into runs/phase5/qml_ablations/."""
    torch.set_num_threads(min(8, torch.get_num_threads()))
    out_dir = base / "runs/phase5/qml_ablations"
    out_dir.mkdir(parents=True, exist_ok=True)
    pred_dir = base / "data/processed/phase5/predictions"
    pred_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(base / "data/processed/phase5/phase5_cohort_manifest.csv", dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"})
    w14_raw = load_weather_sequence_tensor(df["weather_14d_path"].tolist(), base=base, expected_rows=336)
    rgb_emb = extract_or_load_resnet18_features(df, base=base, suppress_marks=True)
    rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(df, rgb_emb, max_frames=4)

    tr_b, va_b, te_b = _prepare_protocol_masks(df, "primary_plot_grouped")
    w_scaler = TrainOnlyScaler.fit(w14_raw[tr_b])
    w_sc = w_scaler.transform(w14_raw)
    r_scaler = TrainOnlyScaler.fit(rgb_emb[tr_b])
    r_sc = r_scaler.transform(rgb_seq)
    m_enc = MetadataEncoder.fit(df[tr_b])
    m_mat = m_enc.transform(df)
    md = m_mat.shape[1]

    ablation_configs = [
        ("P5-QML-01", "E5_cattn_4d", False, 4, 2, True, "ring", (42, 1337, 2026)),
        ("P5-QML-01", "E6_qattn_4q_L2_ring_reup", True, 4, 2, True, "ring", (42, 1337, 2026)),
        ("P5-QML-01", "E5_cattn_6d", False, 6, 2, True, "ring", (42, 1337, 2026)),
        ("P5-QML-01", "E6_qattn_6q_L2_ring_reup", True, 6, 2, True, "ring", (42, 1337, 2026)),
        ("P5-QML-01", "E6_qattn_4q_noreupload", True, 4, 2, False, "ring", (42, 1337, 2026)),
        ("P5-QML-02", "E6_qattn_4q_L1", True, 4, 1, True, "ring", (42, 1337)),
        ("P5-QML-02", "E6_qattn_4q_L3", True, 4, 3, True, "ring", (42, 1337)),
        ("P5-QML-02", "E6_qattn_4q_noent", True, 4, 2, True, "none", (42, 1337)),
        ("P5-QML-02", "E6_qattn_4q_linear", True, 4, 2, True, "linear", (42, 1337)),
        ("P5-QML-02", "E5_wide_cattn_16d", False, 16, 2, True, "ring", (42, 1337, 2026)),
        ("P5-QML-02", "E5_wide_cattn_32d", False, 32, 2, True, "ring", (42, 1337, 2026)),
    ]

    pred_rows: List[pd.DataFrame] = []
    hist_rows: List[dict] = []
    n_bundles = 0

    for hor in ("H3", "H5"):
        y_ser = df[f"label_{hor}"]
        valid = y_ser.notna().to_numpy()
        y_all = y_ser.fillna(-1).to_numpy(dtype=np.int64)
        m_tr, m_va, m_te = tr_b & valid, va_b & valid, te_b & valid
        y_tr, y_va, y_te = y_all[m_tr], y_all[m_va], y_all[m_te]

        dl_tr = DataLoader(TensorDataset(torch.from_numpy(w_sc[m_tr]), torch.from_numpy(r_sc[m_tr]), torch.from_numpy(dt_seq[m_tr]), torch.from_numpy(mask_seq[m_tr]), torch.from_numpy(m_mat[m_tr]), torch.from_numpy(y_tr)), batch_size=64, shuffle=True)
        va_t = (torch.from_numpy(w_sc[m_va]), torch.from_numpy(r_sc[m_va]), torch.from_numpy(dt_seq[m_va]), torch.from_numpy(mask_seq[m_va]), torch.from_numpy(m_mat[m_va]))
        te_t = (torch.from_numpy(w_sc[m_te]), torch.from_numpy(r_sc[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mask_seq[m_te]), torch.from_numpy(m_mat[m_te]))

        for p5_id, tag, use_q, d_b, n_l, reup, ent, seeds in ablation_configs:
            for sd in seeds:
                set_seed(sd)
                mkw = {"weather_channels": 11, "rgb_dim": 512, "meta_dim": md, "enc_hidden": 48, "d_bot": d_b, "n_layers": n_l, "use_quantum": use_q, "reupload": reup, "dropout": 0.25, "entanglement": ent}
                mod = MultimodalTokenAttentionNet(**mkw)
                ckpt_p = out_dir / f"{hor}_{tag}_s{sd}.pt"
                out = _train_binary_model(mod, dl_tr, va_t, te_t, y_tr, y_va, lambda m, xs: m(xs[0], xs[1], xs[2], xs[3], xs[4])[0], epochs=26, patience=7, lr=1e-3, ckpt_path=ckpt_p)
                th = select_validation_threshold(y_va, out["p_val"])
                save_torch_bundle(
                    bundle_path=out_dir / f"{hor}_{tag}_s{sd}.bundle.json",
                    weights_path=ckpt_p, model_class="MultimodalTokenAttentionNet", model_kwargs=mkw,
                    model=mod, scalers={"weather": w_scaler, "rgb": r_scaler}, metadata_encoder=m_enc,
                    val_threshold=th, extra_meta={"p5_id": p5_id, "horizon": hor, "config": tag, "seed": sd},
                    history=out["history"], eval_metrics={"test_S0": compute_binary_metrics(y_te, out["p_test"], threshold=th)},
                    base=base, save_weights=False,
                )
                for hr in out["history"]:
                    hist_rows.append({"horizon": hor, "config": tag, "seed": sd, **hr})
                pred_rows.append(pd.DataFrame({
                    "sample_id": df.loc[m_te, "sample_id"].tolist(), "horizon": hor, "config": tag, "seed": sd,
                    "y_true": y_te, "p_pred": out["p_test"], "val_threshold": th,
                }))
                n_bundles += 1
            print(f"[Phase5 QML] {hor} {tag} persisted ({n_bundles} bundles)", flush=True)

    pd.concat(pred_rows, ignore_index=True).to_csv(pred_dir / "qml_ablation_predictions.csv", index=False)
    pd.DataFrame(hist_rows).to_csv(out_dir / "qml_ablation_histories.csv", index=False)
    return {"qml_ablation_bundles": n_bundles, "history_rows": len(hist_rows)}


def export_robustness_artifacts(base: Path = PROJECT_ROOT) -> Dict[str, object]:
    """Persist P5-GEN-02 (window 72/168/336h) & P5-GEN-03 (image geometry) weights & histories."""
    torch.set_num_threads(min(8, torch.get_num_threads()))
    out_dir = base / "runs/phase5/robustness"
    out_dir.mkdir(parents=True, exist_ok=True)
    pred_dir = base / "data/processed/phase5/predictions"
    pred_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(base / "data/processed/phase5/phase5_cohort_manifest.csv", dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"})
    w14_raw = load_weather_sequence_tensor(df["weather_14d_path"].tolist(), base=base, expected_rows=336)
    tr_b, va_b, te_b = _prepare_protocol_masks(df, "primary_plot_grouped")
    w_scaler = TrainOnlyScaler.fit(w14_raw[tr_b])
    w_sc = w_scaler.transform(w14_raw)

    hist_rows: List[dict] = []
    pred_rows: List[pd.DataFrame] = []
    n_bundles = 0

    for hor in ("H3", "H5"):
        y_ser = df[f"label_{hor}"]
        valid = y_ser.notna().to_numpy()
        y_all = y_ser.fillna(-1).to_numpy(dtype=np.int64)
        m_tr, m_va, m_te = tr_b & valid, va_b & valid, te_b & valid
        y_tr, y_va, y_te = y_all[m_tr], y_all[m_va], y_all[m_te]

        for win_h in (72, 168, 336):
            w_slice = w_sc[:, -win_h:, :]
            for sd in (42, 1337):
                set_seed(sd)
                mkw = {"in_channels": 11, "hidden_dim": 48, "dropout": 0.25}
                mod = WeatherOnlyNet(**mkw)
                dl = DataLoader(TensorDataset(torch.from_numpy(w_slice[m_tr]), torch.from_numpy(y_tr)), batch_size=64, shuffle=True)
                ckpt_p = out_dir / f"win_{hor}_w{win_h}h_s{sd}.pt"
                out = _train_binary_model(mod, dl, (torch.from_numpy(w_slice[m_va]),), (torch.from_numpy(w_slice[m_te]),), y_tr, y_va, lambda m, x: m(x[0]), epochs=28, patience=7, lr=1e-3, ckpt_path=ckpt_p)
                th = select_validation_threshold(y_va, out["p_val"])
                save_torch_bundle(
                    bundle_path=out_dir / f"win_{hor}_w{win_h}h_s{sd}.bundle.json",
                    weights_path=ckpt_p, model_class="WeatherOnlyNet", model_kwargs=mkw, model=mod,
                    scalers={"weather": w_scaler}, val_threshold=th,
                    extra_meta={"p5_id": "P5-GEN-02", "horizon": hor, "window_h": win_h, "seed": sd},
                    history=out["history"], base=base, save_weights=False,
                )
                for hr in out["history"]:
                    hist_rows.append({"p5_id": "P5-GEN-02", "horizon": hor, "variant": f"w{win_h}h", "seed": sd, **hr})
                pred_rows.append(pd.DataFrame({"sample_id": df.loc[m_te, "sample_id"].tolist(), "p5_id": "P5-GEN-02", "horizon": hor, "variant": f"w{win_h}h", "seed": sd, "y_true": y_te, "p_pred": out["p_test"]}))
                n_bundles += 1

    # Image Geometry from cached ResNet embeddings (Phase 4 96x384 + Phase 5 128x512 & 224x224)
    geom_caches = [
        ("96x384_aspect_1to4", extract_or_load_resnet18_features(df, base=base, suppress_marks=True)),
        ("128x512_aspect_1to4_hd", np.load(base / "data/processed/phase5/results/feature_cache/resnet18_128x512_aspect_1to4_hd.npy")),
        ("224x224_squashed_1to1", np.load(base / "data/processed/phase5/results/feature_cache/resnet18_224x224_squashed_1to1.npy")),
    ]
    for tag, emb in geom_caches:
        rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(df, emb, max_frames=4)
        r_scaler = TrainOnlyScaler.fit(emb[tr_b])
        r_sc = r_scaler.transform(rgb_seq)
        for hor in ("H3", "H5"):
            y_ser = df[f"label_{hor}"]
            valid = y_ser.notna().to_numpy()
            y_all = y_ser.fillna(-1).to_numpy(dtype=np.int64)
            m_tr, m_va, m_te = tr_b & valid, va_b & valid, te_b & valid
            y_tr, y_va, y_te = y_all[m_tr], y_all[m_va], y_all[m_te]
            for use_seq in (False, True):
                for sd in (42, 1337):
                    set_seed(sd)
                    mkw = {"in_dim": 512, "hidden_dim": 48, "use_sequence": use_seq, "dropout": 0.3}
                    mod = RGBPrecomputedNet(**mkw)
                    dl = DataLoader(TensorDataset(torch.from_numpy(r_sc[m_tr]), torch.from_numpy(dt_seq[m_tr]), torch.from_numpy(mask_seq[m_tr]), torch.from_numpy(y_tr)), batch_size=64, shuffle=True)
                    seq_lbl = "seq4" if use_seq else "t0"
                    ckpt_p = out_dir / f"geom_{hor}_{tag}_{seq_lbl}_s{sd}.pt"
                    out = _train_binary_model(mod, dl, (torch.from_numpy(r_sc[m_va]), torch.from_numpy(dt_seq[m_va]), torch.from_numpy(mask_seq[m_va])), (torch.from_numpy(r_sc[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mask_seq[m_te])), y_tr, y_va, lambda m, x: m(x[0], x[1], x[2]), epochs=26, patience=6, lr=8e-4, ckpt_path=ckpt_p)
                    th = select_validation_threshold(y_va, out["p_val"])
                    save_torch_bundle(
                        bundle_path=out_dir / f"geom_{hor}_{tag}_{seq_lbl}_s{sd}.bundle.json",
                        weights_path=ckpt_p, model_class="RGBPrecomputedNet", model_kwargs=mkw, model=mod,
                        scalers={"rgb": r_scaler}, val_threshold=th,
                        extra_meta={"p5_id": "P5-GEN-03", "horizon": hor, "geometry": tag, "use_seq": use_seq, "seed": sd},
                        history=out["history"], base=base, save_weights=False,
                    )
                    for hr in out["history"]:
                        hist_rows.append({"p5_id": "P5-GEN-03", "horizon": hor, "variant": f"{tag}_{seq_lbl}", "seed": sd, **hr})
                    pred_rows.append(pd.DataFrame({"sample_id": df.loc[m_te, "sample_id"].tolist(), "p5_id": "P5-GEN-03", "horizon": hor, "variant": f"{tag}_{seq_lbl}", "seed": sd, "y_true": y_te, "p_pred": out["p_test"]}))
                    n_bundles += 1

    pd.concat(pred_rows, ignore_index=True).to_csv(pred_dir / "robustness_predictions.csv", index=False)
    pd.DataFrame(hist_rows).to_csv(out_dir / "robustness_training_histories.csv", index=False)
    return {"robustness_bundles": n_bundles, "history_rows": len(hist_rows)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Persist Phase 5 checkpoints, histories, and OOF predictions.")
    parser.add_argument("--part", choices=["external", "strict_cv", "qml_ablations", "robustness", "all"], default="all")
    args = parser.parse_args()
    summary = {}
    if args.part in ("external", "all"):
        summary["external"] = export_zenodo_artifacts()
    if args.part in ("robustness", "all"):
        summary["robustness"] = export_robustness_artifacts()
    if args.part in ("strict_cv", "all"):
        summary["strict_cv"] = export_strict_cv_artifacts()
    if args.part in ("qml_ablations", "all"):
        summary["qml_ablations"] = export_qml_ablation_artifacts()
    out_json = PROJECT_ROOT / "runs/phase5/phase5_artifact_summary.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    if out_json.exists():
        prev = json.loads(out_json.read_text(encoding="utf-8"))
        prev.update(summary)
        summary = prev
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
