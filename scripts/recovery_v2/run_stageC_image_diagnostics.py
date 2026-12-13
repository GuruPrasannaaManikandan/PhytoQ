"""recovery_v2 Stage C, A4.2-A4.3: what each image / segmenter feature group tracks (diagnostics; no survival fitting).

For each pre-defined group (doc 11 A4.1) and each candidate explanation, an out-of-fold (plot-grouped 5-fold CV) prediction
of the target from the group's features; association measured on one common scale (operational detail fixed here, recorded in
doc 11 Part B): Spearman rho between OOF prediction and target for continuous targets, Somers' D = 2*AUC - 1 for categorical
targets, computed WITHIN each test fold and averaged over the 5 folds (deviation D-C2: pooling OOF predictions across folds
with different base rates produced spurious negative associations; the pooled run is kept as *_POOLED_DEFECTIVE*).
95% CI by plot bootstrap (B = 1000, seed 20261211). Rule uses the signed measure (negative = prediction failure).
  calendar     within-year day-of-year (rho) and year (D; the larger of the two is the calendar measure)
  phenology    days from plot heading (complete-case heading leaves)
  ageing       days since the leaf's first image (follow-up-time proxy; leaf emergence is unknown)
  treatment    treatment (macro one-vs-rest D), features residualised on year x calendar spline
  artefact     max |rho| of residualised features with fg_canvas_frac and log leaf area (self-correlation excluded)
  onset        log time to first lesion image, residualised on year x calendar spline + heading + treatment + genotype
               (complete-case event origins); features residualised the same way
Rule (A4.3): "consistent with X" iff X has the largest signed measure and its CI lies above 0; else "not attributable".
"""
from pathlib import Path
import sys, json
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
from scipy.stats import spearmanr
from sklearn.model_selection import GroupKFold
from sklearn.linear_model import RidgeCV, LogisticRegression, LinearRegression
from sklearn.preprocessing import StandardScaler, SplineTransformer, OneHotEncoder
from sklearn.decomposition import PCA
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
from src.recovery.r1 import SEED
import run_stageC_models as R

OUT = R.OUT; S, meta, RG, SG, EM = R.S.copy(), R.meta, R.RG, R.SG, R.EM
S = S.merge(meta[["leaf_UID", "hd", "hd_complete"]], on="leaf_UID", how="left")
S["doy_w"] = S.t0f - S.groupby("year").t0f.transform("mean")
S["days_from_heading"] = S.t0f - S.hd
S["days_in_study"] = S.t0f - S.groupby("leaf_UID").t0f.transform("min")
S["log_tto"] = np.log(S.dt_R)
plots = S.plot_UID.values
perm = {p: i for i, p in enumerate(np.random.default_rng(SEED).permutation(np.unique(plots)))}
CV = list(GroupKFold(5).split(S, groups=pd.Series(plots).map(perm)))
spl = SplineTransformer(n_knots=5, degree=3).fit(S[["t0f"]])
CAL = np.hstack([pd.get_dummies(S.year, drop_first=True).to_numpy(float), spl.transform(S[["t0f"]]) * (S.year.values == 2023)[:, None], spl.transform(S[["t0f"]]) * (S.year.values == 2024)[:, None]])
DES = OneHotEncoder(drop="first", sparse_output=False).fit_transform(S[["trt", "genotype_name"]])


def group_X(g):
    src, idx = R.GROUPS[g]
    return EM if src == "E" else (RG[:, idx] if src == "R" else SG[:, idx])


def resid(X, Z, rows):
    X = X[rows]; Zr = Z[rows]
    return X - LinearRegression().fit(Zr, X).predict(Zr)


def oof(X, y, rows, kind, pca=False):
    """OOF predictions on `rows` (bool mask) with plot-grouped folds restricted to those rows."""
    idx = np.flatnonzero(rows); pred = np.full(len(idx), np.nan); fold = np.full(len(idx), -1)
    X, y = X[idx], y[idx]  # positions a/b below index the subset
    pos = {v: i for i, v in enumerate(idx)}
    for fi, (tr, te) in enumerate(CV):
        a = np.array([pos[i] for i in tr if i in pos]); b = np.array([pos[i] for i in te if i in pos])
        if len(a) == 0 or len(b) == 0: continue
        fold[b] = fi
        steps = [StandardScaler()] + ([PCA(16, random_state=SEED)] if pca else [])
        if kind == "reg":
            m = make_pipeline(*steps, RidgeCV(alphas=np.logspace(-3, 3, 13))).fit(X[a], y[a]); pred[b] = m.predict(X[b])
        else:
            m = make_pipeline(*steps, LogisticRegression(max_iter=2000)).fit(X[a], y[a]); pr = m.predict_proba(X[b])
            assert list(m.classes_) == list(np.unique(y)), "a class is missing from a training fold"
            pred_b = pr if pr.shape[1] > 2 else pr[:, 1]
            if pred.ndim == 1 and pr.shape[1] > 2: pred = np.full((len(idx), pr.shape[1]), np.nan)
            pred[b] = pred_b
    return pred, fold


