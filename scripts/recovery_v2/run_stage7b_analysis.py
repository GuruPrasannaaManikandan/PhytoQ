"""recovery_v2 Stage 7b: analysis of the Stage 7 simulated-VQC survival heads against classical controls and the frozen reference.

Pre-specified comparisons (per survival model, lambda, mode): vqc vs lin, tanh, mlp, trig, vqc_frozen; vqc vs DR (reference);
vqc|replace vs D (does the circuit carry image information at all). Protocols reported separately.
  - per-leaf held-out log-likelihood, selected init seed. Grouped CV: repeat r0 pooled (each leaf predicted exactly once) for the
    plot-cluster bootstrap (B=2000, Holm within protocol x model x lambda x mode); all 25 folds for fold-share descriptives.
  - equivalence (TOST-style): pre-specified margin |delta log-lik per leaf| < 0.05; 'equivalent' if the 90% bootstrap CI is
    inside (-0.05, 0.05).
  - PR-AUC / ROC-AUC / BSS on all, certain and PLACL==0 subsets; calibration slope; within-day stratified AUC (H3, H7).
  - initialisation sensitivity: SD across the 5 init seeds of per-fold held-out log-likelihood.
  - optimisation diagnostics: gradient norms by parameter group at init and convergence; circuit-parameter displacement.
"""
from pathlib import Path
import sys
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.linear_model import LogisticRegression
from src.recovery.r1 import SEED, holm
OUT = ROOT / "runs/recovery_v2/stage7"
P = pd.read_csv(OUT / "stage7_predictions.csv.gz"); P = P[P.y.notna()]
LL = pd.read_csv(OUT / "stage7_leaf_loglik.csv.gz"); D = pd.read_csv(OUT / "stage7_fit_diagnostics.csv")
SUBS = {"all": lambda d: d, "certain": lambda d: d[d.interval != "ambiguous"], "placl0": lambda d: d[d.placl0]}
PROTS = ("grouped_cv", "loyo_2324", "loyo_2423"); MARGIN = 0.05


def mets(h):
    y, p = h.y.to_numpy(int), h.risk.to_numpy()
    if y.min() == y.max(): return dict(n=len(h))
    lp = np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
    slope = LogisticRegression(C=1e6).fit(lp[:, None], y).coef_[0, 0]
    return dict(n=len(h), base=y.mean(), pr_auc=average_precision_score(y, p), roc_auc=roc_auc_score(y, p),
                bss=1 - brier_score_loss(y, p) / (y.mean() * (1 - y.mean())), calib_gap=p.mean() - y.mean(), calib_slope=slope)


rows = []
for (prot, fold, kind, cs, k), g in P.groupby(["protocol", "fold", "model", "covset", "horizon"]):
    for s, f in SUBS.items():
        rows.append(dict(protocol=prot, fold=fold, model=kind, covset=cs, horizon=k, subset=s, **mets(f(g))))
F = pd.DataFrame(rows); F.to_csv(OUT / "stage7b_fold_metrics.csv", index=False)
F.groupby(["protocol", "model", "covset", "horizon", "subset"])[["n", "base", "pr_auc", "roc_auc", "bss", "calib_gap", "calib_slope"]] \
 .mean().round(4).to_csv(OUT / "stage7b_summary.csv")

sel = LL[LL.selected]
fold_ll = sel.groupby(["protocol", "fold", "model", "covset"]).ll.mean().reset_index()
fold_ll.groupby(["protocol", "model", "covset"]).ll.agg(["mean", "std"]).round(4).to_csv(OUT / "stage7b_loglik_summary.csv")
# initialisation sensitivity
seedsd = LL[LL.seed >= 0].groupby(["protocol", "fold", "model", "covset", "seed"]).ll.mean().groupby(["protocol", "fold", "model", "covset"]) \
    .agg(["std", "min", "max"]).reset_index()
seedsd.groupby(["protocol", "model", "covset"])[["std", "min", "max"]].mean().round(4).rename(
    columns={"std": "mean_seed_sd", "min": "mean_worst_seed", "max": "mean_best_seed"}).to_csv(OUT / "stage7b_init_seed_sensitivity.csv")

plot_of = P.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID
pairs = []
for kind, lam in (("B1_tv", "1"), ("A1_tv", "1"), ("B1_tv", "10")):
    for mode in ("replace", "add"):
        q = f"vqc|{mode}|l{lam}"
        ctrls = ["lin", "tanh", "mlp", "trig", "vqc_frozen"] if (kind, lam) == ("B1_tv", "1") else ["lin", "mlp", "trig"]
        pairs += [(kind, q, f"{c}|{mode}|l{lam}") for c in ctrls] + [(kind, q, "DR")]
        if mode == "replace": pairs.append((kind, q, "D"))
for kind in ("B1_tv", "A1_tv"):
    pairs.append((kind, "DR", "D"))
