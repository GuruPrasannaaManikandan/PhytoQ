"""recovery_v2 Stage 6d: summaries, within-day matched discrimination and calibration of the Stage 6b predictions.

Matched analysis: discrimination computed only WITHIN calendar day (and within day x treatment 0FI1), pooled across strata
(stratified AUC = n-weighted mean of per-stratum ROC-AUC; strata need >=15 origins with both outcomes). Calendar is constant
inside a stratum, so any within-day discrimination comes from non-calendar inputs. Uses repeat r0 of grouped CV (each origin
predicted once, out of fold) and the LOYO predictions. Plot-cluster bootstrap (B=1000) for differences.
Calibration: mean predicted vs observed, logistic recalibration intercept/slope, Brier, Brier skill score vs the test-set
prevalence (a conservative reference: it is the best constant in hindsight), reliability by risk decile.
"""
from pathlib import Path
import sys, json
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.linear_model import LogisticRegression
from src.recovery.r1 import SEED, holm

OUT = ROOT / "runs/recovery_v2/stage6"
P = pd.read_csv(OUT / "stage6b_predictions.csv.gz")
LL = pd.read_csv(OUT / "stage6b_leaf_loglik.csv")
P = P[P.y.notna()]

# ---- 1. summary tables (fold metrics + loglik)
rows = []
for (prot, fold, kind, cs, k), g in P.groupby(["protocol", "fold", "model", "covset", "horizon"]):
    for sub in ("all", "certain"):
        h = g if sub == "all" else g[g.interval != "ambiguous"]
        y, p = h.y.to_numpy(int), h.risk.to_numpy()
        rows.append(dict(protocol=prot, fold=fold, model=kind, covset=cs, horizon=k, subset=sub, n=len(h), pr_auc=average_precision_score(y, p),
                         roc_auc=roc_auc_score(y, p), brier=brier_score_loss(y, p), bss=1 - brier_score_loss(y, p) / (y.mean() * (1 - y.mean())),
                         calib_gap=p.mean() - y.mean()))
F = pd.DataFrame(rows); F.to_csv(OUT / "stage6d_fold_metrics.csv", index=False)
ll = LL.groupby(["protocol", "fold", "model", "covset"]).ll.mean().reset_index()
ll.groupby(["protocol", "model", "covset"]).ll.agg(["mean", "std"]).round(4).to_csv(OUT / "stage6d_loglik_summary.csv")
PAIRS = [("D", "cal"), ("R", "cal"), ("E", "cal"), ("DR", "D"), ("DE", "D"), ("R", "D"), ("E", "R"), ("DS", "D"), ("DSR", "DS"),
         ("EXPL_W", "cal"), ("EXPL_RW", "R"), ("EXPL_DRW", "DR")] + [(f"D+{g}", "D") for g in ("colour", "greenness", "yellowing", "texture", "geometry", "deltas")]
cmp = []
for kind in ("B1_tv", "A1_tv"):
    for A, B in PAIRS:
        for prot in ("grouped_cv", "loyo_2324", "loyo_2423"):
            a = ll[(ll.protocol == prot) & (ll.model == kind) & (ll.covset == A)].set_index("fold").ll
            b = ll[(ll.protocol == prot) & (ll.model == kind) & (ll.covset == B)].set_index("fold").ll
            if a.empty or b.empty: continue
            rec = dict(model=kind, A=A, B=B, protocol=prot, d_loglik=(a - b).mean(), frac_better_loglik=((a - b) > 0).mean())
            for k in (3, 5, 7):
                fa = F[(F.protocol == prot) & (F.model == kind) & (F.covset == A) & (F.horizon == k) & (F.subset == "all")].set_index("fold")
                fb = F[(F.protocol == prot) & (F.model == kind) & (F.covset == B) & (F.horizon == k) & (F.subset == "all")].set_index("fold")
                rec[f"d_pr_H{k}"] = (fa.pr_auc - fb.pr_auc).mean(); rec[f"frac_better_pr_H{k}"] = ((fa.pr_auc - fb.pr_auc) > 0).mean()
                rec[f"d_bss_H{k}"] = (fa.bss - fb.bss).mean()
            cmp.append(rec)
pd.DataFrame(cmp).to_csv(OUT / "stage6d_pairwise_summary.csv", index=False)

# ---- 2. within-day matched discrimination
def strat_auc(h, keys):
    num = den = 0.0
    for _, g in h.groupby(keys):
        if len(g) >= 15 and g.y.nunique() == 2:
            num += len(g) * roc_auc_score(g.y, g.risk); den += len(g)
    return num / den if den else np.nan, den
