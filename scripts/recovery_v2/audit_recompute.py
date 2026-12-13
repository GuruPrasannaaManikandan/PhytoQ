"""recovery_v2 Stage A audit: INDEPENDENT recomputation of key reported numbers from preserved raw artifacts.

Independence: metrics are re-implemented here (average precision, rank AUC, stratified AUC, Brier skill, cluster bootstrap)
and do not import the Stage 5-8 analysis scripts. Inputs are raw prediction / per-leaf log-likelihood files and the tracked
observation table. No model is fitted. Each reported value is listed with the document location it was published in.
Output: docs/recovery_v2/audit/recompute_vs_reported.csv
"""
from pathlib import Path
import sys
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
RV = ROOT / "runs/recovery_v2"; OUT = ROOT / "docs/recovery_v2/audit"; OUT.mkdir(parents=True, exist_ok=True)
SEED = 20261211


# ---------------------------------------------------------------- independent metric implementations
def ap(y, s):
    o = np.argsort(-s, kind="mergesort"); y, s = y[o], s[o]
    last = np.r_[np.flatnonzero(np.diff(s)), len(s) - 1]          # last index of each distinct score
    tp = np.cumsum(y)[last]; fp = (last + 1) - tp
    prec = tp / (tp + fp); rec = tp / y.sum()
    return float(np.sum(np.diff(np.r_[0, rec]) * prec))


def auc(y, s):
    r = pd.Series(s).rank().to_numpy(); n1 = y.sum(); n0 = len(y) - n1
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def strat_auc(d):
    num = den = 0.0
    for _, g in d.groupby(["year", "doy"]):
        y = g.y.to_numpy(int)
        if len(g) >= 15 and 0 < y.sum() < len(y):
            num += len(g) * auc(y, g.risk.to_numpy()); den += len(g)
    return num / den if den else np.nan


def bss(y, p):
    return 1 - np.mean((p - y) ** 2) / (y.mean() * (1 - y.mean()))


def cluster_boot(stat, plots, B, seed=SEED):
    up = np.unique(plots); idx = {p: np.flatnonzero(plots == p) for p in up}; rng = np.random.default_rng(seed); out = []
    for _ in range(B):
        out.append(stat(np.concatenate([idx[p] for p in rng.choice(up, len(up))])))
    out = np.array(out, float); out = out[np.isfinite(out)]
    return np.percentile(out, 2.5), np.percentile(out, 97.5)


# ---------------------------------------------------------------- loaders
def preds(f, **flt):
    d = pd.read_csv(RV / f); d = d[d.y.notna()]
    for k, v in flt.items(): d = d[d[k] == v]
    return d


def fold_pr(d, cs, k, sub=None):
    q = d[(d.covset == cs) & (d.horizon == k)]
    if sub is not None: q = q[sub(q)]
    return q.groupby("fold").apply(lambda g: ap(g.y.to_numpy(int), g.risk.to_numpy()) if 0 < g.y.sum() < len(g) else np.nan)


rows = []
def rec(claim, reported, value, src, doc, tol=0.0015, note=""):
    diff = None if reported is None else abs(value - reported)
    status = "n/a" if reported is None else ("match" if diff <= tol else "DISCREPANCY")
    rows.append(dict(claim=claim, reported=reported, recomputed=round(float(value), 4), abs_diff=None if diff is None else round(diff, 4),
                     tolerance=tol, status=status, source_artifact=src, reported_in=doc, note=note))


