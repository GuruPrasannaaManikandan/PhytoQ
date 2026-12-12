"""recovery_v2 Stage 5: baselines and the RGB contribution, in the approved survival framework plus the binary readout.

Primary: B1_tv (interval-censored-equivalent interval likelihood, smooth calendar baseline, delayed entry),
robustness: A1_tv. Covariate sets: cal | cal+D | cal+R | cal+D+R  (+ exploratory weather sets, decision D4).
D = treatment + genotype (+ year within-period only). R = 29 hand-crafted RGB features at the interval start image.
Protocols: plot-grouped 5-fold CV x 5 repeats; LOYO 2023->2024 and 2024->2023 (two-season stress test, D5).
Binary readout: k-day risk at every origin; also logistic reference models (DT, DT+R, R) for continuity with v1.
"""
from pathlib import Path
import sys, json, importlib.util
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from sklearn.model_selection import GroupKFold
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss
from src.evaluation.metrics import paired_cluster_bootstrap_test
from src.recovery.r1 import N_BOOT, SEED, holm, score
from src.recovery_v2.survival import leaf_intervals, interval_rows, Design, TVModel, frac_doy

OUT = ROOT / "runs/recovery_v2/stage5"; OUT.mkdir(parents=True, exist_ok=True)
obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
zr = np.load(ROOT / "runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz", allow_pickle=True)
zw = np.load(ROOT / "runs/recovery_v2/stage4/weather_summary_14d_full_cohort.npz", allow_pickle=True)
assert (zr["sample_id"] == S.sample_id.values).all()
RG, WX = zr["X"].astype(float), zw["X"].astype(float)
S["t0f"] = frac_doy(S.t0); S["key"] = S.leaf_UID + "|" + S.t0f.round(6).astype(str)
meta = S.groupby("leaf_UID")[["plot_UID", "year", "trt", "genotype_name"]].first().reset_index()
iv = leaf_intervals(obs, set(meta.leaf_UID))
IR = interval_rows(iv).merge(meta, on="leaf_UID")
IR["key"] = IR.leaf_UID + "|" + IR.ta.round(6).astype(str)
pos = pd.Series(np.arange(len(S)), index=S.key)
IR["origin_row"] = IR.key.map(pos)
assert IR.origin_row.notna().all(), "every interval start must be a lesion-free origin with features"
IR["origin_row"] = IR.origin_row.astype(int)

SETS = {"cal": (False, False, False), "cal_D": (True, False, False), "cal_R": (False, True, False),
        "cal_D_R": (True, True, False), "EXPL_cal_D_W": (True, False, True), "EXPL_cal_D_R_W": (True, True, True)}
PAIRS = [("cal_D", "cal"), ("cal_R", "cal"), ("cal_D_R", "cal_D"), ("EXPL_cal_D_W", "cal_D"), ("EXPL_cal_D_R_W", "cal_D_R")]


def Zof(rows_idx, use_r, use_w):
    parts = [RG[rows_idx]] if use_r else []
    if use_w: parts.append(WX[rows_idx])
    return np.hstack(parts) if parts else np.zeros((len(rows_idx), 0))


def folds():
    plots = meta.plot_UID.unique()
    for rep in range(5):
        rng = np.random.default_rng(SEED + rep); perm = {p: i for i, p in enumerate(rng.permutation(plots))}
        g = meta.plot_UID.map(perm)
        for f, (a, b) in enumerate(GroupKFold(5).split(meta, groups=g)):
            yield "grouped_cv", f"r{rep}f{f}", set(meta.leaf_UID.iloc[a]), set(meta.leaf_UID.iloc[b])
    yield "loyo_2324", "fixed", set(meta[meta.year == 2023].leaf_UID), set(meta[meta.year == 2024].leaf_UID)
    yield "loyo_2423", "fixed", set(meta[meta.year == 2024].leaf_UID), set(meta[meta.year == 2023].leaf_UID)


preds, lls = [], []
for prot, fold, trL, teL in folds():
    tr, te = IR[IR.leaf_UID.isin(trL)], IR[IR.leaf_UID.isin(teL)]
    so = S[S.leaf_UID.isin(teL)]; som = so[["leaf_UID"]].merge(meta, on="leaf_UID")
    for kind in ("B1_tv", "A1_tv"):
        for name, (uD, uR, uW) in SETS.items():
            cats = (["year", "trt", "genotype_name"] if prot == "grouped_cv" else ["trt", "genotype_name"]) if uD else []
            m = TVModel(kind, Design(cats)).fit(tr.reset_index(drop=True), Zof(tr.origin_row.values, uR, uW), tr.reset_index(drop=True))
            ll = m.interval_loglik(te.reset_index(drop=True), Zof(te.origin_row.values, uR, uW), te.reset_index(drop=True))
            lls.append(pd.DataFrame(dict(protocol=prot, fold=fold, model=kind, covset=name, leaf_UID=te.leaf_UID.values, ll=ll))
                       .groupby(["protocol", "fold", "model", "covset", "leaf_UID"], as_index=False).ll.sum())
            Zo = Zof(np.flatnonzero(S.leaf_UID.isin(teL)), uR, uW)
            for k in (3, 5, 7):
                preds.append(pd.DataFrame(dict(protocol=prot, fold=fold, model=kind, covset=name, horizon=k,
                    sample_id=so.sample_id.values, plot_UID=so.plot_UID.values, y=so[f"label_H{k}"].values,
                    interval=so[f"interval_H{k}"].values, risk=m.risk(so.t0f.values, k, Zo, som))))
    print(prot, fold, flush=True)

P, LL = pd.concat(preds), pd.concat(lls)
P.to_csv(OUT / "stage5_survival_predictions.csv.gz", index=False); LL.to_csv(OUT / "stage5_survival_leaf_loglik.csv", index=False)

