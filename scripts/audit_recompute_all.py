"""Independent metric recomputation and provenance audit for PhytoQ."""

from __future__ import annotations

import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def compute_ece(y_true: np.ndarray, p_pred: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for lo, hi in zip(bins[:-1], bins[1:]):
        if hi == 1.0:
            mask = (p_pred >= lo) & (p_pred <= hi)
        else:
            mask = (p_pred >= lo) & (p_pred < hi)
        if mask.any():
            ece += (mask.sum() / n) * abs(y_true[mask].mean() - p_pred[mask].mean())
    return float(ece)


def main() -> None:
    dq = pd.read_csv("data/processed/phase4/predictions/phase4_deep_quantum_predictions.csv")
    ab = pd.read_csv("data/processed/phase4/predictions/phase4_ablation_predictions.csv")
    tb = pd.read_csv("data/processed/phase4/predictions/phase4_tabular_predictions.csv")
    manifest = pd.read_csv("data/processed/phase4/phase4_sample_manifest.csv")
    p16 = pd.read_csv("docs/phase16/FINAL_RESULTS_TABLES.csv")

    print("=== 1. H7 E2_rgb_resnet_seq4 DEEP DIVE ===")
    sub = dq[
        (dq["protocol"] == "primary_plot_grouped")
        & (dq["horizon"] == "H7")
        & (dq["experiment"] == "E2_rgb_resnet_seq4")
        & (dq["split"] == "test")
    ]
    y = sub["y_true"].to_numpy()
    p = sub["p_pred"].to_numpy()
    yhat = sub["pred_label"].to_numpy()
    m_sub = manifest.set_index("sample_id").loc[sub["sample_id"]]
    leaf_col = [c for c in manifest.columns if "leaf" in c.lower()][0]
    print(f"n={len(y)}, n_pos={int(y.sum())}, n_neg={int((1-y).sum())}, prev={y.mean():.6f}")
    print(f"unique plots={sub['plot_UID'].nunique()}, unique {leaf_col}={m_sub[leaf_col].nunique()}")
    if "mask85_px" in m_sub.columns:
        print(f"test samples with prior mask85_px > 0: {(m_sub['mask85_px'] > 0).sum()}/{len(m_sub)}")
    print(
        f"nan={np.isnan(p).sum()}, inf={np.isinf(p).sum()}, "
        f"p_min={p.min():.4f}, p_max={p.max():.4f}, p_mean={p.mean():.4f}, p_std={p.std():.4f}"
    )
    print(
        f"PR-AUC={average_precision_score(y,p):.6f}, ROC-AUC={roc_auc_score(y,p):.6f}, "
        f"Brier={brier_score_loss(y,p):.6f}, ECE={compute_ece(y,p):.6f}, "
        f"Acc={accuracy_score(y,yhat):.4f}, Prec={precision_score(y,yhat):.4f}, "
        f"Rec={recall_score(y,yhat):.4f}, F1={f1_score(y,yhat):.4f}"
    )

    print("\n=== 2. PHASE 16 FINAL_RESULTS_TABLES PARITY CHECK ===")
    combined_dq = pd.concat([dq, ab], ignore_index=True)
    rows = []
    for _, row in p16.iterrows():
        proto = row["protocol"]
        hor = row["horizon"]
        exp = row["experiment"]
        g = combined_dq[
            (combined_dq["protocol"] == proto)
            & (combined_dq["horizon"] == hor)
            & (combined_dq["experiment"] == exp)
            & (combined_dq["split"] == "test")
        ]
        if len(g) == 0:
            rows.append((proto, hor, exp, row["pr_auc"], np.nan, np.nan, 0, 0, "NO_RAW_PRED_IN_DQ"))
            continue
        # Average across seeds if multiple seeds exist
        pr_list, roc_list, f1_list, brier_list, ece_list = [], [], [], [], []
        n_s, n_p = 0, 0
        for s, sg in g.groupby("seed"):
            yy = sg["y_true"].to_numpy()
            pp = sg["p_pred"].to_numpy()
            yh = sg["pred_label"].to_numpy()
            n_s = len(yy)
            n_p = int(yy.sum())
            pr_list.append(average_precision_score(yy, pp))
            roc_list.append(roc_auc_score(yy, pp))
            f1_list.append(f1_score(yy, yh))
            brier_list.append(brier_score_loss(yy, pp))
            ece_list.append(compute_ece(yy, pp))
        pr_m = float(np.mean(pr_list))
        diff = abs(pr_m - float(row["pr_auc"]))
        rows.append((proto, hor, exp, float(row["pr_auc"]), pr_m, diff, n_s, n_p, f"MATCH(seeds={g['seed'].nunique()})"))

    res_df = pd.DataFrame(
        rows,
        columns=["protocol", "horizon", "experiment", "reported_pr", "recomputed_pr", "abs_diff", "n", "n_pos", "status"],
    )
    print(res_df.to_string(index=False))
    print("\nMax abs_diff where matched:", res_df["abs_diff"].max())

    print("\n=== 3. KEY TABULAR BASELINES CHECK ===")
    for hor, exp, mod in [
        ("H3", "E2_rgb_handcrafted_supp", "logreg"),
        ("H3", "E1_weather", "rf"),
        ("H5", "E2_rgb_handcrafted_supp", "logreg"),
        ("H7", "E2_rgb_handcrafted_supp", "logreg"),
    ]:
        tg = tb[
            (tb["protocol"] == "primary_plot_grouped")
            & (tb["horizon"] == hor)
            & (tb["experiment"] == exp)
            & (tb["model"] == mod)
            & (tb["split"] == "test")
        ]
        yy = tg["y_true"].to_numpy()
        pp = tg["p_pred"].to_numpy()
        yh = tg["pred_label"].to_numpy()
        print(
            f"{hor} {exp} {mod}: n={len(yy)}, n_pos={int(yy.sum())}, prev={yy.mean():.4f}, "
            f"PR-AUC={average_precision_score(yy,pp):.6f}, ROC-AUC={roc_auc_score(yy,pp):.6f}, "
            f"F1={f1_score(yy,yh):.4f}, ECE={compute_ece(yy,pp):.4f}, Brier={brier_score_loss(yy,pp):.4f}"
        )


if __name__ == "__main__":
    main()
