"""recovery_v2 Stage C analysis (doc 11 Part A, A5-A7). Reads runs/recovery_v2/stageC/stageC_{fits,leaf_loglik,predictions}.

Log-lik contrasts: per-leaf held-out interval log-lik (grouped CV: mean over the 5 repeats); plot-cluster bootstrap,
B = 20,000 (seed 20261211), percentile 95%/90% CI, two-sided bootstrap p; Holm within each pre-registered family.
Binary readouts (A5): certain subset primary (certain_pos / certain_neg / censored with a determinable 0), bounds with
ambiguous labels set to 0 and to 1; grouped CV uses repeat r0 (each origin predicted once).
Selection (A7) applied mechanically.
"""
from pathlib import Path
import sys, json
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.linear_model import LogisticRegression
from src.recovery.r1 import SEED, holm

OUT = ROOT / "runs/recovery_v2/stageC"
F = pd.read_csv(OUT / "stageC_fits.csv"); L = pd.read_csv(OUT / "stageC_leaf_loglik.csv.gz"); PR = pd.read_csv(OUT / "stageC_predictions.csv.gz")
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv", usecols=["file_id", "placl"])
S["placl0"] = S[["file_id"]].merge(obs, on="file_id", how="left").placl.eq(0).values
plot_of = S.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID
event_of = S.groupby("leaf_UID").event.any()
PROTS = ("grouped_cv", "loyo_2324", "loyo_2423"); M1, M2 = 0.03, 0.05; B = 20000; B_BIN = 2000
KEY = ["family", "model", "covset", "timescale", "protocol"]
leaf = L.groupby(KEY + ["leaf_UID"]).ll.mean()
s8 = pd.read_csv(ROOT / "runs/recovery_v2/stage8/stage8_leaf_loglik.csv.gz"); s8 = s8[s8.fit == "tuned"]
leaf8 = s8.groupby(["model", "covset", "protocol", "leaf_UID"]).ll.mean()


def get(key, prot):
    p = key.split("|")
    return leaf8.loc[(p[1], p[2], prot)] if p[0] == "stage8" else leaf.loc[tuple(p) + (prot,)]


def boot(d, leaves, nb=B):
    pl = plot_of.loc[leaves].values; up = np.unique(pl); pos = {p: i for i, p in enumerate(up)}
    pi = np.array([pos[p] for p in pl]); sums = np.bincount(pi, weights=d, minlength=len(up)); cnt = np.bincount(pi, minlength=len(up))
    rng = np.random.default_rng(SEED); out = np.empty(nb)
    for b in range(nb):
        k = np.searchsorted(up, rng.choice(up, len(up))); out[b] = sums[k].sum() / cnt[k].sum()
    return out


def compare(family, contrast, A, Bk, prot):
    a, b = get(A, prot), get(Bk, prot); idx = a.index.intersection(b.index)
    d = (a.loc[idx] - b.loc[idx]).values; bs = boot(d, idx)
    lo90, hi90 = np.percentile(bs, [5, 95])
    nf = int(F[(F.protocol == prot)].fold.nunique()) if prot == "grouped_cv" else 1
    return dict(family=family, protocol=prot, contrast=contrast, A_key=A, B_key=Bk, n_leaves=len(idx), n_events=int(event_of.loc[idx].sum()),
                n_censored=int((~event_of.loc[idx]).sum()), n_plots=int(plot_of.loc[idx].nunique()), n_outer_folds=nf, ll_A=a.loc[idx].mean(), ll_B=b.loc[idx].mean(),
                delta=d.mean(), ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5), ci90_lo=lo90, ci90_hi=hi90,
                equiv_0p03=bool(lo90 > -M1 and hi90 < M1), equiv_0p05=bool(lo90 > -M2 and hi90 < M2),
                p_value=max(1.0 / B, min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()))), B_boot=B)


