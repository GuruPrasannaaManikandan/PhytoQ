"""recovery_v2 Stage 6: multimodal fusion validation (B1_tv survival model, approved primary).

Modalities: M = calendar baseline + design (trt, genotype; year within-period), R = 29 hand-crafted RGB features,
E = frozen ResNet-18 embedding reduced to 16 PCs (PCA fitted on training origins only), W = 76 weather summaries (exploratory).
Fusion strategies:
  early  : concatenated covariates in one B1 model (M+R, M+E, M+R+E, M+W, M+R+W, R+W)
  late   : separate B1 models per modality (each with its own calendar baseline); k-day risks combined by mean logit
  missing: M+R model scored with R missing at test (replaced by the training mean) vs the model trained without R
Pseudo-replication: weather contrast re-tested with a DAY-cluster bootstrap (weather varies only by day) vs plot clusters.
Protocols and folds: identical to Stage 5 (plot-grouped 5x5 CV, LOYO both directions).
"""
from pathlib import Path
import sys, json
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from sklearn.decomposition import PCA
from sklearn.model_selection import GroupKFold
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from src.recovery.r1 import N_BOOT, SEED
from src.recovery_v2.survival import leaf_intervals, interval_rows, Design, TVModel, frac_doy

OUT = ROOT / "runs/recovery_v2/stage6"; OUT.mkdir(parents=True, exist_ok=True)
obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
RG = np.load(ROOT / "runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz", allow_pickle=True)["X"].astype(float)
EM = np.load(ROOT / "runs/recovery_v2/feature_cache/resnet18_supp_96x384.npy").astype(float)
WX = np.load(ROOT / "runs/recovery_v2/stage4/weather_summary_14d_full_cohort.npz", allow_pickle=True)["X"].astype(float)
S["t0f"] = frac_doy(S.t0); S["key"] = S.leaf_UID + "|" + S.t0f.round(7).astype(str)
meta = S.groupby("leaf_UID")[["plot_UID", "year", "trt", "genotype_name"]].first().reset_index()
IR = interval_rows(leaf_intervals(obs, set(meta.leaf_UID))).merge(meta, on="leaf_UID")
IR["origin_row"] = (IR.leaf_UID + "|" + IR.ta.round(7).astype(str)).map(pd.Series(np.arange(len(S)), index=S.key)).astype(int)

EARLY = {"M": "D", "R_only": "R", "M_R": "DR", "M_E": "DE", "M_R_E": "DRE", "EXPL_M_W": "DW", "EXPL_M_R_W": "DRW", "EXPL_R_W": "RW", "EXPL_W_only": "W"}
LATE = {"LATE_M+R": ["M", "R_only"], "LATE_M+E": ["M", "E_only"], "EXPL_LATE_M+R+W": ["M", "R_only", "EXPL_W_only"]}
EARLY["E_only"] = "E"


def folds():
    plots = meta.plot_UID.unique()
    for rep in range(5):
        perm = {p: i for i, p in enumerate(np.random.default_rng(SEED + rep).permutation(plots))}
        for f, (a, b) in enumerate(GroupKFold(5).split(meta, groups=meta.plot_UID.map(perm))):
            yield "grouped_cv", f"r{rep}f{f}", set(meta.leaf_UID.iloc[a]), set(meta.leaf_UID.iloc[b])
    yield "loyo_2324", "fixed", set(meta[meta.year == 2023].leaf_UID), set(meta[meta.year == 2024].leaf_UID)
    yield "loyo_2423", "fixed", set(meta[meta.year == 2024].leaf_UID), set(meta[meta.year == 2023].leaf_UID)


def logit(p): p = np.clip(p, 1e-6, 1 - 1e-6); return np.log(p / (1 - p))


preds = []
for prot, fold, trL, teL in folds():
    tr, te = IR[IR.leaf_UID.isin(trL)].reset_index(drop=True), IR[IR.leaf_UID.isin(teL)].reset_index(drop=True)
    oi = np.flatnonzero(S.leaf_UID.isin(teL)); so = S.iloc[oi]; som = so[["leaf_UID"]].merge(meta, on="leaf_UID")
    tr_orig = np.flatnonzero(S.leaf_UID.isin(trL))
    pca = PCA(16, random_state=SEED).fit(EM[tr_orig])
    EP = pca.transform(EM)
    blocks = {"R": RG, "E": EP, "W": WX}
    def Z(rows, code): return np.hstack([blocks[c][rows] for c in code if c in blocks]) if any(c in blocks for c in code) else np.zeros((len(rows), 0))
    risk = {}
    for name, code in EARLY.items():
        cats = (["year", "trt", "genotype_name"] if prot == "grouped_cv" else ["trt", "genotype_name"]) if "D" in code else []
        m = TVModel("B1_tv", Design(cats)).fit(tr, Z(tr.origin_row.values, code), tr)
        for k in (3, 5, 7):
            risk[(name, k)] = m.risk(so.t0f.values, k, Z(oi, code), som)
        if name == "M_R":  # missing-modality test: R unavailable at test -> training mean
            Zm = Z(oi, code).copy(); Zm[:, :] = Z(tr_orig, code).mean(0)
            for k in (3, 5, 7):
                risk[("MISSING_R_at_test_M_R", k)] = m.risk(so.t0f.values, k, Zm, som)
    for name, parts in LATE.items():
        for k in (3, 5, 7):
            risk[(name, k)] = 1 / (1 + np.exp(-np.mean([logit(risk[(p, k)]) for p in parts], axis=0)))
    for (name, k), r in risk.items():
        preds.append(pd.DataFrame(dict(protocol=prot, fold=fold, covset=name, horizon=k, sample_id=so.sample_id.values,
            plot_UID=so.plot_UID.values, day=(so.year.astype(str) + "_" + so.doy.astype(str)).values,
            y=so[f"label_H{k}"].values, interval=so[f"interval_H{k}"].values, risk=r)))
    print(prot, fold, "pca_var16=%.3f" % pca.explained_variance_ratio_.sum(), flush=True)

