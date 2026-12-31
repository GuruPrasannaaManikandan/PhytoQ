"""recovery_v2 Stage J numerical audit (POST HOC): computed answers to the independent review's numerical queries.

A1  Experiment II (Stage G family GP1-GP9) used B = 2,000 for both bootstraps (doc / run_stageG_analysis.py), Experiment I
    B = 20,000; the same contrast (color over calendar) therefore shows CI 0.074-0.215, Holm p 0.009 (B = 2,000, Holm over 9;
    0.009 is the resolution floor) against 0.074-0.217, Holm p 0.003 (B = 20,000, Holm over 13). This script repeats the
    Experiment II family with B = 20,000 for both bootstraps, the procedure of run_stageG_analysis.g1 otherwise unchanged, and
    reports whether any classification changes.
A2  Two-way (date-aware) equivalence bounds for the Experiment IV contrasts: max |90% CI limit| of the two-way bootstrap of the
    per-interval Delta, rescaled to nats per leaf by the mean number of intervals per leaf, next to the plot-bootstrap bound.
Outputs: runs/recovery_v2/stageJ/audit/.
"""
from pathlib import Path
import sys, json, pickle
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from src.recovery.r1 import SEED
from src.recovery_v2.inference_g import pigeonhole_bootstrap, boot_ci_p, corrected_t, holm, multiplicities

RV = ROOT / "runs/recovery_v2"; G = RV / "stageG"; OUT = RV / "stageJ/audit"; OUT.mkdir(parents=True, exist_ok=True)
S = pd.read_csv(RV / "recovery_v2_samples_full_cohort.csv"); S["date"] = pd.to_datetime(S.t0).dt.strftime("%Y-%m-%d")
plot_of = S.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID
GP = [("GP1", "R", "cal"), ("GP2", "YR", "Y"), ("GP3", "DR", "D"), ("GP4", "R42", "cal"), ("GP5", "YR42", "Y"),
      ("GP6", "DR42", "D"), ("GP7", "DDmgR", "DDmg"), ("GP8", "DDmgR42", "DDmg"), ("GP9", "Dmg", "cal")]


def plot_boot(d, leaves, nb):
    pl = plot_of.loc[leaves].values; up, pi = np.unique(pl, return_inverse=True)
    sums = np.bincount(pi, weights=d, minlength=len(up)); cnt = np.bincount(pi, minlength=len(up)).astype(float)
    rng = np.random.default_rng(SEED); out = np.empty(nb)
    for b in range(nb):
        w = multiplicities(len(up), rng); out[b] = (w * sums).sum() / (w * cnt).sum()
    return out


def g1_family(B):
    L = pd.read_csv(G / "g1/g1_leaf_loglik.csv.gz"); I = pd.read_csv(G / "g1/g1_interval_loglik.csv.gz")
    leaf = L.groupby(["covset", "protocol", "leaf_UID"]).ll.mean()
    fold = L[L.protocol == "grouped_cv"].groupby(["covset", "fold", "leaf_UID"]).ll.mean()
    I["key"] = I.leaf_UID + "|" + I.ta.round(7).astype(str); I["date"] = S.date.values[I.origin_row.values]
    ivl = I[I.protocol == "grouped_cv"].groupby(["covset", "key"]).agg(ll=("ll", "mean"), leaf_UID=("leaf_UID", "first"), date=("date", "first"))
    rows = []
    for name, a, b in GP:
        la, lb = leaf.loc[(a, "grouped_cv")], leaf.loc[(b, "grouped_cv")]; idx = la.index.intersection(lb.index); d = (la.loc[idx] - lb.loc[idx]).values
        bs = plot_boot(d, idx, B); lo, hi, p1 = boot_ci_p(d.mean(), bs)
        ia, ib = ivl.loc[a], ivl.loc[b]; k = ia.index.intersection(ib.index); dv = (ia.ll.loc[k] - ib.ll.loc[k]).values
        pg = pigeonhole_bootstrap(dv, plot_of.loc[ia.leaf_UID.loc[k]].values, ia.date.loc[k].values, B=B, seed=SEED); lo2, hi2, p2 = boot_ci_p(dv.mean(), pg["stats"])
        fa, fb = fold.loc[a], fold.loc[b]; j = pd.concat([fa.rename("a"), fb.rename("b")], axis=1).dropna()
        fd = (j.a - j.b).groupby(level=0).mean(); nte = j.groupby(level=0).size().mean(); t, p3, _ = corrected_t(fd.values, 460 - nte, nte)
        rows.append(dict(contrast=name, A=a, B_=b, delta=float(d.mean()), L1_ci_lo=lo, L1_ci_hi=hi, L1_p=p1, L2_delta=float(dv.mean()),
                         L2_ci_lo=lo2, L2_ci_hi=hi2, L2_p=p2, L3_p=p3, L3_delta=float(fd.mean())))
    P = pd.DataFrame(rows)
    for lv in ("L1", "L2", "L3"): P[f"{lv}_p_holm"] = holm(P[f"{lv}_p"].values)
    same = (np.sign(P.delta) == np.sign(P.L2_delta)) & (np.sign(P.delta) == np.sign(P.L3_delta)); rej = P[["L1_p_holm", "L2_p_holm", "L3_p_holm"]].lt(0.05)
    P["classification"] = np.where(rej.all(axis=1) & same, "statistically supported", np.where(rej.any(axis=1), "inconclusive", "not supported"))
    return P


