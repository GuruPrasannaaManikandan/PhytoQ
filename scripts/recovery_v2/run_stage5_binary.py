"""recovery_v2 Stage 5b: binary k-day readout with logistic reference models (continuity with v1 / historical).

Same cohort, protocols, seeds and statistics as Stage 4; adds the 29 RGB features.
Models: B0 base rate, DT, R (RGB + date spline: images never without calendar), DT_R, and exploratory DT_W, DT_R_W.
"""
from pathlib import Path
import sys, importlib.util
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
spec_path = ROOT / "scripts/recovery_v2/run_stage4_leakage.py"
src = open(spec_path).read().split("rows, comps, folds = [], [], []")[0]
g = {"__file__": str(spec_path)}; exec(compile(src, str(spec_path), "exec"), g)
S, FS, protocols, model = g["S"], g["FS"], g["protocols"], g["model"]
from sklearn.metrics import average_precision_score, roc_auc_score
from src.evaluation.metrics import paired_cluster_bootstrap_test
from src.recovery.r1 import N_BOOT, SEED, holm, score

z = np.load(ROOT / "runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz", allow_pickle=True)
assert (z["sample_id"] == S.sample_id.values).all()
RN = [f"r_{n}" for n in z["names"]]
S[RN] = z["X"]
WN = [c for c in S.columns if c.startswith("w_")]
FS.clear()
FS.update({
    "B0_base_rate": None,
    "DT_date_design": (["doy"], ["hour"], ["year", "trt", "genotype_name"]),
    "R_rgb_date": (["doy"], ["hour"] + RN, ["year"]),
    "R_rgb_only": ([], RN, []),
    "DT_R": (["doy"], ["hour"] + RN, ["year", "trt", "genotype_name"]),
    "EXPL_DT_W": (["doy"], ["hour"] + WN, ["year", "trt", "genotype_name"]),
    "EXPL_DT_R_W": (["doy"], ["hour"] + RN + WN, ["year", "trt", "genotype_name"]),
})
PAIRS = [("DT_R", "DT_date_design"), ("R_rgb_date", "DT_date_design"), ("R_rgb_only", "B0_base_rate"),
         ("EXPL_DT_W", "DT_date_design"), ("EXPL_DT_R_W", "DT_R")]

def predict(name, tr, te, y):
    if FS[name] is None: return np.full(len(te), tr[y].mean())
    sp, num, cat = FS[name]; cols = sp + num + cat
    m = model(FS[name]); m.fit(tr[cols], tr[y].astype(int)); return m.predict_proba(te[cols])[:, 1]

rows, folds, comps = [], [], []
for k in (3, 5, 7):
    y = f"label_H{k}"
    for subset in ("all", "certain"):
        d = S[S[y].notna()]
        if subset == "certain": d = d[d[f"interval_H{k}"] != "ambiguous"]
        d = d.reset_index(drop=True)
        for prot, fold, tr, te in protocols(d, y):
            P = {n: predict(n, tr, te, y) for n in FS}
            yt, gp = te[y].to_numpy(int), te.plot_UID.to_numpy()
            if prot == "grouped_cv":
                for n, p in P.items():
                    folds.append(dict(horizon=k, subset=subset, fold=fold, model=n, pr_auc=average_precision_score(yt, p), roc_auc=roc_auc_score(yt, p)))
            else:
                for n, p in P.items():
                    rows.append(dict(protocol=prot, horizon=k, subset=subset, model=n, **score(yt, p, gp)))
                for A, B in PAIRS:
                    t = paired_cluster_bootstrap_test(yt, P[A], P[B], clusters=gp, n_boot=N_BOOT, seed=SEED)
                    comps.append(dict(protocol=prot, horizon=k, subset=subset, A=A, B=B, **t))
        print("H", k, subset, flush=True)
OUT = ROOT / "runs/recovery_v2/stage5"
F = pd.DataFrame(folds); F.to_csv(OUT / "stage5b_binary_grouped_cv_folds.csv", index=False)
pd.DataFrame(rows).to_csv(OUT / "stage5b_binary_loyo_results.csv", index=False)
C = pd.DataFrame(comps); C["pr_p_holm"] = C.groupby(["protocol", "horizon", "subset"]).pr_p_value.transform(lambda p: holm(p.tolist()))
C.to_csv(OUT / "stage5b_binary_loyo_paired.csv", index=False)
cv = []
for (k, sub), g_ in F.groupby(["horizon", "subset"]):
    piv = g_.pivot(index="fold", columns="model", values="pr_auc")
    for A, B in PAIRS:
        dd = piv[A] - piv[B]
        cv.append(dict(horizon=k, subset=sub, A=A, B=B, mean_A=piv[A].mean(), mean_B=piv[B].mean(), delta=dd.mean(), sd=dd.std(), frac_A_better=(dd > 0).mean()))
pd.DataFrame(cv).to_csv(OUT / "stage5b_binary_grouped_cv_paired.csv", index=False)
print("ok")
