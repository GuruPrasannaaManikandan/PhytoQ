"""recovery_v2 Stage H analysis (POST HOC, doc 35). Reads runs/recovery_v2/stageH/ (and, for the margin analysis, the stored
Stage B B=20000 comparisons); writes runs/recovery_v2/stageH/analysis/.

Every contrast gets the three requirements of Experiment II (the rule the paper applies to the color contrasts):
  L1 plot-cluster bootstrap on per-leaf Delta (leaf value = mean over the 5 repeats), B = 20,000
  L2 two-way plot x imaging-date pigeonhole bootstrap on per-interval Delta (interval value = mean over repeats), B = 20,000
  L3 Nadeau-Bengio corrected resampled t over the 25 fold-level Deltas
  Holm separately per requirement within each family; supported = all three reject with the same sign; inconclusive = some
  but not all reject; not supported = none rejects. Equivalence bound = max |90% L1 CI limit| (smallest margin that would
  declare equivalence); equivalent at +-0.03 if the bound is below 0.03.
Families: F1 = the 28 within-season Experiment IV contrasts (7 four-input circuits x {lin, trig} x 2 modes), recomputed from
the exact refits; F2 = the robustness contrasts (noise, depth, width, penalty asymmetry). Shot noise is reported
descriptively (plot bootstrap only: draws of the same fitted model, not independent fits).
"""
from pathlib import Path
import sys, json
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from src.recovery.r1 import SEED
from src.recovery_v2.inference_g import pigeonhole_bootstrap, boot_ci_p, corrected_t, holm, multiplicities

H = ROOT / "runs/recovery_v2/stageH"; OUT = H / "analysis"; OUT.mkdir(exist_ok=True)
NB = 20000; EQ = 0.03
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
S["date"] = pd.to_datetime(S.t0).dt.strftime("%Y-%m-%d")
plot_of = S.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID
F = pd.read_csv(H / "stageH_fits.csv"); I = pd.read_csv(H / "stageH_interval_loglik.csv.gz")
I["date"] = S.date.values[I.origin_row.values]; I["key"] = I.leaf_UID + "|" + I.ta.round(7).astype(str)
I["head"] = np.where(I.kind == "noise", "q1_noise_" + I.config, I.config)
assert I.groupby(["head", "mode"]).fold.nunique().eq(25).all(), "every head needs all 25 folds"

# reproduction of Stage B. DEVIATION from doc 35 (recorded in doc 37): the plan asserted |diff| < 1e-9. On the lab machine
# (Linux, Python 3.12) the refits differ from the stored Stage B fits (Windows, Python 3.13) by floating-point rounding, which
# L-BFGS amplifies on flat optima (mainly the rank-deficient linear head). The differences are reported, not asserted away.
rf = F[F.kind == "refit"]; assert len(rf) == 11 * 2 * 25
d_ = rf.abs_diff_vs_stored
repro = dict(n=len(rf), max_abs_diff=float(d_.max()), median_abs_diff=float(d_.median()), n_le_1e9=int((d_ <= 1e-9).sum()),
             n_gt_1e6=int((d_ > 1e-6).sum()), n_gt_1e6_by_head=rf[d_ > 1e-6].groupby("config").size().to_dict())
rf.groupby(["config", "mode"]).abs_diff_vs_stored.agg(["median", "max", lambda s: int((s > 1e-6).sum())]).rename(
    columns={"<lambda_0>": "n_gt_1e-6"}).to_csv(OUT / "reproduction_by_head.csv")
assert repro["max_abs_diff"] < 0.1, repro

leaf_fold = I.groupby(["head", "mode", "fold", "leaf_UID"]).ll.sum()
leaf = leaf_fold.groupby(["head", "mode", "leaf_UID"]).mean()
# the stored Stage B per-leaf values (what the published Table 9 used): primary source of L1 and L3 for family F1
SL = pd.read_csv(ROOT / "runs/recovery_v2/stageB/stageB_leaf_loglik.csv.gz"); SL = SL[SL.protocol == "grouped_cv"]
leaf_fold_B = SL.rename(columns={"config": "head"}).set_index(["head", "mode", "fold", "leaf_UID"]).ll
leaf_B = leaf_fold_B.groupby(["head", "mode", "leaf_UID"]).mean()
ivl = I.groupby(["head", "mode", "key"]).agg(ll=("ll", "mean"), leaf_UID=("leaf_UID", "first"), date=("date", "first"))
assert I.groupby(["head", "mode", "key"]).size().eq(5).all()