if __name__ == "__main__":
    pub = pd.read_csv(G / "analysis/g1_primary_family.csv")
    P20 = g1_family(20000); P20["published_classification_B2000"] = pub.classification.values
    P20["published_L1_ci_lo"], P20["published_L1_ci_hi"], P20["published_L1_p_holm"], P20["published_L2_p_holm"] = pub.L1_ci_lo.values, pub.L1_ci_hi.values, pub.L1_p_holm.values, pub.L2_p_holm.values
    P20.to_csv(OUT / "A1_experiment2_B20000.csv", index=False)
    # A2: two-way equivalence bounds for Experiment IV (Stage H F1)
    F1 = pd.read_csv(RV / "stageH/analysis/F1_experiment4_three_test.csv")
    ipl = json.load(open(RV / "stageJ/mc/variance_components.json"))["mean_intervals_per_leaf"]
    I = []
    S2 = S
    for f in sorted((RV / "stageH/tasks").glob("refit__*.pkl")):
        d = pickle.load(open(f, "rb")); I.append(d["ivl"].assign(head=d["config"], mode=d["mode"], fold=d["fold"]))
    I = pd.concat(I); I["date"] = S2.date.values[I.origin_row.values]; I["key"] = I.leaf_UID + "|" + I.ta.round(7).astype(str)
    IV = I.groupby(["head", "mode", "key"]).agg(ll=("ll", "mean"), leaf_UID=("leaf_UID", "first"), date=("date", "first"))
    out = []
    for r in F1.itertuples():
        ia, ib = IV.loc[(r.A, r.mode_A)], IV.loc[(r.B, r.mode_A)]; k = ia.index.intersection(ib.index); dv = (ia.ll.loc[k] - ib.ll.loc[k]).values
        pg = pigeonhole_bootstrap(dv, plot_of.loc[ia.leaf_UID.loc[k]].values, ia.date.loc[k].values, B=20000, seed=SEED)["stats"]
        lo90, hi90 = np.quantile(pg, [0.05, 0.95]); bound2 = ipl * max(abs(lo90), abs(hi90))
        out.append(dict(A=r.A, B=r.B, mode=r.mode_A, delta=r.delta, equiv_bound_plot=r.equiv_bound, equiv_bound_twoway_per_leaf=float(bound2),
                        equiv_plot_0p03=bool(r.equiv_bound < 0.03), equiv_twoway_0p03=bool(bound2 < 0.03)))
    A2 = pd.DataFrame(out); A2.to_csv(OUT / "A2_twoway_equivalence.csv", index=False)
    pd.set_option("display.width", 250)
    print(P20[["contrast", "delta", "L1_ci_lo", "L1_ci_hi", "L1_p_holm", "L2_p_holm", "L3_p_holm", "classification", "published_classification_B2000",
               "published_L1_ci_lo", "published_L1_ci_hi", "published_L1_p_holm", "published_L2_p_holm"]].round(4).to_string())
    print(A2.round(4).to_string())
    print("A1 classification changes:", int((P20.classification != P20.published_classification_B2000).sum()))
    print("A2 equivalent to trig at 0.03: plot", A2[A2.B == "trig"].groupby("mode").equiv_plot_0p03.sum().to_dict(), "two-way", A2[A2.B == "trig"].groupby("mode").equiv_twoway_0p03.sum().to_dict())
