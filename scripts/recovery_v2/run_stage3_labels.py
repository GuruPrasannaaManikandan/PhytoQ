"""recovery_v2 Stage 3: full at-risk cohort samples, label-quality and selection-bias reports."""
from pathlib import Path
import json, sys
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from src.recovery_v2.cohort import build_samples, HORIZONS

OUT = ROOT / "runs/recovery_v2/data_quality"; OUT.mkdir(parents=True, exist_ok=True)
obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
v1 = pd.read_csv(ROOT / "data/processed/metadata/samples_labeled.csv")
S = build_samples(obs)
S["in_v1_cohort"] = S.leaf_UID.isin(set(v1.leaf_UID))
S.to_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv", index=False)

# 1. consistency with v1 labels on the overlapping samples
v1k = v1.assign(t0=pd.to_datetime(v1.t0))[["leaf_UID", "t0"] + [f"label_H{k}" for k in HORIZONS]]
m = S.merge(v1k, on=["leaf_UID", "t0"], suffixes=("", "_v1"))
chk = {"n_v1_samples": len(v1), "n_matched": len(m)}
for k in HORIZONS:
    a, b = m[f"label_H{k}"], m[f"label_H{k}_v1"]
    chk[f"H{k}_mismatch"] = int(((a != b) & ~(a.isna() & b.isna())).sum())
json.dump(chk, open(OUT / "v1_label_consistency.json", "w"), indent=1)

# 2. label distribution, ambiguity, by cohort
rows = []
for coh, g in [("full_at_risk", S), ("v1_260", S[S.in_v1_cohort]), ("extra_201", S[~S.in_v1_cohort])]:
    for k in HORIZONS:
        y = g[f"label_H{k}"]
        rows.append(dict(cohort=coh, horizon=k, n_samples=len(g), n_leaves=g.leaf_UID.nunique(),
                         n_plots=g.plot_UID.nunique(), n_pos=int((y == 1).sum()), n_neg=int((y == 0).sum()),
                         n_censored=int(y.isna().sum()), pos_rate=round(float(y.mean()), 3),
                         n_ambiguous=int((g[f"interval_H{k}"] == "ambiguous").sum()),
                         share_ambiguous=round(float((g[f"interval_H{k}"] == "ambiguous").mean()), 3)))
pd.DataFrame(rows).to_csv(OUT / "label_distribution_by_cohort.csv", index=False)

# 3. selection bias: leaf-level onset timing, v1 vs excluded
Lf = S.groupby("leaf_UID").agg(year=("year", "first"), trt=("trt", "first"), in_v1=("in_v1_cohort", "first"),
        n_pre=("n_pre_lesion_obs", "first"), onset_from_entry=("dt_R", "max"), event=("event", "first")).reset_index()
bias = Lf.groupby("in_v1").agg(n=("leaf_UID", "size"), median_onset_days=("onset_from_entry", "median"),
        mean_n_pre=("n_pre", "mean"), share_2024=("year", lambda x: (x == 2024).mean())).round(3)
bias.to_csv(OUT / "selection_bias_v1_vs_excluded.csv")

# 4. distributions
for col in ["year", "trt", "genotype_name"]:
    S.groupby(col).agg(samples=("sample_id", "size"), leaves=("leaf_UID", "nunique"), plots=("plot_UID", "nunique"),
                       pos_H3=("label_H3", "mean"), pos_H7=("label_H7", "mean")).round(3).to_csv(OUT / f"distribution_by_{col}.csv")
gaps = obs.assign(ts=pd.to_datetime(obs.timestamp)).sort_values(["leaf_UID", "ts"]).groupby("leaf_UID").ts.diff().dt.total_seconds() / 86400
miss = {"obs_gap_days_quantiles": gaps.quantile([.5, .9, .99]).round(2).to_dict(), "share_gaps_gt_2d": round(float((gaps > 2).mean()), 3),
        "n_obs_missing_any_core_field": int(obs[["n_lesion", "timestamp", "plot_UID", "trt", "genotype_name"]].isna().any(axis=1).sum()),
        "duplicate_leaf_timestamp": int(obs.duplicated(["leaf_UID", "timestamp"]).sum()),
        "lesion_reversions_leaves": int(obs.assign(ts=pd.to_datetime(obs.timestamp)).sort_values(["leaf_UID","ts"]).groupby("leaf_UID").n_lesion.apply(lambda x: ((x > 0).cummax() & (x == 0)).any()).sum()), "pycn_without_lesion_obs": int(((obs.n_pycn > 0) & (obs.n_lesion == 0)).sum())}
json.dump(miss, open(OUT / "missingness_and_consistency.json", "w"), indent=1)

print(json.dumps(chk)); print(pd.DataFrame(rows).to_string()); print(bias.to_string()); print(miss)