def plot_boot(d, leaves):
    pl = plot_of.loc[leaves].values; up, pi = np.unique(pl, return_inverse=True)
    s = np.bincount(pi, weights=d, minlength=len(up)); c = np.bincount(pi, minlength=len(up)).astype(float)
    rng = np.random.default_rng(SEED); out = np.empty(NB)
    for b in range(NB):
        w = multiplicities(len(up), rng); out[b] = (w * s).sum() / (w * c).sum()
    return out


def contrast(fam, a, ma, b, mb, leaf=leaf, leaf_fold=leaf_fold):
    la, lb = leaf.loc[(a, ma)], leaf.loc[(b, mb)]; idx = la.index.intersection(lb.index); d = (la.loc[idx] - lb.loc[idx]).values
    bs = plot_boot(d, idx); lo, hi, p1 = boot_ci_p(d.mean(), bs); lo90, hi90 = np.quantile(bs, [.05, .95])
    ia, ib = ivl.loc[(a, ma)], ivl.loc[(b, mb)]; k = ia.index.intersection(ib.index); dv = (ia.ll.loc[k] - ib.ll.loc[k]).values
    pg = pigeonhole_bootstrap(dv, plot_of.loc[ia.leaf_UID.loc[k]].values, ia.date.loc[k].values, B=NB, seed=SEED)
    lo2, hi2, p2 = boot_ci_p(dv.mean(), pg["stats"])
    fa, fb = leaf_fold.loc[(a, ma)], leaf_fold.loc[(b, mb)]; j = pd.concat([fa.rename("a"), fb.rename("b")], axis=1).dropna()
    fd = (j.a - j.b).groupby(level=0).mean(); nte = j.groupby(level=0).size().mean(); assert len(fd) == 25
    t, p3, _ = corrected_t(fd.values, 460 - nte, nte)
    return dict(family=fam, A=a, mode_A=ma, B=b, mode_B=mb, n_leaves=len(idx), n_intervals=len(k), delta=float(d.mean()),
                ci_lo=lo, ci_hi=hi, ci90_lo=float(lo90), ci90_hi=float(hi90), equiv_bound=float(max(abs(lo90), abs(hi90))),
                L1_p=p1, L2_delta=float(dv.mean()), L2_ci_lo=lo2, L2_ci_hi=hi2, L2_p=p2, L2_degenerate=pg["n_degenerate"],
                L3_delta=float(fd.mean()), L3_t=t, L3_p=p3)


def classify(P):
    for lv in ("L1", "L2", "L3"): P[f"{lv}_p_holm"] = holm(P[f"{lv}_p"].values)
    same = (np.sign(P.delta) == np.sign(P.L2_delta)) & (np.sign(P.delta) == np.sign(P.L3_delta))
    rej = P[["L1_p_holm", "L2_p_holm", "L3_p_holm"]].lt(0.05)
    P["classification"] = np.where(rej.all(axis=1) & same, "statistically supported", np.where(rej.any(axis=1), "inconclusive", "not supported"))
    P["equiv_0p03"] = P.equiv_bound < EQ
    return P


FOUR = ["q1", "q2_L1", "q3_noreup", "q4_none", "q4_chain", "q_zz", "q_frozen"]
F1 = classify(pd.DataFrame([contrast("F1", q, m, c, m, leaf=leaf_B, leaf_fold=leaf_fold_B) for m in ("add", "replace") for c in ("lin", "trig") for q in FOUR]))
F1r = classify(pd.DataFrame([contrast("F1_refit", q, m, c, m) for m in ("add", "replace") for c in ("lin", "trig") for q in FOUR]))  # sensitivity: refits only
# consistency with the published Stage B B=20000 numbers (same leaves, same leaf values -> same delta)
SB = pd.read_csv(ROOT / "runs/recovery_v2/stageB/sensitivity_B20000/stageB_comparisons_B20000.csv")
SB = SB[(SB.family == "primary") & (SB.protocol == "grouped_cv")].set_index(["A", "mode_A", "B"])
F1["stageB_delta"] = [SB.loc[(r.A, r.mode_A, r.B), "delta"] for r in F1.itertuples()]
assert (F1.delta - F1.stageB_delta).abs().max() < 1e-9
F1r["stageB_delta"] = F1.stageB_delta.values; F1r["classification_primary"] = F1.classification.values
F1.to_csv(OUT / "F1_experiment4_three_test.csv", index=False); F1r.to_csv(OUT / "F1_refit_only_sensitivity.csv", index=False)

