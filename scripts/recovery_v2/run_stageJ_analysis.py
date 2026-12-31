"""recovery_v2 Stage J analysis (POST HOC; rules fixed in doc 39 before any Stage J result was seen).

J1  synthetic matrix: per cell and head, held-out regret vs the oracle (mean, 95% t-CI over the 10 replicates), C-index;
    contrasts paired over replicates (independent data sets), Delta = held-out log-likelihood per leaf of A minus B
    (positive favours A); paired t-test; Holm over all J1 contrasts; equivalence = 90% CI within +-0.03 nats per leaf;
    verdicts for the pre-registered hypotheses H1-H4.
J5  synthetic shift tests (base cells): regret under each shift; contrasts q1 - trig_full and q1 - lin per shift and mechanism,
    paired over replicates, Holm within J5.
J2/J3 real data: trig_rp24 and q_tf (Stage J full protocol) under the three-test rule of Stage I (run_stageI_analysis.contrast
    re-implemented unchanged): families J2 (q1 vs trig_rp24, trig_rp24 vs trig_full, trig_rp24 vs lin) and J3 (q_tf vs q1, trig,
    trig_full, lin), both modes.
Outputs: runs/recovery_v2/stageJ/analysis/.
"""
from pathlib import Path
import sys, json, pickle, glob
import numpy as np, pandas as pd
from scipy import stats
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from src.recovery.r1 import SEED
from src.recovery_v2.inference_g import pigeonhole_bootstrap, boot_ci_p, corrected_t, holm, multiplicities

RV = ROOT / "runs/recovery_v2"; OUT = RV / "stageJ/analysis"; OUT.mkdir(parents=True, exist_ok=True)
EQ = 0.03; NB = 20000

# ------------------------------------------------------------------ J1 synthetic
rows, shifts = [], []
for f in sorted((RV / "stageJ/synthetic/tasks").glob("*.pkl")):
    d = pickle.load(open(f, "rb")); t = d["test"]
    rows.append(dict(cell=d["cell"], rep=d["rep"], head=d["head"], mech=d["mech"], N=d["N"], snr=d["snr"], rho=d["rho"], cens=d["cens"],
                     cmech=d["cmech"], lam=d["lam"], lam_at_top=d["lam_at_top"], ll=t["ll_per_leaf"], oracle=t["oracle_per_leaf"], regret=t["regret"],
                     cindex=t["cindex"], cindex_oracle=t["cindex_oracle"], cens_frac=t["cens_frac"], train_regret=d["train"]["regret"],
                     n_train_leaves=d["n_train_leaves"], n_effective=d["n_effective"], sec=d["sec"], device=d["device"]))
    for nm, s in d.get("shift", {}).items():
        shifts.append(dict(cell=d["cell"], rep=d["rep"], head=d["head"], mech=d["mech"], shift=nm, ll=s["ll_per_leaf"], regret=s["regret"], cindex=s["cindex"]))
S = pd.DataFrame(rows); S.to_csv(OUT / "synthetic_all.csv", index=False)
cnt = S.groupby(["cell", "head"]).rep.nunique(); cnt.to_csv(OUT / "synthetic_counts.csv")
complete = cnt.eq(10).all()
summ = S.groupby(["cell", "mech", "head"]).agg(regret_mean=("regret", "mean"), regret_sd=("regret", "std"), n=("rep", "nunique"),
                                              cindex=("cindex", "mean"), cindex_oracle=("cindex_oracle", "mean"), lam_top=("lam_at_top", "sum"),
                                              gap=("train_regret", lambda s: float(np.nan)), cens_frac=("cens_frac", "mean"), sec=("sec", "median")).reset_index()
summ["regret_ci_half"] = stats.t.ppf(0.975, summ.n - 1) * summ.regret_sd / np.sqrt(summ.n)
G = S.assign(gap=S.regret - S.train_regret).groupby(["cell", "head"]).gap.mean()
summ = summ.drop(columns="gap").merge(G.rename("generalisation_gap").reset_index(), on=["cell", "head"])
summ.to_csv(OUT / "synthetic_summary.csv", index=False)


