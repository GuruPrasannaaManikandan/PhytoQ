"""recovery_v2 Stage J (POST HOC, doc 39 / directive Section 2): Monte Carlo operating characteristics of the three-test rule.

Simulated per-interval log-likelihood differences on the REAL design (the 460 scored leaves, their 81 plots, their imaging
dates, the intervals of the grouped-CV protocol, and the 5 x 5 plot-grouped fold map):
    d_{ij,r} = delta_int + u_plot + v_date + e_ij + w_{i,r},
u ~ N(0, s_p^2), v ~ N(0, s_d^2), e ~ N(0, s_e^2) shared across repeats, w ~ N(0, s_w^2) per leaf and repeat (refit noise).
Variance components are moment estimates from the real baseline-circuit minus linear-head contrast (additive mode, Stage H
refits). The true per-leaf effect is delta_leaf = delta_int x (mean intervals per leaf). Regimes: "estimated", "no_date"
(s_d = 0), "date_x2" (s_d doubled). Effects delta_leaf in {0, 0.01, 0.02, 0.03, 0.05, 0.08} nats per leaf.
Per data set, exactly as in the paper: L1 plot-cluster bootstrap of leaf values (mean over repeats), L2 two-way plot x date
bootstrap of interval values (mean over repeats), L3 corrected resampled t on the 25 fold means; B = 1,000 (resolution is
not a constraint for a single test at 0.05). Reported: rejection rate of each test and of the unanimity rule (all three
reject, same sign) and of "any test"; coverage of the L1 and L2 95% CIs; minimum detectable effect at 80% power.
Single contrast per data set (no multiplicity), 400 data sets per condition. Output: runs/recovery_v2/stageJ/mc/.
"""
from pathlib import Path
import sys, os, json
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
from joblib import Parallel, delayed
from src.recovery_v2.inference_g import corrected_t, pigeonhole_bootstrap

RV = ROOT / "runs/recovery_v2"; OUT = RV / "stageJ/mc"; OUT.mkdir(parents=True, exist_ok=True)
SEED = 20261211; NB = 1000; NSIM = 400
EFFECTS = [0.0, 0.01, 0.02, 0.03, 0.05, 0.08]


def design():
    import pickle
    S = pd.read_csv(RV / "recovery_v2_samples_full_cohort.csv"); S["date"] = pd.to_datetime(S.t0).dt.strftime("%Y-%m-%d")
    plot_of = S.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID
    I = []
    for c in ("q1", "lin"):
        for f in sorted((RV / "stageH/tasks").glob(f"refit__{c}__add__*.pkl")):
            d = pickle.load(open(f, "rb")); I.append(d["ivl"].assign(head=c, fold=d["fold"]))
    I = pd.concat(I); I["date"] = S.date.values[I.origin_row.values]; I["key"] = I.leaf_UID + "|" + I.ta.round(7).astype(str)
    W = I.pivot_table(index=["key", "fold"], columns="head", values="ll").dropna(); W["d"] = W.q1 - W.lin; W = W.reset_index()
    meta = I.drop_duplicates("key").set_index("key")[["leaf_UID", "date"]]
    W = W.join(meta, on="key"); W["plot"] = plot_of.loc[W.leaf_UID].values; W["rep"] = W.fold.str[1].astype(int)
    # per-interval values (mean over the 5 repeats) and their components
    iv = W.groupby("key").agg(d=("d", "mean"), leaf=("leaf_UID", "first"), pl=("plot", "first"), date=("date", "first"))
    # hierarchical moment estimates: v = mu + u_plot + a_leaf + v_date + e (crossed date effect)
    tot = iv.d.var()
    dm = iv.groupby("date").d.agg(["mean", "size"]); s_d2 = max(dm["mean"].var() - (tot / dm["size"]).mean(), 0.0)
    wl = iv.groupby("leaf").d.agg(["var", "size", "mean"]); within = float(wl.loc[wl["size"] > 1, "var"].mean())      # s_d2 + s_e2
    s_e2 = max(within - s_d2, 1e-12)
    wl["pl"] = iv.groupby("leaf").pl.first()
    bl = wl.groupby("pl")["mean"].var().mean(); s_a2 = max(bl - (within / wl["size"]).mean(), 0.0)             # leaf within plot
    pmean = wl.groupby("pl")["mean"].agg(["mean", "size"]); s_p2 = max(pmean["mean"].var() - ((s_a2 + within / wl["size"].mean()) / pmean["size"]).mean(), 0.0)
    lr = W.groupby(["leaf_UID", "rep"]).d.sum().unstack(); s_w2_leaf = float(lr.var(axis=1).mean())        # per-leaf repeat noise
    n_int_leaf = iv.groupby("leaf").size()
    folds = W.drop_duplicates(["leaf_UID", "fold"])[["leaf_UID", "fold"]]
    comp = dict(s_plot2=s_p2, s_leaf2=s_a2, s_date2=s_d2, s_int2=s_e2, s_rep2_leaf=s_w2_leaf, mean_intervals_per_leaf=float(n_int_leaf.mean()),
                n_intervals=int(len(iv)), n_leaves=int(iv.leaf.nunique()), n_plots=int(iv.pl.nunique()), n_dates=int(iv.date.nunique()),
                real_delta_leaf=float(W.groupby(["leaf_UID", "rep"]).d.sum().groupby(level=0).mean().mean()))
    return iv.reset_index(), folds, comp