R = []
for m in ("add", "replace"):
    for nz in ("lo", "hi"):
        h = f"q1_noise_{nz}"; R += [("noise", h, m, "q1", m), ("noise", h, m, "lin", m), ("noise", h, m, "trig", m)]
    R += [("depth", "q1_L4", m, "q1", m), ("depth", "q1_L4", m, "lin", m), ("depth", "q1_L4", m, "trig", m),
          ("width", "q1_n6", m, "q1", m), ("width", "q1_n6", m, "lin6", m), ("width", "q1_n6", m, "trig6", m), ("width", "lin6", m, "lin", m),
          ("asym", "lin_fs1", m, "lin", m), ("asym", "q1", m, "lin_fs1", m), ("asym", "trig", m, "lin_fs1", m)]
F2 = classify(pd.DataFrame([dict(contrast("F2", a, ma, b, mb), part=p) for p, a, ma, b, mb in R]))
F2.to_csv(OUT / "F2_robustness_three_test.csv", index=False)

# shot noise (descriptive): expected log-likelihood over 10 draws vs the exact readout of the same fitted q1 model
SH = pd.read_csv(H / "stageH_shots_leaf_loglik.csv.gz")
ex = leaf.loc[("q1",)]
sh_rows = []
for (m, s), g in SH.groupby(["mode", "shots"]):
    v = g.groupby(["fold", "leaf_UID"]).ll.mean().groupby("leaf_UID").mean(); e = ex.loc[m].loc[v.index]
    d = (v - e).values; bs = plot_boot(d, v.index); lo, hi, _ = boot_ci_p(d.mean(), bs)
    dsd = g.groupby(["draw", "leaf_UID"]).ll.mean().groupby("draw").mean().std(ddof=1)   # draw-to-draw sd of the mean per leaf
    sh_rows.append(dict(mode=m, shots=s, delta_vs_exact=float(d.mean()), ci_lo=lo, ci_hi=hi, draw_sd=float(dsd)))
SHT = pd.DataFrame(sh_rows); SHT.to_csv(OUT / "shots.csv", index=False)

# equivalence-margin sensitivity for the stored Experiment IV (B = 20,000) contrasts
mg = []
for m in ("add", "replace"):
    for c in ("trig", "lin"):
        s = SB.reset_index(); s = s[(s.mode_A == m) & (s.B == c) & s.A.isin(FOUR)]
        bound = np.maximum(s.ci90_lo.abs(), s.ci90_hi.abs())
        mg.append(dict(mode=m, control=c, **{f"n_equiv_{x:g}": int((bound < x).sum()) for x in (0.01, 0.02, 0.03, 0.04, 0.05)},
                       min_bound=float(bound.min()), max_bound=float(bound.max())))
MG = pd.DataFrame(mg); MG.to_csv(OUT / "margin_sensitivity.csv", index=False)

full = F[F.kind == "full"]
sel = full.groupby(["config", "mode"]).agg(lam_boundary=("lam_at_boundary", "sum"), lam_modal=("lam", lambda s: s.mode().iloc[0]),
                                           pca_evr=("pca_evr", "mean"), n_effective=("n_effective", "first"), sec=("sec", "median"))
sel.to_csv(OUT / "full_selection.csv")
cols = ["family", "A", "mode_A", "B", "delta", "ci_lo", "ci_hi", "equiv_bound", "L1_p_holm", "L2_p_holm", "L3_p_holm", "classification"]
json.dump(dict(reproduction=repro, F1_counts=F1.classification.value_counts().to_dict(),
               F1_refit_counts=F1r.classification.value_counts().to_dict(),
               F1_refit_max_abs_delta_shift=float((F1r.delta - F1r.stageB_delta).abs().max()),
               F1_classification_changes=int((F1r.classification != F1.classification).sum()), F2_counts=F2.classification.value_counts().to_dict(),
               B=NB, seed=SEED), open(OUT / "stageH_summary.json", "w"), indent=1)
pd.set_option("display.width", 250)
print(json.dumps(repro)); print(F1[cols].round(4).to_string()); print(F2[["part"] + cols].round(4).to_string())
print(SHT.round(5).to_string()); print(MG.to_string()); print(sel.to_string())