def paired(df, a, b, keys):
    out = []
    for k, g in df.groupby(keys):
        p = g.pivot_table(index="rep", columns="head", values="ll")
        if a not in p or b not in p: continue
        d = (p[a] - p[b]).dropna(); n = len(d)
        if n < 3: continue
        m, se = d.mean(), d.std(ddof=1) / np.sqrt(n); tq, tq90 = stats.t.ppf(0.975, n - 1), stats.t.ppf(0.95, n - 1)
        pv = stats.ttest_rel(p.loc[d.index, a], p.loc[d.index, b]).pvalue
        out.append(dict(zip(keys, k if isinstance(k, tuple) else (k,))) | dict(A=a, B=b, n=n, delta=m, ci_lo=m - tq * se, ci_hi=m + tq * se,
                     ci90_lo=m - tq90 * se, ci90_hi=m + tq90 * se, p=pv))
    return out


base_cells = [c for c in S.cell.unique() if c.endswith("__base")]
C = []
for a, b in [("q1", "lin"), ("q1", "trig"), ("q1", "trig_full"), ("q1", "trig_rp24")]:
    C += paired(S, a, b, ["cell"])
for a, b in [("q1", "q4_none"), ("q1", "q_tf"), ("q1", "mlp16"), ("q1", "trig_pair"), ("q1", "fx_rff200")]:
    C += paired(S[S.cell.isin(base_cells)], a, b, ["cell"])
J1 = pd.DataFrame(C); J1["p_holm"] = holm(J1.p.values)
J1["result"] = np.where(J1.p_holm < 0.05, np.where(J1.delta > 0, "A better (supported)", "B better (supported)"), "not supported")
J1["equivalent_0p03"] = (J1.ci90_lo > -EQ) & (J1.ci90_hi < EQ)
J1["mech"] = J1.cell.str.split("__").str[0]; J1["factor"] = J1.cell.str.split("__").str[1]
J1.to_csv(OUT / "J1_synthetic_contrasts.csv", index=False)


def look(cell, a, b):
    r = J1[(J1.cell == cell) & (J1.A == a) & (J1.B == b)]; return r.iloc[0] if len(r) else None


H = {}
r_teacher = look("teacher__base", "q1", "trig_full"); r_tN150 = look("teacher__N150", "q1", "trig_full"); r_tN1000 = look("teacher__N1000", "q1", "trig_full")
others = J1[(J1.A == "q1") & (J1.B == "trig_full") & (J1.mech != "teacher")]
H["H1_circuit_beats_trig_full_only_for_teacher"] = dict(
    teacher_base=None if r_teacher is None else r_teacher[["delta", "ci_lo", "ci_hi", "p_holm", "result"]].to_dict(),
    teacher_N150=None if r_tN150 is None else r_tN150[["delta", "ci_lo", "ci_hi", "p_holm", "result"]].to_dict(),
    non_teacher_cells_where_q1_supported_better=int((others.result == "A better (supported)").sum()), non_teacher_cells=int(len(others)))
r_lin = J1[(J1.cell == "linear__base") & (J1.B.isin(["lin"]))]
H["H2_linear_head_best_for_linear"] = dict(q1_minus_lin=None if not len(r_lin) else r_lin.iloc[0][["delta", "ci_lo", "ci_hi", "p_holm", "result"]].to_dict(),
    best_head_linear_base=summ[summ.cell == "linear__base"].sort_values("regret_mean").head(1)["head"].tolist())
H["H3_trig_full_gains_with_N"] = {c: (None if look(f"{m}__{c}", "q1", "trig_full") is None else float(look(f"{m}__{c}", "q1", "trig_full").delta))
                                  for m in ("linear", "pair_sparse", "teacher") for c in ("N150", "base", "N1000")}
H["H3_trig_full_gains_with_N"] = {f"{m}__{c}": (None if look(f"{m}__{c}", "q1", "trig_full") is None else float(look(f"{m}__{c}", "q1", "trig_full").delta))
                                  for m in ("linear", "pair_sparse", "teacher") for c in ("N150", "base", "N1000")}
spread = summ.groupby("cell").regret_mean.agg(lambda s: s.max() - s.min())
H["H4_spread_of_head_regrets"] = {c: float(spread.get(c, np.nan)) for c in sorted(spread.index) if any(x in c for x in ("snr03", "snr15", "cens60", "cens05", "base"))}
json.dump(dict(complete=bool(complete), n_tasks=len(S), hypotheses=H), open(OUT / "J1_hypotheses.json", "w"), indent=1, default=float)

