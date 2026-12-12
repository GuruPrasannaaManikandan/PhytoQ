"""recovery_v2 Stage 6f: analysis of the Stage 6e confounding / PLACL ablations.

Per protocol (grouped CV repeat-averaged; 2023->2024 and 2024->2023 reported SEPARATELY):
  - held-out log-likelihood per leaf, PR-AUC, ROC-AUC, Brier skill score (vs test prevalence), calibration gap
  - evaluated on all origins, on the 'certain' subset, and on the PLACL==0 subset (no lesion-class pixels at t0; n=755).
    Subset evaluation uses the SAME fitted models and predictions (identical training conditions).
  - within-day matched discrimination (stratified AUC; strata >=15 origins with both outcomes), plot bootstrap B=1000
  - decision curve: net benefit of acting on risk >= threshold vs act-on-all / act-on-none (B1, H3 and H7)
"""
from pathlib import Path
import sys
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from src.recovery.r1 import SEED, holm
OUT = ROOT / "runs/recovery_v2/stage6"
P = pd.read_csv(OUT / "stage6e_predictions.csv.gz"); P = P[P.y.notna()]
LL = pd.read_csv(OUT / "stage6e_leaf_loglik.csv")
SUBS = {"all": lambda d: d, "certain": lambda d: d[d.interval != "ambiguous"], "placl0": lambda d: d[d.placl0]}

def mets(h):
    y, p = h.y.to_numpy(int), h.risk.to_numpy()
    if y.min() == y.max(): return dict(n=len(h))
    return dict(n=len(h), base=y.mean(), pr_auc=average_precision_score(y, p), roc_auc=roc_auc_score(y, p),
                bss=1 - brier_score_loss(y, p) / (y.mean() * (1 - y.mean())), calib_gap=p.mean() - y.mean())
rows = []
for (prot, fold, kind, cs, k), g in P.groupby(["protocol", "fold", "model", "covset", "horizon"]):
    for s, f in SUBS.items():
        rows.append(dict(protocol=prot, fold=fold, model=kind, covset=cs, horizon=k, subset=s, **mets(f(g))))
F = pd.DataFrame(rows); F.to_csv(OUT / "stage6f_fold_metrics.csv", index=False)
summ = F.groupby(["protocol", "model", "covset", "horizon", "subset"])[["n", "base", "pr_auc", "roc_auc", "bss", "calib_gap"]].mean().round(4)
summ.to_csv(OUT / "stage6f_summary.csv")
ll = LL.groupby(["protocol", "fold", "model", "covset"]).ll.mean().reset_index()
PAIRS = [("DR", "D"), ("DP", "D"), ("DRP", "DP"), ("DRP", "DR"), ("DQ", "D"), ("DRQ", "DQ"), ("DN", "D"), ("DRN", "DN"),
         ("DS", "D"), ("DRS", "DS"), ("DRS", "DR"), ("DXR", "DX"), ("DX", "D"), ("DC", "D"), ("DR", "DC"), ("DCR", "DC")]
cmp = []
for kind in ("B1_tv", "A1_tv"):
    for A, B in PAIRS:
        for prot in ("grouped_cv", "loyo_2324", "loyo_2423"):
            a = ll[(ll.protocol == prot) & (ll.model == kind) & (ll.covset == A)].set_index("fold").ll
            b = ll[(ll.protocol == prot) & (ll.model == kind) & (ll.covset == B)].set_index("fold").ll
            if a.empty or b.empty: continue
            rec = dict(model=kind, A=A, B=B, protocol=prot, d_loglik=(a - b).mean(), frac_better_loglik=((a - b) > 0).mean())
            for s in SUBS:
                for k in (3, 7):
                    fa = F[(F.protocol == prot) & (F.model == kind) & (F.covset == A) & (F.horizon == k) & (F.subset == s)].set_index("fold")
                    fb = F[(F.protocol == prot) & (F.model == kind) & (F.covset == B) & (F.horizon == k) & (F.subset == s)].set_index("fold")
                    rec[f"{s}_d_pr_H{k}"] = (fa.pr_auc - fb.pr_auc).mean(); rec[f"{s}_frac_pr_H{k}"] = ((fa.pr_auc - fb.pr_auc) > 0).mean()
                    rec[f"{s}_d_bss_H{k}"] = (fa.bss - fb.bss).mean()
            cmp.append(rec)
pd.DataFrame(cmp).to_csv(OUT / "stage6f_pairwise.csv", index=False)