# ---------------------------------------------------------------- cohort facts (tracked observation table)
obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
obs["ts"] = pd.to_datetime(obs.timestamp); obs = obs.sort_values(["leaf_UID", "ts"])
first = obs.groupby("leaf_UID").head(1)
src_obs = "data/processed/metadata/eth_739194_leaf_observations_normalized.csv"
rec("Leaves in normalised table", 1029, obs.leaf_UID.nunique(), src_obs, "doc 02 / summary")
rec("Observations in normalised table", 11768, len(obs), src_obs, "doc 02 / summary")
atrisk = set(first[first.n_lesion == 0].leaf_UID); rec("At-risk leaves (lesion-free at first image)", 461, len(atrisk), src_obs, "doc 14 / 05 §1")
ev = obs[obs.leaf_UID.isin(atrisk) & (obs.n_lesion > 0)].groupby("leaf_UID").head(1)
rec("At-risk leaves with a detected lesion during follow-up", 456, len(ev), src_obs, "doc 14")
rec("Share of first-lesion images with pycnidia (n_pycn>0)", 0.34, (ev.n_pycn > 0).mean(), src_obs, "doc 05 §8", tol=0.01)
S = pd.read_csv(RV / "recovery_v2_samples_full_cohort.csv"); src_S = "runs/recovery_v2/recovery_v2_samples_full_cohort.csv"
rec("Lesion-free origins", 2023, len(S), src_S, "doc 05 §1"); rec("Plots with origins", 81, S.plot_UID.nunique(), src_S, "doc 05 §1")
seg = S[["file_id"]].merge(obs[["file_id", "placl", "la_damaged_f", "n_lesion"]], on="file_id", how="left")
rec("PLACL=0 origins", 755, (seg.placl == 0).sum(), src_S + " + " + src_obs, "doc 05 §4.3")
rec("Share of origins with PLACL>0", 0.627, (seg.placl > 0).mean(), src_S, "doc 05 §4.4", tol=0.001)
rec("Spearman PLACL vs la_damaged_f at origins", 0.93, seg[["placl", "la_damaged_f"]].corr("spearman").iloc[0, 1], src_S, "doc 05 §4.4", tol=0.005)
o2 = obs.copy(); o2["next_placl"] = o2.groupby("leaf_UID").placl.shift(-1); o2["next_les"] = o2.groupby("leaf_UID").n_lesion.shift(-1)
oo = S[["file_id"]].merge(o2[["file_id", "placl", "next_placl", "next_les"]], on="file_id").dropna()
rec("P(next PLACL>0 | PLACL>0 at origin)", 0.898, (oo[oo.placl > 0].next_placl > 0).mean(), src_obs, "doc 05 §4.4", tol=0.002)
rec("P(lesion at next image | PLACL>0)", 0.305, (oo[oo.placl > 0].next_les > 0).mean(), src_obs, "doc 05 §4.4", tol=0.002)
rec("P(lesion at next image | PLACL=0)", 0.091, (oo[oo.placl == 0].next_les > 0).mean(), src_obs, "doc 05 §4.4", tol=0.002)

# ---------------------------------------------------------------- Stage 6b: required comparisons (doc 05 §2)
f6b = "runs/recovery_v2/stage6/stage6b_predictions.csv.gz"; P6 = preds("stage6/stage6b_predictions.csv.gz", model="B1_tv")
L6 = pd.read_csv(RV / "stage6/stage6b_leaf_loglik.csv")
REP = {("grouped_cv", "D"): (0.606, 0.814, 0.907, -2.348), ("grouped_cv", "R"): (0.654, 0.823, 0.914, -2.208),
       ("grouped_cv", "E"): (0.640, 0.824, 0.910, -2.308), ("grouped_cv", "DR"): (0.648, 0.826, 0.916, -2.232),
       ("grouped_cv", "DE"): (0.638, 0.831, 0.919, -2.288), ("grouped_cv", "cal"): (0.592, 0.794, 0.887, -2.380),
       ("loyo_2324", "D"): (0.725, 0.898, 0.928, -2.506), ("loyo_2324", "R"): (0.690, 0.850, 0.924, -2.129),
       ("loyo_2324", "DR"): (0.687, 0.849, 0.907, -2.513), ("loyo_2324", "E"): (0.506, 0.641, 0.698, -3.106),
       ("loyo_2423", "D"): (0.485, 0.707, 0.850, -3.446), ("loyo_2423", "DR"): (0.504, 0.710, 0.851, -3.261),
       ("loyo_2324", "EXPL_DRW"): (0.691, 0.899, 0.964, -13.598), ("loyo_2423", "EXPL_DRW"): (0.305, 0.581, 0.783, -12.331)}
for (prot, cs), r in REP.items():
    d = P6[P6.protocol == prot]
    for k, v in zip((3, 5, 7), r[:3]):
        rec(f"6b B1 {cs} PR-AUC H{k} {prot}", v, fold_pr(d, cs, k).mean(), f6b, "doc 05 §2")
    ll = L6[(L6.protocol == prot) & (L6.model == "B1_tv") & (L6.covset == cs)].groupby("fold").ll.mean().mean()
    rec(f"6b B1 {cs} mean held-out loglik/leaf {prot}", r[3], ll, "runs/recovery_v2/stage6/stage6b_leaf_loglik.csv", "doc 05 §2")