m = lambda mod, cs, fam="main", ts="cal": f"{fam}|{mod}|{cs}|{ts}"
PRIMARY = [("1 D-cal", m("B1_tv", "D"), m("B1_tv", "cal")), ("2 X-cal", m("B1_tv", "X"), m("B1_tv", "cal")), ("3 R-cal", m("B1_tv", "R"), m("B1_tv", "cal")),
           ("4 DR-D", m("B1_tv", "DR"), m("B1_tv", "D")), ("5 E-R", m("B1_tv", "E"), m("B1_tv", "R")), ("6 P-cal", m("B1_tv", "P"), m("B1_tv", "cal")),
           ("7 RP-P", m("B1_tv", "RP"), m("B1_tv", "P")), ("8 DXR-DR", m("B1_tv", "DXR"), m("B1_tv", "DR")), ("9 DXRE-DXR", m("B1_tv", "DXRE"), m("B1_tv", "DXR")),
           ("10 DR decoupled-coupled", m("B1_tv", "DR"), "stage8|B1_tv|DR"), ("11 cal decoupled-coupled", m("B1_tv", "cal"), "stage8|B1_tv|cal"),
           ("12 DR B1-A1", m("B1_tv", "DR"), m("A1_tv", "DR")), ("13 cal B1-A1", m("B1_tv", "cal"), m("A1_tv", "cal"))]
A1SET = [(c.replace(" ", " A1:", 1), a.replace("B1_tv", "A1_tv"), b.replace("B1_tv", "A1_tv")) for c, a, b in PRIMARY[:11]]
GROUPS = ["yellowing", "greenness", "colour_distribution", "heterogeneity", "geometry", "change", "placl", "segmenter_other", "resnet"]

rows = []
for prot in PROTS:
    fam = "primary" if prot == "grouped_cv" else f"S1|{prot}"
    rows += [compare(fam, c, a, b, prot) for c, a, b in PRIMARY]
    rows += [compare(f"S2|{prot}", c, a, b, prot) for c, a, b in A1SET]
    rows += [compare(f"S3|{prot}", f"D+{g} - D", m("B1_tv", f"D+{g}", "group"), m("B1_tv", "D"), prot) for g in GROUPS]
    rows += [compare(f"S4|{prot}", f"{cs}: heading - calendar (complete-case)", m("B1_tv", cs, "hd_cc", "hd"), m("B1_tv", cs, "hd_cc", "cal"), prot) for cs in ("cal", "D", "R", "DR")]
    rows += [compare(f"S4imp|{prot}", f"{cs}: heading - calendar (imputed)", m("B1_tv", cs, "hd_imp", "hd"), m("B1_tv", cs, "hd_imp", "cal"), prot) for cs in ("cal", "DR")]
C = pd.DataFrame(rows)
for (fam, prot), g in C.groupby(["family", "protocol"]): C.loc[g.index, "p_holm"] = holm(g.p_value.tolist())
C.to_csv(OUT / "stageC_comparisons.csv", index=False)

# reproducibility check: hd_imp calendar-time fits are the same specification as main B1 cal / DR
rep = {cs: float((L[(L.family == "hd_imp") & (L.covset == cs) & (L.timescale == "cal")].set_index(["protocol", "fold", "leaf_UID"]).ll
                  - L[(L.family == "main") & (L.model == "B1_tv") & (L.covset == cs)].set_index(["protocol", "fold", "leaf_UID"]).ll).abs().max()) for cs in ("cal", "DR")}

# ---------------------------------------------------------------- binary readouts (A5)
P = PR.merge(S[["sample_id", "year", "doy", "leaf_UID", "plot_UID", "placl0"] + [f"label_H{k}" for k in (3, 5, 7)] + [f"interval_H{k}" for k in (3, 5, 7)]], on="sample_id")
P = P[(P.protocol != "grouped_cv") | P.fold.str.startswith("r0")].copy()
P["k"] = P[KEY].astype(str).agg("|".join, axis=1)


def calib(y, p):
    lp = np.log(np.clip(p, 1e-9, 1 - 1e-9) / np.clip(1 - p, 1e-9, 1))
    slope = LogisticRegression(penalty=None, max_iter=1000).fit(lp[:, None], y).coef_[0, 0]
    a = 0.0
    for _ in range(50):  # calibration-in-the-large: logit(y) ~ a + offset(lp)
        q = 1 / (1 + np.exp(-(a + lp))); a += (y - q).sum() / max((q * (1 - q)).sum(), 1e-12)
    bins = pd.qcut(p, 10, labels=False, duplicates="drop"); ece = sum(np.abs(y[bins == b].mean() - p[bins == b].mean()) * (bins == b).mean() for b in np.unique(bins))
    return a, slope, ece


def strat_auc(g, ycol, pcol):
    num = den = 0.0
    for _, h in g.groupby(["year", "doy"]):
        if len(h) >= 15 and h[ycol].nunique() == 2: num += len(h) * roc_auc_score(h[ycol], h[pcol]); den += len(h)
    return num / den if den else np.nan


