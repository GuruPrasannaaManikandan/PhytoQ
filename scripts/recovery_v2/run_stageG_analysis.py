"""Stage G analysis (doc 16 P2-P5, P9). Reads runs/recovery_v2/stageG/<family>/<family>_*.csv.gz; writes
runs/recovery_v2/stageG/analysis/. Run per family: --family g1|g3|g6|g4.

Inference (P3/P9.2), primary family GP1-GP9 (grouped CV). THREE evidence requirements plus one multiplicity rule:
  Requirement 1  plot-cluster bootstrap on per-leaf Delta (leaf value = mean over the 5 repeats), B = 2,000, seed SEED
  Requirement 2  two-way plot x imaging-date pigeonhole bootstrap on per-interval Delta (interval value = mean over
                 repeats), B = 2,000, seed SEED; unique plots / dates per resample recorded
  Requirement 3  Nadeau-Bengio corrected t over the 25 fold-level Deltas (fold Delta = mean over the fold's test leaves)
  Multiplicity   Holm over GP1-GP9, applied separately to the p-values of each requirement (it is not a fourth test)
  supported = Holm-adjusted p < 0.05 under all three requirements with the same sign; inconclusive = they disagree;
  not supported = none rejects. Equivalent (descriptive) = 90% requirement-1 CI inside +-0.03.
Pairing: every Delta is computed within leaf (req. 1, 3) or within interval (req. 2) before resampling, so each
replicate compares the two models on the same draws. All nine contrasts use the same leaves, the same intervals and
the same seed, so they share identical plot and date draws (checked: n_leaves and n_intervals equal across GP1-GP9).
A pigeonhole replicate with total weight 0 is unusable; it depends on the draws only, so it is dropped identically
for every contrast (count reported). Pigeonhole assumptions: additive crossed plot and date effects; plot x date
interaction and within-leaf serial dependence are not separately modelled; with ~53 dates the date dimension is
coarse; its estimand is the per-interval mean (used as a sign/CI check, not as a different effect size).
"""
from pathlib import Path
import sys, json, argparse
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from sklearn.metrics import roc_auc_score, average_precision_score
from src.recovery.r1 import SEED
from src.recovery_v2.inference_g import pigeonhole_bootstrap, boot_ci_p, corrected_t, holm, multiplicities

G = ROOT / "runs/recovery_v2/stageG"; OUT = G / "analysis"; OUT.mkdir(parents=True, exist_ok=True)
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
S["date"] = pd.to_datetime(S.t0).dt.strftime("%Y-%m-%d")
plot_of = S.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID
event_of = S.groupby("leaf_UID").event.any()
B = 2000; EQ = 0.03
GP = [("GP1", "R", "cal"), ("GP2", "YR", "Y"), ("GP3", "DR", "D"), ("GP4", "R42", "cal"), ("GP5", "YR42", "Y"),
      ("GP6", "DR42", "D"), ("GP7", "DDmgR", "DDmg"), ("GP8", "DDmgR42", "DDmg"), ("GP9", "Dmg", "cal")]
DESC = [("R-R42", "R", "R42"), ("DR-DR42", "DR", "DR42"), ("R-Y", "R", "Y"), ("Y-cal", "Y", "cal"), ("YR-YR42", "YR", "YR42"),
        ("DDmg-D", "DDmg", "D"), ("P-cal", "P", "cal"), ("Dmg-P", "Dmg", "P")]


def plot_boot(d, leaves, nb=B, seed=SEED):
    pl = plot_of.loc[leaves].values; up, pi = np.unique(pl, return_inverse=True)
    sums = np.bincount(pi, weights=d, minlength=len(up)); cnt = np.bincount(pi, minlength=len(up)).astype(float)
    rng = np.random.default_rng(seed); out = np.empty(nb)
    for b in range(nb):
        w = multiplicities(len(up), rng); out[b] = (w * sums).sum() / (w * cnt).sum()
    return out


