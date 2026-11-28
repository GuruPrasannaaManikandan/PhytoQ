"""Phase 6 Part E & Part G (`P6-E-01`, `P6-G-01`): External Zenodo Forensic Audit & Interpretability Stability.

1. Independently inspects `Plant_Phenomics_Data_and_Models.zip` (`Zenodo 22769969`):
   - Reconstructs causal DAI {20,26,27} inputs vs `primary_feature_dataset.csv` (`DAI >= 33` rows)
   - Tests fold isolation, tile adjacency/plot structure, why 28d LogReg achieves 0.9588 vs upstream 0.9009
   - Independently runs 5-fold GroupKFold across LogReg (9d vs 28d), LGBM, E5, E6 (seeds 42, 1337, 2026) logging
     training convergence / validation PR-AUC / seed 2026 failure diagnostics!
2. Audits Part G interpretability (`P5-INT-01`) + Part C image geometry `224x224` mark-suppression check (`P5-GEN-03`).
"""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import torch
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from torch.utils.data import DataLoader, TensorDataset

from src.data.config import HORIZONS
from src.data.image_loader import IMAGENET_MEAN, IMAGENET_STD, suppress_white_marks_constrained
from src.data.metadata_features import MetadataEncoder
from src.data.weather_loader import TrainOnlyScaler, load_weather_sequence_tensor
from src.evaluation.metrics import compute_binary_metrics, paired_cluster_bootstrap_test, select_validation_threshold
from src.models.classical_tabular import fit_tabular_model
from src.models.deep_models import MultimodalTokenAttentionNet, RGBEndToEndCNNNet, TrackBSequenceAttentionNet, WeatherOnlyNet
from src.training.run_deep_and_quantum import _build_sequence_tensors, _train_binary_model, set_seed
from src.training.run_tabular_baselines import _prepare_protocol_masks

P6_RES = ROOT / "docs/phase6/results"
ZENODO_ZIP = ROOT / "data/raw/longitudinal/zenodo_22769969/Plant_Phenomics_Data_and_Models.zip"


