"""recovery_v2 Stage K analysis (POST HOC; rules fixed in doc 44 before any Stage K result was seen).

K1  semi-synthetic control on the real design.
    Pooled: per replicate, Delta = mean over the 460 leaves of the held-out log-likelihood per leaf (averaged over the 5 repeats)
    of head A minus head B; paired t-test over the 10 replicates; Holm over all K1 pooled contrasts; regret vs the oracle.
    Per replicate: the manuscript's three-test rule (plot bootstrap, two-way plot x date bootstrap, corrected resampled t over the
    25 folds; B = 20,000), Holm over that replicate's contrasts; count of replicates with a statistically supported advantage.
K2  quantum-kernel baseline on the real benchmark: three-test rule (re-implemented unchanged from run_stageJ_analysis), family
    fx_qk vs lin, trig, trig_full, fx_gk, q1 in both modes, Holm within the family.
Outputs: runs/recovery_v2/stageK/analysis/.
"""
from pathlib import Path
import sys, json, pickle
import numpy as np, pandas as pd
from scipy import stats
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from src.recovery.r1 import SEED
from src.recovery_v2.inference_g import pigeonhole_bootstrap, boot_ci_p, corrected_t, holm, multiplicities

RV = ROOT / "runs/recovery_v2"; OUT = RV / "stageK/analysis"; OUT.mkdir(parents=True, exist_ok=True)
EQ, NB, N_LEAVES = 0.03, 20000, 460
Sm = pd.read_csv(RV / "recovery_v2_samples_full_cohort.csv"); Sm["date"] = pd.to_datetime(Sm.t0).dt.strftime("%Y-%m-%d")
plot_of = Sm.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID


def plot_boot(d, leaves):
    pl = plot_of.loc[leaves].values; up, pi = np.unique(pl, return_inverse=True)
    s = np.bincount(pi, weights=d, minlength=len(up)); c = np.bincount(pi, minlength=len(up)).astype(float)
    rng = np.random.default_rng(SEED); out = np.empty(NB)
    for b in range(NB):
        w = multiplicities(len(up), rng); out[b] = (w * s).sum() / (w * c).sum()
    return out


def tables(I, keys):
    I = I.copy(); I["date"] = Sm.date.values[I.origin_row.values]; I["key"] = I.leaf_UID + "|" + I.ta.round(7).astype(str)
    LF = I.groupby(keys + ["fold", "leaf_UID"]).ll.sum(); LEAF = LF.groupby(keys + ["leaf_UID"]).mean()
    IV = I.groupby(keys + ["key"]).agg(ll=("ll", "mean"), leaf_UID=("leaf_UID", "first"), date=("date", "first"))
    return LF, LEAF, IV


def three_test(LF, LEAF, IV, ka, kb, label):
    la, lb = LEAF.loc[ka], LEAF.loc[kb]; idx = la.index.intersection(lb.index); d = (la.loc[idx] - lb.loc[idx]).values
    bs = plot_boot(d, idx); lo, hi, p1 = boot_ci_p(d.mean(), bs); lo90, hi90 = np.quantile(bs, [.05, .95])
    ia, ib = IV.loc[ka], IV.loc[kb]; k = ia.index.intersection(ib.index); dv = (ia.ll.loc[k] - ib.ll.loc[k]).values
    pg = pigeonhole_bootstrap(dv, plot_of.loc[ia.leaf_UID.loc[k]].values, ia.date.loc[k].values, B=NB, seed=SEED); lo2, hi2, p2 = boot_ci_p(dv.mean(), pg["stats"])
    fa, fb = LF.loc[ka], LF.loc[kb]; j = pd.concat([fa.rename("a"), fb.rename("b")], axis=1).dropna()
    fd = (j.a - j.b).groupby(level=0).mean(); nte = j.groupby(level=0).size().mean(); assert len(fd) == 25, len(fd)
    t, p3, _ = corrected_t(fd.values, N_LEAVES - nte, nte)
    return dict(label, delta=float(d.mean()), ci_lo=lo, ci_hi=hi, ci90_lo=float(lo90), ci90_hi=float(hi90), equiv_bound=float(max(abs(lo90), abs(hi90))),
                L1_p=p1, L2_delta=float(dv.mean()), L2_lo=lo2, L2_hi=hi2, L2_p=p2, L3_delta=float(fd.mean()), L3_p=p3)


