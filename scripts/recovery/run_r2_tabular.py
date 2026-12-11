"""R2.1/R2.2: does the leaf image (or weather) add information beyond date + design?

Rebuilds handcrafted RGB and weather summary features with the historical functions, caches them under
runs/recovery_v1/feature_cache/ (historical caches are never written), then fits validation-tuned logistic
regression (the historical fit_tabular_model, logreg family only) under three protocols and runs paired
plot-cluster bootstrap tests (B=2000, Holm).
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from sklearn.metrics import average_precision_score, roc_auc_score  # noqa: E402
from sklearn.model_selection import StratifiedGroupKFold  # noqa: E402

from src.data.metadata_features import MetadataEncoder  # noqa: E402
from src.data.weather_loader import build_weather_summary_table  # noqa: E402
from src.evaluation.metrics import paired_cluster_bootstrap_test  # noqa: E402
from src.models.classical_tabular import fit_tabular_model  # noqa: E402
from src.recovery.r1 import N_BOOT, SEED, holm, score  # noqa: E402
from src.training.run_tabular_baselines import _compute_rgb_feature_matrix  # noqa: E402

OUT = ROOT / "runs/recovery_v1"
CACHE = OUT / "feature_cache"
CACHE.mkdir(parents=True, exist_ok=True)


def cached(name, fn):
    p = CACHE / f"{name}.npz"
    if p.exists():
        z = np.load(p, allow_pickle=True)
        return z["x"], z["names"].tolist()
    x, n = fn()
    np.savez_compressed(p, x=x, names=np.array(n, dtype=object))
    return x, n


def date_design(m: pd.DataFrame):
    t0 = pd.to_datetime(m["t0"])
    doy = t0.dt.day_of_year.to_numpy(float)
    hod = (t0.dt.hour + t0.dt.minute / 60).to_numpy(float)
    date = np.c_[np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), doy,
                 np.sin(2 * np.pi * hod / 24), np.cos(2 * np.pi * hod / 24), (m["year"] == 2024).astype(float)]
    design = pd.get_dummies(m[["trt", "genotype_name"]].astype(str)).to_numpy(float)
    return date, design


def inner_val(train_idx, m, rng):
    plots = np.array(sorted(m.loc[train_idx, "plot_UID"].unique()))
    va = set(rng.permutation(plots)[: max(4, int(round(0.15 * len(plots))))])
    is_va = m.loc[train_idx, "plot_UID"].isin(va).to_numpy()
    return train_idx[~is_va], train_idx[is_va]


def main():
    m = pd.read_csv(ROOT / "data/processed/phase4/phase4_sample_manifest.csv")
    rgb, rgb_n = cached("rgb_handcrafted_supp", lambda: _compute_rgb_feature_matrix(m, suppress_marks=True))
    wx, wx_n = cached("weather_summary_14d", lambda: build_weather_summary_table(m["weather_14d_path"].tolist(), base=ROOT, expected_rows=336))
    date, design = date_design(m)

    hist_enc = MetadataEncoder.fit(m[m.split == "train"])
    feats = {
        "B1_date": date,
        "B2_date_design": np.c_[date, design],
        "E3_hist_metadata": hist_enc.transform(m),  # reproduction check only
        "W_weather": wx,
        "R_rgb": rgb,
        "M2_B2_rgb": np.c_[date, design, rgb],
        "M3_B2_weather": np.c_[date, design, wx],
        "M4_B2_rgb_weather": np.c_[date, design, rgb, wx],
    }
    pairs = [("M2_B2_rgb", "B2_date_design"), ("M3_B2_weather", "B2_date_design"),
             ("M4_B2_rgb_weather", "M3_B2_weather"), ("W_weather", "B1_date"), ("R_rgb", "B2_date_design")]

    rows, cmp_rows, fold_rows = [], [], []
    for k in (3, 5, 7):
        y_all = m[f"label_H{k}"]
        ok = y_all.notna().to_numpy()
        d = m[ok].reset_index(drop=True)
        y = y_all[ok].astype(int).to_numpy()
        X = {f: v[ok] for f, v in feats.items()}

        def run(tr, va, te):
            return {f: fit_tabular_model("logreg", X[f][tr], y[tr], X[f][va], y[va], X[f][te], [], seed=42).p_test for f in feats}

        protos = []
        tr = np.where(d.split == "train")[0]; va = np.where(d.split == "validation")[0]; te = np.where(d.split == "test")[0]
        protos.append(("plot_split", tr, va, te))
        rng = np.random.default_rng(SEED)
        for yr in (2023, 2024):
            trv = np.where(d.year != yr)[0]
            a, b = inner_val(trv, d, rng)
            protos.append((f"loyo_test{yr}", a, b, np.where(d.year == yr)[0]))
        for name, tr, va, te in protos:
            P = run(tr, va, te)
            g = d.loc[te, "plot_UID"].to_numpy()
            for f in feats:
                rows.append({"horizon": f"H{k}", "protocol": name, "model": f, **score(y[te], P[f], g)})
            for a, b in pairs:
                cmp_rows.append({"horizon": f"H{k}", "protocol": name, "A": a, "B": b,
                                 **paired_cluster_bootstrap_test(y[te], P[a], P[b], clusters=g, n_boot=N_BOOT, seed=SEED)})
        # repeated grouped CV: per-fold paired deltas
        for rep in range(5):
            cv = StratifiedGroupKFold(5, shuffle=True, random_state=SEED + rep)
            for f_i, (trv, te) in enumerate(cv.split(d, y, d.plot_UID)):
                a, b = inner_val(trv, d, rng)
                P = run(a, b, te)
                if len(np.unique(y[te])) < 2:
                    continue
                for f in feats:
                    fold_rows.append({"horizon": f"H{k}", "rep": rep, "fold": f_i, "model": f,
                                      "pr_auc": average_precision_score(y[te], P[f]), "roc_auc": roc_auc_score(y[te], P[f]),
                                      "base_rate": y[te].mean()})
        print(f"H{k} done", flush=True)

    pd.DataFrame(rows).to_csv(OUT / "recovery_v1_r2_tabular_results.csv", index=False)
    cmp = pd.DataFrame(cmp_rows)
    cmp["pr_p_holm"] = np.nan
    for _, idx in cmp.groupby("protocol").groups.items():
        cmp.loc[idx, "pr_p_holm"] = holm(cmp.loc[idx, "pr_p_value"].tolist())
    cmp.to_csv(OUT / "recovery_v1_r2_paired_comparisons.csv", index=False)
    fr = pd.DataFrame(fold_rows)
    fr.to_csv(OUT / "recovery_v1_r2_grouped_cv_folds.csv", index=False)
    # fold-paired deltas summary (25 folds; folds share training plots, so SD understates uncertainty)
    piv = fr.pivot_table(index=["horizon", "rep", "fold"], columns="model", values="pr_auc")
    summ = []
    for a, b in pairs:
        dlt = (piv[a] - piv[b]).groupby(level=0)
        for h, s in dlt:
            summ.append({"horizon": h, "A": a, "B": b, "mean_delta_pr": s.mean(), "sd": s.std(), "frac_folds_A_better": (s > 0).mean(), "n_folds": len(s)})
    pd.DataFrame(summ).to_csv(OUT / "recovery_v1_r2_grouped_cv_paired_summary.csv", index=False)
    print("done")


if __name__ == "__main__":
    main()
