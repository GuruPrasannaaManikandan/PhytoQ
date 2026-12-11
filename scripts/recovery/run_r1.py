"""Run recovery work package R1. Outputs: runs/recovery_v1/ (new files only)."""

import json
import platform
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score  # noqa: E402

from src.evaluation.metrics import paired_cluster_bootstrap_test  # noqa: E402
from src.recovery import r1  # noqa: E402

OUT = ROOT / "runs/recovery_v1"
OUT.mkdir(parents=True, exist_ok=True)
META = ROOT / "data/processed/metadata"


def env_record():
    import sklearn
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    rec = {"git_sha": sha, "python": sys.version, "platform": platform.platform(), "numpy": np.__version__,
           "pandas": pd.__version__, "sklearn": sklearn.__version__, "seed": r1.SEED, "n_boot": r1.N_BOOT}
    (OUT / "recovery_v1_environment.json").write_text(json.dumps(rec, indent=2))


def main():
    env_record()
    samples = pd.read_csv(ROOT / "data/processed/phase4/phase4_sample_manifest.csv")
    obs = pd.read_csv(META / "eth_739194_leaf_observations_normalized.csv")

    # ---- R1.1 label rebuild + threshold sensitivity
    rebuilt = {t: r1.rebuild_labels(samples, obs, t) for t in r1.THRESHOLDS}
    check = []
    base = rebuilt["lesion_ge1"]
    for k in r1.HORIZONS:
        a = samples[f"label_H{k}"].to_numpy(dtype=float)
        b = base[f"label_H{k}"].to_numpy(dtype=float)
        same = (np.isnan(a) & np.isnan(b)) | (a == b)
        check.append({"horizon": f"H{k}", "n": len(a), "n_mismatch": int((~same).sum())})
    pd.DataFrame(check).to_csv(OUT / "recovery_v1_label_rebuild_check.csv", index=False)

    dist = []
    for t, df in rebuilt.items():
        for k in r1.HORIZONS:
            v = df[f"label_H{k}"]
            dist.append({"threshold": t, "horizon": f"H{k}", "pos": int((v == 1).sum()), "neg": int((v == 0).sum()),
                         "censored": int(v.isna().sum()), "event_at_or_before_t0": int(df["event_before_or_at_t0"].sum())})
    pd.DataFrame(dist).to_csv(OUT / "recovery_v1_threshold_label_distribution.csv", index=False)

    # ---- R1.2/R1.3 confound baselines
    feats = ["B0_base_rate"] + list(r1.FEATURE_SETS)
    rows, preds_store, cmp_rows = [], {}, []
    for t, lab in rebuilt.items():
        df = samples.drop(columns=[f"label_H{k}" for k in r1.HORIZONS]).merge(
            lab[["sample_id"] + [f"label_H{k}" for k in r1.HORIZONS]], on="sample_id")
        df = df[~lab.set_index("sample_id").loc[df["sample_id"], "event_before_or_at_t0"].to_numpy()]
        for k in r1.HORIZONS:
            y_col = f"label_H{k}"
            d = df[df[y_col].notna()].reset_index(drop=True)
            for proto in ("plot_split", "loyo", "grouped_cv"):
                oof = {f: np.full(len(d), np.nan) for f in feats}
                fold_rows = []
                for fname, tr, te in r1.splits(d, y_col, proto):
                    for f in feats:
                        p = r1.fit_predict(f, d.loc[tr], d.loc[te], y_col)
                        if proto == "grouped_cv":
                            # repeated CV: keep per-fold scores, pooled OOF only for rep 0
                            yt = d.loc[te, y_col].astype(int).to_numpy()
                            if len(np.unique(yt)) == 2:
                                from sklearn.metrics import average_precision_score
                                fold_rows.append({"feat": f, "fold": fname, "pr_auc": average_precision_score(yt, p),
                                                  "roc_auc": roc_auc_score(yt, p), "base_rate": yt.mean()})
                            if fname.startswith("r0"):
                                oof[f][te] = p
                        elif proto == "loyo":
                            yt = d.loc[te, y_col].astype(int).to_numpy()
                            g = d.loc[te, "plot_UID"].to_numpy()
                            rows.append({"threshold": t, "horizon": f"H{k}", "protocol": f"loyo_{fname}", "model": f,
                                         **r1.score(yt, p, g)})
                        else:
                            oof[f][te] = p
                if proto == "grouped_cv":
                    fr = pd.DataFrame(fold_rows)
                    for f, s in fr.groupby("feat"):
                        rows.append({"threshold": t, "horizon": f"H{k}", "protocol": "grouped_cv_5x5", "model": f,
                                     "n_folds": len(s), "pr_auc": s.pr_auc.mean(), "pr_sd": s.pr_auc.std(),
                                     "roc_auc": s.roc_auc.mean(), "roc_sd": s.roc_auc.std(), "base_rate": s.base_rate.mean()})
                    continue
                if proto == "plot_split":
                    m = ~np.isnan(oof["B0_base_rate"])
                    yt = d.loc[m, y_col].astype(int).to_numpy()
                    g = d.loc[m, "plot_UID"].to_numpy()
                    for f in feats:
                        rows.append({"threshold": t, "horizon": f"H{k}", "protocol": "plot_split", "model": f,
                                     **r1.score(yt, oof[f][m], g)})
                    preds_store[(t, k)] = (yt, g, {f: oof[f][m] for f in feats})
                    for a, b in [("B3_date_design_obsidx", "B2_date_design"), ("B2_date_design", "B1_date"),
                                 ("B2F_date_design_foreground", "B2_date_design"), ("B1_date", "B0_base_rate")]:
                        res = paired_cluster_bootstrap_test(yt, oof[a][m], oof[b][m], clusters=g,
                                                            n_boot=r1.N_BOOT, seed=r1.SEED)
                        cmp_rows.append({"threshold": t, "horizon": f"H{k}", "A": a, "B": b, **res})

    res = pd.DataFrame(rows)
    res.to_csv(OUT / "recovery_v1_confound_baselines.csv", index=False)
    cmp = pd.DataFrame(cmp_rows)
    cmp["pr_p_holm"] = np.nan
    for t, idx in cmp.groupby("threshold").groups.items():
        cmp.loc[idx, "pr_p_holm"] = r1.holm(cmp.loc[idx, "pr_p_value"].tolist())
    cmp.to_csv(OUT / "recovery_v1_confound_paired_comparisons.csv", index=False)

    # save plot-split predictions for recomputation
    pr = []
    for (t, k), (yt, g, ps) in preds_store.items():
        d = pd.DataFrame({"threshold": t, "horizon": f"H{k}", "y": yt, "plot_UID": g, **ps})
        pr.append(d)
    pd.concat(pr).to_csv(OUT / "recovery_v1_plot_split_predictions.csv", index=False)

    # ---- R1.4 discrete-time hazard
    meta = samples.groupby("leaf_UID")[["trt", "genotype_name", "split"]].first().reset_index()
    iv = r1.build_intervals(obs, set(samples["leaf_UID"]), meta)
    tr, te = iv[iv.split.isin(["train", "validation"])], iv[iv.split == "test"]
    hz = []
    for name, num, cat in [("H0_gap_only", ["log_gap"], []),
                           ("H1_gap_date", ["log_gap", "day_of_year"], ["year"]),
                           ("H2_gap_date_design", ["log_gap", "day_of_year"], ["year", "trt", "genotype_name"])]:
        m = r1.make_model({"num": num, "cat": cat})
        m.fit(tr[num + cat], tr["event"])
        p = m.predict_proba(te[num + cat])[:, 1]
        hz.append({"model": name, "n_intervals_test": len(te), "events_test": int(te.event.sum()),
                   "roc_auc": roc_auc_score(te.event, p), "brier": brier_score_loss(te.event, p),
                   "log_loss": log_loss(te.event, p)})
    pd.DataFrame(hz).to_csv(OUT / "recovery_v1_hazard_models.csv", index=False)
    print("done")


if __name__ == "__main__":
    main()
