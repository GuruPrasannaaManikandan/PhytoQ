"""recovery_v2 Stage B POST-HOC sensitivity analysis (deviation D5, doc 09 Part B.5): bootstrap resolution.

Registered analysis (run_stageB_analysis.py, B=2000) has a minimum attainable two-sided bootstrap p of 1/2000, so the Holm floor over the
120-test primary family is 120/2000 = 0.06 > 0.05 (defect D3): no primary test could reach significance. This script re-runs the SAME
comparisons, the SAME plot-cluster bootstrap with the SAME seed and RNG call sequence, the SAME Holm families and the SAME classification
rule, changing only B to 20000 (Holm floor 120/20000 = 0.006). It reads only the assembled Stage B outputs (no model is refitted) and writes
only to runs/recovery_v2/stageB/sensitivity_B20000/. The registered outputs are not touched and remain the primary record.

Check: the first 2000 resamples of each B=20000 stream are the registered B=2000 resamples, so the registered p / CI are reproduced from
them and compared against stageB_comparisons.csv.
Also reported (descriptive only, not used for classification): a normal-approximation p, 2*Phi(-|mean(bs)|/sd(bs)).
"""
from pathlib import Path
import sys, json, time
import numpy as np, pandas as pd
from scipy.stats import norm
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from src.recovery.r1 import SEED, holm

SRC = ROOT / "runs/recovery_v2/stageB"
OUT = SRC / "sensitivity_B20000"; OUT.mkdir(exist_ok=False)
LL = pd.read_csv(SRC / "stageB_leaf_loglik.csv.gz")
REG = pd.read_csv(SRC / "stageB_comparisons.csv")
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
plot_of = S.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID
PROTS = ("grouped_cv", "loyo_2324", "loyo_2423"); M1, M2 = 0.03, 0.05; B_NEW, B_REG = 20000, 2000

leaf = LL.groupby(["config", "mode", "protocol", "leaf_UID"]).ll.mean()
s8 = pd.read_csv(ROOT / "runs/recovery_v2/stage8/stage8_leaf_loglik.csv.gz")
s8 = s8[(s8.model == "B1_tv") & (s8.fit == "tuned") & s8.covset.isin(["DR", "D"])]
ref = s8.groupby(["covset", "protocol", "leaf_UID"]).ll.mean()


def vec(cfg, mode, prot):
    if cfg in ("DR8", "D8"):
        return ref.loc[(cfg[:-1], prot)]
    return leaf.loc[(cfg, mode, prot)]


def boot(d, leaves, B):
    # identical RNG call sequence to the registered boot(); cluster mean computed from per-plot sums (same value, faster)
    pl = plot_of.loc[leaves].values; up = np.unique(pl); pos = {p: i for i, p in enumerate(up)}
    pi = np.array([pos[p] for p in pl]); sums = np.bincount(pi, weights=d, minlength=len(up)); cnt = np.bincount(pi, minlength=len(up))
    rng = np.random.default_rng(SEED); out = np.empty(B)
    for b in range(B):
        k = np.searchsorted(up, rng.choice(up, len(up)))
        out[b] = sums[k].sum() / cnt[k].sum()
    return out


def pboot(bs, B):
    return max(1.0 / B, min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean())))


def compare(A, mA, Bc, mB, prot, family, tier):
    a = vec(A, mA, prot); b = vec(Bc, mB, prot); idx = a.index.intersection(b.index)
    d = (a.loc[idx] - b.loc[idx]).values; bs = boot(d, idx, B_NEW); b0 = bs[:B_REG]
    lo90, hi90 = np.percentile(bs, [5, 95])
    n_le0, n_ge0 = int((bs <= 0).sum()), int((bs >= 0).sum())
    return dict(tier=tier, family=family, protocol=prot, A=A, mode_A=mA, B=Bc, mode_B=mB, n_leaves=len(d), delta=d.mean(),
                ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5), ci90_lo=lo90, ci90_hi=hi90,
                equiv_0p03=bool(lo90 > -M1 and hi90 < M1), equiv_0p05=bool(lo90 > -M2 and hi90 < M2),
                n_resamples_le0=n_le0, n_resamples_ge0=n_ge0, at_floor=bool(min(n_le0, n_ge0) == 0),
                p_value=pboot(bs, B_NEW), p_normal=float(2 * norm.sf(abs(bs.mean()) / bs.std(ddof=1))),
                reg_p_check=pboot(b0, B_REG), reg_ci_lo_check=np.percentile(b0, 2.5), reg_ci_hi_check=np.percentile(b0, 97.5))