def classify(P):
    for lv in ("L1", "L2", "L3"): P[f"{lv}_p_holm"] = holm(P[f"{lv}_p"].values)
    same = (np.sign(P.delta) == np.sign(P.L2_delta)) & (np.sign(P.delta) == np.sign(P.L3_delta)); rej = P[["L1_p_holm", "L2_p_holm", "L3_p_holm"]].lt(0.05)
    P["classification"] = np.where(rej.all(axis=1) & same, "statistically supported", np.where(rej.any(axis=1), "inconclusive", "not supported"))
    for m in (0.01, 0.02, 0.03, 0.04, 0.05): P[f"equiv_{m:g}"] = P.equiv_bound < m
    return P


summary = {}
# ------------------------------------------------------------------ K1
K1T = sorted((RV / "stageK/semisynth/tasks").glob("*.pkl"))
if K1T:
    rows, ivl = [], []
    for f in K1T:
        d = pickle.load(open(f, "rb"))
        rows.append({k: d[k] for k in ("mech", "rep", "head", "fold", "lam", "lam_at_top", "test_ll_per_leaf", "oracle_per_leaf", "cens_frac_all", "sec", "device")})
        ivl.append(d["ivl"].assign(mech=d["mech"], rep=d["rep"], head=d["head"], fold=d["fold"]))
    R = pd.DataFrame(rows); R.to_csv(OUT / "K1_fits.csv", index=False)
    cnt = R.groupby(["mech", "head", "rep"]).fold.nunique(); complete = bool(cnt.eq(25).all()) and len(cnt) == 70
    I = pd.concat(ivl, ignore_index=True)
    # oracle per leaf (the same for every head and fold of a replicate: it depends only on the simulated outcome)
    O = I.groupby(["mech", "rep", "head", "fold", "leaf_UID"]).oracle.sum().groupby(["mech", "rep", "leaf_UID"]).mean()
    LF, LEAF, IV = tables(I, ["mech", "rep", "head"])
    per = LEAF.groupby(["mech", "rep", "head"]).mean().rename("ll").reset_index()
    per["oracle"] = [O.loc[(m, r)].mean() for m, r in zip(per.mech, per.rep)]; per["regret"] = per.oracle - per.ll
    per.to_csv(OUT / "K1_per_replicate.csv", index=False)
    reg = per.groupby(["mech", "head"]).regret.agg(["mean", "std", "count"]).reset_index()
    reg["ci_half"] = stats.t.ppf(0.975, reg["count"] - 1) * reg["std"] / np.sqrt(reg["count"]); reg.to_csv(OUT / "K1_regret.csv", index=False)
    pairs = {"teacher": [("q1", "trig_full"), ("q1", "trig"), ("q1", "lin")], "linear": [("q1", "trig_full"), ("q1", "lin")]}
    pooled = []
    for mech, ps in pairs.items():
        pv = per[per.mech == mech].pivot_table(index="rep", columns="head", values="ll")
        for a, b in ps:
            if a not in pv or b not in pv: continue
            dd = (pv[a] - pv[b]).dropna(); n = len(dd)
            if n < 3: continue
            m_, se = dd.mean(), dd.std(ddof=1) / np.sqrt(n)
            pooled.append(dict(mech=mech, A=a, B=b, n=n, delta=m_, ci_lo=m_ - stats.t.ppf(.975, n - 1) * se, ci_hi=m_ + stats.t.ppf(.975, n - 1) * se,
                               p=stats.ttest_rel(pv.loc[dd.index, a], pv.loc[dd.index, b]).pvalue))
    P1 = pd.DataFrame(pooled)
    if len(P1):
        P1["p_holm"] = holm(P1.p.values)
        P1["result"] = np.where(P1.p_holm < 0.05, np.where(P1.delta > 0, "A better (supported)", "B better (supported)"), "not supported")
        P1.to_csv(OUT / "K1_pooled.csv", index=False)
    within = []
    for mech, ps in pairs.items():
        for rep in sorted(per[per.mech == mech].rep.unique()):
            heads = set(per[(per.mech == mech) & (per.rep == rep)]["head"])
            if not all(cnt.get((mech, h, rep), 0) == 25 for h in heads): continue
            fam = [three_test(LF, LEAF, IV, (mech, rep, a), (mech, rep, b), dict(mech=mech, rep=rep, A=a, B=b)) for a, b in ps if a in heads and b in heads]
            if fam: within.append(classify(pd.DataFrame(fam)))
    W = pd.concat(within, ignore_index=True) if within else pd.DataFrame()
    if len(W):
        W.to_csv(OUT / "K1_within_replicate_three_test.csv", index=False)
        W["supported_A"] = (W.classification == "statistically supported") & (W.delta > 0)
        det = W.groupby(["mech", "A", "B"]).agg(replicates=("rep", "nunique"), supported_A=("supported_A", "sum"),
                                                 L1_reject=("L1_p_holm", lambda s: int((s < .05).sum())), L2_reject=("L2_p_holm", lambda s: int((s < .05).sum())),
                                                 L3_reject=("L3_p_holm", lambda s: int((s < .05).sum())), mean_delta=("delta", "mean")).reset_index()
        det.to_csv(OUT / "K1_detection.csv", index=False)
    summary["K1"] = dict(complete=complete, n_tasks=len(R), lam_at_top=int(R.lam_at_top.sum()), cens_frac=R.groupby("mech").cens_frac_all.mean().to_dict(),
                         regret=reg.round(4).to_dict("records"), pooled=P1.round(5).to_dict("records") if len(P1) else None,
                         detection=det.to_dict("records") if len(W) else None)