def nb(y, p, t): return (((p >= t) & (y == 1)).sum() - ((p >= t) & (y == 0)).sum() * t / (1 - t)) / len(y)


dm = []
for (fam, mod, cs, ts, prot), g0 in P.groupby(KEY):
    for k in (3, 5, 7):
        st, lab, pc = g0[f"interval_H{k}"], g0[f"label_H{k}"], f"risk_H{k}"
        cert = st.isin(["certain_pos", "certain_neg"]) | ((st == "no_event") & (lab == 0))
        g = g0[cert].assign(y=lab[cert].astype(int)); y, p = g.y.to_numpy(), g[pc].to_numpy()
        amb = st == "ambiguous"; det = cert | amb
        lo = g0[det].assign(y=np.where(amb[det], 0, lab[det]).astype(int)); hi = g0[det].assign(y=np.where(amb[det], 1, lab[det]).astype(int))
        folds = [x for _, x in g.groupby("fold")]
        a_, s_, e_ = calib(y, p); base = y.mean()
        nbs = {f"nb_t{t:g}": nb(y, p, t) - max(0.0, base - (1 - base) * t / (1 - t)) for t in (0.2, 0.3, 0.4, 0.5, 0.6)}
        z = g[g.placl0]
        dm.append(dict(family=fam, model=mod, covset=cs, timescale=ts, protocol=prot, horizon=k, n_certain=len(g), n_ambiguous=int(amb.sum()), prevalence=base,
                       pr_auc=np.mean([average_precision_score(x.y, x[pc]) for x in folds]), roc_auc=np.mean([roc_auc_score(x.y, x[pc]) for x in folds]),
                       pr_auc_bound_amb0=np.mean([average_precision_score(x.y, x[pc]) for _, x in lo.groupby("fold")]),
                       pr_auc_bound_amb1=np.mean([average_precision_score(x.y, x[pc]) for _, x in hi.groupby("fold")]),
                       within_day_auc=strat_auc(g, "y", pc), bss=1 - ((p - y) ** 2).mean() / (base * (1 - base)), cal_intercept=a_, cal_slope=s_, ece=e_,
                       pr_auc_placl0=average_precision_score(z.y, z[pc]) if z.y.nunique() == 2 else np.nan, n_placl0=len(z), **nbs))
DM = pd.DataFrame(dm); DM.round(5).to_csv(OUT / "stageC_binary_metrics.csv", index=False)

# S5: binary-metric differences (certain subset, pooled r0 / LOYO predictions), plot bootstrap B=2000, CIs only
def bin_boot(A, Bk, prot, k):
    ga = P[P.k == f"{A}|{prot}"]; gb = P[P.k == f"{Bk}|{prot}"]
    j = ga.merge(gb[["sample_id", f"risk_H{k}"]], on="sample_id", suffixes=("_a", "_b"))
    st, lab = j[f"interval_H{k}"], j[f"label_H{k}"]; j = j[st.isin(["certain_pos", "certain_neg"]) | ((st == "no_event") & (lab == 0))]
    y = j[f"label_H{k}"].astype(int).to_numpy(); pa, pb = j[f"risk_H{k}_a"].to_numpy(), j[f"risk_H{k}_b"].to_numpy(); pl = j.plot_UID.to_numpy()
    up = np.unique(pl); gi = {u: np.flatnonzero(pl == u) for u in up}; rng = np.random.default_rng(SEED); bs = []
    for _ in range(B_BIN):
        ix = np.concatenate([gi[u] for u in rng.choice(up, len(up))])
        if y[ix].min() == y[ix].max(): continue
        bs.append(average_precision_score(y[ix], pa[ix]) - average_precision_score(y[ix], pb[ix]))
    return dict(protocol=prot, horizon=k, A=A, B=Bk, n=len(y), delta_pr_auc_pooled=average_precision_score(y, pa) - average_precision_score(y, pb),
                ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5), n_boot=len(bs))


S5 = pd.DataFrame([bin_boot(a, b, prot, k) for c, a, b in [PRIMARY[i] for i in (2, 3, 4, 6)] for prot in PROTS for k in (3, 5, 7)])
S5.round(5).to_csv(OUT / "stageC_binary_differences.csv", index=False)

