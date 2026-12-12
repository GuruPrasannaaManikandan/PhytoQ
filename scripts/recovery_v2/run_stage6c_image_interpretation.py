"""recovery_v2 Stage 6c: what do the image features encode? (diagnostics; associations are not causal)

1. Image -> calendar: ridge regression predicting within-year day-of-year (and logistic predicting year) from
   RGB (29) or ResNet-18 (512 -> fold PCA 16), plot-grouped 5-fold CV. High R^2 = images strongly encode season/phenology.
2. Per-feature associations (t0 features only, 14 RGB + 5 segmentation-damage covariates):
   rho_doy  = Spearman with day-of-year within year (pooled after centring per year);
   rho_onset_partial = Spearman between residual feature and residual log(time to first lesion image), both residualised on
   year x spline(doy) + treatment + genotype (OLS). Plot-cluster bootstrap 95% CI (B=1000).
3. Segmentation-damage covariates vs RGB: correlation matrix, to see whether RGB tracks sub-threshold segmenter damage.
"""
from pathlib import Path
import sys, json
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from scipy.stats import spearmanr, rankdata
from sklearn.decomposition import PCA
from sklearn.linear_model import RidgeCV, LogisticRegression
from sklearn.metrics import r2_score, mean_absolute_error, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler, SplineTransformer, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LinearRegression
from src.recovery.r1 import SEED

OUT = ROOT / "runs/recovery_v2/stage6"
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
z = np.load(ROOT / "runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz", allow_pickle=True)
RG, RN = z["X"].astype(float), [str(n) for n in z["names"]]
EM = np.load(ROOT / "runs/recovery_v2/feature_cache/resnet18_supp_96x384.npy").astype(float)
seg = S[["file_id"]].merge(obs[["file_id", "la_damaged_f", "la_insect", "placl", "n_pycn", "la_tot"]], on="file_id", how="left")
SEGF = pd.DataFrame({"seg_la_damaged_f": seg.la_damaged_f, "seg_log_la_insect": np.log1p(seg.la_insect), "seg_placl": seg.placl,
                     "seg_pycn_present": (seg.n_pycn > 0).astype(float), "seg_log_leaf_area": np.log(seg.la_tot)})
S["doy_c"] = S.doy - S.groupby("year").doy.transform("mean")
gkf = list(GroupKFold(5).split(S, groups=S.plot_UID))

# 1. image -> calendar
rows = []
for name, X in (("rgb29", RG), ("rgb_t0_only14", RG[:, :14]), ("resnet16pc", None)):
    pred_d, pred_y = np.zeros(len(S)), np.zeros(len(S))
    for a, b in gkf:
        Xa, Xb = (RG[a], RG[b]) if X is not None and name == "rgb29" else ((RG[a, :14], RG[b, :14]) if name == "rgb_t0_only14" else (None, None))
        if name == "resnet16pc":
            p = PCA(16, random_state=SEED).fit(EM[a]); Xa, Xb = p.transform(EM[a]), p.transform(EM[b])
        r = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 12))).fit(Xa, S.doy_c.values[a]); pred_d[b] = r.predict(Xb)
        c = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=3000)).fit(Xa, (S.year.values[a] == 2024)); pred_y[b] = c.predict_proba(Xb)[:, 1]
    rows.append(dict(features=name, target="within_year_doy", r2=r2_score(S.doy_c, pred_d), mae_days=mean_absolute_error(S.doy_c, pred_d),
                     sd_doy_days=S.doy_c.std(), year_auc=roc_auc_score(S.year == 2024, pred_y)))
D = pd.DataFrame(rows); D.to_csv(OUT / "stage6c_image_predicts_calendar.csv", index=False); print(D.round(3).to_string())

# 2. per-feature associations
F = pd.concat([pd.DataFrame(RG[:, :14], columns=RN[:14]), SEGF], axis=1)
ct = ColumnTransformer([("s", SplineTransformer(n_knots=5), ["doy"]), ("c", OneHotEncoder(drop="first"), ["year", "trt", "genotype_name"])])
Xc = ct.fit_transform(S[["doy", "year", "trt", "genotype_name"]])
Xc = Xc.toarray() if hasattr(Xc, "toarray") else Xc
yr = S.year.values; Xc = np.hstack([Xc, Xc[:, :7] * (yr == 2024)[:, None]])  # year-specific calendar curve
logt = np.log(S.dt_R.values)
ev = S.event.values.astype(bool)
def resid(v, m): return v[m] - LinearRegression().fit(Xc[m], v[m]).predict(Xc[m])
plots = S.plot_UID.values; up = np.unique(plots[ev]); gi = {p: np.flatnonzero((plots == p) & ev) for p in up}
rng = np.random.default_rng(SEED); boots = [np.concatenate([gi[p] for p in rng.choice(up, len(up))]) for _ in range(1000)]
ry = np.zeros(len(S)); ry[ev] = resid(logt, ev)
out = []
for c in F.columns:
    v = F[c].values.astype(float)
    rd = spearmanr(v - pd.Series(v).groupby(yr).transform("mean").values, S.doy_c)[0]
    rr = np.zeros(len(S)); rr[ev] = resid(v, ev)
    idx = np.flatnonzero(ev); rp = spearmanr(rr[idx], ry[idx])[0]
    bs = [spearmanr(rr[b], ry[b])[0] for b in boots]
    raw = spearmanr(v[idx], logt[idx])[0]
    out.append(dict(feature=c, rho_with_doy_within_year=rd, rho_raw_with_log_time_to_onset=raw, rho_partial_onset=rp,
                    ci_lo=np.nanpercentile(bs, 2.5), ci_hi=np.nanpercentile(bs, 97.5)))
A = pd.DataFrame(out); A.to_csv(OUT / "stage6c_feature_associations.csv", index=False); print(A.round(3).to_string())

# 3. RGB vs segmentation-damage correlations
Cm = pd.concat([pd.DataFrame(RG[:, :14], columns=RN[:14]), SEGF], axis=1).corr(method="spearman").loc[RN[:14], SEGF.columns]
Cm.to_csv(OUT / "stage6c_rgb_vs_segmentation_spearman.csv"); print(Cm.round(2).to_string())
print(json.dumps({"n_origins": len(S), "n_with_event": int(ev.sum()), "n_plots_bootstrap": len(up)}))
