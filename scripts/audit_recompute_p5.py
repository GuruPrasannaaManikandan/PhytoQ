"""Independent recomputation of Phase 5 predictions, multiple-comparison corrections, and interpretability stats."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score


def holm_bonferroni(pvals: np.ndarray) -> np.ndarray:
    m = len(pvals)
    order = np.argsort(pvals)
    adj = np.empty(m, dtype=float)
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = (m - rank) * pvals[idx]
        running_max = max(running_max, val)
        adj[idx] = min(1.0, running_max)
    return adj


def bh_fdr(pvals: np.ndarray) -> np.ndarray:
    m = len(pvals)
    order = np.argsort(pvals)
    adj = np.empty(m, dtype=float)
    running_min = 1.0
    for rank in range(m - 1, -1, -1):
        idx = order[rank]
        val = (m / (rank + 1)) * pvals[idx]
        running_min = min(running_min, val)
        adj[idx] = min(1.0, running_min)
    return adj


def main() -> None:
    print("=== 1. STRICT COHORT_B OOF CHECK ===")
    scv = pd.read_csv("data/processed/phase5/predictions/strict_cv_oof_predictions.csv")
    print("strict_cv cols:", scv.columns.tolist(), "shape:", scv.shape)
    cb_h3 = scv[(scv["cohort"] == "Cohort_B") & (scv["horizon"] == "H3")]
    for mod, g in cb_h3.groupby("model"):
        y = g["y_true"].to_numpy()
        p = g["p_pred"].to_numpy()
        print(f"  Cohort_B H3 {mod}: n={len(y)}, n_pos={int(y.sum())}, prev={y.mean():.4f}, PR-AUC={average_precision_score(y,p):.6f}, ROC-AUC={roc_auc_score(y,p):.6f}, Brier={brier_score_loss(y,p):.6f}")

    print("\n=== 2. ZENODO EXTERNAL OOF CHECK ===")
    zen = pd.read_csv("data/processed/phase5/predictions/zenodo_oof_predictions.csv")
    print("zenodo cols:", zen.columns.tolist(), "shape:", zen.shape)
    for mod, g in zen.groupby("model"):
        y = g["y_true"].to_numpy()
        p = g["p_pred"].to_numpy()
        print(f"  Zenodo {mod}: n={len(y)}, n_pos={int(y.sum())}, prev={y.mean():.4f}, PR-AUC={average_precision_score(y,p):.6f}, ROC-AUC={roc_auc_score(y,p):.6f}")

    print("\n=== 3. QML PAIRED COMPARISONS + MULTIPLE COMPARISON CORRECTION ===")
    qml = pd.read_csv("runs/final_phase16/quantum_classical/qml_paired_comparisons.csv")
    qml["pr_p_holm"] = holm_bonferroni(qml["pr_p_value"].to_numpy())
    qml["pr_p_bh_fdr"] = bh_fdr(qml["pr_p_value"].to_numpy())
    qml["roc_p_holm"] = holm_bonferroni(qml["roc_p_value"].to_numpy())
    qml["roc_p_bh_fdr"] = bh_fdr(qml["roc_p_value"].to_numpy())
    print(qml[["horizon", "model_A", "model_B", "delta_pr_auc", "pr_p_value", "pr_p_holm", "pr_p_bh_fdr", "roc_p_value", "roc_p_holm"]].to_string(index=False))

    print("\n=== 4. INTERPRETABILITY STATS CHECK ===")
    gc = pd.read_csv("data/processed/phase5/results/p5_int01_gradcam_cohort_stats.csv")
    print("Grad-CAM stats:\n", gc.to_string(index=False))
    att = pd.read_csv("data/processed/phase5/results/p5_int01_attention_diagnostics.csv")
    print("Attention diagnostics:\n", att.to_string(index=False))

    print("\n=== 5. RUNTIME LOG CHECK ===")
    dq_s0 = pd.read_csv("runs/final_phase16/deep_learning/deep_quantum_primary_s0_test.csv")
    print(dq_s0[dq_s0["experiment"].isin(["E5_matched_cattn_4d", "E6_quantum_attn_4q", "E5_matched_cattn_6d", "E6_quantum_attn_6q"])][["horizon", "experiment", "seed", "n_params", "train_secs", "inf_ms_per_sample", "pr_auc", "roc_auc"]].to_string(index=False))


if __name__ == "__main__":
    main()
