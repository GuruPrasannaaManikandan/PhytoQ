"""Phase 5 Part 7 (P5-INT-01): Quantitative Grad-CAM, Weather Saliency, Modality-Drop & VQC Analysis."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from PIL import Image

from src.data.config import HORIZONS, PROJECT_ROOT
from src.data.image_loader import IMAGENET_MEAN, IMAGENET_STD, load_processed_rgb
from src.data.metadata_features import MetadataEncoder
from src.data.resnet_cache import extract_or_load_resnet18_features
from src.data.weather_loader import TrainOnlyScaler, load_weather_sequence_tensor
from src.evaluation.metrics import compute_binary_metrics
from src.models.deep_models import (
    MultimodalConcatNet,
    MultimodalTokenAttentionNet,
    RGBEndToEndCNNNet,
    WeatherOnlyNet,
)
from src.training.run_deep_and_quantum import _build_sequence_tensors
from src.training.run_tabular_baselines import _prepare_protocol_masks

PHASE5_RESULTS_DIR = PROJECT_ROOT / "data/processed/phase5/results"


def _gradcam_audit_cohort_wide(df: pd.DataFrame, base: Path = PROJECT_ROOT) -> pd.DataFrame:
    """Run LightLeafCNN Grad-CAM over ~60 test frames across Cohort B, D1, D2/D3."""
    ckpt = base / "runs/phase4/primary_plot_grouped_H3_E2_lightcnn_s42.pt"
    mod = RGBEndToEndCNNNet(48, 0.3)
    mod.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True))
    mod.eval()

    te = df[(df["split"] == "test") & df["label_H3"].notna()].copy()
    picks = []
    for cname in ("cohort_B", "cohort_D1_small_lt500", "cohort_D2_incip_500_999", "cohort_D3_margin_ge1000"):
        sub = te[te[cname]]
        picks.append(sub.head(20))
    eval_df = pd.concat(picks, ignore_index=True).drop_duplicates(subset=["sample_id"]).reset_index(drop=True)

    mean_t = torch.from_numpy(IMAGENET_MEAN).view(1, 3, 1, 1)
    std_t = torch.from_numpy(IMAGENET_STD).view(1, 3, 1, 1)

    rows: List[dict] = []
    for _, r in eval_df.iterrows():
        chw = load_processed_rgb(r["image_path"], base=base, target_hw=(96, 384), suppress_marks=True)
        x_in = ((torch.from_numpy(chw).unsqueeze(0) - mean_t) / std_t).requires_grad_(True)
        h = mod.cnn.block3(mod.cnn.block2(mod.cnn.block1(x_in)))
        fmap = mod.cnn.block4(h)
        fmap.retain_grad()
        emb = 0.5 * (fmap.mean(dim=(-2, -1)) + fmap.amax(dim=(-2, -1)))
        logit = mod.head(emb).squeeze()
        prob = float(torch.sigmoid(logit).item())
        mod.zero_grad()
        logit.backward()

        grads = fmap.grad.detach()[0]
        acts = fmap.detach()[0]
        w = grads.mean(dim=(-2, -1), keepdim=True)
        cam = torch.relu((w * acts).sum(dim=0)).unsqueeze(0).unsqueeze(0)
        cam_up = F.interpolate(cam, size=(96, 384), mode="bilinear", align_corners=False)[0, 0].numpy()
        cam_up = cam_up / max(float(cam_up.max()), 1e-6)

        with Image.open(base / r["mask_path"]) as mk:
            m_arr = np.asarray(mk)
            if m_arr.ndim == 3:
                m_arr = m_arr[:, :, 0]
        mh, mw = m_arr.shape[:2]
        sc = min(384 / max(mw, 1), 96 / max(mh, 1))
        nw, nh = max(1, int(round(mw * sc))), max(1, int(round(mh * sc)))
        m_small = Image.fromarray(m_arr.astype(np.uint8), mode="L").resize((nw, nh), resample=Image.NEAREST)
        m_res = np.zeros((96, 384), dtype=np.uint8)
        y0, x0 = (96 - nh) // 2, (384 - nw) // 2
        m_res[y0 : y0 + nh, x0 : x0 + nw] = np.asarray(m_small, dtype=np.uint8)

        fg = m_res > 0
        bg = ~fg
        hot = cam_up >= np.percentile(cam_up, 80)

        rows.append({
            "sample_id": r["sample_id"],
            "y_H3": int(r["label_H3"]),
            "pred_H3": prob,
            "n85": int(r["n85"]),
            "n85_max_cc": int(r["n85_max_cc"]),
            "n127": int(r["n127"]),
            "cam_mean_leaf": float(cam_up[fg].mean()) if fg.any() else 0.0,
            "cam_mean_bg": float(cam_up[bg].mean()) if bg.any() else 0.0,
            "cam_mean_on_85": float(cam_up[m_res == 85].mean()) if (m_res == 85).any() else np.nan,
            "cam_mean_on_42": float(cam_up[m_res == 42].mean()) if (m_res == 42).any() else np.nan,
            "hot20_in_leaf_frac": float(fg[hot].mean()) if hot.any() else 0.0,
            "hot20_on_85_frac": float((m_res == 85)[hot].mean()) if hot.any() else 0.0,
            "hot20_on_127_frac": float((m_res == 127)[hot].mean()) if hot.any() else 0.0,
        })

    out = pd.DataFrame(rows)
    out.to_csv(PHASE5_RESULTS_DIR / "p5_int01_gradcam_cohort_stats.csv", index=False)
    return out


def _weather_and_multimodal_interpretability(df: pd.DataFrame, base: Path = PROJECT_ROOT) -> None:
    runs_dir = base / "runs/phase4"
    w14_raw = load_weather_sequence_tensor(df["weather_14d_path"].tolist(), base=base, expected_rows=336)
    rgb_emb = extract_or_load_resnet18_features(df, base=base, suppress_marks=True)
    rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(df, rgb_emb, max_frames=4)

    tr_b, va_b, te_b = _prepare_protocol_masks(df, "primary_plot_grouped")
    w_sc = TrainOnlyScaler.fit(w14_raw[tr_b]).transform(w14_raw)
    r_sc = TrainOnlyScaler.fit(rgb_emb[tr_b]).transform(rgb_seq)
    m_enc = MetadataEncoder.fit(df[tr_b])
    m_mat = m_enc.transform(df)
    md = m_mat.shape[1]

    temp_rows: List[dict] = []
    perm_rows: List[dict] = []
    mod_drop_rows: List[dict] = []
    vqc_rows: List[dict] = []

    channel_groups = {
        "Temperature (ETH+KLO)": [0, 2],
        "Humidity (ETH+KLO)": [1, 3],
        "DewPoint (KLO)": [4],
        "Precipitation (KLO)": [5],
        "Solar Radiation (KLO)": [6],
        "Pressure (KLO)": [7],
        "Wind (KLO)": [8],
        "Missing Flags": [9, 10],
    }

    for hor in HORIZONS:
        y_ser = df[f"label_{hor}"]
        valid = y_ser.notna().to_numpy()
        y_all = y_ser.fillna(-1).to_numpy(dtype=int)
        m_te = te_b & valid
        y_te = y_all[m_te]
        te_df = df[m_te].reset_index(drop=True)

        # 1. WeatherGRU temporal gradient saliency + channel-group permutation importance
        w_ckpt = runs_dir / f"primary_plot_grouped_{hor}_E1_weather_gru_14d_s42.pt"
        w_mod = WeatherOnlyNet(11, 48, 0.25)
        w_mod.load_state_dict(torch.load(w_ckpt, map_location="cpu", weights_only=True))
        w_mod.eval()

        wt = torch.from_numpy(w_sc[m_te]).requires_grad_(True)
        logits = w_mod(wt)
        logits.sum().backward()
        grad_abs = wt.grad.detach().abs().mean(dim=(0, 2)).numpy()  # (336,)
        for lag_h in range(336):
            temp_rows.append({"horizon": hor, "hours_before_t0": lag_h - 336, "mean_abs_grad": float(grad_abs[lag_h])})

        with torch.no_grad():
            p_base = torch.sigmoid(w_mod(torch.from_numpy(w_sc[m_te]))).numpy()
        base_pr = compute_binary_metrics(y_te, p_base)["pr_auc"]
        rng = np.random.default_rng(42)
        for gname, c_idxs in channel_groups.items():
            drops = []
            for _ in range(10):
                w_perm = w_sc[m_te].copy()
                perm_idx = rng.permutation(len(y_te))
                for ci in c_idxs:
                    w_perm[:, :, ci] = w_perm[perm_idx, :, ci]
                with torch.no_grad():
                    pp = torch.sigmoid(w_mod(torch.from_numpy(w_perm))).numpy()
                drops.append(base_pr - compute_binary_metrics(y_te, pp)["pr_auc"])
            perm_rows.append({"horizon": hor, "group": gname, "base_pr_auc": base_pr, "mean_pr_drop": float(np.mean(drops)), "std_pr_drop": float(np.std(drops))})

        # 2. Multimodal modality-drop ablations (E4, E5, E6) + VQC measurement/attention entropy
        for exp, use_q in (("E4_concat", None), ("E5_matched_cattn_4d", False), ("E6_quantum_attn_4q", True)):
            ckpt = runs_dir / f"primary_plot_grouped_{hor}_{exp}_s42.pt"
            if use_q is None:
                mod = MultimodalConcatNet(11, 512, md, 48, 0.3)
            else:
                mod = MultimodalTokenAttentionNet(11, 512, md, 48, 4, 2, use_q, True, dropout=0.25, entanglement="ring")
            mod.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True))
            mod.eval()

            w_in = torch.from_numpy(w_sc[m_te])
            r_in = torch.from_numpy(r_sc[m_te])
            dt_in = torch.from_numpy(dt_seq[m_te])
            mk_in = torch.from_numpy(mask_seq[m_te])
            mt_in = torch.from_numpy(m_mat[m_te])

            ablations = {
                "Full_Multimodal": (w_in, r_in, mt_in),
                "Drop_Weather": (torch.zeros_like(w_in), r_in, mt_in),
                "Drop_RGB": (w_in, torch.zeros_like(r_in), mt_in),
                "Drop_Metadata": (w_in, r_in, torch.zeros_like(mt_in)),
            }
            for aname, (wi, ri, mi) in ablations.items():
                with torch.no_grad():
                    out = mod(wi, ri, dt_in, mk_in, mi)
                    logits = out[0] if isinstance(out, tuple) else out
                    p = torch.sigmoid(logits).numpy()
                for coh_lbl, c_col in (("Cohort_A", "cohort_A"), ("Cohort_B", "cohort_B")):
                    cm = te_df[c_col].to_numpy(dtype=bool)
                    met = compute_binary_metrics(y_te[cm], p[cm])
                    mod_drop_rows.append({"horizon": hor, "model": exp, "ablation": aname, "cohort": coh_lbl, **met})

            if use_q is not None:
                with torch.no_grad():
                    _, attn = mod(w_in, r_in, dt_in, mk_in, mt_in)  # (N, 4, 4)
                    attn_np = attn.numpy()
                    # Shannon entropy over attended source tokens
                    ent = -np.sum(attn_np * np.log(np.clip(attn_np, 1e-9, 1.0)), axis=-1).mean()
                    # Mean attention received by each of the 4 tokens: [weather, rgb_seq, rgb_t0, meta]
                    col_means = attn_np.mean(axis=(0, 1))
                    vqc_rows.append({
                        "horizon": hor,
                        "model": exp,
                        "attn_entropy": float(ent),
                        "attn_to_weather": float(col_means[0]),
                        "attn_to_rgb_seq": float(col_means[1]),
                        "attn_to_rgb_t0": float(col_means[2]),
                        "attn_to_meta": float(col_means[3]),
                    })

    pd.DataFrame(temp_rows).to_csv(PHASE5_RESULTS_DIR / "p5_int01_weather_temporal_saliency.csv", index=False)
    pd.DataFrame(perm_rows).to_csv(PHASE5_RESULTS_DIR / "p5_int01_weather_perm_importance.csv", index=False)
    pd.DataFrame(mod_drop_rows).to_csv(PHASE5_RESULTS_DIR / "p5_int01_modality_drop.csv", index=False)
    pd.DataFrame(vqc_rows).to_csv(PHASE5_RESULTS_DIR / "p5_int01_attention_diagnostics.csv", index=False)


if __name__ == "__main__":
    df = pd.read_csv(PROJECT_ROOT / "data/processed/phase5/phase5_cohort_manifest.csv", dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"})
    gc = _gradcam_audit_cohort_wide(df)
    print(f"Grad-CAM cohort stats saved ({len(gc)} images)")
    _weather_and_multimodal_interpretability(df)
    print("Weather saliency, perm importance, modality-drop & attention diagnostics saved.")