bt = []
for kind, A, B in pairs:
    for prot in PROTS:
        fa = fold_ll[(fold_ll.protocol == prot) & (fold_ll.model == kind) & (fold_ll.covset == A)].set_index("fold").ll
        fb = fold_ll[(fold_ll.protocol == prot) & (fold_ll.model == kind) & (fold_ll.covset == B)].set_index("fold").ll
        if fa.empty or fb.empty: continue
        s = sel[(sel.protocol == prot) & (sel.model == kind)]
        if prot == "grouped_cv": s = s[s.fold.str.startswith("r0")]
        la = s[s.covset == A].set_index("leaf_UID").ll; lb = s[s.covset == B].set_index("leaf_UID").ll.loc[la.index]
        d = (la - lb).values; pl = plot_of.loc[la.index].values; up = np.unique(pl); gi = {p: np.flatnonzero(pl == p) for p in up}
        rng = np.random.default_rng(SEED); bs = np.array([d[np.concatenate([gi[p] for p in rng.choice(up, len(up))])].mean() for _ in range(2000)])
        lo90, hi90 = np.percentile(bs, [5, 95])
        bt.append(dict(model=kind, A=A, B=B, protocol=prot, n_leaves=len(d), d_loglik_folds=(fa - fb).mean(), frac_folds_better=((fa - fb) > 0).mean(),
                       d_loglik=d.mean(), ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5), ci90_lo=lo90, ci90_hi=hi90,
                       equivalent_within_0p05=bool(lo90 > -MARGIN and hi90 < MARGIN),
                       p_value=min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()))))
BT = pd.DataFrame(bt)
BT["family"] = BT.model + "|" + BT.A.str.split("|").str[1:].str.join("|").fillna("")
BT["p_holm"] = BT.groupby(["protocol", "family"]).p_value.transform(lambda p: holm(p.tolist()))
for kch in (3, 7):
    for s in ("all", "placl0"):
        def dpr(r):
            fa = F[(F.protocol == r.protocol) & (F.model == r.model) & (F.covset == r.A) & (F.horizon == kch) & (F.subset == s)].set_index("fold")
            fb = F[(F.protocol == r.protocol) & (F.model == r.model) & (F.covset == r.B) & (F.horizon == kch) & (F.subset == s)].set_index("fold")
            return (fa.pr_auc - fb.pr_auc).mean()
        BT[f"{s}_d_pr_H{kch}"] = BT.apply(dpr, axis=1)
BT.to_csv(OUT / "stage7b_pairwise.csv", index=False)


def strat_auc(h):
    num = den = 0.0
    for _, g in h.groupby(["year", "doy"]):
        if len(g) >= 15 and g.y.nunique() == 2: num += len(g) * roc_auc_score(g.y, g.risk); den += len(g)
    return (num / den if den else np.nan), den


mt = []
for prot in PROTS:
    q = P[(P.protocol == prot) & (P.model == "B1_tv")]
    if prot == "grouped_cv": q = q[q.fold.str.startswith("r0")]
    for k in (3, 7):
        qk = q[q.horizon == k]
        for A, B in [("vqc|replace|l1", c) for c in ("lin|replace|l1", "trig|replace|l1", "mlp|replace|l1", "DR", "D")] + \
                    [("vqc|add|l1", c) for c in ("trig|add|l1", "DR")]:
            a = qk[qk.covset == A].set_index("sample_id"); b = qk[qk.covset == B].set_index("sample_id").loc[a.index]
            xa, n = strat_auc(a); xb, _ = strat_auc(b)
            plots = a.plot_UID.unique(); pi = {p: np.flatnonzero(a.plot_UID.values == p) for p in plots}; rng = np.random.default_rng(SEED); bs = []
            for _ in range(1000):
                s = np.concatenate([pi[p] for p in rng.choice(plots, len(plots))]); u, _ = strat_auc(a.iloc[s]); v, _ = strat_auc(b.iloc[s]); bs.append(u - v)
            bs = np.array(bs); bs = bs[np.isfinite(bs)]
            mt.append(dict(protocol=prot, horizon=k, A=A, B=B, n_origins_in_strata=int(n), auc_A=xa, auc_B=xb, delta=xa - xb,
                           ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5), p_value=min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()))))
M = pd.DataFrame(mt); M["p_holm"] = M.groupby("protocol").p_value.transform(lambda p: holm(p.tolist()))
M.to_csv(OUT / "stage7b_within_day_matched.csv", index=False)

gcols = [c for c in D.columns if c.startswith("g_")]
D.groupby(["protocol", "model", "covset"])[["train_obj", "seconds", "pc_evr", "n_head_params", "n_readout", "theta_change", "theta_change_effective"] + gcols] \
 .agg(["mean", "std"]).round(5).to_csv(OUT / "stage7b_fit_diagnostics_summary.csv")
print("ok")