def certain(df, k):
    h = df[f"interval_H{k}"]; lab = df[f"label_H{k}"]
    c = h.isin(["certain_pos", "certain_neg"]) | (h.eq("no_event") & lab.eq(0))
    return c, lab


def calib(y, p):
    """Calibration intercept (logit model with offset logit p, intercept only) and slope (logistic y ~ a + b logit p),
    maximum likelihood by L-BFGS-B (bounded, no undamped Newton steps; replaced 2026-12-13 after the G3 run because the
    first version overshot on near-constant predictions). Bounds +-50 are reported as such (non-identifiable)."""
    from scipy.optimize import minimize
    p = np.clip(p, 1e-6, 1 - 1e-6); x = np.log(p / (1 - p)); y = np.asarray(y, float)
    nll = lambda eta: float(np.sum(np.logaddexp(0, eta) - y * eta))
    a = minimize(lambda v: nll(v[0] + x), [0.0], method="L-BFGS-B", bounds=[(-50, 50)]).x[0]
    ab = minimize(lambda v: nll(v[0] + v[1] * x), [0.0, 1.0], method="L-BFGS-B", bounds=[(-50, 50), (-50, 50)]).x
    return float(a), float(ab[1])


# ======================================================================== G1
def g1():
    F = pd.read_csv(G / "g1/g1_fits.csv"); L = pd.read_csv(G / "g1/g1_leaf_loglik.csv.gz"); I = pd.read_csv(G / "g1/g1_interval_loglik.csv.gz")
    PR = pd.read_csv(G / "g1/g1_predictions.csv.gz")
    assert len(F) == 378 and F.groupby(["covset", "protocol"]).size().max() == 25
    leaf = L.groupby(["covset", "protocol", "leaf_UID"]).ll.mean()
    fold = L[L.protocol == "grouped_cv"].groupby(["covset", "fold", "leaf_UID"]).ll.mean()   # grouped CV only (25 folds)
    I["key"] = I.leaf_UID + "|" + I.ta.round(7).astype(str)
    I["date"] = S.date.values[I.origin_row.values]
    ivl = I[I.protocol == "grouped_cv"].groupby(["covset", "key"]).agg(ll=("ll", "mean"), leaf_UID=("leaf_UID", "first"), date=("date", "first"), origin_row=("origin_row", "first"))
    nrep = I[I.protocol == "grouped_cv"].groupby(["covset", "key"]).size()
    assert (nrep == 5).all(), "every interval must be predicted once per repeat"

    def contrast(name, a, b, prot="grouped_cv", levels=True):
        la, lb = leaf.loc[(a, prot)], leaf.loc[(b, prot)]; idx = la.index.intersection(lb.index); d = (la.loc[idx] - lb.loc[idx]).values
        bs = plot_boot(d, idx); lo, hi, p1 = boot_ci_p(d.mean(), bs); lo90, hi90 = np.quantile(bs, [.05, .95])
        r = dict(contrast=name, A=a, B=b, protocol=prot, n_leaves=len(idx), n_events=int(event_of.loc[idx].sum()), n_plots=int(plot_of.loc[idx].nunique()),
                 ll_A=float(la.loc[idx].mean()), ll_B=float(lb.loc[idx].mean()), delta=float(d.mean()), L1_ci_lo=lo, L1_ci_hi=hi, L1_p=p1,
                 ci90_lo=float(lo90), ci90_hi=float(hi90), equiv_0p03=bool(lo90 > -EQ and hi90 < EQ))
        if levels and prot == "grouped_cv":
            ia, ib = ivl.loc[a], ivl.loc[b]; k = ia.index.intersection(ib.index)
            dv = (ia.ll.loc[k] - ib.ll.loc[k]).values
            pg = pigeonhole_bootstrap(dv, plot_of.loc[ia.leaf_UID.loc[k]].values, ia.date.loc[k].values, B=B, seed=SEED)
            lo2, hi2, p2 = boot_ci_p(dv.mean(), pg["stats"])
            fa = fold.loc[a]; fb = fold.loc[b]; j = pd.concat([fa.rename("a"), fb.rename("b")], axis=1).dropna()
            fd = (j.a - j.b).groupby(level=0).mean(); nte = j.groupby(level=0).size().mean()
            assert len(fd) == 25, len(fd)
            t, p3, df = corrected_t(fd.values, 460 - nte, nte)
            r.update(n_intervals=len(k), n_dates=pg["n_dates"], L2_delta_per_interval=float(dv.mean()), L2_ci_lo=lo2, L2_ci_hi=hi2, L2_p=p2,
                     L2_unique_plots_min=int(pg["n_unique_plots"].min()), L2_unique_plots_median=float(np.median(pg["n_unique_plots"])), L2_unique_plots_max=int(pg["n_unique_plots"].max()),
                     L2_unique_dates_min=int(pg["n_unique_dates"].min()), L2_unique_dates_median=float(np.median(pg["n_unique_dates"])), L2_unique_dates_max=int(pg["n_unique_dates"].max()),
                     L2_degenerate=pg["n_degenerate"], L3_t=t, L3_p=p3, L3_df=df, L3_n_folds=len(fd), L3_mean_fold_delta=float(fd.mean()))
        return r

    P = pd.DataFrame([contrast(n, a, b) for n, a, b in GP])
    assert P.n_leaves.nunique() == 1 and P.n_intervals.nunique() == 1, "contrasts must share leaves and intervals (same replicates)"
    for lv in ("L1", "L2", "L3"): P[f"{lv}_p_holm"] = holm(P[f"{lv}_p"].values)
    sign_ok = (np.sign(P.delta) == np.sign(P.L2_delta_per_interval)) & (np.sign(P.delta) == np.sign(P.L3_mean_fold_delta))
    rej = P[["L1_p_holm", "L2_p_holm", "L3_p_holm"]].lt(0.05)
    P["classification"] = np.where(rej.all(axis=1) & sign_ok, "statistically supported", np.where(rej.any(axis=1), "inconclusive", "not supported"))
    P.to_csv(OUT / "g1_primary_family.csv", index=False)
    D = pd.DataFrame([contrast(n, a, b, levels=False) for n, a, b in DESC] +
                     [contrast(n, a, b, prot=p, levels=False) for p in ("loyo_2324", "loyo_2423") for n, a, b in GP + DESC])
    D.to_csv(OUT / "g1_descriptive.csv", index=False)

    # season share of the image gain: 1 - GP2/GP1 (paired plot bootstrap over leaves)
    l = {c: leaf.loc[(c, "grouped_cv")] for c in ("R", "cal", "YR", "Y")}; idx = l["R"].index
    d1 = (l["R"] - l["cal"]).loc[idx].values; d2 = (l["YR"] - l["Y"]).loc[idx].values
    pl = plot_of.loc[idx].values; up, pi = np.unique(pl, return_inverse=True)
    s1, s2, c = (np.bincount(pi, weights=w, minlength=len(up)) for w in (d1, d2, np.ones_like(d1)))
    rng = np.random.default_rng(SEED); sh = []
    for _ in range(B):
        w = multiplicities(len(up), rng); sh.append(1 - (w * s2).sum() / (w * s1).sum())
    season = dict(share=float(1 - d2.mean() / d1.mean()), ci_lo=float(np.quantile(sh, .025)), ci_hi=float(np.quantile(sh, .975)))

    # selection diagnostics
    sel = F[F.protocol == "grouped_cv"].groupby("covset").agg(boundary_spl=("boundary_spl", "sum"), boundary_cov=("boundary_cov", "sum"),
                                                              modal_pair=("lam_cov", lambda s: None)).drop(columns="modal_pair")
    sel["modal_pair"] = F[F.protocol == "grouped_cv"].groupby("covset").apply(lambda g: str(g.groupby(["lam_cov", "lam_spl"]).size().idxmax()))
    sel.to_csv(OUT / "g1_selection.csv")

    # decisions (P5)
    pr = P.set_index("contrast"); ds = D[D.protocol == "grouped_cv"].set_index("contrast")
    sup = lambda c: pr.loc[c, "classification"] == "statistically supported"
    notsup_or_eq = lambda c: (pr.loc[c, "classification"] == "not supported") or bool(pr.loc[c, "equiv_0p03"])
    if sup("GP5") and sup("GP6") and bool(ds.loc["R-R42", "equiv_0p03"]):
        e1 = "signal from segmenter-healthy tissue colour"
    elif (sup("GP2") or sup("GP3")) and notsup_or_eq("GP4") and notsup_or_eq("GP5"):
        e1 = "damage-pixel driven"
    else:
        e1 = "mixed / inconclusive"
    if sup("GP7") or sup("GP8"):
        e2 = "RGB adds information beyond detected damage"
    elif bool(pr.loc["GP7", "equiv_0p03"]):
        e2 = "RGB does not add beyond detected damage"
    else:
        e2 = "inconclusive"
    e3 = "RGB effect beyond season identity" if sup("GP2") else "not established beyond season identity"
    indep = sup("GP5") and sup("GP6") and sup("GP8")
    res = dict(G1_E1=e1, G1_E2=e2, G1_E3=e3, season_share_of_R_gain=season, independent_signal_criterion_met=bool(indep),
               classification=P.set_index("contrast").classification.to_dict())
    json.dump(res, open(OUT / "g1_decisions.json", "w"), indent=1, default=str)
    subsets(I, PR)
    print(P[["contrast", "delta", "L1_ci_lo", "L1_ci_hi", "L1_p_holm", "L2_ci_lo", "L2_ci_hi", "L2_p_holm", "L3_p_holm", "classification"]].round(4).to_string())
    print(json.dumps(res, indent=1, default=str))


