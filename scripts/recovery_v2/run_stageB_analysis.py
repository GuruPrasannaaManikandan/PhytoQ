"""recovery_v2 Stage B analysis (doc 09 Part A, A6-A7). Reads runs/recovery_v2/stageB/stageB_{fits,leaf_loglik,predictions}.

Primary: mean held-out interval log-lik per leaf (grouped CV: leaf value averaged over the 5 repeats); plot-cluster bootstrap
B=2000 (seed 20261211), 95%/90% percentile CI, two-sided bootstrap p; one Holm family over all 120 primary tests; equivalence
margin +-0.03 (sensitivity +-0.05). Classification per quantum variant x mode on grouped CV.
"""
from pathlib import Path
import sys, json
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from src.recovery.r1 import SEED, holm

OUT = ROOT / "runs/recovery_v2/stageB"
FITS = pd.read_csv(OUT / "stageB_fits.csv"); LL = pd.read_csv(OUT / "stageB_leaf_loglik.csv.gz"); PR = pd.read_csv(OUT / "stageB_predictions.csv.gz")
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
plot_of = S.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID
PROTS = ("grouped_cv", "loyo_2324", "loyo_2423"); M1, M2 = 0.03, 0.05; B = 2000
LAMS = sorted({float(c.split("_l")[-1]) for c in FITS.columns if c.startswith("inner_ll_l")})

# per-leaf values: grouped CV averaged over repeats
LL["rep"] = np.where(LL.protocol == "grouped_cv", LL.fold.str[:2], "x")
leaf = LL.groupby(["config", "mode", "protocol", "leaf_UID"]).ll.mean()
r0 = LL[(LL.protocol == "grouped_cv") & (LL.rep == "r0")].set_index(["config", "mode", "leaf_UID"]).ll
s8 = pd.read_csv(ROOT / "runs/recovery_v2/stage8/stage8_leaf_loglik.csv.gz")
s8 = s8[(s8.model == "B1_tv") & (s8.fit == "tuned") & s8.covset.isin(["DR", "D"])]
ref = s8.groupby(["covset", "protocol", "leaf_UID"]).ll.mean()


def vec(cfg, mode, prot):
    if cfg in ("DR8", "D8"):
        return ref.loc[(cfg[:-1], prot)]
    return leaf.loc[(cfg, mode, prot)]


def boot(d, leaves):
    pl = plot_of.loc[leaves].values; up = np.unique(pl); gi = {p: np.flatnonzero(pl == p) for p in up}
    rng = np.random.default_rng(SEED)
    return np.array([d[np.concatenate([gi[p] for p in rng.choice(up, len(up))])].mean() for _ in range(B)])


def compare(A, mA, Bc, mB, prot, family, tier):
    a = vec(A, mA, prot); b = vec(Bc, mB, prot); idx = a.index.intersection(b.index)
    d = (a.loc[idx] - b.loc[idx]).values; bs = boot(d, idx)
    lo90, hi90 = np.percentile(bs, [5, 95])
    return dict(tier=tier, family=family, protocol=prot, A=A, mode_A=mA, B=Bc, mode_B=mB, n_leaves=len(d), ll_A=a.loc[idx].mean(), ll_B=b.loc[idx].mean(),
                delta=d.mean(), ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5), ci90_lo=lo90, ci90_hi=hi90,
                equiv_0p03=bool(lo90 > -M1 and hi90 < M1), equiv_0p05=bool(lo90 > -M2 and hi90 < M2),
                p_value=max(1.0 / B, min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()))))


Q4 = ["q1", "q2_L1", "q3_noreup", "q4_none", "q4_chain", "q_zz", "q_frozen"]
rows = []
for prot in PROTS:
    for mode in ("add", "replace"):
        for q in Q4:
            for c in ("lin", "trig"): rows.append(compare(q, mode, c, mode, prot, "primary", "primary"))
        for c in ("lin8", "trig8"): rows.append(compare("q3_dense8", mode, c, mode, prot, "primary", "primary"))
        for q in ("fx_iqp", "fx_frozen_wide"):
            for c in ("fx_rff", "fx_poly2"): rows.append(compare(q, mode, c, mode, prot, "primary", "primary"))
        # secondary (a) vs mlp / tanh
        for q in Q4 + ["q3_dense8"]:
            for c in ("mlp", "tanh"): rows.append(compare(q, mode, c, mode, prot, f"sec_a|{prot}", "secondary"))
        # secondary (c) quantum-internal ablations
        for alt in ("q4_none", "q2_L1", "q3_noreup", "q_frozen", "q4_chain", "q_zz"):
            rows.append(compare("q1", mode, alt, mode, prot, f"sec_c|{prot}", "secondary"))
        # diagnostics: fixed input scale (r0 + LOYO only -> compare on those leaves; grouped CV uses r0)
    for q in Q4 + ["q3_dense8", "fx_iqp", "fx_frozen_wide", "lin", "trig", "mlp"]:
        rows.append(compare(q, "add", "DR8", None, prot, f"sec_b|{prot}", "secondary"))
    rows.append(compare("lin", "add", "DR8", None, prot, f"sec_b|{prot}", "secondary"))
CMP = pd.DataFrame(rows).drop_duplicates(subset=["tier", "family", "protocol", "A", "mode_A", "B", "mode_B"])
prim = CMP.tier == "primary"
assert prim.sum() == 120, prim.sum()
CMP.loc[prim, "p_holm"] = holm(CMP.loc[prim, "p_value"].tolist())
for fam, g in CMP[~prim].groupby("family"):
    CMP.loc[g.index, "p_holm"] = holm(g.p_value.tolist())