def audit_zenodo_external() -> None:
    with zipfile.ZipFile(ZENODO_ZIP) as zf:
        with zf.open("Plant_Phenomics_Data_and_Models/longitudinal/longitudinal_cohort.csv") as f:
            cohort = pd.read_csv(f)
        with zf.open("Plant_Phenomics_Data_and_Models/longitudinal/longitudinal_source_rows.csv") as f:
            src_rows = pd.read_csv(f)
        with zf.open("Plant_Phenomics_Data_and_Models/longitudinal/longitudinal_fold_assignments.csv") as f:
            folds = pd.read_csv(f)
        with zf.open("Plant_Phenomics_Data_and_Models/longitudinal/longitudinal_pooled_features.csv") as f:
            pooled = pd.read_csv(f)
        with zf.open("Plant_Phenomics_Data_and_Models/longitudinal/fold_level_results.json") as f:
            up_fold_res = json.load(f)
        with zf.open("Plant_Phenomics_Data_and_Models/data/primary_feature_dataset.csv") as f:
            prim = pd.read_csv(f)

    # 1. Verify exact temporal & target construction from primary_feature_dataset.csv
    early_src_dais = sorted(src_rows["DAI"].unique().tolist())
    max_early_m = float(cohort["early_annotation_mean_max"].max())
    min_late_pos_m = float(cohort.loc[cohort["future_threshold_status"] == 1, "late_annotation_mean_max"].min())
    max_late_pos_m = float(cohort.loc[cohort["future_threshold_status"] == 1, "late_annotation_mean_max"].max())
    max_late_neg_m = float(cohort.loc[cohort["future_threshold_status"] == 0, "late_annotation_mean_max"].max())

    # Check primary dataset DAI >= 33 values for these 240 tiles
    cohort_ids = set(cohort["tile_group_id"])
    prim_sub = prim[prim["tile_group_id"].isin(cohort_ids)]
    prim_late_dais = sorted(prim_sub[prim_sub["DAI"] >= 33]["DAI"].unique().tolist())

    # Check fold disjointness and tile spacing (consecutive IDs across folds?)
    meta = cohort.merge(folds[["tile_group_id", "fold"]], on="tile_group_id", how="inner").sort_values("tile_group_id").reset_index(drop=True)
    fold_tile_sets = [set(meta.loc[meta["fold"] == f, "tile_group_id"]) for f in sorted(meta["fold"].unique())]
    overlap_pairs = sum(len(fold_tile_sets[i] & fold_tile_sets[j]) for i in range(5) for j in range(i + 1, 5))

    # Build both 9d mean-only features (closer to upstream) and 28d causal features (Phase 5)
    feats9 = ["TIR_mean", "Blue444_mean", "NDVI", "NDRE", "GNDVI", "SAVI", "PSRI", "NPCI", "ExG"]
    src_sorted = src_rows.sort_values(["tile_group_id", "DAI"])
    grp_map = {int(tid): g for tid, g in src_sorted.groupby("tile_group_id")}

    seq_arr = np.zeros((len(meta), 3, 10), dtype=np.float32)
    tab9_rows, tab28_rows = [], []
    for i, r in meta.iterrows():
        tid = int(r["tile_group_id"])
        g = grp_map[tid].sort_values("DAI")
        vals = g[feats9].to_numpy(dtype=np.float32)
        dais = (g["DAI"].to_numpy(dtype=np.float32) - 20.0) / 10.0
        step = np.concatenate([vals, dais[:, None]], axis=1)
        k = len(step)
        pad = 3 - k
        if pad > 0:
            seq_arr[i, :pad] = step[0:1]
        seq_arr[i, pad:] = step
        tab9_rows.append(vals.mean(axis=0))
        tab28_rows.append(np.concatenate([vals.mean(axis=0), vals[-1], vals[-1] - vals[0], np.array([float(k)], dtype=np.float32)]))

    tab9 = np.stack(tab9_rows, axis=0)
    tab28 = np.stack(tab28_rows, axis=0)
    names9 = [f"{c}_mean" for c in feats9]
    names28 = names9 + [f"{c}_last" for c in feats9] + [f"{c}_delta" for c in feats9] + ["n_early_obs"]
    y = meta["future_threshold_status"].to_numpy(dtype=np.int64)
    fold_ids = meta["fold"].to_numpy(dtype=int)

    # Reproduce 5-fold GroupKFold
    oof = {
        "logreg_9d_mean": np.zeros(len(y)),
        "logreg_28d_traj": np.zeros(len(y)),
        "lgbm_28d_traj": np.zeros(len(y)),
    }
    for sd in (42, 1337, 2026):
        oof[f"E5_s{sd}"] = np.zeros(len(y))
        oof[f"E6_s{sd}"] = np.zeros(len(y))

    seed_diag_rows = []
    uniq_folds = sorted(np.unique(fold_ids).tolist())

    for f in uniq_folds:
        te_m = fold_ids == f
        va_f = uniq_folds[(uniq_folds.index(f) + 1) % len(uniq_folds)]
        va_m = fold_ids == va_f
        tr_m = (~te_m) & (~va_m)

        oof["logreg_9d_mean"][te_m] = fit_tabular_model("logreg", tab9[tr_m], y[tr_m], tab9[va_m], y[va_m], tab9[te_m], names9, seed=42).p_test
        oof["logreg_28d_traj"][te_m] = fit_tabular_model("logreg", tab28[tr_m], y[tr_m], tab28[va_m], y[va_m], tab28[te_m], names28, seed=42).p_test
        oof["lgbm_28d_traj"][te_m] = fit_tabular_model("lgbm", tab28[tr_m], y[tr_m], tab28[va_m], y[va_m], tab28[te_m], names28, seed=42).p_test

        sc = TrainOnlyScaler.fit(seq_arr[tr_m])
        s_tr, s_va, s_te = sc.transform(seq_arr[tr_m]), sc.transform(seq_arr[va_m]), sc.transform(seq_arr[te_m])
        dl_tr = DataLoader(TensorDataset(torch.from_numpy(s_tr), torch.from_numpy(y[tr_m])), batch_size=32, shuffle=True)
        va_t, te_t = (torch.from_numpy(s_va),), (torch.from_numpy(s_te),)

        for sd in (42, 1337, 2026):
            for tag, use_q in (("E5", False), ("E6", True)):
                set_seed(sd)
                mod = TrackBSequenceAttentionNet(in_channels=10, seq_len=3, d_bot=4, n_layers=2, use_quantum=use_q, dropout=0.2, token_stride=1)
                out = _train_binary_model(
                    mod, dl_tr, va_t, te_t, y[tr_m], y[va_m],
                    lambda m, xs: m(xs[0])[0],
                    epochs=36, patience=9, lr=2e-3,
                )
                oof[f"{tag}_s{sd}"][te_m] = out["p_test"]
                seed_diag_rows.append({
                    "fold": int(f), "model": tag, "seed": sd,
                    "best_epoch": int(out["best_epoch"]), "epochs_run": int(out["epochs_run"]),
                    "val_pr_auc": round(float(out["best_val_pr_auc"]), 4),
                    "fold_te_roc": round(float(roc_auc_score(y[te_m], out["p_test"])), 4),
                    "fold_te_pr": round(float(average_precision_score(y[te_m], out["p_test"])), 4),
                    "p_test_std": round(float(np.std(out["p_test"])), 4),
                })

    summary = []
    for k, preds in oof.items():
        summary.append({"model": k, **compute_binary_metrics(y, preds, threshold=0.5)})
    e5_ens = np.mean([oof[f"E5_s{s}"] for s in (42, 1337, 2026)], axis=0)
    e6_ens = np.mean([oof[f"E6_s{s}"] for s in (42, 1337, 2026)], axis=0)
    summary.append({"model": "E5_mean3s", **compute_binary_metrics(y, e5_ens, threshold=0.5)})
    summary.append({"model": "E6_mean3s", **compute_binary_metrics(y, e6_ens, threshold=0.5)})

    tst_q_e = paired_cluster_bootstrap_test(y, e6_ens, e5_ens, clusters=None, n_boot=1000, seed=42)
    tst_lr_q = paired_cluster_bootstrap_test(y, oof["logreg_28d_traj"], e6_ens, clusters=None, n_boot=1000, seed=42)

    meta_audit = {
        "n_tiles": int(len(cohort)),
        "n_source_rows": int(len(src_rows)),
        "early_dais": early_src_dais,
        "prim_late_dais_for_cohort": prim_late_dais,
        "max_early_annotation_mean_max": max_early_m,
        "max_late_neg_m": max_late_neg_m,
        "min_late_pos_m": min_late_pos_m,
        "max_late_pos_m": max_late_pos_m,
        "fold_tile_overlap": overlap_pairs,
        "pos_count": int((y == 1).sum()),
        "neg_count": int((y == 0).sum()),
        "base_rate": round(float(y.mean()), 4),
        "upstream_longitudinal_vi_tbdi_lr_mean_auc": float(up_fold_res["label_mask_pooled_tbdi"]["auc_lr"]),
        "paired_E6_vs_E5": tst_q_e,
        "paired_LogReg28d_vs_E6": tst_lr_q,
    }
    (P6_RES / "p6_e_zenodo_audit.json").write_text(json.dumps(meta_audit, indent=2), encoding="utf-8")
    pd.DataFrame(summary).to_csv(P6_RES / "p6_e_zenodo_repro_oof.csv", index=False)
    pd.DataFrame(seed_diag_rows).to_csv(P6_RES / "p6_e_zenodo_seed_diagnostics.csv", index=False)
    print(f"[P6-E] Zenodo check done: LogReg9d ROC={roc_auc_score(y, oof['logreg_9d_mean']):.4f}, LogReg28d ROC={roc_auc_score(y, oof['logreg_28d_traj']):.4f}, E6_s2026 ROC={roc_auc_score(y, oof['E6_s2026']):.4f}", flush=True)