def subsets(I, PR):
    """Secondary, descriptive: C1-C3 (doc 16 P2/P9.4). Survival metric: mean held-out interval log-lik per interval over
    intervals whose start origin is in the subset; binary metrics on certain labels (grouped CV r0), bounds."""
    D = pd.read_csv(G / "diag/origin_mask_classes.csv"); assert (D.sample_id == S.sample_id).all()
    dam = (D.px_lesion + D.px_insect + D.px_mildew + D.px_pycnidia + D.px_rust).values
    fo = D.assign(dam=dam).sort_values(["leaf_UID", "origin_index"]).groupby("leaf_UID").dam.first()
    C = {"C0 all eligible at-risk origins": np.ones(len(S), bool),
         "C1 no class-85/212 pixels at origin": ((D.px_lesion + D.px_pycnidia) == 0).values,
         "C2 no detected damage at this origin image": dam == 0,
         "C3 origins of leaves whose first image had no detected damage": S.leaf_UID.map(fo).eq(0).values}
    gi = I[I.protocol == "grouped_cv"].groupby(["covset", "key"]).agg(ll=("ll", "mean"), leaf_UID=("leaf_UID", "first"), origin_row=("origin_row", "first"))
    pr = PR[(PR.protocol == "grouped_cv") & PR.fold.str.startswith("r0")]
    rows = []
    for cname, mask in C.items():
        sub_rows = set(np.flatnonzero(mask))
        for cs in ("cal", "Y", "D", "R", "YR", "DR", "R42", "YR42", "DR42", "Dmg", "DDmg", "DDmgR", "DDmgR42"):
            g = gi.loc[cs]; g = g[g.origin_row.isin(sub_rows)]
            p = pr[pr.covset == cs].set_index("row").loc[sorted(sub_rows & set(pr.row))]
            so = S.loc[p.index]; c3, lab = certain(so, 3)
            y = lab[c3].values; ph = p.risk_H3[c3.values].values
            pc = pr[pr.covset == "cal"].set_index("row").loc[p.index].risk_H3[c3.values].values
            amb = so.interval_H3.eq("ambiguous").values
            bs_lo = np.mean((p.risk_H3.values[c3.values | amb] - np.where(amb, 0, lab.fillna(0)).astype(float)[c3.values | amb]) ** 2)
            bs_hi = np.mean((p.risk_H3.values[c3.values | amb] - np.where(amb, 1, lab.fillna(0)).astype(float)[c3.values | amb]) ** 2)
            rows.append(dict(cohort=cname, covset=cs, n_origins=int(mask.sum()), n_leaves=int(S.leaf_UID[mask].nunique()), n_plots=int(S.plot_UID[mask].nunique()),
                             n_intervals=len(g), n_interval_events=int(I[(I.protocol == "grouped_cv") & (I.covset == cs) & I.origin_row.isin(sub_rows)].groupby("key").y.first().sum()),
                             ll_per_interval=float(g.ll.mean()), n_certain_H3=int(c3.sum()), n_pos_H3=int(y.sum()), n_ambiguous_H3=int(amb.sum()),
                             prevalence_H3=float(y.mean()) if len(y) else np.nan,
                             pr_auc_H3=float(average_precision_score(y, ph)) if 0 < y.sum() < len(y) else np.nan,
                             roc_auc_H3=float(roc_auc_score(y, ph)) if 0 < y.sum() < len(y) else np.nan,
                             brier_H3=float(np.mean((ph - y) ** 2)), brier_cal_H3=float(np.mean((pc - y) ** 2)),
                             bss_vs_cal_H3=float(1 - np.mean((ph - y) ** 2) / np.mean((pc - y) ** 2)),
                             brier_bound_amb0=float(bs_lo), brier_bound_amb1=float(bs_hi)))
    T = pd.DataFrame(rows)
    # paired subset contrasts on interval log-lik (plot bootstrap), descriptive
    cr = []
    for cname, mask in C.items():
        sub_rows = set(np.flatnonzero(mask))
        for nm, a, b in [("R-cal", "R", "cal"), ("YR-Y", "YR", "Y"), ("DR-D", "DR", "D"), ("R42-cal", "R42", "cal"), ("DDmgR-DDmg", "DDmgR", "DDmg"), ("DDmgR42-DDmg", "DDmgR42", "DDmg")]:
            ga, gb = gi.loc[a], gi.loc[b]; ga = ga[ga.origin_row.isin(sub_rows)]; k = ga.index.intersection(gb.index)
            dv = (ga.ll.loc[k] - gb.ll.loc[k]).values; lv = ga.leaf_UID.loc[k].values
            pl = plot_of.loc[lv].values; up, pi = np.unique(pl, return_inverse=True)
            s, c = np.bincount(pi, weights=dv, minlength=len(up)), np.bincount(pi, minlength=len(up)).astype(float)
            rng = np.random.default_rng(SEED); bs = [(w * s).sum() / (w * c).sum() for w in (multiplicities(len(up), rng) for _ in range(B))]
            cr.append(dict(cohort=cname, contrast=nm, n_intervals=len(k), n_plots=len(up), delta_per_interval=float(dv.mean()),
                           ci_lo=float(np.quantile(bs, .025)), ci_hi=float(np.quantile(bs, .975))))
    T.to_csv(OUT / "g1_subsets_metrics.csv", index=False); pd.DataFrame(cr).to_csv(OUT / "g1_subsets_contrasts.csv", index=False)
    print(pd.DataFrame(cr).round(4).to_string())


