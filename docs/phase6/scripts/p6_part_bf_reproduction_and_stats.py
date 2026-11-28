"""Phase 6 Part B (B1, B2, B4, B5) & Part F: Independent Reproduction & Statistical Rigor Suite.

Independently reconstructs strict cohorts from `p6_independent_samples_with_masks.csv`, checks
whether any test-fold leakage occurred in P5-STR-02/03 validation fallback, independently
reproduces B1 (Cohort B), B2 (Cohort C), B4 (Year-Gen 2023->2024), B5 (E5 vs E6 multi-seed with
actual QNode call hooks), and computes Part F TOST equivalence + Holm-Bonferroni corrections.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from torch.utils.data import DataLoader, TensorDataset

from src.data.config import HORIZONS, PROJECT_ROOT
from src.data.metadata_features import MetadataEncoder
from src.data.resnet_cache import extract_or_load_resnet18_features
from src.data.weather_loader import TrainOnlyScaler, load_weather_sequence_tensor
from src.evaluation.metrics import (
    compute_binary_metrics,
    paired_cluster_bootstrap_test,
    select_validation_threshold,
)
from src.models.classical_tabular import fit_tabular_model
from src.models.deep_models import (
    MultimodalConcatNet,
    MultimodalTokenAttentionNet,
    RGBPrecomputedNet,
    WeatherOnlyNet,
)
from src.models.quantum_layers import VariationalQuantumTransform, count_trainable_params
from src.training.run_deep_and_quantum import _build_sequence_tensors, _train_binary_model, set_seed
from src.training.run_tabular_baselines import _prepare_protocol_masks
from src.validation.integrity import assert_feature_allowlist

P6_RES = ROOT / "docs/phase6/results"


def _logit_eps(p: np.ndarray) -> np.ndarray:
    p_c = np.clip(p, 1e-6, 1.0 - 1e-6)
    return np.log(p_c / (1.0 - p_c))


def check_str02_validation_fallback_and_reproduce(df: pd.DataFrame) -> dict:
    """Reproduce B1 (Cohort B) and B2 (Cohort C) and audit P5-STR-02/03 validation fallback."""
    cache_dir = ROOT / "data/processed/phase4/results/feature_cache"
    wz = np.load(cache_dir / "weather_summary_14d.npz", allow_pickle=True)
    w_tab, w_names = wz["x"], wz["names"].tolist()
    rz1 = np.load(cache_dir / "rgb_handcrafted_supp.npz", allow_pickle=True)
    rgb_tab, rgb_names = rz1["x"], rz1["names"].tolist()

    w14_raw = load_weather_sequence_tensor(df["weather_14d_path"].tolist(), base=ROOT, expected_rows=336)
    rgb_emb = extract_or_load_resnet18_features(df, base=ROOT, suppress_marks=True)
    rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(df, rgb_emb, max_frames=4)

    # First, reconstruct strict_label exactly to check fallback audit on STR-03 too
    t0_dt = pd.to_datetime(df["t0"])
    df = df.copy()
    df["t0_dt_p6"] = t0_dt
    strict_ts = {}
    for lid, grp in df.sort_values("t0_dt_p6").groupby("leaf_UID"):
        hit = grp[grp["n85_max_cc"] >= 500]
        t_s = hit["t0_dt_p6"].iloc[0] if len(hit) else pd.NaT
        t_o = pd.to_datetime(grp["first_lesion_timestamp"].iloc[0], errors="coerce")
        if pd.notna(t_s) and pd.notna(t_o):
            strict_ts[str(lid)] = min(t_s, t_o)
        elif pd.notna(t_o):
            strict_ts[str(lid)] = t_o
        else:
            strict_ts[str(lid)] = t_s
    sdt = df["leaf_UID"].map(strict_ts)
    dt_s = (sdt - t0_dt).dt.total_seconds() / 86400.0
    dt_end = pd.to_numeric(df["days_until_seq_end"], errors="coerce")
    for hn, hd in (("H3", 3.0), ("H5", 5.0), ("H7", 7.0)):
        lbl = pd.Series(pd.NA, index=df.index, dtype="Int64")
        pos = sdt.notna() & (dt_s > 0) & (dt_s <= hd)
        neg = (sdt.notna() & (dt_s > hd)) | (sdt.isna() & (dt_end >= hd))
        lbl[pos] = 1
        lbl[neg] = 0
        lbl[sdt.notna() & (dt_s <= 0)] = pd.NA
        df[f"p6_strict_label_{hn}"] = lbl

    fallback_audit = []
    repro_rows = []

    configs = [
        ("B1_Cohort_B", "p6_cohort_B", "label"),
        ("B2_Cohort_C", "p6_cohort_C2", "label"),
        ("B1_Cohort_B_strict_target", "p6_cohort_B", "p6_strict_label"),
    ]

    for cfg_name, col_mask, lbl_pref in configs:
        sub_mask = df[col_mask].to_numpy(dtype=bool)
        for hor in HORIZONS:
            y_ser = df[f"{lbl_pref}_{hor}"]
            valid = sub_mask & y_ser.notna().to_numpy()
            idx_sub = np.where(valid)[0]
            y_sub = y_ser.iloc[idx_sub].to_numpy(dtype=int)
            groups = df["plot_UID"].iloc[idx_sub].to_numpy()
            if len(np.unique(groups)) < 5 or (y_sub == 1).sum() < 10 or (y_sub == 0).sum() < 10:
                continue

            sgkf = StratifiedGroupKFold(n_splits=5)
            # Track fallback trigger!
            oof_p = {
                "dummy_rate": np.full(len(idx_sub), np.nan),
                "E1_weather_logreg": np.full(len(idx_sub), np.nan),
                "E1_weather_lgbm": np.full(len(idx_sub), np.nan),
                "E3_metadata_logreg": np.full(len(idx_sub), np.nan),
                "E1_weather_gru_14d": np.full(len(idx_sub), np.nan),
                "E2_rgb_resnet_t0": np.full(len(idx_sub), np.nan),
                "E2_rgb_resnet_seq4": np.full(len(idx_sub), np.nan),
            }
            if cfg_name in ("B1_Cohort_B", "B2_Cohort_C") and hor in ("H3", "H5"):
                oof_p["E5_matched_cattn_4d"] = np.full(len(idx_sub), np.nan)
                oof_p["E6_quantum_attn_4q_ring"] = np.full(len(idx_sub), np.nan)

            # Also track leak-free clean OOF if any fold triggered te_idx fallback
            clean_triggered_folds = 0

            for fold_i, (tr_rel, te_rel) in enumerate(sgkf.split(idx_sub, y_sub, groups)):
                tr_idx = idx_sub[tr_rel]
                te_idx = idx_sub[te_rel]
                y_tr, y_te = y_sub[tr_rel], y_sub[te_rel]

                tr_plots = np.unique(df["plot_UID"].iloc[tr_idx].to_numpy())
                rng = np.random.default_rng(42 + fold_i)
                perm_p = rng.permutation(len(tr_plots))
                va_p = set(tr_plots[perm_p[: max(2, int(round(0.2 * len(tr_plots))))]].tolist())
                is_va_f = df["plot_UID"].iloc[tr_idx].isin(va_p).to_numpy()
                ftr_idx = tr_idx[~is_va_f]
                fva_idx = tr_idx[is_va_f]
                yf_tr = y_ser.iloc[ftr_idx].to_numpy(dtype=int)
                yf_va = y_ser.iloc[fva_idx].to_numpy(dtype=int)
                fallback_fired = (len(np.unique(yf_tr)) < 2) or (len(np.unique(yf_va)) < 2)
                if fallback_fired:
                    clean_triggered_folds += 1
                fallback_audit.append({
                    "config": cfg_name, "horizon": hor, "fold": fold_i,
                    "n_tr": int(len(tr_idx)), "pos_tr": int(y_tr.sum()),
                    "n_te": int(len(te_idx)), "pos_te": int(y_te.sum()),
                    "ftr_pos": int(yf_tr.sum()), "fva_pos": int(yf_va.sum()),
                    "p5_te_fallback_triggered": bool(fallback_fired),
                })

                # Re-run ONLY B1 & B2 full model reproduction (skip redundant STR-03 retrain here unless fallback check)
                if cfg_name == "B1_Cohort_B_strict_target":
                    continue

                if fallback_fired:
                    # Strictly use StratifiedGroupKFold on tr_idx to pick a valid minority-containing inner val fold (NEVER te_idx!)
                    inner_sgkf = StratifiedGroupKFold(n_splits=4)
                    tr_groups = df["plot_UID"].iloc[tr_idx].to_numpy()
                    chosen_ftr, chosen_fva = None, None
                    for itr, iva in inner_sgkf.split(tr_idx, y_tr, tr_groups):
                        if len(np.unique(y_tr[itr])) == 2 and len(np.unique(y_tr[iva])) == 2:
                            chosen_ftr, chosen_fva = tr_idx[itr], tr_idx[iva]
                            break
                    ftr_idx, fva_idx = chosen_ftr, chosen_fva
                    yf_tr = y_ser.iloc[ftr_idx].to_numpy(dtype=int)
                    yf_va = y_ser.iloc[fva_idx].to_numpy(dtype=int)

                oof_p["dummy_rate"][te_rel] = float(y_tr.mean())
                m_enc = MetadataEncoder.fit(df.iloc[ftr_idx])
                assert_feature_allowlist(m_enc.feature_names)
                meta_all = m_enc.transform(df)
                meta_dim = meta_all.shape[1]

                for key, fmat, fnames, fam in (
                    ("E1_weather_logreg", w_tab, w_names, "logreg"),
                    ("E1_weather_lgbm", w_tab, w_names, "lgbm"),
                    ("E3_metadata_logreg", meta_all, m_enc.feature_names, "logreg"),
                ):
                    res = fit_tabular_model(fam, fmat[ftr_idx], yf_tr, fmat[fva_idx], yf_va, fmat[te_idx], fnames, seed=42)
                    oof_p[key][te_rel] = res.p_test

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

                set_seed(42)
                dl = DataLoader(TensorDataset(w_tr, yt_tr), batch_size=64, shuffle=True)
                o_w = _train_binary_model(WeatherOnlyNet(11, 48, 0.25), dl, (w_va,), (w_te,), yf_tr, yf_va, lambda m, x: m(x[0]), epochs=24, patience=6, lr=1e-3)
                oof_p["E1_weather_gru_14d"][te_rel] = o_w["p_test"]

                for r_key, use_seq in (("E2_rgb_resnet_t0", False), ("E2_rgb_resnet_seq4", True)):
                    set_seed(42)
                    dl = DataLoader(TensorDataset(r_tr, dt_tr, mk_tr, yt_tr), batch_size=64, shuffle=True)
                    o_r = _train_binary_model(RGBPrecomputedNet(512, 48, use_seq, 0.3), dl, (r_va, dt_va, mk_va), (r_te, dt_te, mk_te), yf_tr, yf_va, lambda m, x: m(x[0], x[1], x[2]), epochs=24, patience=6, lr=8e-4)
                    oof_p[r_key][te_rel] = o_r["p_test"]

                if "E5_matched_cattn_4d" in oof_p:
                    dl_mm = DataLoader(TensorDataset(w_tr, r_tr, dt_tr, mk_tr, mt_tr, yt_tr), batch_size=64, shuffle=True)
                    set_seed(42)
                    o_e5 = _train_binary_model(MultimodalTokenAttentionNet(11, 512, meta_dim, 48, 4, 2, False, True, dropout=0.25, entanglement="ring"), dl_mm, (w_va, r_va, dt_va, mk_va, mt_va), (w_te, r_te, dt_te, mk_te, mt_te), yf_tr, yf_va, lambda m, x: m(x[0], x[1], x[2], x[3], x[4])[0], epochs=22, patience=6, lr=1e-3)
                    oof_p["E5_matched_cattn_4d"][te_rel] = o_e5["p_test"]

                    set_seed(42)
                    o_e6 = _train_binary_model(MultimodalTokenAttentionNet(11, 512, meta_dim, 48, 4, 2, True, True, dropout=0.25, entanglement="ring"), dl_mm, (w_va, r_va, dt_va, mk_va, mt_va), (w_te, r_te, dt_te, mk_te, mt_te), yf_tr, yf_va, lambda m, x: m(x[0], x[1], x[2], x[3], x[4])[0], epochs=22, patience=6, lr=1e-3)
                    oof_p["E6_quantum_attn_4q_ring"][te_rel] = o_e6["p_test"]

            if cfg_name != "B1_Cohort_B_strict_target":
                for mname, probs in oof_p.items():
                    fin = np.isfinite(probs)
                    met = compute_binary_metrics(y_sub[fin], probs[fin], threshold=0.5)
                    repro_rows.append({
                        "config": cfg_name, "horizon": hor, "model": mname,
                        "te_fallback_folds": clean_triggered_folds, **met,
                    })
                print(f"[P6-B1/B2] {cfg_name} {hor} done (fallback_folds={clean_triggered_folds})", flush=True)

    pd.DataFrame(fallback_audit).to_csv(P6_RES / "p6_c_str02_fallback_audit.csv", index=False)
    pd.DataFrame(repro_rows).to_csv(P6_RES / "p6_b1_b2_reproduction.csv", index=False)
    return {"fallback_triggered_total": sum(x["p5_te_fallback_triggered"] for x in fallback_audit)}


def reproduce_b4_cross_year(df: pd.DataFrame) -> pd.DataFrame:
    """Independently verify and reproduce 2023->2024 Year-Gen (checkpoints + fresh retrain + Platt)."""
    w14_raw = load_weather_sequence_tensor(df["weather_14d_path"].tolist(), base=ROOT, expected_rows=336)
    rgb_emb = extract_or_load_resnet18_features(df, base=ROOT, suppress_marks=True)
    rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(df, rgb_emb, max_frames=4)

    tr_b, va_b, te_b = _prepare_protocol_masks(df, "year_generalization")
    assert set(df.loc[tr_b | va_b, "year"].unique()) == {2023}
    assert set(df.loc[te_b, "year"].unique()) == {2024}
    assert len(set(df.loc[tr_b | va_b, "plot_UID"]) & set(df.loc[te_b, "plot_UID"])) == 0

    ws = TrainOnlyScaler.fit(w14_raw[tr_b])
    rs = TrainOnlyScaler.fit(rgb_emb[tr_b])
    w_sc = ws.transform(w14_raw)
    r_sc = rs.transform(rgb_seq)
    m_enc = MetadataEncoder.fit(df[tr_b])
    assert_feature_allowlist(m_enc.feature_names)
    m_mat = m_enc.transform(df)
    md = m_mat.shape[1]

    # Verify scaler mean matches ONLY tr_b in float64 precision (not 2024)
    exp_m = np.nanmean(w14_raw[tr_b][:, :, :9].astype(np.float64).reshape(-1, 9), axis=0)
    assert np.allclose(ws.means[:9], exp_m, rtol=1e-4, atol=1e-3), (ws.means[:9], exp_m)

    rows = []
    runs_dir = ROOT / "runs/phase4"
    for hor in HORIZONS:
        y_ser = df[f"label_{hor}"]
        valid = y_ser.notna().to_numpy()
        y_all = y_ser.fillna(-1).to_numpy(dtype=np.int64)
        m_tr, m_va, m_te = tr_b & valid, va_b & valid, te_b & valid
        y_tr, y_va, y_te = y_all[m_tr], y_all[m_va], y_all[m_te]

        # Fresh training E1 WeatherGRU & E2 RGB Seq4 (H3 & H5) + saved checkpoint eval on all
        dl_w = DataLoader(TensorDataset(torch.from_numpy(w_sc[m_tr]), torch.from_numpy(y_tr)), batch_size=64, shuffle=True)
        set_seed(42)
        o_w = _train_binary_model(WeatherOnlyNet(11, 48, 0.25), dl_w, (torch.from_numpy(w_sc[m_va]),), (torch.from_numpy(w_sc[m_te]),), y_tr, y_va, lambda m, x: m(x[0]), epochs=32, patience=8, lr=1e-3)
        th_w = select_validation_threshold(y_va, o_w["p_val"])
        rows.append({"horizon": hor, "model": "E1_weather_gru_14d", "mode": "fresh_retrain_s42", **compute_binary_metrics(y_te, o_w["p_test"], threshold=th_w)})

        dl_r = DataLoader(TensorDataset(torch.from_numpy(r_sc[m_tr]), torch.from_numpy(dt_seq[m_tr]), torch.from_numpy(mask_seq[m_tr]), torch.from_numpy(y_tr)), batch_size=64, shuffle=True)
        set_seed(42)
        o_r = _train_binary_model(RGBPrecomputedNet(512, 48, True, 0.3), dl_r, (torch.from_numpy(r_sc[m_va]), torch.from_numpy(dt_seq[m_va]), torch.from_numpy(mask_seq[m_va])), (torch.from_numpy(r_sc[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mask_seq[m_te])), y_tr, y_va, lambda m, x: m(x[0], x[1], x[2]), epochs=28, patience=7, lr=8e-4)
        th_r = select_validation_threshold(y_va, o_r["p_val"])
        rows.append({"horizon": hor, "model": "E2_rgb_resnet_seq4", "mode": "fresh_retrain_s42", **compute_binary_metrics(y_te, o_r["p_test"], threshold=th_r)})

        # Saved checkpoints + Cohort C1 check + 2023->2024 Platt check
        c1_m = df.loc[m_te, "p6_cohort_C1"].to_numpy(dtype=bool)
        for exp, use_q in (("E5_matched_cattn_4d", False), ("E6_quantum_attn_4q", True)):
            ckpt = runs_dir / f"year_generalization_{hor}_{exp}_s42.pt"
            mod = MultimodalTokenAttentionNet(11, 512, md, 48, 4, 2, use_q, True, dropout=0.25, entanglement="ring")
            mod.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True))
            mod.eval()
            with torch.no_grad():
                p_va = torch.sigmoid(mod(torch.from_numpy(w_sc[m_va]), torch.from_numpy(r_sc[m_va]), torch.from_numpy(dt_seq[m_va]), torch.from_numpy(mask_seq[m_va]), torch.from_numpy(m_mat[m_va]))[0]).numpy()
                p_te = torch.sigmoid(mod(torch.from_numpy(w_sc[m_te]), torch.from_numpy(r_sc[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mask_seq[m_te]), torch.from_numpy(m_mat[m_te]))[0]).numpy()
            raw_m = compute_binary_metrics(y_te, p_te, threshold=0.5)
            platt = LogisticRegression(C=1.0).fit(_logit_eps(p_va)[:, None], y_va)
            p_cal = platt.predict_proba(_logit_eps(p_te)[:, None])[:, 1]
            cal_m = compute_binary_metrics(y_te, p_cal, threshold=0.5)
            rows.append({"horizon": hor, "model": exp, "mode": "ckpt_s42_raw", **raw_m, "platt_ece": cal_m["ece"], "platt_brier": cal_m["brier"]})

        # Fresh E1_GRU & saved E2_seq4 on 2024 Cohort C1
        if (y_te[c1_m] == 1).sum() > 0:
            rows.append({"horizon": hor, "model": "E1_weather_gru_14d", "mode": "fresh_cohort_C1", **compute_binary_metrics(y_te[c1_m], o_w["p_test"][c1_m], threshold=th_w)})
            rows.append({"horizon": hor, "model": "E2_rgb_resnet_seq4", "mode": "fresh_cohort_C1", **compute_binary_metrics(y_te[c1_m], o_r["p_test"][c1_m], threshold=th_r)})

    out = pd.DataFrame(rows)
    out.to_csv(P6_RES / "p6_b4_cross_year_repro.csv", index=False)
    print("[P6-B4] Year-gen reproduction complete", flush=True)
    return out


def reproduce_b5_quantum_classical_and_stats(df: pd.DataFrame) -> None:
    """Reproduce core multi-seed E5 vs E6 comparisons with EXACT QNode invocation counts + TOST + Holm."""
    w14_raw = load_weather_sequence_tensor(df["weather_14d_path"].tolist(), base=ROOT, expected_rows=336)
    rgb_emb = extract_or_load_resnet18_features(df, base=ROOT, suppress_marks=True)
    rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(df, rgb_emb, max_frames=4)
    tr_b, va_b, te_b = _prepare_protocol_masks(df, "primary_plot_grouped")
    w_sc = TrainOnlyScaler.fit(w14_raw[tr_b]).transform(w14_raw)
    r_sc = TrainOnlyScaler.fit(rgb_emb[tr_b]).transform(rgb_seq)
    m_enc = MetadataEncoder.fit(df[tr_b])
    m_mat = m_enc.transform(df)
    md = m_mat.shape[1]

    configs = [
        ("E5_cattn_4d", False, 4, 2, True, "ring", (42, 1337, 2026)),
        ("E6_qattn_4q_ring", True, 4, 2, True, "ring", (42, 1337, 2026)),
        ("E5_cattn_6d", False, 6, 2, True, "ring", (42, 1337, 2026)),
        ("E6_qattn_6q_ring", True, 6, 2, True, "ring", (42, 1337, 2026)),
    ]

    rows = []
    comp_rows = []

    for hor in ("H3", "H5"):
        y_ser = df[f"label_{hor}"]
        valid = y_ser.notna().to_numpy()
        y_all = y_ser.fillna(-1).to_numpy(dtype=np.int64)
        m_tr, m_va, m_te = tr_b & valid, va_b & valid, te_b & valid
        y_tr, y_va, y_te = y_all[m_tr], y_all[m_va], y_all[m_te]
        te_df = df[m_te].reset_index(drop=True)
        clusters = te_df["plot_UID"].to_numpy()

        dl_tr = DataLoader(
            TensorDataset(
                torch.from_numpy(w_sc[m_tr]), torch.from_numpy(r_sc[m_tr]),
                torch.from_numpy(dt_seq[m_tr]), torch.from_numpy(mask_seq[m_tr]),
                torch.from_numpy(m_mat[m_tr]), torch.from_numpy(y_tr),
            ),
            batch_size=64, shuffle=True,
        )
        va_t = (torch.from_numpy(w_sc[m_va]), torch.from_numpy(r_sc[m_va]), torch.from_numpy(dt_seq[m_va]), torch.from_numpy(mask_seq[m_va]), torch.from_numpy(m_mat[m_va]))
        te_t = (torch.from_numpy(w_sc[m_te]), torch.from_numpy(r_sc[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mask_seq[m_te]), torch.from_numpy(m_mat[m_te]))

        ens_preds = {}
        for cfg, use_q, d_b, n_l, reup, ent, seeds in configs:
            sp_list = []
            for sd in seeds:
                set_seed(sd)
                mod = MultimodalTokenAttentionNet(11, 512, md, 48, d_b, n_l, use_q, reup, dropout=0.25, entanglement=ent)

                # Hook QNodes to measure ACTUAL batch invocations vs vector-element evaluations
                q_stats = {"batch_calls": 0, "vec_elems": 0}
                if use_q:
                    for mod_child in mod.modules():
                        if isinstance(mod_child, VariationalQuantumTransform):
                            orig_fwd = mod_child.forward
                            def wrapped_fwd(x, _orig=orig_fwd):
                                q_stats["batch_calls"] += 1
                                q_stats["vec_elems"] += int(x.reshape(-1, x.shape[-1]).shape[0])
                                return _orig(x)
                            mod_child.forward = wrapped_fwd

                out = _train_binary_model(
                    mod, dl_tr, va_t, te_t, y_tr, y_va,
                    lambda m, xs: m(xs[0], xs[1], xs[2], xs[3], xs[4])[0],
                    epochs=26, patience=7, lr=1e-3,
                )
                sp_list.append(out["p_test"])
                th = select_validation_threshold(y_va, out["p_val"])
                met = compute_binary_metrics(y_te, out["p_test"], threshold=th)
                vqc_params = sum(
                    p.numel() for name, p in mod.named_parameters()
                    if ("q_transform" in name or "v_transform" in name)
                ) if use_q else 0
                rows.append({
                    "horizon": hor, "config": cfg, "seed": sd,
                    "use_quantum": use_q, "d_bot": d_b,
                    "n_params": out["n_params"], "vqc_params": vqc_params,
                    "epochs_run": out["epochs_run"], "train_secs": out["train_secs"],
                    "actual_qnode_batch_calls": q_stats["batch_calls"],
                    "actual_qnode_vec_elems": q_stats["vec_elems"],
                    **met,
                })
            ens_preds[cfg] = np.mean(sp_list, axis=0)
            print(f"[P6-B5] {hor} {cfg} ({len(seeds)}s) done", flush=True)

        # Paired tests + 90% CI for TOST equivalence at margins delta in {0.03, 0.05}
        for qa, cb in (("E6_qattn_4q_ring", "E5_cattn_4d"), ("E6_qattn_6q_ring", "E5_cattn_6d")):
            pa, pb = ens_preds[qa], ens_preds[cb]
            tst = paired_cluster_bootstrap_test(y_te, pa, pb, clusters=clusters, n_boot=1000, seed=42)
            # Re-run raw bootstrap draws to compute 90% CI for TOST (alpha = 0.05 two one-sided tests)
            rng = np.random.default_rng(42)
            uniq = np.unique(clusters)
            grps = [np.where(clusters == c)[0] for c in uniq]
            d_pr = []
            for _ in range(1000):
                chosen = rng.integers(0, len(grps), size=len(grps))
                sel = np.concatenate([grps[g] for g in chosen])
                yb = y_te[sel]
                if len(np.unique(yb)) < 2:
                    continue
                d_pr.append(float(average_precision_score(yb, pa[sel]) - average_precision_score(yb, pb[sel])))
            ci90_lo, ci90_hi = float(np.percentile(d_pr, 5.0)), float(np.percentile(d_pr, 95.0))
            comp_rows.append({
                "horizon": hor, "model_A": qa, "model_B": cb,
                **tst,
                "ci90_lo": ci90_lo, "ci90_hi": ci90_hi,
                "tost_equiv_003": (ci90_lo >= -0.03) and (ci90_hi <= 0.03),
                "tost_equiv_005": (ci90_lo >= -0.05) and (ci90_hi <= 0.05),
            })

    pd.DataFrame(rows).to_csv(P6_RES / "p6_b5_qml_repro.csv", index=False)

    # Also apply TOST & Holm-Bonferroni on ALL Phase 5 reported comparisons (`p5_qml_paired_comparisons.csv` + `p5_str02_03`)
    p5_qml_comp = pd.read_csv(ROOT / "data/processed/phase5/results/p5_qml_paired_comparisons.csv").copy()
    # Holm-Bonferroni adjustment on 12 Phase 5 QML PR p-values
    pvals = p5_qml_comp["pr_p_value"].to_numpy()
    order = np.argsort(pvals)
    holm = np.empty_like(pvals)
    running_max = 0.0
    m = len(pvals)
    for rank, idx in enumerate(order):
        adj = min(1.0, pvals[idx] * (m - rank))
        running_max = max(running_max, adj)
        holm[idx] = running_max
    p5_qml_comp["pr_p_holm_12tests"] = holm
    p5_qml_comp["approx_equiv_95ci_inside_005"] = (p5_qml_comp["delta_pr_ci95_lo"] >= -0.05) & (p5_qml_comp["delta_pr_ci95_hi"] <= 0.05)

    pd.DataFrame(comp_rows).to_csv(P6_RES / "p6_f_qml_repro_tost.csv", index=False)
    p5_qml_comp.to_csv(P6_RES / "p6_f_p5_qml_holm_corrected.csv", index=False)


if __name__ == "__main__":
    torch.set_num_threads(min(8, torch.get_num_threads()))
    ind_df = pd.read_csv(
        P6_RES / "p6_independent_samples_with_masks.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    if not (P6_RES / "p6_b1_b2_reproduction.csv").exists():
        fb = check_str02_validation_fallback_and_reproduce(ind_df)
        print("Fallback check:", fb, flush=True)
    if not (P6_RES / "p6_b4_cross_year_repro.csv").exists():
        reproduce_b4_cross_year(ind_df)
    reproduce_b5_quantum_classical_and_stats(ind_df)