CMP.to_csv(OUT / "stageB_comparisons.csv", index=False)

# classification (grouped CV primary; LOYO reported alongside)
cls = []
for prot in PROTS:
    P_ = CMP[prim & (CMP.protocol == prot)]
    for (q, mode), g in P_.groupby(["A", "mode_A"]):
        sig = g.p_holm < 0.05
        if (sig & (g.delta > 0)).all(): c = "better"
        elif (sig & (g.delta < 0)).any(): c = "worse"
        elif g.equiv_0p03.all(): c = "equivalent"
        else: c = "inconclusive"
        cls.append(dict(protocol=prot, config=q, mode=mode, classification=c, controls="/".join(g.B), deltas="/".join(f"{x:+.3f}" for x in g.delta),
                        p_holm="/".join(f"{x:.3g}" for x in g.p_holm), equiv_0p05_all=bool(g.equiv_0p05.all())))
pd.DataFrame(cls).to_csv(OUT / "stageB_classification.csv", index=False)

# B2 input-scale diagnostic: q1 with fixed input scale vs trained scale; grouped CV uses repeat r0 for both (like-for-like)
dg = []
for prot in PROTS:
    for mode in ("add", "replace"):
        for alt in ("q1_s025", "q1_s05", "q1_s2"):
            if prot == "grouped_cv":
                a = r0.loc[(alt, mode)]; b = r0.loc[("q1", mode)].loc[a.index]
            else:
                a = leaf.loc[(alt, mode, prot)]; b = leaf.loc[("q1", mode, prot)].loc[a.index]
            d = (a - b).values; bs = boot(d, a.index)
            dg.append(dict(protocol=prot, mode=mode, A=alt, B="q1", delta=d.mean(), ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5)))
pd.DataFrame(dg).round(4).to_csv(OUT / "stageB2_input_scale.csv", index=False)

# fit summary
F = FITS.copy(); F["gap"] = -F.test_ll_per_leaf - F.train_nll_per_leaf
F["lam_boundary"] = np.where(F.lam_selected == min(LAMS), "lower", np.where(F.lam_selected == max(LAMS), "upper", "interior"))
agg = F.groupby(["config", "mode", "protocol"]).agg(n_fits=("fold", "size"), test_ll=("test_ll_per_leaf", "mean"), train_nll=("train_nll_per_leaf", "mean"),
    gap=("gap", "mean"), lam_median=("lam_selected", "median"), n_upper=("lam_boundary", lambda s: (s == "upper").sum()),
    n_lower=("lam_boundary", lambda s: (s == "lower").sum()), seed_sd=("seed_test_ll_sd", "mean"), n_eff=("n_effective", "first"),
    pca_evr=("pca_evr", "mean"), sec_fit=("sec_per_outer_fit", "mean"), sec_task=("sec_task", "mean"))
for c in ("jac_rank", "jac_n_params", "jac_eff_dim_participation", "meyer_wallach_mean"):
    if c in F: agg[c] = F[F.fold.str.startswith("r0", na=False)].groupby(["config", "mode", "protocol"])[c].mean()
lm = leaf.groupby(["config", "mode", "protocol"]).mean().rename("ll_leaf_mean"); agg = agg.join(lm)
agg.round(5).to_csv(OUT / "stageB_fit_summary.csv")
F.groupby(["config", "lam_selected"]).size().unstack(fill_value=0).to_csv(OUT / "stageB_lambda_distribution.csv")

# discrimination / calibration on grouped CV r0 + LOYO
PR = PR.merge(S[["sample_id", "year", "doy", "plot_UID", "label_H3", "label_H7"]], on="sample_id")
PR["y"] = np.where(PR.horizon == 3, PR.label_H3, PR.label_H7); PR = PR[PR.y.notna()]
PR = PR[(PR.protocol != "grouped_cv") | PR.fold.str.startswith("r0")]


def strat_auc(h):
    num = den = 0.0
    for _, g in h.groupby(["year", "doy"]):
        if len(g) >= 15 and g.y.nunique() == 2: num += len(g) * roc_auc_score(g.y, g.risk); den += len(g)
    return num / den if den else np.nan


dm = []
for (cfg, mode, prot, h), g in PR.groupby(["config", "mode", "protocol", "horizon"]):
    y, p = g.y.to_numpy(int), g.risk.to_numpy()
    folds = [x for _, x in g.groupby("fold")]
    dm.append(dict(config=cfg, mode=mode, protocol=prot, horizon=h, n=len(g),
                   pr_auc=np.mean([average_precision_score(x.y, x.risk) for x in folds]), roc_auc=np.mean([roc_auc_score(x.y, x.risk) for x in folds]),
                   bss=1 - brier_score_loss(y, p) / (y.mean() * (1 - y.mean())), within_day_auc=strat_auc(g)))
pd.DataFrame(dm).round(4).to_csv(OUT / "stageB_discrimination.csv", index=False)
json.dump({"margin_primary": M1, "margin_sensitivity": M2, "B": B, "lambdas": LAMS, "n_primary": int(prim.sum())}, open(OUT / "stageB_analysis_meta.json", "w"), indent=1)
print(pd.DataFrame(cls).to_string())