cv = P6[P6.protocol == "grouped_cv"]
d = fold_pr(cv, "DR", 3) - fold_pr(cv, "D", 3)
rec("6b DR-D dPR-AUC H3 grouped CV", 0.042, d.mean(), f6b, "doc 05 §2"); rec("6b DR-D share folds better H3", 0.88, (d > 0).mean(), f6b, "doc 05 §2", tol=1e-9)
lf = L6[(L6.model == "B1_tv") & (L6.protocol == "grouped_cv")].groupby(["fold", "covset"]).ll.mean().unstack()
rec("6b DR-D dloglik grouped CV", 0.117, (lf.DR - lf.D).mean(), "stage6b_leaf_loglik.csv", "doc 05 §2")
rec("6b E-R dloglik grouped CV", -0.100, (lf.E - lf.R).mean(), "stage6b_leaf_loglik.csv", "doc 05 §2")

# ---------------------------------------------------------------- Stage 6e/6f: PLACL, PLACL0, image-calendar, within-day
f6e = "runs/recovery_v2/stage6/stage6e_predictions.csv.gz"; P6e = preds("stage6/stage6e_predictions.csv.gz", model="B1_tv")
L6e = pd.read_csv(RV / "stage6/stage6e_leaf_loglik.csv"); L6e = L6e[L6e.model == "B1_tv"]
cve = P6e[P6e.protocol == "grouped_cv"]
for cs, v in {"DP": 0.664, "DRP": 0.698, "DQ": 0.676, "DRQ": 0.704, "DC": 0.625, "DCR": 0.648}.items():
    rec(f"6e {cs} PR-AUC H3 grouped CV (all)", v, fold_pr(cve, cs, 3).mean(), f6e, "doc 05 §4.2 / 3.2")
p0 = lambda q: q.placl0.astype(bool)
for prot, v in {"grouped_cv": 0.012, "loyo_2324": -0.105, "loyo_2423": 0.020}.items():
    q = P6e[P6e.protocol == prot]
    rec(f"6e DR-D dPR-AUC H3 PLACL=0 {prot}", v, (fold_pr(q, "DR", 3, p0) - fold_pr(q, "D", 3, p0)).mean(), f6e, "doc 05 §4.3")
lfe = L6e[L6e.protocol == "grouped_cv"].groupby(["fold", "covset"]).ll.mean().unstack()
rec("6e DC-D dloglik grouped CV", 0.045, (lfe.DC - lfe.D).mean(), "stage6e_leaf_loglik.csv", "doc 05 §3.2")
rec("6e DR-DC dloglik grouped CV", 0.072, (lfe.DR - lfe.DC).mean(), "stage6e_leaf_loglik.csv", "doc 05 §3.2")
rec("6e DRP-DP dloglik grouped CV", 0.148, (lfe.DRP - lfe.DP).mean(), "stage6e_leaf_loglik.csv", "doc 05 §4.2")
plot_of = S.set_index("leaf_UID").plot_UID.groupby(level=0).first()
for prot, A, B, v, lo, hi in [("loyo_2324", "DP", "D", 0.338, 0.213, 0.464), ("loyo_2423", "DR", "D", 0.185, 0.073, 0.288)]:
    q = L6e[L6e.protocol == prot].pivot_table(index="leaf_UID", columns="covset", values="ll")
    dd = (q[A] - q[B]).to_numpy(); pl = plot_of.loc[q.index].to_numpy()
    c = cluster_boot(lambda i: dd[i].mean(), pl, 2000)
    rec(f"6f {A}-{B} dloglik {prot}", v, dd.mean(), "stage6e_leaf_loglik.csv", "doc 05 §4.2/§2")
    rec(f"6f {A}-{B} dloglik {prot} CI low", lo, c[0], "stage6e_leaf_loglik.csv", "doc 05", tol=0.02, note="independent bootstrap; CI tolerance 0.02")
    rec(f"6f {A}-{B} dloglik {prot} CI high", hi, c[1], "stage6e_leaf_loglik.csv", "doc 05", tol=0.02, note="independent bootstrap; CI tolerance 0.02")
