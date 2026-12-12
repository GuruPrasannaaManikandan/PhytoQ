"""recovery_v2 Stage 8b: analysis of the nested-CV lambda re-selection (doc 07 Part A section A5).

  1. selected-lambda distribution;  2. tuned vs lambda=1 per covariate set;  3. doc 05 comparisons on tuned models
  (loglik bootstrap on CV repeat r0 pooled / each LOYO direction, Holm within protocol x model; PR-AUC all/certain/PLACL0; BSS;
  calibration; within-day stratified AUC; net benefit). Protocols always separate.
"""
from pathlib import Path
import sys
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.linear_model import LogisticRegression
from src.recovery.r1 import SEED, holm
OUT = ROOT / "runs/recovery_v2/stage8"
P = pd.read_csv(OUT / "stage8_predictions.csv.gz"); P = P[P.y.notna()]
LL = pd.read_csv(OUT / "stage8_leaf_loglik.csv.gz"); SEL = pd.read_csv(OUT / "stage8_lambda_selection.csv")
SUBS = {"all": lambda d: d, "certain": lambda d: d[d.interval != "ambiguous"], "placl0": lambda d: d[d.placl0]}
PROTS = ("grouped_cv", "loyo_2324", "loyo_2423")

# 1. lambda distribution
SEL.groupby(["protocol", "model", "covset"]).lam_selected.agg(
    median="median", min="min", max="max", share_at_upper_bound=lambda v: (v == 100).mean(), share_at_lower_bound=lambda v: (v == 0.1).mean()
).to_csv(OUT / "stage8b_lambda_distribution.csv")


def mets(h):
    y, p = h.y.to_numpy(int), h.risk.to_numpy()
    if y.min() == y.max(): return dict(n=len(h))
    pc = np.clip(p, 1e-6, 1 - 1e-6); lp = np.log(pc / (1 - pc))
    lr = LogisticRegression(C=1e6).fit(lp[:, None], y)
    return dict(n=len(h), base=y.mean(), pr_auc=average_precision_score(y, p), roc_auc=roc_auc_score(y, p),
                bss=1 - brier_score_loss(y, p) / (y.mean() * (1 - y.mean())), calib_gap=p.mean() - y.mean(), calib_slope=lr.coef_[0, 0])


rows = []
for (prot, fold, kind, cs, fit, k), g in P.groupby(["protocol", "fold", "model", "covset", "fit", "horizon"]):
    for s, f in SUBS.items():
        rows.append(dict(protocol=prot, fold=fold, model=kind, covset=cs, fit=fit, horizon=k, subset=s, **mets(f(g))))
F = pd.DataFrame(rows); F.to_csv(OUT / "stage8b_fold_metrics.csv", index=False)
F.groupby(["protocol", "model", "covset", "fit", "horizon", "subset"])[["n", "base", "pr_auc", "roc_auc", "bss", "calib_gap", "calib_slope"]] \
 .mean().round(4).to_csv(OUT / "stage8b_summary.csv")
fold_ll = LL.groupby(["protocol", "fold", "model", "covset", "fit"]).ll.mean().reset_index()
fold_ll.groupby(["protocol", "model", "covset", "fit"]).ll.agg(["mean", "std"]).round(4).to_csv(OUT / "stage8b_loglik_summary.csv")
plot_of = P.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID


def boot(la, lb):
    d = (la - lb.loc[la.index]).values; pl = plot_of.loc[la.index].values; up = np.unique(pl); gi = {p: np.flatnonzero(pl == p) for p in up}
    rng = np.random.default_rng(SEED); bs = np.array([d[np.concatenate([gi[p] for p in rng.choice(up, len(up))])].mean() for _ in range(2000)])
    return dict(n_leaves=len(d), d_loglik=d.mean(), ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5),
                p_value=min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean())))


def leaf_ll(prot, kind, cs, fit):
    s = LL[(LL.protocol == prot) & (LL.model == kind) & (LL.covset == cs) & (LL.fit == fit)]
    if prot == "grouped_cv": s = s[s.fold.str.startswith("r0")]
    return s.set_index("leaf_UID").ll


def fold_d(prot, kind, A, fa, B, fb):
    a = fold_ll[(fold_ll.protocol == prot) & (fold_ll.model == kind) & (fold_ll.covset == A) & (fold_ll.fit == fa)].set_index("fold").ll
    b = fold_ll[(fold_ll.protocol == prot) & (fold_ll.model == kind) & (fold_ll.covset == B) & (fold_ll.fit == fb)].set_index("fold").ll
    return (a - b).mean(), ((a - b) > 0).mean()


def dpr(prot, kind, A, fa, B, fb, k, s):
    q = F[(F.protocol == prot) & (F.model == kind) & (F.horizon == k) & (F.subset == s)]
    a = q[(q.covset == A) & (q.fit == fa)].set_index("fold").pr_auc; b = q[(q.covset == B) & (q.fit == fb)].set_index("fold").pr_auc
    return (a - b).mean()