# ---------------------------------------------------------------- lambda distribution
F["pair"] = F.lam_cov.map("{:g}".format) + "/" + F.lam_spl.map("{:g}".format)
LD = F.groupby(["family", "model", "covset", "timescale", "protocol"]).agg(lam_cov_median=("lam_cov", "median"), lam_spl_median=("lam_spl", "median"),
     n_boundary_cov=("boundary_cov", "sum"), n_boundary_spl=("boundary_spl", "sum"), n_fits=("fold", "size"), test_ll=("test_ll_per_leaf", "mean"),
     n_cov=("n_cov", "first"), n_design=("n_design", "median"), sec=("sec", "mean")).reset_index()
LD.to_csv(OUT / "stageC_lambda_summary.csv", index=False)

# ---------------------------------------------------------------- eligible counts per family x model x covset x timescale x protocol
ec = []
for k, g in L.groupby(KEY):
    lv = pd.Index(g.leaf_UID.unique()); so = S[S.leaf_UID.isin(lv)]
    pk = PR[(PR[KEY] == pd.Series(k, index=KEY)).all(axis=1)]
    rec = dict(zip(KEY, k), n_leaves_scored=len(lv), n_events=int(event_of.loc[lv].sum()), n_censored=int((~event_of.loc[lv]).sum()),
               n_plots=int(plot_of.loc[lv].nunique()), n_folds=int(g.fold.nunique()), n_origins_predicted_unique=int(pk.sample_id.nunique()))
    for h in (3, 5, 7):
        st, lab = so[f"interval_H{h}"], so[f"label_H{h}"]
        rec[f"n_certain_H{h}"] = int((st.isin(["certain_pos", "certain_neg"]) | ((st == "no_event") & (lab == 0))).sum()); rec[f"n_ambiguous_H{h}"] = int((st == "ambiguous").sum())
    ec.append(rec)
pd.DataFrame(ec).to_csv(OUT / "stageC_eligible_counts.csv", index=False)

# ---------------------------------------------------------------- selection (A7)
CAND = ["cal", "X", "D", "R", "E", "RX", "DR", "DXR", "DXRE"]
mods = lambda cs: sum(ch in cs for ch in "DXRE")
size = {cs: int(LD[(LD.family == "main") & (LD.model == "B1_tv") & (LD.covset == cs) & (LD.protocol == "grouped_cv")].eval("n_cov + n_design").iloc[0]) for cs in CAND}
llc = {cs: get(m("B1_tv", cs), "grouped_cv").mean() for cs in CAND}
best = max(CAND, key=llc.get)
sel_rows = []
for cs in CAND:
    r = compare("selection", f"{cs} - {best}", m("B1_tv", cs), m("B1_tv", best), "grouped_cv") if cs != best else dict(delta=0.0, ci90_lo=0.0, ci90_hi=0.0, equiv_0p03=True)
    sel_rows.append(dict(covset=cs, n_params=size[cs], n_modalities=mods(cs), ll=llc[cs], delta_vs_best=r["delta"], ci90_lo=r["ci90_lo"], ci90_hi=r["ci90_hi"],
                         within_margin=bool(r["ci90_lo"] > -M1 and r["ci90_hi"] < M1) if cs != best else True))
SEL = pd.DataFrame(sel_rows)
el = SEL[SEL.within_margin].sort_values(["n_params", "n_modalities", "ll"], ascending=[True, True, False])
selected = el.covset.iloc[0]; SEL["selected"] = SEL.covset == selected
SEL.to_csv(OUT / "stageC_selection.csv", index=False)
# stability of the selected model vs its one-modality-removed sub-models and cal (fold shares over the 25 grouped-CV folds)
fl = L[(L.family == "main") & (L.model == "B1_tv") & (L.protocol == "grouped_cv")].groupby(["covset", "fold"]).ll.mean().unstack(0)
subs = sorted({selected.replace(ch, "", 1) or "cal" for ch in "DXRE" if ch in selected} | {"cal"})
stab = {s: float((fl[selected] > fl[s]).mean()) for s in subs if s in fl and s != selected}

json.dump(dict(B=B, B_binary=B_BIN, margins=[M1, M2], best_ll_candidate=best, selected=selected, stability_fold_share=stab,
               repro_hd_imp_cal_vs_main=rep, n_comparisons=len(C), n_primary=int((C.family == "primary").sum())), open(OUT / "stageC_analysis_meta.json", "w"), indent=1)
print(C[C.family == "primary"][["contrast", "n_leaves", "delta", "ci_lo", "ci_hi", "p_holm", "equiv_0p03"]].round(4).to_string())
print(SEL.round(4).to_string()); print("selected", selected, "stability", stab, "repro", rep)
