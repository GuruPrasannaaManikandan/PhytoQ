"""recovery_v2 Stage 4: leakage and temporal-confounding ablations on the full at-risk cohort (461 leaves).

Logistic regression, fixed C=1 (reference models, no tuning). Protocols:
  grouped_cv : 5x5 StratifiedGroupKFold by plot (within-period interpolation)
  loyo_2324  : train 2023 -> test 2024;  loyo_2423 : train 2024 -> test 2023
Inference: plot-cluster bootstrap (B=2000) for LOYO; fold distribution for grouped CV. Holm within protocol x horizon.
"""
from pathlib import Path
import sys, json
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, SplineTransformer, StandardScaler
from src.evaluation.metrics import paired_cluster_bootstrap_test
from src.recovery.r1 import N_BOOT, SEED, holm, score
from src.recovery_v2.weather import weather_summary

OUT = ROOT / "runs/recovery_v2/stage4"; OUT.mkdir(parents=True, exist_ok=True)
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv", parse_dates=["t0"])
cache = OUT / "weather_summary_14d_full_cohort.npz"
if cache.exists():
    z = np.load(cache, allow_pickle=True); W, wn = z["X"], list(z["names"])
else:
    W, wn = weather_summary(S.t0); np.savez(cache, X=W, names=np.array(wn))
WN = [f"w_{n}" for n in wn]
S = pd.concat([S, pd.DataFrame(W, columns=WN)], axis=1)
S["year_doy"] = S.year.astype(str) + "_" + S.doy.astype(str)
S["n_obs_total"] = S.leaf_UID.map(S.groupby("leaf_UID").size())  # deliberate LEAK demo: needs future
S["days_since_entry"] = (S.t0 - S.groupby("leaf_UID").t0.transform("min")).dt.total_seconds() / 86400

SPL = lambda: SplineTransformer(n_knots=5, degree=3)
FS = {  # name: (spline_num, scaled_num, categorical)
    "B0_base_rate": None,
    "D_date": (["doy"], ["hour"], []),
    "DY_date_year": (["doy"], ["hour"], ["year"]),
    "Dflex_dayindicator": ([], ["hour"], ["year_doy"]),
    "T_design": ([], [], ["trt", "genotype_name"]),
    "DT_date_design": (["doy"], ["hour"], ["year", "trt", "genotype_name"]),
    "DT_plus_originidx": (["doy"], ["hour", "origin_index"], ["year", "trt", "genotype_name"]),
    "DT_plus_dayssinceentry": (["doy"], ["hour", "days_since_entry"], ["year", "trt", "genotype_name"]),
    "LEAK_DT_plus_nobstotal": (["doy"], ["hour", "n_obs_total"], ["year", "trt", "genotype_name"]),
    "LEAK_DT_plus_npreobs": (["doy"], ["hour", "n_pre_lesion_obs"], ["year", "trt", "genotype_name"]),
    "W_weather_only": ([], WN, []),
    "WD_weather_date": (["doy"], WN + ["hour"], ["year"]),
    "DTW_date_design_weather": (["doy"], WN + ["hour"], ["year", "trt", "genotype_name"]),
}
CROSS_YEAR_DROP = {"Dflex_dayindicator"}  # year-specific day dummies cannot transfer


def model(spec):
    sp, num, cat = spec; tr = []
    if sp: tr.append(("spl", SPL(), sp))
    if num: tr.append(("num", StandardScaler(), num))
    if cat: tr.append(("cat", OneHotEncoder(handle_unknown="ignore"), cat))
    return Pipeline([("pre", ColumnTransformer(tr)), ("clf", LogisticRegression(C=1.0, max_iter=5000))])


def predict(name, tr, te, y):
    if FS[name] is None: return np.full(len(te), tr[y].mean())
    sp, num, cat = FS[name]; cols = sp + num + cat
    m = model(FS[name]); m.fit(tr[cols], tr[y].astype(int)); return m.predict_proba(te[cols])[:, 1]


def protocols(d, y):
    for rep in range(5):
        cv = StratifiedGroupKFold(5, shuffle=True, random_state=SEED + rep)
        for f, (a, b) in enumerate(cv.split(d, d[y].astype(int), d.plot_UID)):
            yield "grouped_cv", f"r{rep}f{f}", d.iloc[a], d.iloc[b]
    yield "loyo_2324", "fixed", d[d.year == 2023], d[d.year == 2024]
    yield "loyo_2423", "fixed", d[d.year == 2024], d[d.year == 2023]


rows, comps, folds = [], [], []
for k in (3, 5, 7):
    y = f"label_H{k}"
    for subset in ("all", "certain"):
        d = S[S[y].notna()]
        if subset == "certain": d = d[d[f"interval_H{k}"] != "ambiguous"]
        d = d.reset_index(drop=True)
        for prot, fold, tr, te in protocols(d, y):
            preds = {n: predict(n, tr, te, y) for n in FS if not (prot != "grouped_cv" and n in CROSS_YEAR_DROP)}
            yt, g = te[y].to_numpy(int), te.plot_UID.to_numpy()
            if prot == "grouped_cv":
                for n, p in preds.items():
                    folds.append(dict(horizon=k, subset=subset, fold=fold, model=n,
                                      pr_auc=average_precision_score(yt, p), roc_auc=roc_auc_score(yt, p)))
            elif subset == "all" or True:
                for n, p in preds.items():
                    rows.append(dict(protocol=prot, horizon=k, subset=subset, model=n, **score(yt, p, g)))
                ref = preds["DT_date_design"]
                for n, p in preds.items():
                    if n == "DT_date_design": continue
                    t = paired_cluster_bootstrap_test(yt, p, ref, clusters=g, n_boot=N_BOOT, seed=SEED)
                    comps.append(dict(protocol=prot, horizon=k, subset=subset, A=n, B="DT_date_design", **t))
        print("done H", k, subset, flush=True)

R, C, F = pd.DataFrame(rows), pd.DataFrame(comps), pd.DataFrame(folds)
C["pr_p_holm"] = C.groupby(["protocol", "horizon", "subset"]).pr_p_value.transform(lambda p: holm(p.tolist()))
ref = F[F.model == "DT_date_design"].set_index(["horizon", "subset", "fold"]).pr_auc
F["delta_vs_DT"] = F.pr_auc.to_numpy() - ref.reindex(pd.MultiIndex.from_frame(F[["horizon", "subset", "fold"]])).to_numpy()
FS_ = F.groupby(["horizon", "subset", "model"]).agg(pr_mean=("pr_auc", "mean"), pr_sd=("pr_auc", "std"),
        roc_mean=("roc_auc", "mean"), d_vs_DT_mean=("delta_vs_DT", "mean"), d_vs_DT_sd=("delta_vs_DT", "std"),
        frac_better_than_DT=("delta_vs_DT", lambda x: (x > 0).mean())).reset_index()
R.to_csv(OUT / "recovery_v2_stage4_loyo_results.csv", index=False)
C.to_csv(OUT / "recovery_v2_stage4_loyo_paired_vs_DT.csv", index=False)
F.to_csv(OUT / "recovery_v2_stage4_grouped_cv_folds.csv", index=False)
FS_.to_csv(OUT / "recovery_v2_stage4_grouped_cv_summary.csv", index=False)
json.dump({"n_samples": len(S), "weather_features": len(WN), "n_boot": N_BOOT, "seed": SEED,
           "unique_weather_vectors": int(pd.DataFrame(W).round(6).drop_duplicates().shape[0])},
          open(OUT / "stage4_meta.json", "w"), indent=1)
print("ok")
