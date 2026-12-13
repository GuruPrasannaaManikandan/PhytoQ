"""recovery_v2 Stage C, A1.1: read-only specification check of the survival baseline (doc 11 Part A).

Every item is verified against the cohort file, the raw observation table and the code that implements it. Writes only
runs/recovery_v2/stageC/spec_check.json. Any failed check -> exit 1 (Stage C stops for a decision; nothing is fixed here).
"""
from pathlib import Path
import sys, json, hashlib
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from sklearn.model_selection import GroupKFold
from src.recovery.r1 import SEED
from src.recovery_v2.survival import leaf_intervals, interval_rows, Design, frac_doy, GRID, T0, T1
from src.recovery_v2.cohort import build_samples, HORIZONS

OUT = ROOT / "runs/recovery_v2/stageC"; OUT.mkdir(parents=True, exist_ok=True)
REF = ROOT / "runs/recovery_v2/reference"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
checks = []


def check(item, code_ref, ok, detail):
    checks.append(dict(item=item, code=code_ref, passed=bool(ok), detail=detail)); print(("PASS " if ok else "FAIL ") + item, "|", detail)


# 0. cohort identity
ref_ids = pd.read_csv(REF / "reference_eligible_origins.csv").sample_id.tolist()
check("cohort = frozen reference origins", "runs/recovery_v2/reference/reference_eligible_origins.csv", S.sample_id.tolist() == ref_ids,
      f"{len(S)} origins, {S.leaf_UID.nunique()} leaves, {S.plot_UID.nunique()} plots")

# 1. event definition: first image with n_lesion > 0; cohort rebuild reproduces the file
rb = build_samples(obs)
rb = rb[rb.sample_id.isin(S.sample_id)].set_index("sample_id").loc[S.sample_id]
cols = ["dt_L", "dt_R", "dt_end", "label_H3", "label_H5", "label_H7", "interval_H3", "interval_H5", "interval_H7", "origin_index"]
same = all(np.allclose(rb[c].astype(float).fillna(-9), S[c].astype(float).fillna(-9)) if S[c].dtype != object else (rb[c].values == S[c].values).all() for c in cols)
check("event = first image with segmenter n_lesion > 0 (rebuild reproduces cohort)", "src/recovery_v2/cohort.py build_samples", same,
      f"{S[S.event].leaf_UID.nunique()} event leaves")

# 2. risk set: at-risk leaves (lesion-free at first image); origins strictly before the first lesion image
o = obs.copy(); o["ts"] = pd.to_datetime(o.timestamp); o = o.sort_values(["leaf_UID", "ts"])
first_pos = o.groupby("leaf_UID").n_lesion.first() > 0
check("risk set excludes leaves lesion-positive at first image", "cohort.py:44", not S.leaf_UID.isin(first_pos[first_pos].index).any(),
      f"{int(first_pos.sum())} leaves excluded as positive at first image; {int((~first_pos).sum())} at risk (incl. leaves outside the 2 seasons' cohort rules)")
check("origins strictly before onset", "cohort.py pre = ~is_event.cummax()", bool((S.dt_R.isna() | (S.dt_R > 0)).all()), "dt_R > 0 for every origin with an event")

# 3/4. time origin and delayed entry; intervals within the calendar grid
meta = S.groupby("leaf_UID")[["plot_UID", "year", "trt", "genotype_name"]].first().reset_index()
iv = leaf_intervals(obs, set(meta.leaf_UID)); IR = interval_rows(iv)
S["t0f"] = frac_doy(S.t0)
entry = S.groupby("leaf_UID").t0f.min()
check("time scale = fractional calendar day-of-year; entry at the leaf's first image", "survival.py frac_doy, leaf_intervals E=t[0]",
      bool(np.allclose(iv.set_index("leaf_UID").E.loc[entry.index], entry.values)), f"entry doy range {entry.min():.2f}-{entry.max():.2f}")
first_ta = IR.groupby("leaf_UID").ta.min()
check("delayed entry: each leaf's first interval starts at its entry", "survival.py TVModel docstring (rows start at first image)",
      bool(np.allclose(first_ta.values, entry.loc[first_ta.index].values)), f"{len(IR)} intervals, {IR.leaf_UID.nunique()} leaves")
check("all interval endpoints inside the spline grid (no silent clipping by _idx)", f"survival.py GRID [{T0}, {T1}]",
      bool(IR.ta.min() >= T0 and IR.tb.max() <= T1), f"ta min {IR.ta.min():.2f}, tb max {IR.tb.max():.2f}")

# 5. interval censoring: one y=1 interval per event leaf, ending at R, starting at L
ev = IR[IR.y == 1].merge(iv[["leaf_UID", "L", "R"]], on="leaf_UID")
check("interval censoring: event leaves contribute (L, R] as their last interval", "survival.py interval_rows y=(b==R)",
      bool(len(ev) == iv.event.sum() and np.allclose(ev.ta, ev.L) and np.allclose(ev.tb, ev.R)), f"{len(ev)} event intervals")