# ------------------------------------------------------------------ K2
K2T = sorted((RV / "stageK/qkernel/tasks").glob("*.pkl"))
if K2T:
    ivl = []
    for stage, kinds in (("stageH", ("refit",)), ("stageI", ("full",)), ("stageK/qkernel", ("full",))):
        for f in sorted((RV / stage / "tasks").glob("*.pkl")):
            if f.name.split("__")[0] not in kinds: continue
            d = pickle.load(open(f, "rb"))
            if d["fold"].startswith("a"): continue
            if stage == "stageI" and d["config"] != "trig_full": continue
            if stage == "stageH" and d["config"] not in ("q1", "lin", "trig"): continue
            ivl.append(d["ivl"].assign(head=d["config"], mode=d["mode"], fold=d["fold"]))
    I2 = pd.concat(ivl, ignore_index=True); c2 = I2.groupby(["head", "mode"]).fold.nunique()
    k2_complete = bool(c2.eq(25).all()) and {"fx_qk", "fx_gk"} <= set(c2.index.get_level_values(0))
    LF2, LEAF2, IV2 = tables(I2, ["head", "mode"])
    levels = LEAF2.groupby(["head", "mode"]).mean().rename("ll_per_leaf"); levels.to_csv(OUT / "K2_head_levels.csv")
    if k2_complete:
        fits = [pickle.load(open(f, "rb")) for f in K2T]
        lam = pd.DataFrame([dict(config=d["config"], mode=d["mode"], lam=d["lam"], boundary=d["lam_at_boundary"], n_eff=d["n_effective"]) for d in fits])
        K2 = classify(pd.DataFrame([three_test(LF2, LEAF2, IV2, ("fx_qk", m), (b, m), dict(family="K2", A="fx_qk", B=b, mode=m))
                                    for m in ("add", "replace") for b in ("lin", "trig", "trig_full", "fx_gk", "q1")]))
        K2.to_csv(OUT / "K2_three_test.csv", index=False)
        summary["K2"] = dict(complete=True, classification=K2.classification.value_counts().to_dict(), levels=levels.round(4).reset_index().to_dict("records"),
                             lam_at_boundary=lam.groupby(["config", "mode"]).boundary.sum().to_dict(), lam_median=lam.groupby(["config", "mode"]).lam.median().to_dict(),
                             n_eff=lam.groupby("config").n_eff.median().to_dict())
        pd.set_option("display.width", 250)
        print(K2[["mode", "A", "B", "delta", "ci_lo", "ci_hi", "equiv_bound", "L1_p_holm", "L2_p_holm", "L3_p_holm", "classification"]].round(4).to_string())
def _clean(o):
    if isinstance(o, dict): return {(k if isinstance(k, (str, int, float, bool)) or k is None else "|".join(map(str, k))): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [_clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer, np.bool_)): return o.item()
    return o


json.dump(_clean(summary), open(OUT / "stageK_summary.json", "w"), indent=1, default=str)
print(json.dumps(_clean(summary), indent=1, default=str)[:6000])
