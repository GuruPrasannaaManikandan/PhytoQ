"""Generate diagnostic training/validation learning curves from persisted model histories."""

from __future__ import annotations

from pathlib import Path
from typing import List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.data.config import PROJECT_ROOT


def plot_persisted_training_histories(base: Path = PROJECT_ROOT) -> Path:
    fig_dir = base / "docs/audit/figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    out_png = fig_dir / "training_histories_overview.png"

    fig, axes = plt.subplots(2, 2, figsize=(13, 8.5), dpi=150)

    # Panel A: Phase 4 6d / 6q / 4q-noreup Ablation Curves (H3 & H5)
    ax = axes[0, 0]
    p_abl = base / "runs/phase4/ablations/phase4_ablation_histories.csv"
    if p_abl.exists():
        df_a = pd.read_csv(p_abl)
        for (hor, exp), g in df_a.groupby(["horizon", "experiment"]):
            if hor == "H3":
                ax.plot(g["epoch"], g["va_pr_auc"], marker="o", ms=3, label=f"{exp}")
        ax.set_title("Track A H3 Ablation Val PR-AUC Curves")
        ax.set_xlabel("Epoch")
        ax.set_ylabel("Validation PR-AUC")
        ax.legend(fontsize=7.5)
        ax.grid(alpha=0.3)

    # Panel B: Track B AgriDataValue Training Loss & Val PR-AUC (Downy Mildew H3d)
    ax = axes[0, 1]
    p_tb = base / "runs/track_b/track_b_training_histories.csv"
    if p_tb.exists():
        df_b = pd.read_csv(p_tb)
        sub = df_b[(df_b["dataset"] == "AgriDataValue") & (df_b["target"] == "down_mildew") & (df_b["horizon_d"] == 3) & (df_b["seed"] == 42)]
        for m, g in sub.groupby("model"):
            ax.plot(g["epoch"], g["va_pr_auc"], marker="s", ms=3, label=m)
        ax.set_title("Track B AgriDataValue (Downy H3d) Val PR-AUC")
        ax.set_xlabel("Epoch")
        ax.set_ylabel("Validation PR-AUC")
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)

    # Panel C: Phase 5 External Zenodo Wheat Stripe Rust (Fold 1, s42)
    ax = axes[1, 0]
    p_zen = base / "runs/phase5/external_zenodo/zenodo_training_histories.csv"
    if p_zen.exists():
        df_z = pd.read_csv(p_zen)
        sub = df_z[(df_z["fold"] == 1) & (df_z["seed"] == 42)]
        for m, g in sub.groupby("model"):
            ax.plot(g["epoch"], g["tr_loss"], linestyle="--", label=f"{m} train_loss")
            ax.plot(g["epoch"], g["va_loss"], marker=".", label=f"{m} val_loss")
        ax.set_title("Phase 5 Zenodo Fold-1 Loss Curves (s42)")
        ax.set_xlabel("Epoch")
        ax.set_ylabel("BCE Loss")
        ax.legend(fontsize=7.5)
        ax.grid(alpha=0.3)

    # Panel D: Phase 5 QML Critical Ablations H3 (E5 vs E6 variants)
    ax = axes[1, 1]
    p_qml = base / "runs/phase5/qml_ablations/qml_ablation_histories.csv"
    if p_qml.exists():
        df_q = pd.read_csv(p_qml)
        sub = df_q[(df_q["horizon"] == "H3") & (df_q["seed"] == 42)]
        for cfg in ("E5_cattn_4d", "E6_qattn_4q_L2_ring_reup", "E6_qattn_4q_noent", "E5_wide_cattn_32d"):
            g = sub[sub["config"] == cfg]
            if len(g) > 0:
                ax.plot(g["epoch"], g["va_pr_auc"], marker="^", ms=3, label=cfg)
        ax.set_title("Phase 5 QML Critical Ablation Curves (H3, s42)")
        ax.set_xlabel("Epoch")
        ax.set_ylabel("Validation PR-AUC")
        ax.legend(fontsize=7.5)
        ax.grid(alpha=0.3)
    else:
        p_rob = base / "runs/phase5/robustness/robustness_training_histories.csv"
        if p_rob.exists():
            df_r = pd.read_csv(p_rob)
            sub = df_r[(df_r["horizon"] == "H3") & (df_r["seed"] == 42) & (df_r["p5_id"] == "P5-GEN-02")]
            for v, g in sub.groupby("variant"):
                ax.plot(g["epoch"], g["va_pr_auc"], marker="^", ms=3, label=v)
            ax.set_title("Phase 5 Weather Window Curves (H3, s42)")
            ax.set_xlabel("Epoch")
            ax.set_ylabel("Validation PR-AUC")
            ax.legend(fontsize=7.5)
            ax.grid(alpha=0.3)

    plt.tight_layout()
    fig.savefig(out_png, dpi=150)
    plt.close(fig)
    print(f"Saved training curves overview to {out_png}")
    return out_png


if __name__ == "__main__":
    plot_persisted_training_histories()