r0 = cve[cve.fold.str.startswith("r0") & (cve.horizon == 3)]
for A, B, v, lo, hi in [("DR", "D", 0.041, 0.007, 0.092), ("DP", "D", 0.076, 0.036, 0.142), ("DS", "D", 0.090, 0.054, 0.146),
                        ("DRP", "DP", 0.008, -0.025, 0.039), ("DRS", "DS", 0.009, -0.019, 0.042), ("DC", "D", 0.020, -0.012, 0.067)]:
    a = r0[r0.covset == A].set_index("sample_id"); b = r0[r0.covset == B].set_index("sample_id").loc[a.index]
    pl = a.plot_UID.to_numpy()
    c = cluster_boot(lambda i: strat_auc(a.iloc[i]) - strat_auc(b.iloc[i]), pl, 1000)
    rec(f"6f within-day stratified AUC {A}-{B} H3 grouped CV", v, strat_auc(a) - strat_auc(b), f6e, "doc 05 §4.1")
    rec(f"  CI low", lo, c[0], f6e, "doc 05 §4.1", tol=0.02, note="independent bootstrap")
    rec(f"  CI high", hi, c[1], f6e, "doc 05 §4.1", tol=0.02, note="independent bootstrap")
rec("within-day strata origins grouped CV r0 H3", 1767,
    sum(len(g) for _, g in r0[r0.covset == "D"].groupby(["year", "doy"]) if len(g) >= 15 and 0 < g.y.sum() < len(g)), f6e, "doc 05 §4.1", tol=0)

# calibration (doc 05 §5): CV r0 by test year, LOYO
cr = P6[(P6.covset == "DR") & ((P6.protocol != "grouped_cv") | P6.fold.str.startswith("r0"))]
for prot, yr, k, v in [("grouped_cv", 2024, 3, 0.286), ("grouped_cv", 2023, 3, -0.051), ("loyo_2324", 2024, 3, 0.103), ("loyo_2423", 2023, 7, -1.218)]:
    g = cr[(cr.protocol == prot) & (cr.year == yr) & (cr.horizon == k)]
    rec(f"6d BSS DR H{k} {prot} test {yr}", v, bss(g.y.to_numpy(), g.risk.to_numpy()), f6b, "doc 05 §5", tol=0.002)

# ---------------------------------------------------------------- Stage 7
L7 = pd.read_csv(RV / "stage7/stage7_leaf_loglik.csv.gz"); s7 = L7[L7.selected]
for prot, A, B, v in [("grouped_cv", "vqc|add|l1", "DR", -0.075), ("loyo_2423", "vqc|add|l1", "DR", -0.170), ("grouped_cv", "vqc|replace|l1", "lin|replace|l1", -0.089),
                      ("loyo_2423", "vqc|replace|l1", "lin|replace|l1", -0.520), ("loyo_2423", "vqc|add|l10", "trig|add|l10", 0.057)]:
    q = s7[(s7.protocol == prot) & (s7.model == "B1_tv")]
    if prot == "grouped_cv": q = q[q.fold.str.startswith("r0")]
    q = q.pivot_table(index="leaf_UID", columns="covset", values="ll")
    rec(f"7b {A} - {B} dloglik {prot} (B1)", v, (q[A] - q[B]).mean(), "runs/recovery_v2/stage7/stage7_leaf_loglik.csv.gz", "doc 06 §4.1")