t0 = time.time()
Q4 = ["q1", "q2_L1", "q3_noreup", "q4_none", "q4_chain", "q_zz", "q_frozen"]
rows = []
for prot in PROTS:
    for mode in ("add", "replace"):
        for q in Q4:
            for c in ("lin", "trig"): rows.append(compare(q, mode, c, mode, prot, "primary", "primary"))
        for c in ("lin8", "trig8"): rows.append(compare("q3_dense8", mode, c, mode, prot, "primary", "primary"))
        for q in ("fx_iqp", "fx_frozen_wide"):
            for c in ("fx_rff", "fx_poly2"): rows.append(compare(q, mode, c, mode, prot, "primary", "primary"))
        for q in Q4 + ["q3_dense8"]:
            for c in ("mlp", "tanh"): rows.append(compare(q, mode, c, mode, prot, f"sec_a|{prot}", "secondary"))
        for alt in ("q4_none", "q2_L1", "q3_noreup", "q_frozen", "q4_chain", "q_zz"):
            rows.append(compare("q1", mode, alt, mode, prot, f"sec_c|{prot}", "secondary"))
    for q in Q4 + ["q3_dense8", "fx_iqp", "fx_frozen_wide", "lin", "trig", "mlp"]:
        rows.append(compare(q, "add", "DR8", None, prot, f"sec_b|{prot}", "secondary"))
    rows.append(compare("lin", "add", "DR8", None, prot, f"sec_b|{prot}", "secondary"))
CMP = pd.DataFrame(rows).drop_duplicates(subset=["tier", "family", "protocol", "A", "mode_A", "B", "mode_B"]).reset_index(drop=True)
prim = CMP.tier == "primary"
assert prim.sum() == 120, prim.sum()
CMP.loc[prim, "p_holm"] = holm(CMP.loc[prim, "p_value"].tolist())
CMP.loc[prim, "p_holm_normal"] = holm(CMP.loc[prim, "p_normal"].tolist())
for fam, g in CMP[~prim].groupby("family"):
    CMP.loc[g.index, "p_holm"] = holm(g.p_value.tolist()); CMP.loc[g.index, "p_holm_normal"] = holm(g.p_normal.tolist())

# reproduction check against the registered B=2000 table
key = ["tier", "family", "protocol", "A", "mode_A", "B", "mode_B"]
R = REG.copy(); R["mode_B"] = R.mode_B.fillna("NA"); C = CMP.copy(); C["mode_B"] = C.mode_B.fillna("NA")
J = C.merge(R, on=key, suffixes=("", "_reg"), how="outer", indicator=True)
assert (J._merge == "both").all() and len(J) == len(REG) == len(CMP), J._merge.value_counts()
chk = dict(n=len(J), max_abs_delta_diff=float((J.delta - J.delta_reg).abs().max()),
           max_abs_p_diff=float((J.reg_p_check - J.p_value_reg).abs().max()),
           max_abs_ci_lo_diff=float((J.reg_ci_lo_check - J.ci_lo_reg).abs().max()),
           max_abs_ci_hi_diff=float((J.reg_ci_hi_check - J.ci_hi_reg).abs().max()))
CMP.to_csv(OUT / "stageB_comparisons_B20000.csv", index=False)


def classify(P, pcol):
    cls = []
    for prot in PROTS:
        for (q, mode), g in P[P.protocol == prot].groupby(["A", "mode_A"]):
            sig = g[pcol] < 0.05
            if (sig & (g.delta > 0)).all(): c = "better"
            elif (sig & (g.delta < 0)).any(): c = "worse"
            elif g.equiv_0p03.all(): c = "equivalent"
            else: c = "inconclusive"
            cls.append(dict(protocol=prot, config=q, mode=mode, classification=c, controls="/".join(g.B),
                            deltas="/".join(f"{x:+.3f}" for x in g.delta), p_holm="/".join(f"{x:.3g}" for x in g[pcol]),
                            equiv_0p05_all=bool(g.equiv_0p05.all())))
    return pd.DataFrame(cls)


CL = classify(CMP[CMP.tier == "primary"], "p_holm")
CLn = classify(CMP[CMP.tier == "primary"], "p_holm_normal").rename(columns={"classification": "classification_normal_p"})
CLr = pd.read_csv(SRC / "stageB_classification.csv").rename(columns={"classification": "classification_registered_B2000"})
CL = CL.merge(CLn[["protocol", "config", "mode", "classification_normal_p"]], on=["protocol", "config", "mode"]) \
       .merge(CLr[["protocol", "config", "mode", "classification_registered_B2000"]], on=["protocol", "config", "mode"])
CL.to_csv(OUT / "stageB_classification_B20000.csv", index=False)
P = CMP[prim]
meta = dict(analysis="post-hoc sensitivity (deviation D5); registered B=2000 analysis remains primary", B=B_NEW, seed=SEED,
            holm_floor_primary=120 / B_NEW, n_primary=int(prim.sum()), n_total=len(CMP), reproduction_check_vs_registered=chk,
            primary_at_floor=int(P.at_floor.sum()), primary_holm_lt_0p05=int((P.p_holm < 0.05).sum()),
            primary_holm_normal_lt_0p05=int((P.p_holm_normal < 0.05).sum()), primary_raw_lt_0p05=int((P.p_value < 0.05).sum()),
            primary_equiv_0p03=int(P.equiv_0p03.sum()), primary_equiv_0p05=int(P.equiv_0p05.sum()), seconds=round(time.time() - t0, 1))
json.dump(meta, open(OUT / "sensitivity_meta.json", "w"), indent=1)
print(json.dumps(meta, indent=1)); print(CL.to_string())
