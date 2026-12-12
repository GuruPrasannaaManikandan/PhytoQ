"""recovery_v2 Stage 8: pre-registered nested-CV re-selection of the ridge penalty lambda (doc 07 Part A).

Per outer fold (frozen reference fold map; LOYO both directions) x survival model x covariate set:
  inner GroupKFold(5) on plots of the outer-training leaves (plots permuted with rng(SEED + 1000)); for each lambda in
  GRID fit on inner-train, score mean held-out interval log-lik per leaf pooled over inner folds; pick the max (ties -> larger
  lambda); refit on outer-train with the selected lambda and evaluate once on outer-test. The lambda=1 fit is also refitted
  (must reproduce Stage 6b/6e) for paired comparison. ResNet PCA(16) is refitted on every (inner or outer) training set.
"""
from pathlib import Path
import sys, json, os, time
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from joblib import Parallel, delayed
from sklearn.decomposition import PCA
from sklearn.model_selection import GroupKFold
from src.recovery.r1 import SEED
from src.recovery_v2.survival import leaf_intervals, interval_rows, Design, TVModel, frac_doy

OUT = ROOT / "runs/recovery_v2/stage8"; OUT.mkdir(parents=True, exist_ok=True)
REF = ROOT / "runs/recovery_v2/reference"
LAMBDAS = [0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0]
obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
assert S.sample_id.tolist() == pd.read_csv(REF / "reference_eligible_origins.csv").sample_id.tolist()
RG = np.load(ROOT / "runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz", allow_pickle=True)["X"].astype(float)
EM = np.load(ROOT / "runs/recovery_v2/feature_cache/resnet18_supp_96x384.npy").astype(float)
WX = np.load(ROOT / "runs/recovery_v2/stage4/weather_summary_14d_full_cohort.npz", allow_pickle=True)["X"].astype(float)
seg = S[["file_id"]].merge(obs[["file_id", "la_damaged_f", "la_insect", "placl", "n_pycn", "la_tot"]], on="file_id", how="left")
assert seg.notna().all().all()
SG = np.column_stack([seg.la_damaged_f, np.log1p(seg.la_insect), seg.placl, (seg.n_pycn > 0).astype(float), np.log(seg.la_tot)])
S["placl0"] = (seg.placl == 0).values
S["t0f"] = frac_doy(S.t0); S["key"] = S.leaf_UID + "|" + S.t0f.round(7).astype(str)
meta = S.groupby("leaf_UID")[["plot_UID", "year", "trt", "genotype_name"]].first().reset_index()
IR = interval_rows(leaf_intervals(obs, set(meta.leaf_UID))).merge(meta, on="leaf_UID")
IR["origin_row"] = (IR.leaf_UID + "|" + IR.ta.round(7).astype(str)).map(pd.Series(np.arange(len(S)), index=S.key)).astype(int)

REQ = {"cal": "", "D": "D", "R": "R", "E": "E", "DR": "DR", "DE": "DE", "EXPL_W": "W", "EXPL_RW": "RW", "EXPL_DRW": "DRW"}
SEGS = {"DP": "DP", "DQ": "DQ", "DRQ": "DRQ", "DS": "DS", "DRS": "DRS"}
TASKS = [(k, n, c) for k in ("B1_tv", "A1_tv") for n, c in REQ.items()] + [("B1_tv", n, c) for n, c in SEGS.items()]


def folds():
    plots = meta.plot_UID.unique(); fm = []
    for rep in range(5):
        perm = {p: i for i, p in enumerate(np.random.default_rng(SEED + rep).permutation(plots))}
        for f, (a, b) in enumerate(GroupKFold(5).split(meta, groups=meta.plot_UID.map(perm))):
            fm.extend(dict(repeat=rep, fold=f, leaf_UID=u) for u in meta.leaf_UID.iloc[b])
            yield "grouped_cv", f"r{rep}f{f}", set(meta.leaf_UID.iloc[a]), set(meta.leaf_UID.iloc[b])
    ref = pd.read_csv(REF / "reference_grouped_cv_fold_map.csv"); key = ["repeat", "fold", "leaf_UID"]
    assert pd.DataFrame(fm)[key].sort_values(key).reset_index(drop=True).equals(ref[key].sort_values(key).reset_index(drop=True))
    yield "loyo_2324", "fixed", set(meta[meta.year == 2023].leaf_UID), set(meta[meta.year == 2024].leaf_UID)
    yield "loyo_2423", "fixed", set(meta[meta.year == 2024].leaf_UID), set(meta[meta.year == 2023].leaf_UID)