f7 = s7.groupby(["protocol", "fold", "model", "covset"]).ll.mean().reset_index()
rec("7 B1 vqc|replace|l1 fold-mean loglik grouped CV", -2.414, f7[(f7.protocol == "grouped_cv") & (f7.model == "B1_tv") & (f7.covset == "vqc|replace|l1")].ll.mean(), "stage7_leaf_loglik.csv.gz", "chat/doc 06 §4.2 context")
sd = L7[(L7.seed >= 0) & (L7.model == "B1_tv") & (L7.protocol == "grouped_cv")].groupby(["fold", "covset", "seed"]).ll.mean().groupby(["fold", "covset"]).std().groupby("covset").mean()
rec("7 seed SD vqc|replace|l1 grouped CV", 0.047, sd["vqc|replace|l1"], "stage7_leaf_loglik.csv.gz", "doc 06 §4.4", tol=0.001)
rec("7 seed SD lin|replace|l1 grouped CV", 0.014, sd["lin|replace|l1"], "stage7_leaf_loglik.csv.gz", "doc 06 §4.4 (range 0.005-0.017)", tol=0.001)
D7 = pd.read_csv(RV / "stage7/stage7_fit_diagnostics.csv"); q = D7[(D7.model == "B1_tv") & (D7.covset == "vqc|replace|l1")]
rec("7 median ||theta-theta0|| effective (B1 vqc replace l1)", 2.6406, q.theta_change_effective.median(), "stage7_fit_diagnostics.csv", "doc 06 §4.4 (2.6)", tol=0.001)
rec("7 median grad-norm theta at init", 1.6832, q.g_init_theta.median(), "stage7_fit_diagnostics.csv", "doc 06 §4.4 (1.68)", tol=0.001)

# ---------------------------------------------------------------- Stage 8
L8 = pd.read_csv(RV / "stage8/stage8_leaf_loglik.csv.gz"); L8 = L8[L8.model == "B1_tv"]
def d8(prot, A, B, fa="tuned", fb="tuned"):
    q = L8[L8.protocol == prot]
    if prot == "grouped_cv": q = q[q.fold.str.startswith("r0")]
    a = q[(q.covset == A) & (q.fit == fa)].set_index("leaf_UID").ll; b = q[(q.covset == B) & (q.fit == fb)].set_index("leaf_UID").ll
    return (a - b.loc[a.index]).mean()
rec("8 DR tuned - DR lambda1 grouped CV (r0 leaf)", 0.100, d8("grouped_cv", "DR", "DR", "tuned", "lambda1"), "runs/recovery_v2/stage8/stage8_leaf_loglik.csv.gz", "doc 07 §B2")
rec("8 DR tuned - DR lambda1 2023->2024", 0.372, d8("loyo_2324", "DR", "DR", "tuned", "lambda1"), "stage8_leaf_loglik.csv.gz", "doc 07 §B2")
rec("8 tuned DR-D grouped CV (r0 leaf)", 0.112, d8("grouped_cv", "DR", "D"), "stage8_leaf_loglik.csv.gz", "doc 07 §B3")
rec("8 tuned DR-D 2023->2024", 0.170, d8("loyo_2324", "DR", "D"), "stage8_leaf_loglik.csv.gz", "doc 07 §B3")
rec("8 tuned DR-D 2024->2023", 0.631, d8("loyo_2423", "DR", "D"), "stage8_leaf_loglik.csv.gz", "doc 07 §B3")
f8 = L8[(L8.protocol == "grouped_cv") & (L8.fit == "tuned") & (L8.covset == "DR")].groupby("fold").ll.mean().mean()
rec("8 tuned DR fold-mean loglik grouped CV", -2.208, f8, "stage8_leaf_loglik.csv.gz", "doc 07 / doc 06 §5 addendum")
sel = pd.read_csv(RV / "stage8/stage8_lambda_selection.csv")
rec("8 median selected lambda B1 DR grouped CV", 10, sel[(sel.model == "B1_tv") & (sel.covset == "DR") & (sel.protocol == "grouped_cv")].lam_selected.median(), "stage8_lambda_selection.csv", "doc 07 §B1", tol=0)
P8 = preds("stage8/stage8_predictions.csv.gz", model="B1_tv"); r8 = P8[(P8.protocol == "grouped_cv") & P8.fold.str.startswith("r0") & (P8.horizon == 3) & (P8.fit == "tuned")]
a = r8[r8.covset == "DR"].set_index("sample_id"); b = r8[r8.covset == "D"].set_index("sample_id").loc[a.index]
rec("8 tuned within-day stratified AUC DR-D H3 grouped CV", 0.029, strat_auc(a) - strat_auc(b), "stage8_predictions.csv.gz", "doc 07 §B3")

R = pd.DataFrame(rows); R.to_csv(OUT / "recompute_vs_reported.csv", index=False)
print(R.status.value_counts().to_dict()); print(R[R.status == "DISCREPANCY"].to_string())