# ------------------------------------------------------------------ J5 shifts
SH = pd.DataFrame(shifts); SH.to_csv(OUT / "synthetic_shifts_all.csv", index=False)
SHs = SH.groupby(["mech", "shift", "head"]).agg(regret_mean=("regret", "mean"), regret_sd=("regret", "std"), n=("rep", "nunique")).reset_index()
SHs.to_csv(OUT / "synthetic_shifts_summary.csv", index=False)
C5 = []
for a, b in [("q1", "trig_full"), ("q1", "lin")]:
    C5 += paired(SH, a, b, ["mech", "shift"])
J5 = pd.DataFrame(C5); J5["p_holm"] = holm(J5.p.values)
J5["result"] = np.where(J5.p_holm < 0.05, np.where(J5.delta > 0, "A better (supported)", "B better (supported)"), "not supported")
J5.to_csv(OUT / "J5_shift_contrasts.csv", index=False)

# ------------------------------------------------------------------ J2/J3 real data (three-test rule, as Stage I)
Sm = pd.read_csv(RV / "recovery_v2_samples_full_cohort.csv"); Sm["date"] = pd.to_datetime(Sm.t0).dt.strftime("%Y-%m-%d")
plot_of = Sm.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID
ivl = []
for stage, kinds in (("stageH", ("refit",)), ("stageI", ("full",)), ("stageJ/real", ("full",))):
    for f in sorted((RV / stage / "tasks").glob("*.pkl")):
        if f.name.split("__")[0] not in kinds: continue
        d = pickle.load(open(f, "rb"))
        if d["fold"].startswith("a"): continue
        if stage == "stageI" and d["config"] != "trig_full": continue
        if stage == "stageH" and d["config"] not in ("q1", "lin", "trig"): continue
        ivl.append(d["ivl"].assign(head=d["config"], mode=d["mode"], fold=d["fold"]))
I = pd.concat(ivl, ignore_index=True); I["date"] = Sm.date.values[I.origin_row.values]; I["key"] = I.leaf_UID + "|" + I.ta.round(7).astype(str)
cnt2 = I.groupby(["head", "mode"]).fold.nunique(); real_complete = bool(cnt2.eq(25).all()) and {"trig_rp24", "q_tf"} <= set(cnt2.index.get_level_values(0))
LF = I.groupby(["head", "mode", "fold", "leaf_UID"]).ll.sum(); LEAF = LF.groupby(["head", "mode", "leaf_UID"]).mean()
IV = I.groupby(["head", "mode", "key"]).agg(ll=("ll", "mean"), leaf_UID=("leaf_UID", "first"), date=("date", "first"))


def plot_boot(d, leaves):
    pl = plot_of.loc[leaves].values; up, pi = np.unique(pl, return_inverse=True)
    s = np.bincount(pi, weights=d, minlength=len(up)); c = np.bincount(pi, minlength=len(up)).astype(float)
    rng = np.random.default_rng(SEED); out = np.empty(NB)
    for b in range(NB):
        w = multiplicities(len(up), rng); out[b] = (w * s).sum() / (w * c).sum()
    return out


def contrast(fam, a, b, mode):
    la, lb = LEAF.loc[(a, mode)], LEAF.loc[(b, mode)]; idx = la.index.intersection(lb.index); d = (la.loc[idx] - lb.loc[idx]).values
    bs = plot_boot(d, idx); lo, hi, p1 = boot_ci_p(d.mean(), bs); lo90, hi90 = np.quantile(bs, [.05, .95])
    ia, ib = IV.loc[(a, mode)], IV.loc[(b, mode)]; k = ia.index.intersection(ib.index); dv = (ia.ll.loc[k] - ib.ll.loc[k]).values
    pg = pigeonhole_bootstrap(dv, plot_of.loc[ia.leaf_UID.loc[k]].values, ia.date.loc[k].values, B=NB, seed=SEED); lo2, hi2, p2 = boot_ci_p(dv.mean(), pg["stats"])
    fa, fb = LF.loc[(a, mode)], LF.loc[(b, mode)]; j = pd.concat([fa.rename("a"), fb.rename("b")], axis=1).dropna()
    fd = (j.a - j.b).groupby(level=0).mean(); nte = j.groupby(level=0).size().mean(); assert len(fd) == 25
    t, p3, _ = corrected_t(fd.values, 460 - nte, nte)
    return dict(family=fam, A=a, B=b, mode=mode, delta=float(d.mean()), ci_lo=lo, ci_hi=hi, equiv_bound=float(max(abs(lo90), abs(hi90))),
                L1_p=p1, L2_delta=float(dv.mean()), L2_p=p2, L3_delta=float(fd.mean()), L3_p=p3)