# ======================================================================== G3
def g3():
    F = pd.read_csv(G / "g3/g3_fits.csv"); PR = pd.read_csv(G / "g3/g3_predictions.csv.gz"); L = pd.read_csv(G / "g3/g3_leaf_loglik.csv.gz")
    failed = sorted(f.name for f in (G / "g3/tasks").glob("*.failed.json"))
    assert len(F) + len(failed) == 31, (len(F), failed)   # failed tasks are reported as not estimable, never dropped silently
    prev = PR[PR.sid == "prev2023"].set_index("row")
    rows, boots = [], {}
    for sid, fs in F[F.sid != "prev2023"].groupby("sid"):
        y_, cut = map(int, sid.split("_")); fr = fs.set_index("covset")
        n_ev = int(fr.n_train_events.iloc[0]); evaluable = n_ev >= 10
        pc = PR[(PR.sid == sid)]
        base_rows = pc[pc.covset == "cal"].row.values
        for cs in fr.index: assert np.array_equal(np.sort(pc[pc.covset == cs].row.values), np.sort(base_rows)), "identical test origins required"
        so = S.loc[base_rows]
        for k in (3, 5, 7):
            c, lab = certain(so, k); rr = base_rows[c.values]; y = lab[c].values.astype(float)
            b = fr[f"base_rate_H{k}"].iloc[0]; bs_base = np.mean((b - y) ** 2)
            pm = {cs: pc[pc.covset == cs].set_index("row").loc[rr, f"risk_H{k}"].values for cs in fr.index}
            pl = plot_of.loc[S.leaf_UID.loc[rr]].values; up, pi = np.unique(pl, return_inverse=True)
            rng = np.random.default_rng(SEED); W = np.stack([multiplicities(len(up), rng)[pi] for _ in range(B)])
            wbs = lambda p: (W * (p - y) ** 2).sum(1) / W.sum(1)
            wb_base, wb_cal = wbs(np.full_like(y, b)), wbs(pm["cal"])
            for cs in fr.index:
                p = pm[cs]; bsm = np.mean((p - y) ** 2); bsc = np.mean((pm["cal"] - y) ** 2)
                wb_m = wbs(p); bss_b = 1 - wb_m / wb_base; dbs_b = wb_cal - wb_m
                ci, sl = calib(y, p) if 0 < y.sum() < len(y) else (np.nan, np.nan)
                const = bool(np.std(p) < 1e-9)   # constant forecast (e.g. cal beyond t_last): slope and ranking undefined
                if const: sl = np.nan
                rows.append(dict(sid=sid, year=y_, cutoff=cut, horizon=k, covset=cs, evaluable=evaluable, n_train_events=n_ev,
                                 n_train_leaves=int(fr.n_train_leaves.iloc[0]), n_test_origins_all=len(base_rows), n_test_certain=len(y),
                                 n_test_leaves=int(S.leaf_UID.loc[rr].nunique()), n_test_plots=len(up), test_prevalence=float(y.mean()),
                                 train_base_rate=float(b), base_n=int(fr[f"base_n_H{k}"].iloc[0]), lam_cov=fr.loc[cs, "lam_cov"], lam_spl=fr.loc[cs, "lam_spl"],
                                 t_last=fr.loc[cs, "t_last"], mean_pred=float(p.mean()), BS_model=float(bsm), BS_base=float(bs_base), BS_cal=float(bsc),
                                 BSS_vs_base=float(1 - bsm / bs_base), BSS_ci_lo=float(np.quantile(bss_b, .025)), BSS_ci_hi=float(np.quantile(bss_b, .975)),
                                 dBS_cal_minus_model=float(bsc - bsm), dBS_ci_lo=float(np.quantile(dbs_b, .025)), dBS_ci_hi=float(np.quantile(dbs_b, .975)),
                                 dBSS_model_minus_cal=float((bsc - bsm) / bs_base), cal_intercept=ci, cal_slope=sl,
                                 pred_sd=float(np.std(p)), constant_forecast=const,
                                 pr_auc=float(average_precision_score(y, p)) if (0 < y.sum() < len(y) and not const) else np.nan,
                                 roc_auc=float(roc_auc_score(y, p)) if (0 < y.sum() < len(y) and not const) else np.nan,
                                 BS_prev_season=float(np.mean((prev.loc[rr, f"risk_H{k}"].values - y) ** 2)) if y_ == 2024 else np.nan))
    T = pd.DataFrame(rows); T.to_csv(OUT / "g3_forward_chaining.csv", index=False)
    # secondary: held-out log-lik per leaf, model - cal (plot bootstrap)
    ll = []
    for sid, g in L.groupby("sid"):
        a = g.set_index(["covset", "leaf_UID"]).ll
        for cs in ("D", "R", "DR", "R42"):
            idx = a.loc[cs].index.intersection(a.loc["cal"].index); d = (a.loc[cs].loc[idx] - a.loc["cal"].loc[idx]).values
            bs = plot_boot(d, idx); ll.append(dict(sid=sid, contrast=f"{cs}-cal", n_leaves=len(idx), delta=float(d.mean()), ci_lo=float(np.quantile(bs, .025)), ci_hi=float(np.quantile(bs, .975))))
    pd.DataFrame(ll).to_csv(OUT / "g3_loglik_contrasts.csv", index=False)
    dec = {}
    for cs in ("R", "DR", "R42"):
        t = T[(T.covset == cs) & (T.horizon == 3)]
        ok = (t.BSS_ci_lo > 0) & (t.BSS_vs_base > 0) & (t.dBS_ci_lo > 0) & (t.dBS_cal_minus_model > 0) & t.cal_slope.between(0.5, 2) & t.evaluable
        per = {}
        for yr in (2023, 2024):
            ev = t[(t.year == yr) & t.evaluable]; per[yr] = dict(evaluable_cutoffs=int(len(ev)), passing=int(ok[ev.index].sum()), passing_cutoffs=sorted(t.loc[ok[ok].index].query("year == @yr").cutoff.tolist()))
        supported = all(v["evaluable_cutoffs"] >= 2 and v["passing"] >= 2 for v in per.values())
        dec[cs] = dict(per_season=per, decision="supported" if supported else "not established")
    dec["_not_estimable_tasks"] = failed
    json.dump(dec, open(OUT / "g3_decision.json", "w"), indent=1)
    print(T[T.horizon == 3][["sid", "covset", "evaluable", "n_train_events", "test_prevalence", "train_base_rate", "mean_pred", "BS_model", "BS_base", "BS_cal", "BSS_vs_base", "BSS_ci_lo", "BSS_ci_hi", "dBS_cal_minus_model", "dBS_ci_lo", "dBS_ci_hi", "cal_slope"]].round(3).to_string())
    print(json.dumps(dec, indent=1))