def _codes(x):
    u, c = np.unique(np.asarray(x), return_inverse=True); return c, len(u)


def boot_l1(leafv, plot_codes, P, rng):
    s = np.bincount(plot_codes, weights=leafv, minlength=P); c = np.bincount(plot_codes, minlength=P).astype(float)
    Wp = rng.multinomial(P, np.full(P, 1.0 / P), size=NB); return (Wp @ s) / (Wp @ c)


def boot_l2(v, pc, P, dc, D, rng):
    Wp = rng.multinomial(P, np.full(P, 1.0 / P), size=NB); Wd = rng.multinomial(D, np.full(D, 1.0 / D), size=NB)
    W = Wp[:, pc] * Wd[:, dc]; den = W.sum(1); ok = den > 0
    return (W[ok] @ v) / den[ok]


def ci_p(est, bs):
    lo, hi = np.quantile(bs, [0.025, 0.975]); p = min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()))
    return lo, hi, max(p, 1.0 / (len(bs) + 1))


def one(regime, eff, sim, iv, folds, comp, keep_boot=False):
    rng = np.random.default_rng([SEED, {"estimated": 1, "no_date": 2, "date_x2": 3}[regime], int(round(eff * 1e4)), sim])
    pc, P = _codes(iv.pl); dc, D = _codes(iv.date); lc, NL = _codes(iv.leaf)
    s_d = np.sqrt(comp["s_date2"]) * {"estimated": 1.0, "no_date": 0.0, "date_x2": np.sqrt(2.0)}[regime]
    d_int = eff / comp["mean_intervals_per_leaf"]
    base = (d_int + rng.normal(0, np.sqrt(comp["s_plot2"]), P)[pc] + rng.normal(0, np.sqrt(comp["s_leaf2"]), NL)[lc]
            + rng.normal(0, s_d, D)[dc] + rng.normal(0, np.sqrt(comp["s_int2"]), len(iv)))
    n_int = np.bincount(lc, minlength=NL)
    rep_noise = rng.normal(0, np.sqrt(comp["s_rep2_leaf"]), (NL, 5))                       # per leaf and repeat (refit noise)
    leaf_true = np.bincount(lc, weights=base, minlength=NL)
    leaf_rep = leaf_true[:, None] + rep_noise                                                # leaf value in each repeat
    leafv = leaf_rep.mean(1); plot_of_leaf = np.zeros(NL, int); plot_of_leaf[lc] = pc
    # interval values (mean over repeats): repeat noise spread over a leaf's intervals
    v = base + (rep_noise.mean(1) / n_int)[lc]
    bs1 = boot_l1(leafv, plot_of_leaf, P, rng); lo1, hi1, p1 = ci_p(leafv.mean(), bs1)
    bs2 = boot_l2(v, pc, P, dc, D, rng); lo2, hi2, p2 = ci_p(v.mean(), bs2)
    lid = {l: i for i, l in enumerate(np.unique(iv.leaf))}
    fd = []
    for f, g in folds.groupby("fold"):
        r = int(f[1]); idx = np.array([lid[l] for l in g.leaf_UID]); fd.append(leaf_rep[idx, r].mean())
    t, p3, _ = corrected_t(np.array(fd), 460 - 92, 92)
    sgn = np.sign([leafv.mean(), v.mean(), np.mean(fd)])
    rej = (p1 < 0.05, p2 < 0.05, p3 < 0.05)
    if keep_boot: return dict(L1_se=float(np.std(bs1)), L2_se=float(np.std(bs2)))
    return dict(regime=regime, effect=eff, sim=sim, est=leafv.mean(), L1=rej[0], L2=rej[1], L3=rej[2], unanimous=all(rej) and len(set(sgn)) == 1,
                any=any(rej), L1_cover=lo1 <= eff <= hi1, L2_cover=lo2 <= d_int <= hi2, L1_width=hi1 - lo1)