# 6. right censoring
cens = iv[~iv.event]; single = sorted(set(meta.leaf_UID) - set(IR.leaf_UID))
check("right censoring: censored leaves have only y=0 intervals; R = inf", "survival.py leaf_intervals R=np.inf",
      bool(np.isinf(cens.R).all() and IR[IR.leaf_UID.isin(cens.leaf_UID)].y.eq(0).all()),
      f"{len(cens)} censored leaves, {int(S.leaf_UID.isin(cens.leaf_UID).sum())} origins; leaves with no interval: {single}")

# 7/8. treatment and genotype coding (drop-first dummies), year within-period only
d = Design(["year", "trt", "genotype_name"]); Xd = d.X(meta)
check("treatment/genotype/year coded as drop-first dummies", "survival.py Design.X", Xd.shape[1] == 1 + meta.trt.nunique() - 1 + meta.genotype_name.nunique() - 1,
      f"trt levels {sorted(meta.trt.unique())}; {meta.genotype_name.nunique()} genotypes; baseline levels {[sorted(meta[c].astype(str).unique())[0] for c in ['year','trt','genotype_name']]}")
tg = meta.groupby("year").agg(trt=("trt", lambda s: sorted(s.unique())), n_gen=("genotype_name", "nunique"))
check("treatment levels per year recorded (LOYO uses trt+genotype without year)", "run_stage8_lambda_nested.py cats", True, tg.to_dict())

# 9. calendar representation
check("calendar baseline: cubic B-spline, 6 knots on the grid, 2nd-difference penalty", "survival.py Design(n_knots=6, degree=3); TVModel penalty",
      d.spl.n_knots == 6 and d.spl.degree == 3, f"{d.spl.transform(GRID[:1, None]).shape[1]} basis functions, grid step {GRID[1]-GRID[0]:.2f} d")

# 10. plot grouping
check("each leaf in exactly one plot; each plot in one year", "cohort", bool(S.groupby("leaf_UID").plot_UID.nunique().eq(1).all() and S.groupby("plot_UID").year.nunique().eq(1).all()),
      f"{meta.plot_UID.nunique()} plots")

# 11. fold construction reproduces the frozen fold map
plots = meta.plot_UID.unique(); fm = []
for rep in range(5):
    perm = {p: i for i, p in enumerate(np.random.default_rng(SEED + rep).permutation(plots))}
    for f, (a, b) in enumerate(GroupKFold(5).split(meta, groups=meta.plot_UID.map(perm))):
        fm.extend(dict(repeat=rep, fold=f, leaf_UID=u) for u in meta.leaf_UID.iloc[b])
key = ["repeat", "fold", "leaf_UID"]; ref = pd.read_csv(REF / "reference_grouped_cv_fold_map.csv")
same = pd.DataFrame(fm)[key].sort_values(key).reset_index(drop=True).equals(ref[key].sort_values(key).reset_index(drop=True))
cj = json.load(open(REF / "classical_reference.json"))
check("fold map regenerated = frozen reference", "run_stage8_lambda_nested.py folds()", same, f"fold map sha256 {sha(REF / 'reference_grouped_cv_fold_map.csv')[:16]}")
leak = pd.DataFrame(fm).merge(meta[["leaf_UID", "plot_UID"]]).groupby(["repeat", "plot_UID"]).fold.nunique().max()
check("no plot split across test folds within a repeat", "GroupKFold on plots", leak == 1, "")

# 12. horizons
cnt = {k: S[f"interval_H{k}"].value_counts().to_dict() for k in HORIZONS}
certain = {k: int((S[f"interval_H{k}"].isin(["certain_pos", "certain_neg"]) | ((S[f"interval_H{k}"] == "no_event") & (S[f"label_H{k}"] == 0))).sum()) for k in HORIZONS}
amb0 = all((S.loc[S[f"interval_H{k}"] == "ambiguous", f"label_H{k}"] == 0).all() for k in HORIZONS)
check("horizons 3/5/7; ambiguous labels are coded 0 in label_Hk (v1 convention) -> A5 scores them separately", "cohort.py binary_label/interval_status",
      tuple(HORIZONS) == (3, 5, 7) and amb0, {"status_counts": cnt, "certain_n (incl. censored with determinable 0)": certain})

res = dict(n_checks=len(checks), n_failed=sum(not c["passed"] for c in checks), checks=checks,
           files={p: sha(ROOT / p)[:16] for p in ["src/recovery_v2/survival.py", "src/recovery_v2/cohort.py", "runs/recovery_v2/recovery_v2_samples_full_cohort.csv"]})
json.dump(res, open(OUT / "spec_check.json", "w"), indent=1, default=str)
print(f"{res['n_checks'] - res['n_failed']}/{res['n_checks']} passed")
sys.exit(1 if res["n_failed"] else 0)