def measure(pf, y, kind, pl, nb=1000):
    pred, fold = pf
    def stat1(ix):
        if kind == "reg": return spearmanr(pred[ix], y[ix]).statistic
        if pred.ndim == 2:
            yy = y[ix]; cls = np.unique(yy)
            if len(cls) < 2: return np.nan
            return 2 * np.mean([roc_auc_score(yy == c, pred[ix][:, list(np.unique(y)).index(c)]) for c in cls if 0 < (yy == c).sum() < len(yy)]) - 1
        return 2 * roc_auc_score(y[ix], pred[ix]) - 1 if len(np.unique(y[ix])) == 2 else np.nan
    def stat(ix):  # fold-averaged: within-fold association, mean over the 5 test folds (D-C2)
        v = [stat1(ix[fold[ix] == f]) for f in range(5) if (fold[ix] == f).sum() > 2]
        return np.nanmean(v) if v else np.nan
    full = stat(np.arange(len(y)))
    up = np.unique(pl); gi = {u: np.flatnonzero(pl == u) for u in up}; rng = np.random.default_rng(SEED)
    bs = [stat(np.concatenate([gi[u] for u in rng.choice(up, len(up))])) for _ in range(nb)]
    return full, np.nanpercentile(bs, 2.5), np.nanpercentile(bs, 97.5)


allrows = np.ones(len(S), bool); cc = S.hd_complete.values; ev = cc & S.dt_R.notna().values
resZ_onset = np.hstack([CAL, S[["hd"]].fillna(0).to_numpy(), DES])
rows = []
for g in R.GROUPS:
    X = group_X(g); pca = g == "resnet"; out = {}
    p = oof(X, S.doy_w.values, allrows, "reg", pca); out["calendar_doy"] = measure(p, S.doy_w.values, "reg", plots)
    p = oof(X, (S.year.values == 2024).astype(int), allrows, "clf", pca); out["calendar_year"] = measure(p, (S.year.values == 2024).astype(int), "clf", plots)
    p = oof(X, S.days_from_heading.values, cc, "reg", pca); out["phenology"] = measure(p, S.days_from_heading.values[cc], "reg", plots[cc])
    p = oof(X, S.days_in_study.values, allrows, "reg", pca); out["ageing_proxy"] = measure(p, S.days_in_study.values, "reg", plots)
    Xr = resid(X, CAL, allrows)
    yt = S.trt.values; p = oof(Xr, yt, allrows, "clf", pca); out["treatment"] = measure(p, yt, "clf", plots)
    art = []
    for nm, v in (("fg_canvas_frac", RG[:, R.RN.index("rgb_rgb_fg_canvas_frac")]), ("log_leaf_area", SG[:, 4])):
        vr = (v - LinearRegression().fit(CAL, v).predict(CAL))
        cols = [j for j in range(Xr.shape[1]) if not np.allclose(np.abs(np.corrcoef(X[:, j], v)[0, 1]), 1.0)]
        if cols:
            pr = oof(Xr[:, cols], vr, allrows, "reg", pca and len(cols) >= 16); art.append((nm, measure(pr, vr, "reg", plots)))
    best_art = max(art, key=lambda t: t[1][0]) if art else (None, (np.nan, np.nan, np.nan))
    out["artefact"] = best_art[1]
    yo = S.log_tto.values; yor = yo[ev] - LinearRegression().fit(resZ_onset[ev], yo[ev]).predict(resZ_onset[ev])
    Xo = np.full_like(X, np.nan, dtype=float); Xo[ev] = resid(X, resZ_onset, ev)
    yfull = np.full(len(S), np.nan); yfull[ev] = yor
    p = oof(Xo, yfull, ev, "reg", pca); out["future_onset"] = measure(p, yor, "reg", plots[ev])
    for k, (v, lo, hi) in out.items():
        rows.append(dict(group=g, explanation=k, measure=v, ci_lo=lo, ci_hi=hi, excludes0=bool(lo > 0 or hi < 0), artefact_target=best_art[0] if k == "artefact" else ""))
D = pd.DataFrame(rows)
D["abs_measure"] = D.measure.abs()
D.round(4).to_csv(OUT / "stageC_image_diagnostics.csv", index=False)
# A4.3 rule; calendar measure = larger of doy rho and year D
cls = []
for g, d in D.groupby("group", sort=False):
    c = d.set_index("explanation")
    calk = "calendar_doy" if c.measure["calendar_doy"] >= c.measure["calendar_year"] else "calendar_year"
    cand = c.loc[[calk, "phenology", "ageing_proxy", "treatment", "artefact", "future_onset"]]
    top = cand.measure.idxmax()
    lab = f"consistent with {top.replace('calendar_doy', 'calendar progression').replace('calendar_year', 'season/calendar')}" if cand.loc[top, "ci_lo"] > 0 else "not attributable"
    cls.append(dict(group=g, top_measure=top, value=round(float(cand.loc[top, "measure"]), 3), classification=lab,
                    future_onset_rho=round(float(c.measure["future_onset"]), 3), future_onset_ci=f"[{c.ci_lo['future_onset']:.3f}, {c.ci_hi['future_onset']:.3f}]"))
pd.DataFrame(cls).to_csv(OUT / "stageC_image_classification.csv", index=False)
json.dump(dict(cv="GroupKFold(5) on plots, perm rng(SEED)", bootstrap=1000, n_origins=len(S), n_heading_complete_origins=int(cc.sum()), n_onset_origins=int(ev.sum())),
          open(OUT / "stageC_image_diagnostics_meta.json", "w"), indent=1)
print(pd.DataFrame(cls).to_string())
