"""Phase 5 Part 4 Experiments (P5-GEN-01, P5-GEN-02, P5-GEN-03): Generalization & Robustness."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import torch
from scipy.stats import ks_2samp
from sklearn.linear_model import LogisticRegression
from torch.utils.data import DataLoader, TensorDataset

from src.data.config import HORIZONS, PROJECT_ROOT, WEATHER_CORE_VARS
from src.data.metadata_features import MetadataEncoder
from src.data.resnet_cache import extract_or_load_resnet18_features
from src.data.weather_loader import TrainOnlyScaler, load_weather_sequence_tensor
from src.evaluation.metrics import compute_binary_metrics, select_validation_threshold
from src.models.deep_models import (
    MultimodalConcatNet,
    MultimodalTokenAttentionNet,
    RGBPrecomputedNet,
    WeatherOnlyNet,
)
from src.training.run_deep_and_quantum import _build_sequence_tensors, _train_binary_model, set_seed
from src.training.run_tabular_baselines import _prepare_protocol_masks

PHASE5_RESULTS_DIR = PROJECT_ROOT / "data/processed/phase5/results"


def _logit_eps(p: np.ndarray) -> np.ndarray:
    p_c = np.clip(p, 1e-6, 1.0 - 1e-6)
    return np.log(p_c / (1.0 - p_c))


def run_p5_gen_01_shift_and_calibration(df: pd.DataFrame, base: Path = PROJECT_ROOT) -> None:
    """Quantify 2023 vs 2024 weather/image/composition shift & test val-fitted Platt recalibration."""
    PHASE5_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    w_tab = np.load(base / "data/processed/phase4/results/feature_cache/weather_summary_14d.npz")["x"]
    w_names = np.load(base / "data/processed/phase4/results/feature_cache/weather_summary_14d.npz", allow_pickle=True)["names"].tolist()
    rgb_tab = np.load(base / "data/processed/phase4/results/feature_cache/rgb_handcrafted_supp.npz")["x"]
    rgb_names = np.load(base / "data/processed/phase4/results/feature_cache/rgb_handcrafted_supp.npz", allow_pickle=True)["names"].tolist()

    m23 = (df["year"] == 2023).to_numpy()
    m24 = (df["year"] == 2024).to_numpy()
    shift_rows: List[dict] = []

    key_feats = [
        ("w_7d_temp_mean", w_tab, w_names),
        ("w_7d_rh_mean", w_tab, w_names),
        ("w_7d_precip_sum", w_tab, w_names),
        ("w_7d_solar_mean", w_tab, w_names),
        ("w_14d_dew_dep_mean", w_tab, w_names),
        ("supp_rgb_exg_mean", rgb_tab, rgb_names),
        ("supp_rgb_yellow_mean", rgb_tab, rgb_names),
        ("supp_rgb_fg_canvas_frac", rgb_tab, rgb_names),
    ]
    for col, mat, names in key_feats:
        if col not in names:
            continue
        idx = names.index(col)
        x23, x24 = mat[m23, idx], mat[m24, idx]
        ks = ks_2samp(x23, x24)
        shift_rows.append({
            "feature": col,
            "mean_2023": float(np.nanmean(x23)),
            "std_2023": float(np.nanstd(x23)),
            "mean_2024": float(np.nanmean(x24)),
            "std_2024": float(np.nanstd(x24)),
            "ks_stat": float(ks.statistic),
            "ks_pvalue": float(ks.pvalue),
        })

    for col in ("leaf_foreground_pct", "white_mark_pixel_pct", "n85", "n_rust_at_t0", "n_pycn_at_t0"):
        x23, x24 = df.loc[m23, col].to_numpy(dtype=float), df.loc[m24, col].to_numpy(dtype=float)
        ks = ks_2samp(x23, x24)
        shift_rows.append({
            "feature": col,
            "mean_2023": float(np.nanmean(x23)),
            "std_2023": float(np.nanstd(x23)),
            "mean_2024": float(np.nanmean(x24)),
            "std_2024": float(np.nanstd(x24)),
            "ks_stat": float(ks.statistic),
            "ks_pvalue": float(ks.pvalue),
        })
    pd.DataFrame(shift_rows).to_csv(PHASE5_RESULTS_DIR / "p5_gen01_year_distribution_shift.csv", index=False)

    # Validation-fitted Platt recalibration audit on saved primary & year_gen checkpoints
    w14_raw = load_weather_sequence_tensor(df["weather_14d_path"].tolist(), base=base, expected_rows=336)
    rgb_emb = extract_or_load_resnet18_features(df, base=base, suppress_marks=True)
    rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(df, rgb_emb, max_frames=4)
    runs_dir = base / "runs/phase4"

    cal_rows: List[dict] = []
    for proto in ("primary_plot_grouped", "year_generalization"):
        tr_b, va_b, te_b = _prepare_protocol_masks(df, proto)
        w_sc = TrainOnlyScaler.fit(w14_raw[tr_b]).transform(w14_raw)
        r_sc = TrainOnlyScaler.fit(rgb_emb[tr_b]).transform(rgb_seq)
        m_enc = MetadataEncoder.fit(df[tr_b])
        m_mat = m_enc.transform(df)
        md = m_mat.shape[1]

        for hor in HORIZONS:
            y_ser = df[f"label_{hor}"]
            valid = y_ser.notna().to_numpy()
            y_all = y_ser.fillna(-1).to_numpy(dtype=int)
            m_va, m_te = va_b & valid, te_b & valid
            y_va, y_te = y_all[m_va], y_all[m_te]

            for exp, sd, use_q in (
                ("E5_matched_cattn_4d", 42, False),
                ("E6_quantum_attn_4q", 42, True),
            ):
                ckpt = runs_dir / f"{proto}_{hor}_{exp}_s{sd}.pt"
                if not ckpt.exists():
                    continue
                mod = MultimodalTokenAttentionNet(11, 512, md, 48, 4, 2, use_q, True, dropout=0.25, entanglement="ring")
                mod.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True))
                mod.eval()
                with torch.no_grad():
                    p_va = torch.sigmoid(mod(torch.from_numpy(w_sc[m_va]), torch.from_numpy(r_sc[m_va]), torch.from_numpy(dt_seq[m_va]), torch.from_numpy(mask_seq[m_va]), torch.from_numpy(m_mat[m_va]))[0]).numpy()
                    p_te = torch.sigmoid(mod(torch.from_numpy(w_sc[m_te]), torch.from_numpy(r_sc[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mask_seq[m_te]), torch.from_numpy(m_mat[m_te]))[0]).numpy()

                raw_m = compute_binary_metrics(y_te, p_te, threshold=0.5)
                # Fit logistic Platt calibration strictly on validation logits
                platt = LogisticRegression(C=1.0).fit(_logit_eps(p_va)[:, None], y_va)
                p_te_cal = platt.predict_proba(_logit_eps(p_te)[:, None])[:, 1]
                cal_m = compute_binary_metrics(y_te, p_te_cal, threshold=0.5)
                cal_rows.append({
                    "p5_id": "P5-GEN-01",
                    "protocol": proto,
                    "horizon": hor,
                    "experiment": exp,
                    "seed": sd,
                    "raw_pr_auc": raw_m["pr_auc"],
                    "raw_brier": raw_m["brier"],
                    "raw_ece": raw_m["ece"],
                    "platt_brier": cal_m["brier"],
                    "platt_ece": cal_m["ece"],
                })
    pd.DataFrame(cal_rows).to_csv(PHASE5_RESULTS_DIR / "p5_gen01_calibration_recheck.csv", index=False)


def run_p5_gen_02_window_and_noise(df: pd.DataFrame, base: Path = PROJECT_ROOT) -> None:
    """3d vs 7d vs 14d weather window + Gaussian weather noise robustness curves."""
    torch.set_num_threads(min(8, torch.get_num_threads()))
    PHASE5_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    w14_raw = load_weather_sequence_tensor(df["weather_14d_path"].tolist(), base=base, expected_rows=336)
    rgb_emb = extract_or_load_resnet18_features(df, base=base, suppress_marks=True)
    rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(df, rgb_emb, max_frames=4)

    tr_b, va_b, te_b = _prepare_protocol_masks(df, "primary_plot_grouped")
    w_sc = TrainOnlyScaler.fit(w14_raw[tr_b]).transform(w14_raw)
    r_sc = TrainOnlyScaler.fit(rgb_emb[tr_b]).transform(rgb_seq)
    m_enc = MetadataEncoder.fit(df[tr_b])
    m_mat = m_enc.transform(df)
    md = m_mat.shape[1]

    rows: List[dict] = []
    # 1. Window ablation: 3d (72h) vs 7d (168h) vs 14d (336h) on H3 & H5 (seeds 42, 1337)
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
                dl = DataLoader(TensorDataset(torch.from_numpy(w_slice[m_tr]), torch.from_numpy(y_tr)), batch_size=64, shuffle=True)
                mod = WeatherOnlyNet(11, 48, 0.25)
                out = _train_binary_model(mod, dl, (torch.from_numpy(w_slice[m_va]),), (torch.from_numpy(w_slice[m_te]),), y_tr, y_va, lambda m, x: m(x[0]), epochs=28, patience=7, lr=1e-3)
                th = select_validation_threshold(y_va, out["p_val"])
                met = compute_binary_metrics(y_te, out["p_test"], threshold=th)
                rows.append({"p5_id": "P5-GEN-02-window", "horizon": hor, "window_h": win_h, "seed": sd, "noise_sigma": 0.0, "model": "WeatherGRU", **met})

        # 2. Noise injection stress test on saved E1_weather_gru_14d, E5, E6 checkpoints
        runs_dir = base / "runs/phase4"
        for exp, kind in (("E1_weather_gru_14d", "w"), ("E5_matched_cattn_4d", "e5"), ("E6_quantum_attn_4q", "e6")):
            ckpt = runs_dir / f"primary_plot_grouped_{hor}_{exp}_s42.pt"
            if kind == "w":
                mod = WeatherOnlyNet(11, 48, 0.25)
            else:
                mod = MultimodalTokenAttentionNet(11, 512, md, 48, 4, 2, kind == "e6", True, dropout=0.25, entanglement="ring")
            mod.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True))
            mod.eval()
            rng = np.random.default_rng(42)
            for sigma in (0.0, 0.25, 0.5, 1.0):
                # Add noise only to the 9 continuous weather channels (preserve binary missing flags 9,10)
                w_noisy = w_sc[m_te].copy()
                if sigma > 0:
                    w_noisy[:, :, :9] += rng.normal(0.0, sigma, size=w_noisy[:, :, :9].shape).astype(np.float32)
                with torch.no_grad():
                    if kind == "w":
                        p_te = torch.sigmoid(mod(torch.from_numpy(w_noisy))).numpy()
                    else:
                        p_te = torch.sigmoid(mod(torch.from_numpy(w_noisy), torch.from_numpy(r_sc[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mask_seq[m_te]), torch.from_numpy(m_mat[m_te]))[0]).numpy()
                met = compute_binary_metrics(y_te, p_te, threshold=0.5)
                rows.append({"p5_id": "P5-GEN-02-noise", "horizon": hor, "window_h": 336, "seed": 42, "noise_sigma": sigma, "model": exp, **met})

    pd.DataFrame(rows).to_csv(PHASE5_RESULTS_DIR / "p5_gen02_window_and_noise.csv", index=False)


def run_p5_gen_03_image_geometry(df: pd.DataFrame, base: Path = PROJECT_ROOT) -> None:
    """Compare aspect-preserving (96, 384) vs higher-res (128, 512) vs squashed (224, 224) RGB features."""
    torch.set_num_threads(min(8, torch.get_num_threads()))
    PHASE5_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    cache_dir = PHASE5_RESULTS_DIR / "feature_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)

    from torchvision import models
    import torch.nn as nn
    from src.data.image_loader import IMAGENET_MEAN, IMAGENET_STD, load_processed_rgb
    from PIL import Image

    tr_b, va_b, te_b = _prepare_protocol_masks(df, "primary_plot_grouped")
    rows: List[dict] = []

    def _get_or_build_emb(tag: str, hw: tuple[int, int], squash: bool) -> np.ndarray:
        cpath = cache_dir / f"resnet18_{tag}.npy"
        if cpath.exists():
            return np.load(cpath)
        if hw == (96, 384) and not squash:
            return extract_or_load_resnet18_features(df, base=base, suppress_marks=True)

        backbone = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
        backbone.fc = nn.Identity()
        backbone.eval()
        mean_t = torch.from_numpy(IMAGENET_MEAN).view(1, 3, 1, 1)
        std_t = torch.from_numpy(IMAGENET_STD).view(1, 3, 1, 1)
        paths = df["image_path"].tolist()
        embs = []
        with torch.no_grad():
            for st in range(0, len(paths), 64):
                batch_p = paths[st : st + 64]
                if not squash:
                    imgs = np.stack([load_processed_rgb(p, base=base, target_hw=hw, suppress_marks=True) for p in batch_p], axis=0)
                else:
                    # Aspect-destroying direct resize to 224x224 for ablation check
                    arrs = []
                    for p in batch_p:
                        with Image.open(base / p) as im:
                            arr = np.asarray(im.convert("RGB").resize((hw[1], hw[0]), Image.BILINEAR), dtype=np.float32) / 255.0
                        arrs.append(np.transpose(arr, (2, 0, 1)))
                    imgs = np.stack(arrs, axis=0)
                t_im = (torch.from_numpy(imgs) - mean_t) / std_t
                embs.append(backbone(t_im).cpu().numpy().astype(np.float32))
        full = np.concatenate(embs, axis=0)
        np.save(cpath, full)
        return full

    configs = [
        ("96x384_aspect_1to4", (96, 384), False),
        ("128x512_aspect_1to4_hd", (128, 512), False),
        ("224x224_squashed_1to1", (224, 224), True),
    ]

    for tag, hw, squash in configs:
        emb = _get_or_build_emb(tag, hw, squash)
        rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(df, emb, max_frames=4)
        r_sc = TrainOnlyScaler.fit(emb[tr_b]).transform(rgb_seq)
        for hor in ("H3", "H5"):
            y_ser = df[f"label_{hor}"]
            valid = y_ser.notna().to_numpy()
            y_all = y_ser.fillna(-1).to_numpy(dtype=np.int64)
            m_tr, m_va, m_te = tr_b & valid, va_b & valid, te_b & valid
            y_tr, y_va, y_te = y_all[m_tr], y_all[m_va], y_all[m_te]
            te_df = df[m_te].reset_index(drop=True)

            for use_seq in (False, True):
                for sd in (42, 1337):
                    set_seed(sd)
                    dl = DataLoader(TensorDataset(torch.from_numpy(r_sc[m_tr]), torch.from_numpy(dt_seq[m_tr]), torch.from_numpy(mask_seq[m_tr]), torch.from_numpy(y_tr)), batch_size=64, shuffle=True)
                    mod = RGBPrecomputedNet(512, 48, use_seq, 0.3)
                    out = _train_binary_model(mod, dl, (torch.from_numpy(r_sc[m_va]), torch.from_numpy(dt_seq[m_va]), torch.from_numpy(mask_seq[m_va])), (torch.from_numpy(r_sc[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mask_seq[m_te])), y_tr, y_va, lambda m, x: m(x[0], x[1], x[2]), epochs=26, patience=6, lr=8e-4)
                    th = select_validation_threshold(y_va, out["p_val"])
                    for slice_name, sm in (("Cohort_A", te_df["cohort_A"].to_numpy()), ("Cohort_B", te_df["cohort_B"].to_numpy())):
                        met = compute_binary_metrics(y_te[sm], out["p_test"][sm], threshold=th)
                        rows.append({"p5_id": "P5-GEN-03", "geometry": tag, "use_seq": use_seq, "horizon": hor, "seed": sd, "cohort": slice_name, **met})
        print(f"[Part4 ImgGeom] {tag} complete", flush=True)

    pd.DataFrame(rows).to_csv(PHASE5_RESULTS_DIR / "p5_gen03_image_geometry.csv", index=False)


def run_p5_gen_04_subgroups(df: pd.DataFrame, base: Path = PROJECT_ROOT) -> None:
    """Part 4.2 Subgroup breakdown (cultivar, treatment, obs_index bucket, year) on saved models."""
    PHASE5_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    w14_raw = load_weather_sequence_tensor(df["weather_14d_path"].tolist(), base=base, expected_rows=336)
    rgb_emb = extract_or_load_resnet18_features(df, base=base, suppress_marks=True)
    rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(df, rgb_emb, max_frames=4)
    runs_dir = base / "runs/phase4"

    # Load all saved test predictions across protocols and H3/H5/H7
    sub_rows: List[dict] = []
    for proto in ("primary_plot_grouped", "year_generalization"):
        tr_b, va_b, te_b = _prepare_protocol_masks(df, proto)
        w_sc = TrainOnlyScaler.fit(w14_raw[tr_b]).transform(w14_raw)
        r_sc = TrainOnlyScaler.fit(rgb_emb[tr_b]).transform(rgb_seq)
        m_enc = MetadataEncoder.fit(df[tr_b])
        m_mat = m_enc.transform(df)
        md = m_mat.shape[1]

        for hor in HORIZONS:
            y_ser = df[f"label_{hor}"]
            valid = y_ser.notna().to_numpy()
            y_all = y_ser.fillna(-1).to_numpy(dtype=int)
            m_va, m_te = va_b & valid, te_b & valid
            y_va, y_te = y_all[m_va], y_all[m_te]
            te_df = df[m_te].reset_index(drop=True)

            # Define subgroups cleanly inside te_df
            te_df = te_df.copy()
            te_df["obs_bucket"] = np.where(
                te_df["obs_index_in_seq"] == 0,
                "obs_0",
                np.where(te_df["obs_index_in_seq"] <= 2, "obs_1_2", "obs_ge3"),
            )
            groups_map: List[tuple[str, str, np.ndarray]] = []
            for gcol in ("genotype_name", "trt", "obs_bucket"):
                for gval in sorted(te_df[gcol].dropna().unique()):
                    groups_map.append((gcol, str(gval), (te_df[gcol] == gval).to_numpy()))

            for exp, kind in (
                ("E1_weather_gru_14d", "w"),
                ("E2_rgb_resnet_seq4", "r"),
                ("E5_matched_cattn_4d", "e5"),
                ("E6_quantum_attn_4q", "e6"),
            ):
                ckpt = runs_dir / f"{proto}_{hor}_{exp}_s42.pt"
                if not ckpt.exists():
                    continue
                if kind == "w":
                    mod = WeatherOnlyNet(11, 48, 0.25)
                elif kind == "r":
                    mod = RGBPrecomputedNet(512, 48, True, 0.3)
                else:
                    mod = MultimodalTokenAttentionNet(11, 512, md, 48, 4, 2, kind == "e6", True, dropout=0.25, entanglement="ring")
                mod.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True))
                mod.eval()
                with torch.no_grad():
                    if kind == "w":
                        p_va = torch.sigmoid(mod(torch.from_numpy(w_sc[m_va]))).numpy()
                        p_te = torch.sigmoid(mod(torch.from_numpy(w_sc[m_te]))).numpy()
                    elif kind == "r":
                        p_va = torch.sigmoid(mod(torch.from_numpy(r_sc[m_va]), torch.from_numpy(dt_seq[m_va]), torch.from_numpy(mask_seq[m_va]))).numpy()
                        p_te = torch.sigmoid(mod(torch.from_numpy(r_sc[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mask_seq[m_te]))).numpy()
                    else:
                        p_va = torch.sigmoid(mod(torch.from_numpy(w_sc[m_va]), torch.from_numpy(r_sc[m_va]), torch.from_numpy(dt_seq[m_va]), torch.from_numpy(mask_seq[m_va]), torch.from_numpy(m_mat[m_va]))[0]).numpy()
                        p_te = torch.sigmoid(mod(torch.from_numpy(w_sc[m_te]), torch.from_numpy(r_sc[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mask_seq[m_te]), torch.from_numpy(m_mat[m_te]))[0]).numpy()

                th = select_validation_threshold(y_va, p_va)
                for gcol, gval, sm in groups_map:
                    met = compute_binary_metrics(y_te[sm], p_te[sm], threshold=th)
                    sub_rows.append({
                        "p5_id": "P5-GEN-04",
                        "protocol": proto,
                        "horizon": hor,
                        "experiment": exp,
                        "subgroup_col": gcol,
                        "subgroup_val": gval,
                        "n": int(sm.sum()),
                        "n_pos": int(y_te[sm].sum()),
                        **met,
                    })
    pd.DataFrame(sub_rows).to_csv(PHASE5_RESULTS_DIR / "p5_gen04_subgroups.csv", index=False)


if __name__ == "__main__":
    df = pd.read_csv(PROJECT_ROOT / "data/processed/phase5/phase5_cohort_manifest.csv", dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"})
    run_p5_gen_01_shift_and_calibration(df)
    run_p5_gen_02_window_and_noise(df)
    run_p5_gen_03_image_geometry(df)
    run_p5_gen_04_subgroups(df)
