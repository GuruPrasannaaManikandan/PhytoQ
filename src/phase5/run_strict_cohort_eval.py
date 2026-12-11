"""Phase 5 Part 2 Experiments (P5-STR-01, P5-STR-02, P5-STR-03): Strict Lesion-Free Evaluation."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedGroupKFold
from torch.utils.data import DataLoader, TensorDataset

from src.data.config import HORIZONS, PROJECT_ROOT
from src.data.metadata_features import MetadataEncoder
from src.data.resnet_cache import extract_or_load_resnet18_features
from src.data.weather_loader import TrainOnlyScaler, build_weather_summary_table, load_weather_sequence_tensor
from src.evaluation.metrics import compute_binary_metrics, paired_cluster_bootstrap_test, select_validation_threshold
from src.models.classical_tabular import fit_tabular_model
from src.models.deep_models import (
    MultimodalConcatNet,
    MultimodalTokenAttentionNet,
    RGBPrecomputedNet,
    WeatherOnlyNet,
)
from src.training.run_deep_and_quantum import _build_sequence_tensors, _train_binary_model, set_seed
from src.training.run_tabular_baselines import _compute_rgb_feature_matrix, _prepare_protocol_masks
from src.validation.integrity import assert_feature_allowlist

PHASE5_RESULTS_DIR = PROJECT_ROOT / "data/processed/phase5/results"


def run_p5_str_01_saved_model_audit(df: pd.DataFrame, base: Path = PROJECT_ROOT) -> pd.DataFrame:
    """Re-evaluate saved Phase 4 deep/quantum checkpoints across Phase 5 strict cohorts A/B/C1/C2/D1/D2."""
    runs_dir = base / "runs/phase4"
    w14_raw = load_weather_sequence_tensor(df["weather_14d_path"].tolist(), base=base, expected_rows=336)
    rgb_emb = extract_or_load_resnet18_features(df, base=base, suppress_marks=True)
    rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(df, rgb_emb, max_frames=4)

    cohorts = {
        "Cohort_A": "cohort_A",
        "Cohort_B": "cohort_B",
        "Cohort_C1": "cohort_C1_no_fungal",
        "Cohort_C2": "cohort_C2_zero_damage",
        "Cohort_D": "cohort_D",
        "Cohort_D1": "cohort_D1_small_lt500",
        "Cohort_D2": "cohort_D2_incip_500_999",
    }

    rows: List[dict] = []
    for protocol in ("primary_plot_grouped", "year_generalization"):
        tr_b, va_b, te_b = _prepare_protocol_masks(df, protocol)
        w14_sc = TrainOnlyScaler.fit(w14_raw[tr_b]).transform(w14_raw)
        rgb_sc = TrainOnlyScaler.fit(rgb_emb[tr_b]).transform(rgb_seq)
        meta_enc = MetadataEncoder.fit(df[tr_b])
        meta_mat = meta_enc.transform(df)
        meta_dim = meta_mat.shape[1]

        for hor in HORIZONS:
            y_ser = df[f"label_{hor}"]
            valid = y_ser.notna().to_numpy()
            y_all = y_ser.fillna(-1).to_numpy(dtype=int)
            m_va = va_b & valid
            m_te = te_b & valid
            y_va, y_te = y_all[m_va], y_all[m_te]
            te_df = df[m_te].reset_index(drop=True)
            dt_les = pd.to_numeric(te_df["days_until_first_lesion"], errors="coerce").to_numpy()

            model_specs = [
                ("E1_weather_gru_14d", 42, lambda: WeatherOnlyNet(11, 48, 0.25), "w"),
                ("E2_rgb_resnet_t0", 42, lambda: RGBPrecomputedNet(512, 48, False, 0.3), "r"),
                ("E2_rgb_resnet_seq4", 42, lambda: RGBPrecomputedNet(512, 48, True, 0.3), "r"),
                ("E4_concat", 42, lambda: MultimodalConcatNet(11, 512, meta_dim, 48, 0.3), "mm"),
            ]
            for sd in (42, 1337, 2026):
                model_specs.append(("E5_matched_cattn_4d", sd, lambda: MultimodalTokenAttentionNet(11, 512, meta_dim, 48, 4, 2, False, True, 0.25), "mm_att"))
                model_specs.append(("E6_quantum_attn_4q", sd, lambda: MultimodalTokenAttentionNet(11, 512, meta_dim, 48, 4, 2, True, True, 0.25), "mm_att"))

            for exp_name, sd, ctor, kind in model_specs:
                ckpt = runs_dir / f"{protocol}_{hor}_{exp_name}_s{sd}.pt"
                if not ckpt.exists():
                    continue
                mod = ctor()
                mod.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True))
                mod.eval()
                with torch.no_grad():
                    if kind == "w":
                        p_va = torch.sigmoid(mod(torch.from_numpy(w14_sc[m_va]))).numpy()
                        p_te = torch.sigmoid(mod(torch.from_numpy(w14_sc[m_te]))).numpy()
                    elif kind == "r":
                        p_va = torch.sigmoid(mod(torch.from_numpy(rgb_sc[m_va]), torch.from_numpy(dt_seq[m_va]), torch.from_numpy(mask_seq[m_va]))).numpy()
                        p_te = torch.sigmoid(mod(torch.from_numpy(rgb_sc[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mask_seq[m_te]))).numpy()
                    elif kind == "mm":
                        p_va = torch.sigmoid(mod(torch.from_numpy(w14_sc[m_va]), torch.from_numpy(rgb_sc[m_va]), torch.from_numpy(dt_seq[m_va]), torch.from_numpy(mask_seq[m_va]), torch.from_numpy(meta_mat[m_va]))).numpy()
                        p_te = torch.sigmoid(mod(torch.from_numpy(w14_sc[m_te]), torch.from_numpy(rgb_sc[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mask_seq[m_te]), torch.from_numpy(meta_mat[m_te]))).numpy()
                    else:
                        p_va = torch.sigmoid(mod(torch.from_numpy(w14_sc[m_va]), torch.from_numpy(rgb_sc[m_va]), torch.from_numpy(dt_seq[m_va]), torch.from_numpy(mask_seq[m_va]), torch.from_numpy(meta_mat[m_va]))[0]).numpy()
                        p_te = torch.sigmoid(mod(torch.from_numpy(w14_sc[m_te]), torch.from_numpy(rgb_sc[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mask_seq[m_te]), torch.from_numpy(meta_mat[m_te]))[0]).numpy()

                th = select_validation_threshold(y_va, p_va)
                for c_lbl, c_col in cohorts.items():
                    cm = te_df[c_col].to_numpy(dtype=bool)
                    met = compute_binary_metrics(y_te[cm], p_te[cm], threshold=th, days_until_lesion=dt_les[cm])
                    rows.append({
                        "p5_id": "P5-STR-01",
                        "protocol": protocol,
                        "horizon": hor,
                        "experiment": exp_name,
                        "seed": sd,
                        "cohort": c_lbl,
                        **met,
                    })

    out = pd.DataFrame(rows)
    out.to_csv(PHASE5_RESULTS_DIR / "p5_str01_saved_model_cohorts.csv", index=False)
    return out


def run_p5_str_02_and_03_retrained_cv(df: pd.DataFrame, base: Path = PROJECT_ROOT) -> pd.DataFrame:
    """5-fold plot-grouped CV trained & tested STRICTLY inside Cohort B & Cohort C1/C2 (tabular + deep/QML)."""
    torch.set_num_threads(min(8, torch.get_num_threads()))
    cache_dir = base / "data/processed/phase4/results/feature_cache"
    wz = np.load(cache_dir / "weather_summary_14d.npz", allow_pickle=True)
    w_tab, w_names = wz["x"], wz["names"].tolist()
    rz1 = np.load(cache_dir / "rgb_handcrafted_supp.npz", allow_pickle=True)
    rgb_tab, rgb_names = rz1["x"], rz1["names"].tolist()

    w14_raw = load_weather_sequence_tensor(df["weather_14d_path"].tolist(), base=base, expected_rows=336)
    rgb_emb = extract_or_load_resnet18_features(df, base=base, suppress_marks=True)
    rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(df, rgb_emb, max_frames=4)

    rows: List[dict] = []

    cv_configs = [
        ("P5-STR-02", "Cohort_B", "cohort_B", "label"),
        ("P5-STR-02", "Cohort_C_strict", "cohort_C2_zero_damage", "label"),
        ("P5-STR-03", "Cohort_B_strict_target", "cohort_B", "strict_label"),
    ]

    for p5_id, c_name, c_col, lbl_prefix in cv_configs:
        sub_mask = df[c_col].to_numpy(dtype=bool)
        for hor in HORIZONS:
            y_ser = df[f"{lbl_prefix}_{hor}"]
            valid = sub_mask & y_ser.notna().to_numpy()
            idx_sub = np.where(valid)[0]
            y_sub = y_ser.iloc[idx_sub].to_numpy(dtype=int)
            groups = df["plot_UID"].iloc[idx_sub].to_numpy()

            # Check sufficient positives/negatives across folds
            if len(np.unique(groups)) < 5 or (y_sub == 1).sum() < 10 or (y_sub == 0).sum() < 10:
                continue

            sgkf = StratifiedGroupKFold(n_splits=5)
            # Store out-of-fold probabilities for pooled calibrated evaluation + per-fold metrics
            oof_probs: Dict[str, np.ndarray] = {}
            oof_models = [
                "dummy_rate",
                "E1_weather_logreg",
                "E1_weather_lgbm",
                "E2_rgb_handcrafted_logreg",
                "E3_metadata_logreg",
                "E4_tab_weather_rgb_logreg",
                "E1_weather_gru_14d",
                "E2_rgb_resnet_t0",
                "E2_rgb_resnet_seq4",
                "E4_multimodal_concat",
                "E5_matched_cattn_4d",
                "E6_quantum_attn_4q",
            ]
            # Restrict heavy E5/E6 5-fold quantum retraining to Cohort_B + Cohort_B_strict_target (run fast E5 on C1/C2 too)
            for mname in oof_models:
                oof_probs[mname] = np.full(len(idx_sub), np.nan, dtype=np.float64)

            for fold_i, (tr_rel, te_rel) in enumerate(sgkf.split(idx_sub, y_sub, groups)):
                tr_idx = idx_sub[tr_rel]
                te_idx = idx_sub[te_rel]
                y_tr, y_te = y_sub[tr_rel], y_sub[te_rel]
                if len(np.unique(y_te)) < 2 or len(np.unique(y_tr)) < 2:
                    continue

                # Internal validation split strictly inside fold training plots (20% of fold training plots)
                tr_plots = np.unique(df["plot_UID"].iloc[tr_idx].to_numpy())
                rng = np.random.default_rng(42 + fold_i)
                perm_p = rng.permutation(len(tr_plots))
                va_p = set(tr_plots[perm_p[: max(2, int(round(0.2 * len(tr_plots))))]].tolist())
                is_va_f = df["plot_UID"].iloc[tr_idx].isin(va_p).to_numpy()
                ftr_idx = tr_idx[~is_va_f]
                fva_idx = tr_idx[is_va_f]
                yf_tr = y_ser.iloc[ftr_idx].to_numpy(dtype=int)
                yf_va = y_ser.iloc[fva_idx].to_numpy(dtype=int)
                if len(np.unique(yf_tr)) < 2 or len(np.unique(yf_va)) < 2:
                    # Never fall back to the held-out test fold for early stopping or thresholding
                    # (that would leak test labels). Skip the fold instead; its OOF entries stay NaN.
                    # Audit 2026-12-11: this branch was simulated for all 30 cohort/horizon/fold
                    # combinations used in the published results and never triggered.
                    print(f"[Part2 CV] {c_name} / {hor} fold {fold_i}: inner validation lacks a class; fold skipped", flush=True)
                    continue

                oof_probs["dummy_rate"][te_rel] = float(y_tr.mean())

                # Safe metadata encoder fitted strictly inside fold training split
                m_enc = MetadataEncoder.fit(df.iloc[ftr_idx])
                assert_feature_allowlist(m_enc.feature_names)
                meta_all = m_enc.transform(df)
                meta_dim = meta_all.shape[1]

                # Tabular baselines (fit on full tr_idx with LogReg C=0.1/1.0 tuned on fva_idx)
                for key, feat_mat, f_names, fam in (
                    ("E1_weather_logreg", w_tab, w_names, "logreg"),
                    ("E1_weather_lgbm", w_tab, w_names, "lgbm"),
                    ("E2_rgb_handcrafted_logreg", rgb_tab, rgb_names, "logreg"),
                    ("E3_metadata_logreg", meta_all, m_enc.feature_names, "logreg"),
                    ("E4_tab_weather_rgb_logreg", np.concatenate([w_tab, rgb_tab], axis=1), w_names + rgb_names, "logreg"),
                ):
                    res = fit_tabular_model(
                        fam, feat_mat[ftr_idx], yf_tr, feat_mat[fva_idx], yf_va, feat_mat[te_idx], f_names, seed=42
                    )
                    oof_probs[key][te_rel] = res.p_test

                # Deep neural & quantum models (fit scalers strictly on ftr_idx)
                ws = TrainOnlyScaler.fit(w14_raw[ftr_idx])
                w_tr = torch.from_numpy(ws.transform(w14_raw[ftr_idx]))
                w_va = torch.from_numpy(ws.transform(w14_raw[fva_idx]))
                w_te = torch.from_numpy(ws.transform(w14_raw[te_idx]))

                rs = TrainOnlyScaler.fit(rgb_emb[ftr_idx])
                r_tr = torch.from_numpy(rs.transform(rgb_seq[ftr_idx]))
                r_va = torch.from_numpy(rs.transform(rgb_seq[fva_idx]))
                r_te = torch.from_numpy(rs.transform(rgb_seq[te_idx]))

                dt_tr, dt_va, dt_te = torch.from_numpy(dt_seq[ftr_idx]), torch.from_numpy(dt_seq[fva_idx]), torch.from_numpy(dt_seq[te_idx])
                mk_tr, mk_va, mk_te = torch.from_numpy(mask_seq[ftr_idx]), torch.from_numpy(mask_seq[fva_idx]), torch.from_numpy(mask_seq[te_idx])
                mt_tr, mt_va, mt_te = torch.from_numpy(meta_all[ftr_idx]), torch.from_numpy(meta_all[fva_idx]), torch.from_numpy(meta_all[te_idx])
                yt_tr = torch.from_numpy(yf_tr.astype(np.int64))

                # WeatherGRU
                set_seed(42)
                dl = DataLoader(TensorDataset(w_tr, yt_tr), batch_size=64, shuffle=True)
                o_w = _train_binary_model(WeatherOnlyNet(11, 48, 0.25), dl, (w_va,), (w_te,), yf_tr, yf_va, lambda m, x: m(x[0]), epochs=24, patience=6, lr=1e-3)
                oof_probs["E1_weather_gru_14d"][te_rel] = o_w["p_test"]

                # ResNet t0 & seq4
                for r_key, use_seq in (("E2_rgb_resnet_t0", False), ("E2_rgb_resnet_seq4", True)):
                    set_seed(42)
                    dl = DataLoader(TensorDataset(r_tr, dt_tr, mk_tr, yt_tr), batch_size=64, shuffle=True)
                    o_r = _train_binary_model(RGBPrecomputedNet(512, 48, use_seq, 0.3), dl, (r_va, dt_va, mk_va), (r_te, dt_te, mk_te), yf_tr, yf_va, lambda m, x: m(x[0], x[1], x[2]), epochs=24, patience=6, lr=8e-4)
                    oof_probs[r_key][te_rel] = o_r["p_test"]

                # Multimodal Concat & E5 & E6
                dl_mm = DataLoader(TensorDataset(w_tr, r_tr, dt_tr, mk_tr, mt_tr, yt_tr), batch_size=64, shuffle=True)
                set_seed(42)
                o_cat = _train_binary_model(MultimodalConcatNet(11, 512, meta_dim, 48, 0.3), dl_mm, (w_va, r_va, dt_va, mk_va, mt_va), (w_te, r_te, dt_te, mk_te, mt_te), yf_tr, yf_va, lambda m, x: m(x[0], x[1], x[2], x[3], x[4]), epochs=24, patience=6, lr=8e-4)
                oof_probs["E4_multimodal_concat"][te_rel] = o_cat["p_test"]

                set_seed(42)
                o_e5 = _train_binary_model(MultimodalTokenAttentionNet(11, 512, meta_dim, 48, 4, 2, False, True, 0.25), dl_mm, (w_va, r_va, dt_va, mk_va, mt_va), (w_te, r_te, dt_te, mk_te, mt_te), yf_tr, yf_va, lambda m, x: m(x[0], x[1], x[2], x[3], x[4])[0], epochs=22, patience=6, lr=1e-3, shuffle_seed=42)
                oof_probs["E5_matched_cattn_4d"][te_rel] = o_e5["p_test"]

                if c_name in ("Cohort_B", "Cohort_B_strict_target", "Cohort_C_strict"):
                    set_seed(42)
                    o_e6 = _train_binary_model(MultimodalTokenAttentionNet(11, 512, meta_dim, 48, 4, 2, True, True, 0.25), dl_mm, (w_va, r_va, dt_va, mk_va, mt_va), (w_te, r_te, dt_te, mk_te, mt_te), yf_tr, yf_va, lambda m, x: m(x[0], x[1], x[2], x[3], x[4])[0], epochs=22, patience=6, lr=1e-3, shuffle_seed=42)
                    oof_probs["E6_quantum_attn_4q"][te_rel] = o_e6["p_test"]

            # Compute pooled OOF metrics + paired E6 vs E5 test
            for mname, probs in oof_probs.items():
                fin = np.isfinite(probs)
                if not fin.any():
                    continue
                met = compute_binary_metrics(y_sub[fin], probs[fin], threshold=0.5)
                rows.append({"p5_id": p5_id, "cohort": c_name, "horizon": hor, "model": mname, **met})

            if np.isfinite(oof_probs["E6_quantum_attn_4q"]).all() and np.isfinite(oof_probs["E5_matched_cattn_4d"]).all():
                tst = paired_cluster_bootstrap_test(
                    y_sub, oof_probs["E6_quantum_attn_4q"], oof_probs["E5_matched_cattn_4d"], clusters=groups, n_boot=400, seed=42
                )
                rows.append({
                    "p5_id": p5_id, "cohort": c_name, "horizon": hor,
                    "model": "COMPARE_E6_vs_E5_OOF",
                    "pr_auc": tst["delta_pr_auc"], "roc_auc": tst["delta_roc_auc"],
                    "pr_p_value": tst["pr_p_value"], "roc_p_value": tst["roc_p_value"],
                })
            pd.DataFrame(rows).to_csv(PHASE5_RESULTS_DIR / "p5_str02_03_strict_retrained_cv.csv", index=False)
            print(f"[Part2 CV] {p5_id} {c_name} / {hor} complete (N={len(idx_sub)}, pos={int(y_sub.sum())})", flush=True)

    out_df = pd.DataFrame(rows)
    out_df.to_csv(PHASE5_RESULTS_DIR / "p5_str02_03_strict_retrained_cv.csv", index=False)
    return out_df


if __name__ == "__main__":
    from src.phase5.strict_cohorts import build_strict_cohorts_and_temporal_audit
    df = build_strict_cohorts_and_temporal_audit()
    run_p5_str_01_saved_model_audit(df)
    run_p5_str_02_and_03_retrained_cv(df)