# 2. tuned vs lambda=1
tv = []
for (kind, cs) in LL[["model", "covset"]].drop_duplicates().itertuples(index=False):
    for prot in PROTS:
        r = boot(leaf_ll(prot, kind, cs, "tuned"), leaf_ll(prot, kind, cs, "lambda1"))
        dm, fr = fold_d(prot, kind, cs, "tuned", cs, "lambda1")
        tv.append(dict(model=kind, covset=cs, protocol=prot, **r, d_loglik_folds=dm, frac_folds_better=fr,
                       d_pr_H3=dpr(prot, kind, cs, "tuned", cs, "lambda1", 3, "all"), d_pr_H7=dpr(prot, kind, cs, "tuned", cs, "lambda1", 7, "all")))
TV = pd.DataFrame(tv); TV["p_holm"] = TV.groupby(["protocol", "model"]).p_value.transform(lambda p: holm(p.tolist()))
TV.to_csv(OUT / "stage8b_tuned_vs_lambda1.csv", index=False)

# 3. doc 05 comparisons, tuned and lambda1 side by side
PAIRS = [("DR", "D"), ("R", "cal"), ("D", "cal"), ("DE", "D"), ("E", "R"), ("DR", "DE"), ("EXPL_DRW", "DR"), ("EXPL_RW", "R"), ("EXPL_W", "cal"),
         ("DP", "D"), ("DQ", "D"), ("DRQ", "DQ"), ("DRQ", "DR"), ("DS", "D"), ("DRS", "DS"), ("DRS", "DR")]
cmp = []
for kind in ("B1_tv", "A1_tv"):
    for A, B in PAIRS:
        for prot in PROTS:
            for fit in ("tuned", "lambda1"):
                la, lb = leaf_ll(prot, kind, A, fit), leaf_ll(prot, kind, B, fit)
                if la.empty or lb.empty: continue
                dm, fr = fold_d(prot, kind, A, fit, B, fit)
                rec = dict(model=kind, A=A, B=B, protocol=prot, fit=fit, **boot(la, lb), d_loglik_folds=dm, frac_folds_better=fr)
                for s in SUBS:
                    for k in (3, 5, 7):
                        rec[f"{s}_d_pr_H{k}"] = dpr(prot, kind, A, fit, B, fit, k, s)
                cmp.append(rec)
C = pd.DataFrame(cmp); C["p_holm"] = C.groupby(["protocol", "model", "fit"]).p_value.transform(lambda p: holm(p.tolist()))
C.to_csv(OUT / "stage8b_pairwise.csv", index=False)


def strat_auc(h):
    num = den = 0.0
    for _, g in h.groupby(["year", "doy"]):
        if len(g) >= 15 and g.y.nunique() == 2: num += len(g) * roc_auc_score(g.y, g.risk); den += len(g)
    return (num / den if den else np.nan), den


mt = []
for prot in PROTS:
    q = P[(P.protocol == prot) & (P.model == "B1_tv") & (P.fit == "tuned")]
    if prot == "grouped_cv": q = q[q.fold.str.startswith("r0")]
    for k in (3, 7):
        qk = q[q.horizon == k]
        for A, B in [("DR", "D"), ("R", "cal"), ("DE", "D"), ("DQ", "D"), ("DRQ", "DQ"), ("DS", "D"), ("DRS", "DS")]:
            a = qk[qk.covset == A].set_index("sample_id"); b = qk[qk.covset == B].set_index("sample_id").loc[a.index]
            xa, n = strat_auc(a); xb, _ = strat_auc(b)
            plots = a.plot_UID.unique(); pi = {p: np.flatnonzero(a.plot_UID.values == p) for p in plots}; rng = np.random.default_rng(SEED); bs = []
            for _ in range(1000):
                s = np.concatenate([pi[p] for p in rng.choice(plots, len(plots))]); u, _ = strat_auc(a.iloc[s]); v, _ = strat_auc(b.iloc[s]); bs.append(u - v)
            bs = np.array(bs); bs = bs[np.isfinite(bs)]
            mt.append(dict(protocol=prot, horizon=k, A=A, B=B, n_origins_in_strata=int(n), auc_A=xa, auc_B=xb, delta=xa - xb,
                           ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5), p_value=min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()))))
M = pd.DataFrame(mt); M["p_holm"] = M.groupby("protocol").p_value.transform(lambda p: holm(p.tolist()))
M.to_csv(OUT / "stage8b_within_day_matched.csv", index=False)

dc = []
for prot in PROTS:
    q = P[(P.protocol == prot) & (P.model == "B1_tv") & P.covset.isin(["cal", "D", "DR", "R"])]
    if prot == "grouped_cv": q = q[q.fold.str.startswith("r0")]
    for (cs, fit, k), g in q[q.horizon.isin([3, 7])].groupby(["covset", "fit", "horizon"]):
        y, p = g.y.to_numpy(int), g.risk.to_numpy(); n = len(y); prev = y.mean()
        for t in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
            w = t / (1 - t)
            dc.append(dict(protocol=prot, covset=cs, fit=fit, horizon=k, threshold=t,
                           net_benefit=((p >= t) & (y == 1)).sum() / n - ((p >= t) & (y == 0)).sum() / n * w, nb_treat_all=prev - (1 - prev) * w))
pd.DataFrame(dc).to_csv(OUT / "stage8b_decision_curve.csv", index=False)
print("ok")