# ---- summaries
def metr(h):
    h = h[h.y.notna()]; y = h.y.to_numpy(int); p = h.risk.to_numpy()
    return average_precision_score(y, p), roc_auc_score(y, p), brier_score_loss(y, p), p.mean() - y.mean(), len(h)

rows = []
for (prot, fold, kind, cs, k), g in P.groupby(["protocol", "fold", "model", "covset", "horizon"]):
    for sub in ("all", "certain"):
        h = g if sub == "all" else g[g.interval != "ambiguous"]
        pr, roc, br, cal, n = metr(h)
        rows.append(dict(protocol=prot, fold=fold, model=kind, covset=cs, horizon=k, subset=sub, pr_auc=pr, roc_auc=roc, brier=br, calib_gap=cal, n=n))
F = pd.DataFrame(rows); F.to_csv(OUT / "stage5_survival_fold_metrics.csv", index=False)
llf = LL.groupby(["protocol", "fold", "model", "covset"]).ll.mean().rename("mean_leaf_ll").reset_index()
summ = F.groupby(["protocol", "model", "covset", "horizon", "subset"])[["pr_auc", "roc_auc", "brier", "calib_gap"]].agg(["mean", "std"]).round(4)
summ.to_csv(OUT / "stage5_survival_summary.csv")
llf.groupby(["protocol", "model", "covset"]).mean_leaf_ll.agg(["mean", "std"]).round(4).to_csv(OUT / "stage5_survival_loglik_summary.csv")

# ---- paired comparisons
comp = []
for kind in ("B1_tv", "A1_tv"):
    for A, B in PAIRS:
        # grouped CV: fold-wise deltas
        for k in (3, 5, 7):
            for sub in ("all", "certain"):
                a = F[(F.protocol == "grouped_cv") & (F.model == kind) & (F.covset == A) & (F.horizon == k) & (F.subset == sub)].set_index("fold")
                b = F[(F.protocol == "grouped_cv") & (F.model == kind) & (F.covset == B) & (F.horizon == k) & (F.subset == sub)].set_index("fold")
                d = a.pr_auc - b.pr_auc
                comp.append(dict(protocol="grouped_cv", model=kind, A=A, B=B, horizon=k, subset=sub, metric="pr_auc",
                                 delta=d.mean(), delta_sd=d.std(), frac_A_better=(d > 0).mean(), p_value=np.nan))
        la = LL[(LL.protocol == "grouped_cv") & (LL.model == kind) & (LL.covset == A)].set_index(["fold", "leaf_UID"]).ll
        lb = LL[(LL.protocol == "grouped_cv") & (LL.model == kind) & (LL.covset == B)].set_index(["fold", "leaf_UID"]).ll
        dl = (la - lb).groupby("fold").mean()
        comp.append(dict(protocol="grouped_cv", model=kind, A=A, B=B, horizon=0, subset="leaf", metric="mean_leaf_loglik",
                         delta=dl.mean(), delta_sd=dl.std(), frac_A_better=(dl > 0).mean(), p_value=np.nan))
        for prot in ("loyo_2324", "loyo_2423"):
            for k in (3, 5, 7):
                for sub in ("all", "certain"):
                    q = P[(P.protocol == prot) & (P.model == kind) & (P.horizon == k) & P.y.notna()]
                    if sub == "certain": q = q[q.interval != "ambiguous"]
                    qa, qb = q[q.covset == A].set_index("sample_id"), q[q.covset == B].set_index("sample_id").loc[q[q.covset == A].sample_id]
                    t = paired_cluster_bootstrap_test(qa.y.values.astype(int), qa.risk.values, qb.risk.values, clusters=qa.plot_UID.values, n_boot=N_BOOT, seed=SEED)
                    comp.append(dict(protocol=prot, model=kind, A=A, B=B, horizon=k, subset=sub, metric="pr_auc",
                                     delta=t["delta_pr_auc"], ci_lo=t.get("delta_pr_ci95_lo"), ci_hi=t.get("delta_pr_ci95_hi"), p_value=t["pr_p_value"]))
            la = LL[(LL.protocol == prot) & (LL.model == kind) & (LL.covset == A)].set_index("leaf_UID").ll
            lb = LL[(LL.protocol == prot) & (LL.model == kind) & (LL.covset == B)].set_index("leaf_UID").ll.loc[la.index]
            d = (la - lb); plots = meta.set_index("leaf_UID").plot_UID.loc[d.index].values
            up = np.unique(plots); rng = np.random.default_rng(SEED); bs = []
            gi = {p: np.flatnonzero(plots == p) for p in up}
            for _ in range(N_BOOT):
                sel = np.concatenate([gi[p] for p in rng.choice(up, len(up))]); bs.append(d.values[sel].mean())
            bs = np.array(bs)
            comp.append(dict(protocol=prot, model=kind, A=A, B=B, horizon=0, subset="leaf", metric="mean_leaf_loglik",
                             delta=d.mean(), ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5),
                             p_value=min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()))))
C = pd.DataFrame(comp)
m = C.p_value.notna()
C.loc[m, "p_holm"] = C[m].groupby(["protocol", "model", "subset", "metric"]).p_value.transform(lambda p: holm(p.tolist()))
C.to_csv(OUT / "stage5_survival_paired_comparisons.csv", index=False)
json.dump({"n_origins": len(S), "n_interval_rows": len(IR), "n_leaves": int(IR.leaf_UID.nunique()), "n_rgb": RG.shape[1],
           "n_weather": WX.shape[1], "n_boot": N_BOOT, "seed": SEED, "cv_repeats": 5}, open(OUT / "stage5_meta.json", "w"), indent=1)
print("ok")