def real_se(iv):
    rng = np.random.default_rng(5); pc, P = _codes(iv.pl); dc, D = _codes(iv.date); lc, NL = _codes(iv.leaf)
    leafv = np.bincount(lc, weights=iv.d.values, minlength=NL); pol = np.zeros(NL, int); pol[lc] = pc
    return float(np.std(boot_l1(leafv, pol, P, rng))), float(np.std(boot_l2(iv.d.values, pc, P, dc, D, rng)))


def sim_se(iv, folds, comp, n=40):
    R = [one("estimated", 0.0, 10000 + s, iv, folds, comp, keep_boot=True) for s in range(n)]
    return float(np.mean([r["L1_se"] for r in R])), float(np.mean([r["L2_se"] for r in R]))


def calibrate(iv, folds, comp):
    """Scale plot, leaf and interval variances by k1 so the simulated L1 (plot bootstrap) SE equals the real one, then the date
    variance by k2 so the simulated L2 (two-way bootstrap) SE equals the real one (two fixed-point passes)."""
    t1, t2 = real_se(iv); c = dict(comp)
    for _ in range(3):
        s1, s2 = sim_se(iv, folds, c)
        k1 = (t1 / s1) ** 2
        for key in ("s_plot2", "s_leaf2", "s_int2", "s_rep2_leaf"): c[key] *= k1
        lo, hi = -8.0, -1.0                                                    # bisection on log10(s_date2) for the L2 SE
        for _ in range(12):
            mid = (lo + hi) / 2; c["s_date2"] = 10 ** mid
            if sim_se(iv, folds, c, n=30)[1] < t2: lo = mid
            else: hi = mid
        c["s_date2"] = 10 ** ((lo + hi) / 2)
    s1, s2 = sim_se(iv, folds, c)
    c.update(real_L1_se=t1, real_L2_se=t2, sim_L1_se=s1, sim_L2_se=s2, calibrated=True)
    return c


if __name__ == "__main__":
    iv, folds, comp = design(); comp = calibrate(iv, folds, comp)
    # check: vectorised two-way bootstrap = reference implementation in distribution (same mean and SD of replicates)
    rng = np.random.default_rng(1); pc, P = _codes(iv.pl); dc, D = _codes(iv.date)
    ref = pigeonhole_bootstrap(iv.d.values, iv.pl.values, iv.date.values, B=2000, seed=2)["stats"]; vec = boot_l2(iv.d.values, pc, P, dc, D, rng)
    comp["check_pigeonhole_sd_ref_vs_vec"] = [float(np.std(ref)), float(np.std(vec))]
    json.dump(comp, open(OUT / "variance_components.json", "w"), indent=1); print(comp)
    J = [(r, e, s) for r in ("estimated", "no_date", "date_x2") for e in EFFECTS for s in range(NSIM)]
    R = pd.DataFrame(Parallel(n_jobs=int(sys.argv[1]) if len(sys.argv) > 1 else 20, verbose=2, batch_size=50)(delayed(one)(r, e, s, iv, folds, comp) for r, e, s in J))
    R.to_csv(OUT / "mc_runs.csv.gz", index=False)
    Sm = R.groupby(["regime", "effect"])[["L1", "L2", "L3", "unanimous", "any", "L1_cover", "L2_cover", "L1_width"]].mean().reset_index()
    Sm.to_csv(OUT / "mc_operating_characteristics.csv", index=False)
    mde = {}
    for reg, g in Sm.groupby("regime"):
        for col in ("L1", "L2", "L3", "unanimous"):
            ok = g[(g[col] >= 0.8) & (g.effect > 0)]; mde[f"{reg}_{col}"] = float(ok.effect.min()) if len(ok) else None
    json.dump(dict(mde_80=mde, nsim=NSIM, B=NB), open(OUT / "mc_mde.json", "w"), indent=1)
    print(Sm.round(3).to_string()); print(mde)
