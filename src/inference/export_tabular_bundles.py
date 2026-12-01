"""Train, serialize, and verify all Track A classical tabular model bundles (.joblib + .bundle.json)
without modifying immutable Phase 4 summary CSVs.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from src.data.config import HORIZONS, PHASE4_RESULTS_DIR, PROJECT_ROOT
from src.data.metadata_features import MetadataEncoder
from src.evaluation.metrics import compute_binary_metrics, select_validation_threshold
from src.inference.checkpoint_bundle import load_sklearn_bundle, save_sklearn_bundle
from src.models.classical_tabular import fit_tabular_model
from src.training.run_tabular_baselines import _prepare_protocol_masks
from src.validation.integrity import assert_feature_allowlist


def export_tabular_bundles(base: Path = PROJECT_ROOT) -> Dict[str, object]:
    cache_dir = PHASE4_RESULTS_DIR / "feature_cache"
    manifest = pd.read_csv(
        base / "data/processed/phase4/phase4_sample_manifest.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    ref_df = pd.read_csv(PHASE4_RESULTS_DIR / "tabular_baselines_summary.csv")

    wz = np.load(cache_dir / "weather_summary_14d.npz", allow_pickle=True)
    w_mat, w_names = wz["x"], wz["names"].tolist()
    rz0 = np.load(cache_dir / "rgb_handcrafted_unsupp.npz", allow_pickle=True)
    rgb0_mat, rgb0_names = rz0["x"], rz0["names"].tolist()
    rz1 = np.load(cache_dir / "rgb_handcrafted_supp.npz", allow_pickle=True)
    rgb1_mat, rgb1_names = rz1["x"], rz1["names"].tolist()

    tab_dir = base / "runs/phase4/tabular"
    tab_dir.mkdir(parents=True, exist_ok=True)
    pred_dir = base / "data/processed/phase4/predictions"
    pred_dir.mkdir(parents=True, exist_ok=True)

    pred_dfs: List[pd.DataFrame] = []
    max_pr_diff = 0.0
    max_roc_diff = 0.0
    exported = 0

    for protocol in ("primary_plot_grouped", "year_generalization"):
        tr_base, va_base, te_base = _prepare_protocol_masks(manifest, protocol)
        meta_enc = MetadataEncoder.fit(manifest[tr_base])
        assert_feature_allowlist(meta_enc.feature_names)
        meta_mat = meta_enc.transform(manifest)
        meta_names = meta_enc.feature_names

        feature_sets: Dict[str, Tuple[np.ndarray, List[str], bool]] = {
            "E1_weather": (w_mat, w_names, False),
            "E2_rgb_handcrafted_unsupp": (rgb0_mat, rgb0_names, False),
            "E2_rgb_handcrafted_supp": (rgb1_mat, rgb1_names, False),
            "E3_metadata": (meta_mat, meta_names, True),
            "E4_tab_weather_rgb_supp": (np.concatenate([w_mat, rgb1_mat], axis=1), w_names + rgb1_names, False),
            "E4_tab_weather_rgb_supp_meta": (
                np.concatenate([w_mat, rgb1_mat, meta_mat], axis=1),
                w_names + rgb1_names + meta_names,
                True,
            ),
        }

        for horizon in HORIZONS:
            y_ser = manifest[f"label_{horizon}"]
            valid_y = y_ser.notna().to_numpy()
            y_all = y_ser.fillna(-1).to_numpy(dtype=int)
            m_tr, m_va, m_te = tr_base & valid_y, va_base & valid_y, te_base & valid_y
            y_tr, y_va, y_te = y_all[m_tr], y_all[m_va], y_all[m_te]

            for exp_name, (x_full, feat_names, uses_meta) in feature_sets.items():
                for mf in ("logreg", "rf", "lgbm"):
                    res = fit_tabular_model(
                        model_family=mf,
                        x_tr=x_full[m_tr], y_tr=y_tr,
                        x_va=x_full[m_va], y_va=y_va,
                        x_te=x_full[m_te],
                        feature_names=feat_names, seed=42,
                    )
                    th = select_validation_threshold(y_va, res.p_val)
                    te_m = compute_binary_metrics(y_te, res.p_test, threshold=th)
                    va_m = compute_binary_metrics(y_va, res.p_val, threshold=th)

                    stem = f"{protocol}_{horizon}_{exp_name}__{mf}_s42"
                    model_path = tab_dir / f"{stem}.joblib"
                    bundle_path = tab_dir / f"{stem}.bundle.json"
                    save_sklearn_bundle(
                        bundle_path=bundle_path,
                        model_path=model_path,
                        estimator=res.estimator,
                        model_family=mf,
                        feature_names=feat_names,
                        scaler=res.scaler,
                        metadata_encoder=meta_enc if uses_meta else None,
                        val_threshold=th,
                        best_params=res.best_params,
                        extra_meta={"track": "track_a_tabular", "protocol": protocol, "horizon": horizon, "experiment": exp_name, "seed": 42},
                        eval_metrics={"validation_S0": va_m, "test_S0": te_m},
                        base=base,
                    )

                    # Round-trip load check on every bundle
                    loaded = load_sklearn_bundle(bundle_path, base=base)
                    x_te_s = loaded["scaler"].transform(x_full[m_te])
                    p_te_reload = loaded["estimator"].predict_proba(x_te_s)[:, 1]
                    assert np.allclose(p_te_reload, res.p_test, atol=1e-6)

                    ref = ref_df[
                        (ref_df["protocol"] == protocol)
                        & (ref_df["horizon"] == horizon)
                        & (ref_df["experiment"] == exp_name)
                        & (ref_df["model"] == mf)
                        & (ref_df["split"] == "test")
                        & (ref_df["stratum"] == "S0")
                    ]
                    if len(ref) == 1:
                        max_pr_diff = max(max_pr_diff, abs(float(ref.iloc[0]["pr_auc"]) - te_m["pr_auc"]))
                        max_roc_diff = max(max_roc_diff, abs(float(ref.iloc[0]["roc_auc"]) - te_m["roc_auc"]))

                    for sp_name, mask_sp, probs_sp, y_sp in (("validation", m_va, res.p_val, y_va), ("test", m_te, res.p_test, y_te)):
                        pred_dfs.append(pd.DataFrame({
                            "sample_id": manifest.loc[mask_sp, "sample_id"].tolist(),
                            "plot_UID": manifest.loc[mask_sp, "plot_UID"].tolist(),
                            "protocol": protocol,
                            "horizon": horizon,
                            "experiment": exp_name,
                            "model": mf,
                            "split": sp_name,
                            "y_true": y_sp,
                            "p_pred": probs_sp,
                            "val_threshold": th,
                            "pred_label": (probs_sp >= th).astype(int),
                        }))
                    exported += 1

    all_preds = pd.concat(pred_dfs, ignore_index=True)
    pred_csv = pred_dir / "phase4_tabular_predictions.csv"
    all_preds.to_csv(pred_csv, index=False)

    summary = {
        "tabular_bundles_exported": exported,
        "predictions_rows": len(all_preds),
        "max_pr_auc_delta_vs_summary": round(max_pr_diff, 8),
        "max_roc_auc_delta_vs_summary": round(max_roc_diff, 8),
    }
    (tab_dir / "tabular_bundle_verification.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    assert max_pr_diff < 1e-5 and max_roc_diff < 1e-5
    return summary


if __name__ == "__main__":
    export_tabular_bundles()
