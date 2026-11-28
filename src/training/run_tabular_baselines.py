"""Run Track A classical tabular baselines (E1 weather, E3 metadata, E2 handcrafted RGB, fused).

Evaluates across H3, H5, H7 independently for both `primary_plot_grouped` and
`year_generalization` protocols, logging validation-selected thresholds, all Phase 3/4
strata (`S0`, `S3a`, `S3b`, `sym0`, `S3c`, `dt>=0.5d`, `year_2023`, `year_2024`),
calibration metrics (Brier, ECE), plot-cluster bootstrap 95% CIs, and top features.
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from src.data.config import HORIZONS, PHASE4_RESULTS_DIR, PROJECT_ROOT
from src.data.image_loader import extract_rgb_handcrafted_features
from src.data.metadata_features import MetadataEncoder
from src.data.sequence_builder import build_causal_sequence_index
from src.data.weather_loader import build_weather_summary_table
from src.evaluation.metrics import (
    compute_binary_metrics,
    evaluate_all_strata,
    paired_cluster_bootstrap_test,
    select_validation_threshold,
)
from src.models.classical_tabular import fit_tabular_model
from src.validation.integrity import assert_feature_allowlist


def _compute_rgb_feature_matrix(
    manifest: pd.DataFrame,
    suppress_marks: bool,
    workers: int = 8,
) -> Tuple[np.ndarray, List[str]]:
    rel_paths = manifest["image_path"].tolist()

    def _one(p: str) -> Tuple[np.ndarray, Tuple[str, ...]]:
        return extract_rgb_handcrafted_features(p, target_hw=(96, 384), suppress_marks=suppress_marks)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        res = list(ex.map(_one, rel_paths))

    vecs_t0 = np.stack([r[0] for r in res], axis=0)
    base_names = list(res[0][1])

    # Add causal temporal delta from previous observed frame (0 when obs_index == 0)
    sid_to_idx = {sid: i for i, sid in enumerate(manifest["sample_id"].tolist())}
    seq_idx = build_causal_sequence_index(manifest, max_frames=4)
    deltas = np.zeros_like(vecs_t0)
    has_hist = np.zeros((len(manifest), 1), dtype=np.float32)

    for i, sid in enumerate(manifest["sample_id"].tolist()):
        item = seq_idx[sid]
        if item.n_observed_frames >= 2:
            prev_sid = item.frame_sample_ids[-2]
            prev_vec = vecs_t0[sid_to_idx[prev_sid]]
            deltas[i] = vecs_t0[i] - prev_vec
            has_hist[i, 0] = 1.0

    tag = "supp" if suppress_marks else "raw"
    names = [f"{tag}_{n}" for n in base_names] + [f"{tag}_delta_{n}" for n in base_names] + [f"{tag}_has_prev_frame"]
    mat = np.concatenate([vecs_t0, deltas, has_hist], axis=1).astype(np.float32)
    return mat, names


def _prepare_protocol_masks(manifest: pd.DataFrame, protocol: str) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    if protocol == "primary_plot_grouped":
        return (
            (manifest["split"] == "train").to_numpy(),
            (manifest["split"] == "validation").to_numpy(),
            (manifest["split"] == "test").to_numpy(),
        )
    if protocol == "year_generalization":
        # Inside 2023, create a plot-grouped 85/15 train/val split so early-stopping/tuning never touches 2024 test
        y23 = manifest[manifest["year"] == 2023]
        plots23 = sorted(y23["plot_UID"].unique().tolist())
        # Deterministic plot-grouped holdout of 4 plots (~15%) for validation
        rng = np.random.default_rng(42)
        perm = rng.permutation(len(plots23))
        val_plots = set(plots23[i] for i in perm[: max(4, int(round(0.15 * len(plots23))))])
        is_23 = (manifest["year"] == 2023).to_numpy()
        is_va_p = manifest["plot_UID"].isin(val_plots).to_numpy()
        tr_mask = is_23 & (~is_va_p)
        va_mask = is_23 & is_va_p
        te_mask = (manifest["year"] == 2024).to_numpy()
        return tr_mask, va_mask, te_mask
    raise ValueError(f"Unknown protocol: {protocol}")


def run_all_tabular_baselines(base: Path = PROJECT_ROOT) -> None:
    t_start = time.perf_counter()
    PHASE4_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    cache_dir = PHASE4_RESULTS_DIR / "feature_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)

    manifest = pd.read_csv(
        base / "data/processed/phase4/phase4_sample_manifest.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )

    # Cache expensive deterministic feature tables
    w_cache = cache_dir / "weather_summary_14d.npz"
    if w_cache.exists():
        wz = np.load(w_cache, allow_pickle=True)
        w_mat, w_names = wz["x"], wz["names"].tolist()
    else:
        w_mat, w_names = build_weather_summary_table(manifest["weather_14d_path"].tolist(), base=base, expected_rows=336)
        np.savez_compressed(w_cache, x=w_mat, names=np.array(w_names, dtype=object))

    rgb_unsupp_cache = cache_dir / "rgb_handcrafted_unsupp.npz"
    if rgb_unsupp_cache.exists():
        rz0 = np.load(rgb_unsupp_cache, allow_pickle=True)
        rgb0_mat, rgb0_names = rz0["x"], rz0["names"].tolist()
    else:
        rgb0_mat, rgb0_names = _compute_rgb_feature_matrix(manifest, suppress_marks=False)
        np.savez_compressed(rgb_unsupp_cache, x=rgb0_mat, names=np.array(rgb0_names, dtype=object))

    rgb_supp_cache = cache_dir / "rgb_handcrafted_supp.npz"
    if rgb_supp_cache.exists():
        rz1 = np.load(rgb_supp_cache, allow_pickle=True)
        rgb1_mat, rgb1_names = rz1["x"], rz1["names"].tolist()
    else:
        rgb1_mat, rgb1_names = _compute_rgb_feature_matrix(manifest, suppress_marks=True)
        np.savez_compressed(rgb_supp_cache, x=rgb1_mat, names=np.array(rgb1_names, dtype=object))

    assert_feature_allowlist(w_names)
    assert_feature_allowlist(rgb0_names)
    assert_feature_allowlist(rgb1_names)

    records: List[Dict[str, object]] = []
    pred_store: Dict[Tuple[str, str, str], np.ndarray] = {}
    importance_log: Dict[str, List[Tuple[str, float]]] = {}

    for protocol in ("primary_plot_grouped", "year_generalization"):
        tr_base, va_base, te_base = _prepare_protocol_masks(manifest, protocol)

        # Fit metadata strictly on training split of this protocol
        meta_enc = MetadataEncoder.fit(manifest[tr_base])
        assert_feature_allowlist(meta_enc.feature_names)
        meta_mat = meta_enc.transform(manifest)
        meta_names = meta_enc.feature_names

        feature_sets: Dict[str, Tuple[np.ndarray, List[str]]] = {
            "E1_weather": (w_mat, w_names),
            "E2_rgb_handcrafted_unsupp": (rgb0_mat, rgb0_names),
            "E2_rgb_handcrafted_supp": (rgb1_mat, rgb1_names),
            "E3_metadata": (meta_mat, meta_names),
            "E4_tab_weather_rgb_supp": (
                np.concatenate([w_mat, rgb1_mat], axis=1),
                w_names + rgb1_names,
            ),
            "E4_tab_weather_rgb_supp_meta": (
                np.concatenate([w_mat, rgb1_mat, meta_mat], axis=1),
                w_names + rgb1_names + meta_names,
            ),
        }

        for horizon in HORIZONS:
            print(f"[Tabular] Running {protocol} / {horizon} ...", flush=True)
            y_ser = manifest[f"label_{horizon}"]
            valid_y = y_ser.notna().to_numpy()
            y_all = y_ser.fillna(-1).to_numpy(dtype=int)

            m_tr = tr_base & valid_y
            m_va = va_base & valid_y
            m_te = te_base & valid_y

            y_tr, y_va, y_te = y_all[m_tr], y_all[m_va], y_all[m_te]
            te_manifest = manifest[m_te].reset_index(drop=True)
            va_manifest = manifest[m_va].reset_index(drop=True)

            # Compute constant/majority prevalence baseline for sanity check
            pos_rate_tr = float(y_tr.mean())
            p_const = np.full(len(y_te), pos_rate_tr, dtype=np.float64)
            const_m = compute_binary_metrics(y_te, p_const, threshold=0.5)
            records.append({
                "protocol": protocol,
                "horizon": horizon,
                "experiment": "E0_prevalence_dummy",
                "model": "dummy_rate",
                "stratum": "S0",
                "split": "test",
                **const_m,
                "val_pr_auc": float(y_va.mean()),
                "best_params": "{}",
            })

            for exp_name, (x_full, feat_names) in feature_sets.items():
                for model_family in ("logreg", "rf", "lgbm"):
                    res = fit_tabular_model(
                        model_family=model_family,
                        x_tr=x_full[m_tr],
                        y_tr=y_tr,
                        x_va=x_full[m_va],
                        y_va=y_va,
                        x_te=x_full[m_te],
                        feature_names=feat_names,
                        seed=42,
                    )
                    th = select_validation_threshold(y_va, res.p_val)
                    pred_store[(protocol, horizon, f"{exp_name}__{model_family}")] = res.p_test
                    importance_log[f"{protocol}__{horizon}__{exp_name}__{model_family}"] = res.feature_importance

                    # Evaluate validation S0 + test all strata
                    va_m = compute_binary_metrics(
                        y_va,
                        res.p_val,
                        threshold=th,
                        days_until_lesion=pd.to_numeric(va_manifest["days_until_first_lesion"], errors="coerce").to_numpy(),
                    )
                    records.append({
                        "protocol": protocol,
                        "horizon": horizon,
                        "experiment": exp_name,
                        "model": model_family,
                        "stratum": "S0",
                        "split": "validation",
                        **va_m,
                        "val_pr_auc": res.val_pr_auc,
                        "best_params": json.dumps(res.best_params),
                    })

                    strata_res = evaluate_all_strata(te_manifest, y_te, res.p_test, threshold=th)
                    for stratum_name, metrics in strata_res.items():
                        records.append({
                            "protocol": protocol,
                            "horizon": horizon,
                            "experiment": exp_name,
                            "model": model_family,
                            "stratum": stratum_name,
                            "split": "test",
                            **metrics,
                            "val_pr_auc": res.val_pr_auc,
                            "best_params": json.dumps(res.best_params),
                        })

            # Paired statistical comparison: E1_weather lgbm vs E3_metadata lgbm & E4 fused vs E1 weather
            te_clusters = te_manifest["plot_UID"].to_numpy()
            pairs = [
                ("E1_weather__lgbm", "E3_metadata__lgbm"),
                ("E4_tab_weather_rgb_supp_meta__lgbm", "E1_weather__lgbm"),
                ("E2_rgb_handcrafted_supp__lgbm", "E2_rgb_handcrafted_unsupp__lgbm"),
            ]
            for a_k, b_k in pairs:
                pa = pred_store[(protocol, horizon, a_k)]
                pb = pred_store[(protocol, horizon, b_k)]
                tst = paired_cluster_bootstrap_test(y_te, pa, pb, clusters=te_clusters, n_boot=800, seed=42)
                records.append({
                    "protocol": protocol,
                    "horizon": horizon,
                    "experiment": f"COMPARE_{a_k}_vs_{b_k}",
                    "model": "paired_cluster_bootstrap",
                    "stratum": "S0",
                    "split": "test_comparison",
                    **tst,
                })

    out_df = pd.DataFrame(records)
    out_csv = PHASE4_RESULTS_DIR / "tabular_baselines_summary.csv"
    out_df.to_csv(out_csv, index=False)
    (PHASE4_RESULTS_DIR / "tabular_feature_importances.json").write_text(
        json.dumps(importance_log, indent=2), encoding="utf-8"
    )
    elapsed = time.perf_counter() - t_start
    print(f"Saved {out_csv} ({len(out_df)} rows) in {elapsed:.1f}s")


if __name__ == "__main__":
    run_all_tabular_baselines()