def audit_part_g_interpretability_and_224(df: pd.DataFrame) -> None:
    """1) Test WeatherGRU perm-importance stability across seeds (train fresh s42 vs s1337 + saved year_gen s42);
       2) Test P5-GEN-03 224x224 with mark suppression ON vs OFF to quantify preprocessing inconsistency."""
    w14_raw = load_weather_sequence_tensor(df["weather_14d_path"].tolist(), base=ROOT, expected_rows=336)
    tr_b, va_b, te_b = _prepare_protocol_masks(df, "primary_plot_grouped")
    w_sc = TrainOnlyScaler.fit(w14_raw[tr_b]).transform(w14_raw)

    channel_groups = {
        "Temperature": [0, 2], "Humidity": [1, 3], "DewPoint": [4],
        "Precipitation": [5], "Solar": [6], "Pressure": [7], "Wind": [8], "MissingFlags": [9, 10],
    }

    y_ser = df["label_H3"]
    valid = y_ser.notna().to_numpy()
    y_all = y_ser.fillna(-1).to_numpy(dtype=np.int64)
    m_tr, m_va, m_te = tr_b & valid, va_b & valid, te_b & valid
    y_tr, y_va, y_te = y_all[m_tr], y_all[m_va], y_all[m_te]

    perm_stab = []
    # Check both saved primary H3 s42 checkpoint AND freshly trained seed 1337 + seed 2026
    for mode, sd in (("saved_primary_ckpt", 42), ("fresh_retrain", 1337), ("fresh_retrain", 2026)):
        if mode == "saved_primary_ckpt":
            mod = WeatherOnlyNet(11, 48, 0.25)
            mod.load_state_dict(torch.load(ROOT / "runs/phase4/primary_plot_grouped_H3_E1_weather_gru_14d_s42.pt", map_location="cpu", weights_only=True))
            mod.eval()
        else:
            dl = DataLoader(TensorDataset(torch.from_numpy(w_sc[m_tr]), torch.from_numpy(y_tr)), batch_size=64, shuffle=True)
            set_seed(sd)
            mod = WeatherOnlyNet(11, 48, 0.25)
            _train_binary_model(mod, dl, (torch.from_numpy(w_sc[m_va]),), (torch.from_numpy(w_sc[m_te]),), y_tr, y_va, lambda m, x: m(x[0]), epochs=28, patience=7, lr=1e-3)
            mod.eval()

        with torch.no_grad():
            p_base = torch.sigmoid(mod(torch.from_numpy(w_sc[m_te]))).numpy()
        base_pr = float(average_precision_score(y_te, p_base))
        rng = np.random.default_rng(42)
        for gname, cidxs in channel_groups.items():
            drops = []
            for _ in range(10):
                wp = w_sc[m_te].copy()
                pidx = rng.permutation(len(y_te))
                for ci in cidxs:
                    wp[:, :, ci] = wp[pidx, :, ci]
                with torch.no_grad():
                    pp = torch.sigmoid(mod(torch.from_numpy(wp))).numpy()
                drops.append(base_pr - float(average_precision_score(y_te, pp)))
            perm_stab.append({
                "horizon": "H3", "source": mode, "seed": sd, "group": gname,
                "base_pr": round(base_pr, 4), "mean_drop": round(float(np.mean(drops)), 4),
                "std_drop": round(float(np.std(drops)), 4),
            })

    # Also test 224x224 squashed WITH suppress_marks=True vs OFF (`P5-GEN-03` consistency check)
    from torchvision import models
    import torch.nn as nn
    from src.models.deep_models import RGBPrecomputedNet

    backbone = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
    backbone.fc = nn.Identity()
    backbone.eval()
    mean_t = torch.from_numpy(IMAGENET_MEAN).view(1, 3, 1, 1)
    std_t = torch.from_numpy(IMAGENET_STD).view(1, 3, 1, 1)
    embs_224_supp = []
    paths = df["image_path"].tolist()
    with torch.no_grad():
        for st in range(0, len(paths), 64):
            arrs = []
            for p in paths[st : st + 64]:
                with Image.open(ROOT / p) as im:
                    arr = np.asarray(im.convert("RGB").resize((224, 224), Image.BILINEAR), dtype=np.uint8)
                arr, _ = suppress_white_marks_constrained(arr)
                arrs.append(np.transpose(arr.astype(np.float32) / 255.0, (2, 0, 1)))
            t_im = (torch.from_numpy(np.stack(arrs, axis=0)) - mean_t) / std_t
            embs_224_supp.append(backbone(t_im).numpy())
    emb_224_supp = np.concatenate(embs_224_supp, axis=0)

    rseq, dt_seq, mk_seq = _build_sequence_tensors(df, emb_224_supp, max_frames=4)
    rs = TrainOnlyScaler.fit(emb_224_supp[tr_b])
    r_sc = rs.transform(rseq)
    dl_r = DataLoader(TensorDataset(torch.from_numpy(r_sc[m_tr]), torch.from_numpy(dt_seq[m_tr]), torch.from_numpy(mk_seq[m_tr]), torch.from_numpy(y_tr)), batch_size=64, shuffle=True)
    geom_rows = []
    for sd in (42, 1337):
        set_seed(sd)
        mod_r = RGBPrecomputedNet(512, 48, True, 0.3)
        out = _train_binary_model(mod_r, dl_r, (torch.from_numpy(r_sc[m_va]), torch.from_numpy(dt_seq[m_va]), torch.from_numpy(mk_seq[m_va])), (torch.from_numpy(r_sc[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mk_seq[m_te])), y_tr, y_va, lambda m, xs: m(xs[0], xs[1], xs[2]), epochs=24, patience=6, lr=8e-4)
        te_df = df[m_te].reset_index(drop=True)
        for cname, ccol in (("Cohort_A", "p6_cohort_A" if "p6_cohort_A" in df.columns else "n_lesion_at_t0"), ("Cohort_B", "p6_cohort_B")):
            cm = np.ones(len(te_df), dtype=bool) if cname == "Cohort_A" else te_df[ccol].to_numpy(dtype=bool)
            geom_rows.append({"geometry": "224x224_squashed_WITH_supp", "horizon": "H3", "seed": sd, "cohort": cname, **compute_binary_metrics(y_te[cm], out["p_test"][cm])})

    pd.DataFrame(perm_stab).to_csv(P6_RES / "p6_g_weather_perm_seed_stability.csv", index=False)
    pd.DataFrame(geom_rows).to_csv(P6_RES / "p6_c_224_suppressed_check.csv", index=False)
    print("[P6-G/C] Weather perm stability & 224x224 suppression check done", flush=True)


if __name__ == "__main__":
    torch.set_num_threads(min(8, torch.get_num_threads()))
    ind_df = pd.read_csv(
        P6_RES / "p6_independent_samples_with_masks.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    audit_zenodo_external()
    audit_part_g_interpretability_and_224(ind_df)