# loglik bootstrap for LOYO (plot clusters), B1
meta = P.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID
bt = []
for prot in ("loyo_2324", "loyo_2423"):
    for A, B in PAIRS:
        la = LL[(LL.protocol == prot) & (LL.model == "B1_tv") & (LL.covset == A)].set_index("leaf_UID").ll
        lb = LL[(LL.protocol == prot) & (LL.model == "B1_tv") & (LL.covset == B)].set_index("leaf_UID").ll.loc[la.index]
        d = (la - lb).values; pl = meta.loc[la.index].values; up = np.unique(pl); gi = {p: np.flatnonzero(pl == p) for p in up}
        rng = np.random.default_rng(SEED); bs = np.array([d[np.concatenate([gi[p] for p in rng.choice(up, len(up))])].mean() for _ in range(2000)])
        bt.append(dict(protocol=prot, A=A, B=B, d_loglik=d.mean(), ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5),
                       p_value=min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()))))
BT = pd.DataFrame(bt); BT["p_holm"] = BT.groupby("protocol").p_value.transform(lambda p: holm(p.tolist()))
BT.to_csv(OUT / "stage6f_loyo_loglik_bootstrap.csv", index=False)

# within-day matched
def strat_auc(h):
    num = den = 0.0
    for _, g in h.groupby(["year", "doy"]):
        if len(g) >= 15 and g.y.nunique() == 2: num += len(g) * roc_auc_score(g.y, g.risk); den += len(g)
    return (num / den if den else np.nan), den
MATCH = [("DR", "D"), ("DP", "D"), ("DRP", "DP"), ("DS", "D"), ("DRS", "DS"), ("DC", "D"), ("DR", "DC")]
mt = []
for prot in ("grouped_cv", "loyo_2324", "loyo_2423"):
    q = P[(P.protocol == prot) & (P.model == "B1_tv")]
    if prot == "grouped_cv": q = q[q.fold.str.startswith("r0")]
    for k in (3, 7):
        for stratum, sub in (("day", q), ("day_placl0", q[q.placl0]), ("day_trt0FI1", q[q.trt == "0FI1"])):
            qk = sub[sub.horizon == k]
            for A, B in MATCH:
                a = qk[qk.covset == A].set_index("sample_id"); b = qk[qk.covset == B].set_index("sample_id").loc[a.index]
                xa, n = strat_auc(a); xb, _ = strat_auc(b)
                plots = a.plot_UID.unique(); pi = {p: np.flatnonzero(a.plot_UID.values == p) for p in plots}; rng = np.random.default_rng(SEED); bs = []
                for _ in range(1000):
                    s = np.concatenate([pi[p] for p in rng.choice(plots, len(plots))]); u, _ = strat_auc(a.iloc[s]); v, _ = strat_auc(b.iloc[s]); bs.append(u - v)
                bs = np.array(bs); bs = bs[np.isfinite(bs)]
                n_days = sum(1 for _, g in a.groupby(["year", "doy"]) if len(g) >= 15 and g.y.nunique() == 2)
                mt.append(dict(protocol=prot, horizon=k, stratum=stratum, A=A, B=B, n_origins_in_strata=int(n), n_days=n_days, auc_A=xa, auc_B=xb,
                               delta=xa - xb, ci_lo=np.percentile(bs, 2.5) if len(bs) else np.nan, ci_hi=np.percentile(bs, 97.5) if len(bs) else np.nan,
                               p_value=min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean())) if len(bs) else np.nan))
M = pd.DataFrame(mt); M["p_holm"] = M.groupby(["protocol", "stratum"]).p_value.transform(lambda p: holm(p.fillna(1).tolist()))
M.to_csv(OUT / "stage6f_within_day_matched.csv", index=False)

# decision curve (net benefit)
dc = []
for prot in ("grouped_cv", "loyo_2324", "loyo_2423"):
    q = P[(P.protocol == prot) & (P.model == "B1_tv") & P.covset.isin(["D", "DR", "DRP", "DS", "DRS"])]
    if prot == "grouped_cv": q = q[q.fold.str.startswith("r0")]
    for (cs, k), g in q[q.horizon.isin([3, 7])].groupby(["covset", "horizon"]):
        y, p = g.y.to_numpy(int), g.risk.to_numpy(); n = len(y); prev = y.mean()
        for t in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
            tp = ((p >= t) & (y == 1)).sum() / n; fp = ((p >= t) & (y == 0)).sum() / n; w = t / (1 - t)
            dc.append(dict(protocol=prot, covset=cs, horizon=k, threshold=t, net_benefit=tp - fp * w, nb_treat_all=prev - (1 - prev) * w,
                           share_flagged=(p >= t).mean()))
pd.DataFrame(dc).to_csv(OUT / "stage6f_decision_curve.csv", index=False)
print("ok")