MATCH = [("D", "cal"), ("R", "cal"), ("E", "cal"), ("DR", "D"), ("DE", "D"), ("DS", "D"), ("DSR", "DS")]
mt = []
for prot in ("grouped_cv", "loyo_2324", "loyo_2423"):
    for kind in ("B1_tv",):
        q = P[(P.protocol == prot) & (P.model == kind)]
        if prot == "grouped_cv": q = q[q.fold.str.startswith("r0")]
        for k in (3, 5, 7):
            qk = q[q.horizon == k]
            for strat, keys in (("day", ["year", "doy"]), ("day_x_trt0FI1", ["year", "doy"])):
                base = qk if strat == "day" else qk[qk.trt == "0FI1"]
                for A, B in MATCH:
                    a, b = base[base.covset == A].set_index("sample_id"), base[base.covset == B].set_index("sample_id")
                    b = b.loc[a.index]
                    aa, n = strat_auc(a, keys); ab, _ = strat_auc(b, keys)
                    plots = a.plot_UID.unique(); rng = np.random.default_rng(SEED); bs = []
                    pi = {p: np.flatnonzero(a.plot_UID.values == p) for p in plots}
                    for _ in range(1000):
                        sel = np.concatenate([pi[p] for p in rng.choice(plots, len(plots))])
                        sa, sb = a.iloc[sel].copy(), b.iloc[sel].copy()
                        x1, _ = strat_auc(sa, keys); x2, _ = strat_auc(sb, keys); bs.append(x1 - x2)
                    bs = np.array(bs); bs = bs[np.isfinite(bs)]
                    mt.append(dict(protocol=prot, horizon=k, stratum=strat, A=A, B=B, n_in_strata=int(n), auc_A=aa, auc_B=ab, delta=aa - ab,
                                   ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5), p_value=min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()))))
M = pd.DataFrame(mt)
M["p_holm"] = M.groupby(["protocol", "stratum"]).p_value.transform(lambda p: holm(p.tolist()))
M.to_csv(OUT / "stage6d_within_day_matched.csv", index=False)

# ---- 3. calibration
cal = []; rel = []
for prot in ("grouped_cv", "loyo_2324", "loyo_2423"):
    q = P[(P.protocol == prot) & (P.model == "B1_tv") & P.covset.isin(["cal", "D", "R", "DR", "DSR"])]
    if prot == "grouped_cv": q = q[q.fold.str.startswith("r0")]
    for (cs, k, yr), g in q.groupby(["covset", "horizon", "year"]):
        y, p = g.y.to_numpy(int), np.clip(g.risk.to_numpy(), 1e-6, 1 - 1e-6)
        lr = LogisticRegression(C=1e6, max_iter=1000).fit(np.log(p / (1 - p))[:, None], y)
        bs = brier_score_loss(y, p); ref = y.mean() * (1 - y.mean())
        plots = g.plot_UID.unique(); rng = np.random.default_rng(SEED); pi = {pp: np.flatnonzero(g.plot_UID.values == pp) for pp in plots}; bb = []
        for _ in range(1000):
            s = np.concatenate([pi[pp] for pp in rng.choice(plots, len(plots))]); ys = y[s]
            if ys.min() == ys.max(): continue
            bb.append(1 - brier_score_loss(ys, p[s]) / (ys.mean() * (1 - ys.mean())))
        cal.append(dict(protocol=prot, covset=cs, horizon=k, test_year=yr, n=len(g), observed=y.mean(), mean_pred=p.mean(),
                        calib_intercept=lr.intercept_[0], calib_slope=lr.coef_[0, 0], brier=bs, bss=1 - bs / ref,
                        bss_ci_lo=np.percentile(bb, 2.5), bss_ci_hi=np.percentile(bb, 97.5), roc_auc=roc_auc_score(y, p)))
        dec = pd.qcut(p, 10, labels=False, duplicates="drop")
        for d_, gg in pd.DataFrame(dict(y=y, p=p, d=dec)).groupby("d"):
            rel.append(dict(protocol=prot, covset=cs, horizon=k, test_year=yr, decile=int(d_), n=len(gg), mean_pred=gg.p.mean(), observed=gg.y.mean()))
pd.DataFrame(cal).to_csv(OUT / "stage6d_calibration.csv", index=False); pd.DataFrame(rel).to_csv(OUT / "stage6d_reliability_deciles.csv", index=False)
print("ok")
