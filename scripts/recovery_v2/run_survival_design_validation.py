"""recovery_v2 Task 1: compare survival designs on the 461-leaf at-risk cohort (validation, not final modelling)."""
from pathlib import Path
import sys, json, time
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from sklearn.model_selection import GroupKFold
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss
from src.recovery.r1 import score
from src.recovery_v2.survival import leaf_intervals, Design, SurvModel, frac_doy

OUT = ROOT / "runs/recovery_v2/survival_design"; OUT.mkdir(parents=True, exist_ok=True)
obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
S["t0f"] = frac_doy(S.t0)
meta = S.groupby("leaf_UID")[["plot_UID", "year", "trt", "genotype_name"]].first().reset_index()
iv = leaf_intervals(obs, set(meta.leaf_UID)).merge(meta, on="leaf_UID")
assert len(iv) == 461
KINDS = ["A0_naive_logit", "A1_interval_cll", "B_ic_spline", "B_ic_weibull"]


def folds():
    gkf = GroupKFold(n_splits=5)
    for f, (a, b) in enumerate(gkf.split(iv, groups=iv.plot_UID)):
        yield "grouped_cv5", iv.iloc[a], iv.iloc[b]
    yield "loyo_2324", iv[iv.year == 2023], iv[iv.year == 2024]
    yield "loyo_2423", iv[iv.year == 2024], iv[iv.year == 2023]


preds, lls, coefs = [], [], []
for prot, tr, te in folds():
    for cov in ("calendar_only", "calendar_design"):
        cats = [] if cov == "calendar_only" else (["year", "trt", "genotype_name"] if prot == "grouped_cv5" else ["trt", "genotype_name"])
        for kind in KINDS:
            t = time.time()
            m = SurvModel(kind, Design(cats)).fit(tr.reset_index(drop=True), tr.reset_index(drop=True))
            ll = m.leaf_loglik(te.reset_index(drop=True), te.reset_index(drop=True))
            lls += [dict(protocol=prot, covariates=cov, model=kind, leaf_UID=u, loglik=v) for u, v in zip(te.leaf_UID, ll)]
            st = S[S.leaf_UID.isin(set(te.leaf_UID))].reset_index(drop=True)
            sm = st[["leaf_UID"]].merge(meta, on="leaf_UID")
            for k in (3, 5, 7):
                r = m.risk(st.t0f.to_numpy(), k, sm)
                preds.append(pd.DataFrame(dict(protocol=prot, covariates=cov, model=kind, horizon=k, sample_id=st.sample_id,
                    plot_UID=st.plot_UID, y=st[f"label_H{k}"], interval=st[f"interval_H{k}"], risk=r)))
            if prot != "grouped_cv5":
                coefs.append(dict(protocol=prot, covariates=cov, model=kind, train_nll=m.train_nll, **m.coefs()))
            print(prot, cov, kind, f"{time.time()-t:.1f}s", flush=True)

P = pd.concat(preds); LL = pd.DataFrame(lls)
P.to_csv(OUT / "survival_design_predictions.csv", index=False); LL.to_csv(OUT / "survival_design_heldout_leaf_loglik.csv", index=False)
pd.DataFrame(coefs).to_csv(OUT / "survival_design_coefficients.csv", index=False)
rows = []
for (prot, cov, kind, k), g in P.groupby(["protocol", "covariates", "model", "horizon"]):
    for sub in ("all", "certain"):
        h = g[g.y.notna()]
        if sub == "certain": h = h[h.interval != "ambiguous"]
        y, p = h.y.to_numpy(int), h.risk.to_numpy()
        s = score(y, p, h.plot_UID.to_numpy())
        rows.append(dict(protocol=prot, covariates=cov, model=kind, horizon=k, subset=sub, mean_pred=p.mean(), **s))
R = pd.DataFrame(rows)
ll_s = LL.groupby(["protocol", "covariates", "model"]).loglik.agg(["mean", "sum", "size"]).reset_index()
R.to_csv(OUT / "survival_design_binary_readout.csv", index=False); ll_s.to_csv(OUT / "survival_design_loglik_summary.csv", index=False)
print(ll_s.round(3).to_string())
print(R[R.subset == "all"].pivot_table(index=["protocol", "covariates", "model"], columns="horizon", values="pr_auc").round(3).to_string())