# ======================================================================== G6
def g6():
    L = pd.read_csv(G / "g6/g6_leaf_loglik.csv.gz"); F = pd.read_csv(G / "g6/g6_fits.csv"); assert len(F) == 324
    leaf = L.groupby(["covset", "timescale", "lam_spl", "protocol", "leaf_UID"]).ll.mean()
    rows = []
    for cs in ("cal", "DR"):
        for ls in (0.01, 1.0, 100.0):
            for prot in ("grouped_cv", "loyo_2324", "loyo_2423"):
                a, b = leaf.loc[(cs, "hd", ls, prot)], leaf.loc[(cs, "cal", ls, prot)]; idx = a.index.intersection(b.index)
                d = (a.loc[idx] - b.loc[idx]).values; bs = plot_boot(d, idx); lo90, hi90 = np.quantile(bs, [.05, .95])
                rows.append(dict(covset=cs, lam_spl=ls, protocol=prot, n_leaves=len(idx), ll_hd=float(a.loc[idx].mean()), ll_cal=float(b.loc[idx].mean()),
                                 delta_hd_minus_cal=float(d.mean()), ci_lo=float(np.quantile(bs, .025)), ci_hi=float(np.quantile(bs, .975)),
                                 equiv_0p03=bool(lo90 > -EQ and hi90 < EQ)))
    T = pd.DataFrame(rows); T.to_csv(OUT / "g6_heading_vs_calendar.csv", index=False)
    dec = {}
    for cs in ("cal", "DR"):
        t = T[(T.covset == cs) & T.protocol.str.startswith("loyo")]
        if ((t.ci_lo > 0) & (t.delta_hd_minus_cal > 0)).all(): dec[cs] = "consistent with a phenological offset (retrospective)"
        elif (t.equiv_0p03 | ((t.ci_lo <= 0) & (t.ci_hi >= 0))).all(): dec[cs] = "smoothing artefact"
        else: dec[cs] = "inconclusive"
    # availability of heading at the forecast origin (complete-case heading cohort)
    sys.path.insert(0, str(ROOT / "scripts/recovery_v2")); import run_stageC_models as C
    mm = C.meta.set_index("leaf_UID"); so = C.S[C.S.leaf_UID.isin(mm.index[mm.hd_complete])].copy(); so["hd"] = so.leaf_UID.map(mm.hd)
    so["known"] = np.floor(so.t0f) >= so.hd
    av = so.groupby("year").agg(origins=("known", "size"), heading_known_at_origin=("known", "sum")); av["share_known"] = av.heading_known_at_origin / av.origins
    tot = dict(origins=int(len(so)), known=int(so.known.sum()), not_yet_known=int((~so.known).sum()))
    json.dump(dict(decision=dec, availability_by_year=av.reset_index().to_dict("records"), availability_total=tot), open(OUT / "g6_decision.json", "w"), indent=1, default=str)
    print(T.round(4).to_string()); print(dec, tot); print(av)