P = pd.concat(preds); P.to_csv(OUT / "stage6_predictions.csv.gz", index=False)
rows = []
for (prot, fold, cs, k), g in P.groupby(["protocol", "fold", "covset", "horizon"]):
    for sub in ("all", "certain"):
        h = g[g.y.notna()]
        if sub == "certain": h = h[h.interval != "ambiguous"]
        y, p = h.y.to_numpy(int), h.risk.to_numpy()
        rows.append(dict(protocol=prot, fold=fold, covset=cs, horizon=k, subset=sub, pr_auc=average_precision_score(y, p),
                         roc_auc=roc_auc_score(y, p), brier=brier_score_loss(y, p), calib_gap=p.mean() - y.mean()))
F = pd.DataFrame(rows); F.to_csv(OUT / "stage6_fold_metrics.csv", index=False)

PAIRS = [("M_R", "M"), ("M_E", "M"), ("M_R_E", "M_R"), ("LATE_M+R", "M_R"), ("LATE_M+R", "M"), ("LATE_M+E", "M_E"),
         ("MISSING_R_at_test_M_R", "M"), ("EXPL_M_W", "M"), ("EXPL_M_R_W", "M_R"), ("EXPL_R_W", "R_only"), ("EXPL_LATE_M+R+W", "LATE_M+R")]
comp = []
for prot in ("grouped_cv", "loyo_2324", "loyo_2423"):
    for k in (3, 5, 7):
        for sub in ("all", "certain"):
            f = F[(F.protocol == prot) & (F.horizon == k) & (F.subset == sub)].pivot(index="fold", columns="covset", values="pr_auc")
            b = F[(F.protocol == prot) & (F.horizon == k) & (F.subset == sub)].pivot(index="fold", columns="covset", values="brier")
            for A, B in PAIRS:
                d = f[A] - f[B]; db = b[A] - b[B]
                comp.append(dict(protocol=prot, horizon=k, subset=sub, A=A, B=B, mean_A=f[A].mean(), mean_B=f[B].mean(),
                                 delta_pr=d.mean(), sd_pr=d.std(), frac_A_better=(d > 0).mean(), delta_brier=db.mean()))
C = pd.DataFrame(comp)

# LOYO paired bootstrap with plot clusters AND day clusters (pseudo-replication check)
def boot(y, a, b, cl):
    u = np.unique(cl); gi = {c: np.flatnonzero(cl == c) for c in u}; rng = np.random.default_rng(SEED); out = []
    for _ in range(N_BOOT):
        s = np.concatenate([gi[c] for c in rng.choice(u, len(u))])
        if len(np.unique(y[s])) < 2: continue
        out.append(average_precision_score(y[s], a[s]) - average_precision_score(y[s], b[s]))
    out = np.array(out); return np.percentile(out, 2.5), np.percentile(out, 97.5), min(1.0, 2 * min((out <= 0).mean(), (out >= 0).mean())), len(u)
bt = []
for prot in ("loyo_2324", "loyo_2423", "grouped_cv"):
    for k in (3, 5, 7):
        for A, B in [("M_R", "M"), ("M_E", "M"), ("EXPL_M_W", "M"), ("LATE_M+R", "M_R")]:
            q = P[(P.protocol == prot) & (P.horizon == k) & P.y.notna()]
            if prot == "grouped_cv": q = q[q.fold.str.startswith("r0")]  # one repeat = each origin once (pooled OOF)
            qa = q[q.covset == A].set_index(["fold", "sample_id"]); qb = q[q.covset == B].set_index(["fold", "sample_id"]).loc[qa.index]
            y = qa.y.to_numpy(int)
            for unit, cl in (("plot", qa.plot_UID.values), ("day", qa.day.values)):
                lo, hi, p, ncl = boot(y, qa.risk.values, qb.risk.values, cl)
                bt.append(dict(protocol=prot, horizon=k, A=A, B=B, cluster=unit, n_clusters=ncl,
                               delta_pr=average_precision_score(y, qa.risk) - average_precision_score(y, qb.risk), ci_lo=lo, ci_hi=hi, p_value=p))
BT = pd.DataFrame(bt)
C.to_csv(OUT / "stage6_paired_fold_deltas.csv", index=False); BT.to_csv(OUT / "stage6_bootstrap_plot_vs_day_clusters.csv", index=False)
json.dump({"n_origins": len(S), "n_interval_rows": len(IR), "pca_components": 16, "n_boot": N_BOOT, "seed": SEED}, open(OUT / "stage6_meta.json", "w"), indent=1)
print("ok")