def zfun(code, train_leaves):
    """Covariate builder for one training set (ResNet PCA fitted on its origins)."""
    EP = PCA(16, random_state=SEED).fit(EM[np.flatnonzero(S.leaf_UID.isin(train_leaves))]).transform(EM) if "E" in code else None
    def Z(rows):
        parts = []
        for c in code:
            if c == "R": parts.append(RG[rows])
            elif c == "E": parts.append(EP[rows])
            elif c == "W": parts.append(WX[rows])
            elif c == "P": parts.append(SG[rows][:, [2]])
            elif c == "Q": parts.append(SG[rows][:, [2, 0]])
            elif c == "S": parts.append(SG[rows])
        return np.hstack(parts) if parts else np.zeros((len(rows), 0))
    return Z


def fit_eval(kind, code, cats, trL, teL, lam):
    tr, te = IR[IR.leaf_UID.isin(trL)].reset_index(drop=True), IR[IR.leaf_UID.isin(teL)].reset_index(drop=True)
    Z = zfun(code, trL)
    m = TVModel(kind, Design(cats), l2=lam).fit(tr, Z(tr.origin_row.values), tr)
    return m, Z, te, m.interval_loglik(te, Z(te.origin_row.values), te)


def run_task(prot, fold, trL, teL, kind, name, code):
    import torch; torch.set_num_threads(1)
    cats = (["year", "trt", "genotype_name"] if prot == "grouped_cv" else ["trt", "genotype_name"]) if code.startswith("D") else []
    trm = meta[meta.leaf_UID.isin(trL)].reset_index(drop=True); plots = trm.plot_UID.unique()
    perm = {p: i for i, p in enumerate(np.random.default_rng(SEED + 1000).permutation(plots))}
    inner = list(GroupKFold(5).split(trm, groups=trm.plot_UID.map(perm)))
    scores = []
    for lam in LAMBDAS:
        tot, n = 0.0, 0
        for a, b in inner:
            _, _, te_i, ll = fit_eval(kind, code, cats, set(trm.leaf_UID.iloc[a]), set(trm.leaf_UID.iloc[b]), lam)
            tot += ll.sum(); n += te_i.leaf_UID.nunique()
        scores.append(tot / n)
    sc = np.array(scores); best = max(i for i in range(len(LAMBDAS)) if sc[i] >= sc.max() - 1e-9)
    lam_sel = LAMBDAS[best]
    so = S[S.leaf_UID.isin(teL)]; oi = so.index.values; som = so[["leaf_UID"]].merge(meta, on="leaf_UID")
    preds, lls = [], []
    for tag, lam in (("tuned", lam_sel), ("lambda1", 1.0)):
        m, Z, te, ll = fit_eval(kind, code, cats, trL, teL, lam)
        lls.append(pd.DataFrame(dict(protocol=prot, fold=fold, model=kind, covset=name, fit=tag, lam=lam, leaf_UID=te.leaf_UID.values, ll=ll))
                   .groupby(["protocol", "fold", "model", "covset", "fit", "lam", "leaf_UID"], as_index=False).ll.sum())
        Zo = Z(oi)
        for k in (3, 5, 7):
            preds.append(pd.DataFrame(dict(protocol=prot, fold=fold, model=kind, covset=name, fit=tag, horizon=k, sample_id=so.sample_id.values,
                leaf_UID=so.leaf_UID.values, plot_UID=so.plot_UID.values, year=so.year.values, doy=so.doy.values, trt=so.trt.values,
                placl0=so.placl0.values, y=so[f"label_H{k}"].values, interval=so[f"interval_H{k}"].values, risk=m.risk(so.t0f.values, k, Zo, som))))
    sel = dict(protocol=prot, fold=fold, model=kind, covset=name, lam_selected=lam_sel, **{f"inner_ll_l{l:g}": s for l, s in zip(LAMBDAS, scores)})
    return pd.concat(preds), pd.concat(lls), sel


if __name__ == "__main__":
    t0 = time.time()
    jobs = [(p, f, a, b, k, n, c) for (p, f, a, b) in folds() for (k, n, c) in TASKS]
    res = Parallel(n_jobs=min(20, os.cpu_count() - 2), verbose=5, batch_size=1)(delayed(run_task)(*j) for j in jobs)
    pd.concat([r[0] for r in res]).to_csv(OUT / "stage8_predictions.csv.gz", index=False)
    pd.concat([r[1] for r in res]).to_csv(OUT / "stage8_leaf_loglik.csv.gz", index=False)
    pd.DataFrame([r[2] for r in res]).to_csv(OUT / "stage8_lambda_selection.csv", index=False)
    json.dump({"lambdas": LAMBDAS, "inner": "GroupKFold(5) on plots of outer-train leaves, perm rng(SEED+1000)", "criterion": "mean inner held-out interval loglik per leaf",
               "ties": "larger lambda", "tasks": TASKS, "seed": SEED, "seconds": time.time() - t0}, open(OUT / "stage8_meta.json", "w"), indent=1)
    print("ok", round(time.time() - t0))