# ======================================================================== G4
def g4():
    sys.path.insert(0, str(ROOT / "scripts/recovery_v2")); import run_stageG_models as M
    L = pd.read_csv(G / "g4/g4_leaf_loglik.csv.gz"); F = pd.read_csv(G / "g4/g4_fits.csv"); assert len(F) == 162
    leaf = L.groupby(["variant", "covset", "protocol", "leaf_UID"]).ll.mean()
    iv, V = M._g4_variants(); _, keep, info = M.g4_threshold_rows()
    base = dict(leaves=460, events=int(M.IR0.y.sum()), intervals=len(M.IR0), origins=len(M.S), censored=int(460 - M.IR0.y.sum()))
    cnt = {"primary (>=1,000 px object, all intervals)": base}
    for v in ("excl_gt5d", "excl_gt3d"):
        ir = M.IR0[M.IR0.leaf_UID.isin(V[v])]
        cnt[v] = dict(leaves=ir.leaf_UID.nunique(), events=int(ir.y.sum()), intervals=len(ir), origins=int(M.S.leaf_UID.isin(V[v]).sum()), censored=int(ir.leaf_UID.nunique() - ir.y.sum()))
    cnt["thr100"] = info
    rows = []
    for v in ("excl_gt5d", "excl_gt3d", "thr100"):
        for prot in ("grouped_cv", "loyo_2324", "loyo_2423"):
            a, b = leaf.loc[(v, "R", prot)], leaf.loc[(v, "cal", prot)]; idx = a.index.intersection(b.index); d = (a.loc[idx] - b.loc[idx]).values
            bs = plot_boot(d, idx)
            rows.append(dict(variant=v, protocol=prot, n_leaves=len(idx), ll_cal=float(b.loc[idx].mean()), ll_R=float(a.loc[idx].mean()), delta_R_cal=float(d.mean()),
                             ci_lo=float(np.quantile(bs, .025)), ci_hi=float(np.quantile(bs, .975))))
    T = pd.DataFrame(rows); T.to_csv(OUT / "g4_sensitivity.csv", index=False)
    json.dump(cnt, open(OUT / "g4_counts.json", "w"), indent=1, default=str)
    print(T.round(4).to_string()); print(json.dumps(cnt, indent=1, default=str))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--family", required=True, choices=["g1", "g3", "g6", "g4"]); a = ap.parse_args()
    {"g1": g1, "g3": g3, "g6": g6, "g4": g4}[a.family]()