def classify(P):
    for lv in ("L1", "L2", "L3"): P[f"{lv}_p_holm"] = holm(P[f"{lv}_p"].values)
    same = (np.sign(P.delta) == np.sign(P.L2_delta)) & (np.sign(P.delta) == np.sign(P.L3_delta)); rej = P[["L1_p_holm", "L2_p_holm", "L3_p_holm"]].lt(0.05)
    P["classification"] = np.where(rej.all(axis=1) & same, "statistically supported", np.where(rej.any(axis=1), "inconclusive", "not supported"))
    for m in (0.01, 0.02, 0.03, 0.04, 0.05): P[f"equiv_{m:g}"] = P.equiv_bound < m
    return P


if real_complete:
    J2 = classify(pd.DataFrame([contrast("J2", a, b, m) for m in ("add", "replace") for a, b in [("q1", "trig_rp24"), ("trig_rp24", "trig_full"), ("trig_rp24", "lin")]]))
    J3 = classify(pd.DataFrame([contrast("J3", a, b, m) for m in ("add", "replace") for a, b in [("q_tf", "q1"), ("q_tf", "trig"), ("q_tf", "trig_full"), ("q_tf", "lin")]]))
    J2.to_csv(OUT / "J2_real_three_test.csv", index=False); J3.to_csv(OUT / "J3_real_three_test.csv", index=False)
    lvl = LEAF.groupby(["head", "mode"]).mean().rename("ll_per_leaf"); lvl.to_csv(OUT / "real_head_levels.csv")
trees_complete = {"gbm", "rf"} <= set(cnt2.index.get_level_values(0)) and bool(cnt2.loc[["gbm", "rf"]].eq(25).all())
if trees_complete:                                                        # family J4: practical discrete-time tree baselines
    J4 = classify(pd.DataFrame([contrast("J4", a, b, m) for m in ("add", "replace") for a, b in
                                [("gbm", "lin"), ("gbm", "q1"), ("gbm", "trig_full"), ("rf", "lin"), ("rf", "q1"), ("rf", "trig_full")]]))
    J4.to_csv(OUT / "J4_real_three_test.csv", index=False)
    LEAF.groupby(["head", "mode"]).mean().rename("ll_per_leaf").to_csv(OUT / "real_head_levels.csv")
json.dump(dict(synthetic_complete=bool(complete), real_complete=real_complete, n_synthetic_tasks=len(S),
               J1_counts=J1.result.value_counts().to_dict(), J5_counts=J5.result.value_counts().to_dict(),
               J2=None if not real_complete else J2.classification.value_counts().to_dict(),
               J3=None if not real_complete else J3.classification.value_counts().to_dict(),
               J4=None if not trees_complete else J4.classification.value_counts().to_dict()), open(OUT / "stageJ_summary.json", "w"), indent=1)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400)
print(summ.pivot_table(index="cell", columns="head", values="regret_mean").round(4).to_string())
print(J1[["cell", "A", "B", "delta", "ci_lo", "ci_hi", "p_holm", "result", "equivalent_0p03"]].round(4).to_string())
print(json.dumps(H, indent=1, default=float))
print(J5[["mech", "shift", "A", "B", "delta", "ci_lo", "ci_hi", "p_holm", "result"]].round(4).to_string())
if trees_complete: print(J4[["family", "mode", "A", "B", "delta", "ci_lo", "ci_hi", "L1_p_holm", "L2_p_holm", "L3_p_holm", "classification"]].round(4).to_string())
if real_complete: print(pd.concat([J2, J3])[["family", "mode", "A", "B", "delta", "ci_lo", "ci_hi", "equiv_bound", "L1_p_holm", "L2_p_holm", "L3_p_holm", "classification"]].round(4).to_string())
