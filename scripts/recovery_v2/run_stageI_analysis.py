"""recovery_v2 Stage I analysis (POST HOC; rules fixed in doc 38 before any Stage I result was seen).

Inputs: runs/recovery_v2/stageH/tasks and runs/recovery_v2/stageI/tasks (all fitted on the lab machine). Output:
runs/recovery_v2/stageI/analysis/. Contrasts use the doc 35 three-test rule (L1 plot-cluster bootstrap per leaf, L2 two-way
plot x imaging-date bootstrap per interval, L3 corrected resampled t over the 25 folds; B = 20,000; Holm per requirement
within a family). Sweeps, seeds, gradients and resources are descriptive.
"""
from pathlib import Path
import sys, json, pickle
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from src.recovery.r1 import SEED
from src.recovery_v2.inference_g import pigeonhole_bootstrap, boot_ci_p, corrected_t, holm, multiplicities

RV = ROOT / "runs/recovery_v2"; OUT = RV / "stageI/analysis"; OUT.mkdir(parents=True, exist_ok=True)
NB = 20000; EQ = 0.03; MARGINS = (0.01, 0.02, 0.03, 0.04, 0.05)
S = pd.read_csv(RV / "recovery_v2_samples_full_cohort.csv"); S["date"] = pd.to_datetime(S.t0).dt.strftime("%Y-%m-%d")
plot_of = S.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID

# ---------------------------------------------------------------- assemble per-interval log-likelihoods
rows, ivls = [], []
for stage in ("stageH", "stageI"):
    for f in sorted((RV / stage / "tasks").glob("*.pkl")):
        kind = f.name.split("__")[0]
        if kind not in ("refit", "full", "noise"): continue
        d = pickle.load(open(f, "rb")); fm = "alt" if d["fold"].startswith("a") else "main"
        head = ("q1_noise_" + d["config"]) if kind == "noise" else d["config"]
        ivls.append(d["ivl"].assign(head=head, mode=d["mode"], fold=d["fold"], foldmap=fm))
        rows.append({k: v for k, v in d.items() if k not in ("ivl", "shots")} | dict(stage=stage, foldmap=fm))
F = pd.DataFrame(rows); F.to_csv(OUT / "all_fits.csv", index=False)
I = pd.concat(ivls, ignore_index=True)
I["date"] = S.date.values[I.origin_row.values]; I["key"] = I.leaf_UID + "|" + I.ta.round(7).astype(str)
cnt = I.groupby(["foldmap", "head", "mode"]).fold.nunique(); cnt.to_csv(OUT / "fold_counts.csv")
assert cnt.eq(25).all(), cnt[cnt != 25]

LF = I.groupby(["foldmap", "head", "mode", "fold", "leaf_UID"]).ll.sum()
LEAF = LF.groupby(["foldmap", "head", "mode", "leaf_UID"]).mean()
IV = I.groupby(["foldmap", "head", "mode", "key"]).agg(ll=("ll", "mean"), leaf_UID=("leaf_UID", "first"), date=("date", "first"))


def plot_boot(d, leaves):
    pl = plot_of.loc[leaves].values; up, pi = np.unique(pl, return_inverse=True)
    s = np.bincount(pi, weights=d, minlength=len(up)); c = np.bincount(pi, minlength=len(up)).astype(float)
    rng = np.random.default_rng(SEED); out = np.empty(NB)
    for b in range(NB):
        w = multiplicities(len(up), rng); out[b] = (w * s).sum() / (w * c).sum()
    return out


def contrast(fam, fm, a, b, mode):
    la, lb = LEAF.loc[(fm, a, mode)], LEAF.loc[(fm, b, mode)]; idx = la.index.intersection(lb.index); d = (la.loc[idx] - lb.loc[idx]).values
    bs = plot_boot(d, idx); lo, hi, p1 = boot_ci_p(d.mean(), bs); lo90, hi90 = np.quantile(bs, [.05, .95])
    ia, ib = IV.loc[(fm, a, mode)], IV.loc[(fm, b, mode)]; k = ia.index.intersection(ib.index); dv = (ia.ll.loc[k] - ib.ll.loc[k]).values
    pg = pigeonhole_bootstrap(dv, plot_of.loc[ia.leaf_UID.loc[k]].values, ia.date.loc[k].values, B=NB, seed=SEED)
    lo2, hi2, p2 = boot_ci_p(dv.mean(), pg["stats"])
    fa, fb = LF.loc[(fm, a, mode)], LF.loc[(fm, b, mode)]; j = pd.concat([fa.rename("a"), fb.rename("b")], axis=1).dropna()
    fd = (j.a - j.b).groupby(level=0).mean(); nte = j.groupby(level=0).size().mean(); assert len(fd) == 25
    t, p3, _ = corrected_t(fd.values, 460 - nte, nte)
    return dict(family=fam, foldmap=fm, A=a, B=b, mode=mode, n_leaves=len(idx), n_intervals=len(k), delta=float(d.mean()), ci_lo=lo, ci_hi=hi,
                ci90_lo=float(lo90), ci90_hi=float(hi90), equiv_bound=float(max(abs(lo90), abs(hi90))), L1_p=p1, L2_delta=float(dv.mean()),
                L2_ci_lo=lo2, L2_ci_hi=hi2, L2_p=p2, L2_degenerate=pg["n_degenerate"], L3_delta=float(fd.mean()), L3_t=t, L3_p=p3)


def classify(P):
    for lv in ("L1", "L2", "L3"): P[f"{lv}_p_holm"] = holm(P[f"{lv}_p"].values)
    same = (np.sign(P.delta) == np.sign(P.L2_delta)) & (np.sign(P.delta) == np.sign(P.L3_delta))
    rej = P[["L1_p_holm", "L2_p_holm", "L3_p_holm"]].lt(0.05)
    P["classification"] = np.where(rej.all(axis=1) & same, "statistically supported", np.where(rej.any(axis=1), "inconclusive", "not supported"))
    P["direction"] = np.where(P.delta > 0, "A better", "B better")
    for m in MARGINS: P[f"equiv_{m:g}"] = P.equiv_bound < m
    return P


def family(name, fm, pairs):
    P = classify(pd.DataFrame([contrast(name, fm, a, b, m) for m in ("add", "replace") for a, b in pairs]))
    P.to_csv(OUT / f"{name}_three_test.csv", index=False); return P


I1 = family("I1", "main", [("q1", "trig_full"), ("q1", "trig_pair"), ("q1", "fx_rff200"), ("q1", "mlp16"), ("q1", "fx_poly2"), ("q1", "fx_rff"),
                           ("trig_full", "trig"), ("trig_full", "lin")])
I1x = family("I1x", "main", [("q1", "trig_full_xg"), ("q1", "trig_pair_xg"), ("trig_full_xg", "trig"), ("trig_full_xg", "lin")])   # addendum A1
I2 = family("I2", "main", [("q_n2", "lin2"), ("q_n2", "trig2"), ("q_n8", "lin8"), ("q_n8", "trig8"), ("q_L3", "q1"), ("q_L3", "lin"), ("q_L3", "trig"),
                           ("q_L6", "q1"), ("q_L6", "lin"), ("q_L6", "trig"), ("q_all", "q1"), ("q_all", "lin"), ("q_all", "trig")])
I6 = family("I6", "alt", [("q1", "lin"), ("q1", "trig"), ("q1", "trig_full"), ("trig_full", "lin")])
ALLC = pd.concat([I1, I1x, I2, I6])
MS = ALLC.groupby(["family", "mode"])[[f"equiv_{m:g}" for m in MARGINS]].sum().astype(int); MS.to_csv(OUT / "margin_sensitivity_I.csv")
# precision: half-width of the 95% plot-bootstrap CI, the smallest difference the design resolves
PREC = ALLC.assign(halfwidth=(ALLC.ci_hi - ALLC.ci_lo) / 2).groupby(["family", "mode"]).halfwidth.describe()[["min", "50%", "max"]]; PREC.to_csv(OUT / "precision_I.csv")

# head-level summary: mean held-out log-likelihood per leaf (main fold map), selected penalty, boundary hits, effective size, cost
lvl = LEAF.loc["main"].groupby(["head", "mode"]).mean().rename("ll_per_leaf")
F["head"] = [("q1_noise_" + c) if k == "noise" else c for k, c in zip(F.kind, F.config)]
F["at_top"] = F.lam_at_boundary.fillna(F.lam == 300.0).astype(bool)          # top of the grid each head selected from
sel = F[F.foldmap == "main"].groupby(["head", "mode"]).agg(lam_modal=("lam", lambda s: s.mode().iloc[0]), lam_at_top=("at_top", "sum"),
                                                             n_effective=("n_effective", "first"), sec_median=("sec", "median"), device=("device", "first"))
HS = sel.join(lvl, how="outer"); HS.to_csv(OUT / "head_summary.csv")

# ---------------------------------------------------------------- I3 sweeps (descriptive)
SW = pd.concat([pickle.load(open(f, "rb"))["leaf"].assign(mode=f.name.split("__")[2], fold=f.name.split("__")[3].replace(".pkl", ""))
                for f in sorted((RV / "stageI/tasks").glob("sweep__*.pkl"))])
assert SW.groupby("mode").fold.nunique().eq(25).all()
ex = SW[SW.channel == "exact"].groupby(["mode", "fold", "leaf_UID"]).ll.first()
srows = []
for (m, ch, lv), g in SW[SW.channel != "exact"].groupby(["mode", "channel", "level"]):
    v = g.groupby(["fold", "leaf_UID"]).ll.mean(); d_leaf = (v - ex.loc[m].loc[v.index]).groupby(level=1).mean()
    bs = plot_boot(d_leaf.values, d_leaf.index); lo, hi, _ = boot_ci_p(d_leaf.mean(), bs)
    dsd = g.groupby(["draw", "leaf_UID"]).ll.mean().groupby("draw").mean().std(ddof=1) if g.draw.nunique() > 1 else 0.0
    srows.append(dict(mode=m, channel=ch, level=lv, delta_vs_exact=float(d_leaf.mean()), ci_lo=lo, ci_hi=hi, draw_sd=float(dsd)))
SWT = pd.DataFrame(srows); SWT.to_csv(OUT / "noise_shot_sweep.csv", index=False)

# ---------------------------------------------------------------- I4 seeds and trained-circuit diagnostics (descriptive)
sd_rows, diag = [], []
for f in sorted((RV / "stageI/tasks").glob("seed__*.pkl")):
    d = pickle.load(open(f, "rb"))
    for r in d["fits"]:
        sd_rows.append(dict(config=d["config"], mode=d["mode"], fold=d["fold"], seed=r["seed"], train_obj=r["train_obj"], test_ll=r["test_ll_per_leaf"]))
        if "theta_disp" in r: diag.append(dict(mode=d["mode"], fold=d["fold"], seed=r["seed"], **{k: r[k] for k in ("theta_disp", "grad_theta_init", "grad_theta_opt", "grad_all_init")}))
SD = pd.DataFrame(sd_rows); SD.to_csv(OUT / "seed_fits.csv", index=False)
best3 = SD[SD.seed < SEED + 3].sort_values("train_obj").groupby(["config", "mode", "fold"]).head(1).set_index(["config", "mode", "fold"]).test_ll
best10 = SD.sort_values("train_obj").groupby(["config", "mode", "fold"]).head(1).set_index(["config", "mode", "fold"]).test_ll
g = SD.groupby(["config", "mode", "fold"])
SST = pd.DataFrame(dict(sd_over_seeds=g.test_ll.std(), range_over_seeds=g.test_ll.max() - g.test_ll.min(), train_obj_range=g.train_obj.max() - g.train_obj.min(),
                        best3=best3, best10=best10)).groupby(["config", "mode"]).agg(sd_over_seeds_median=("sd_over_seeds", "median"), sd_over_seeds_max=("sd_over_seeds", "max"),
                        range_median=("range_over_seeds", "median"), train_obj_range_median=("train_obj_range", "median"),
                        best10_minus_best3_mean=("best10", lambda s: float((s - best3.loc[s.index]).mean())))
SST.to_csv(OUT / "seed_stability.csv")
DG = pd.DataFrame(diag); DG.to_csv(OUT / "q1_theta_diagnostics.csv", index=False)
DGS = DG.groupby("mode")[["theta_disp", "grad_theta_init", "grad_theta_opt", "grad_all_init"]].median(); DGS.to_csv(OUT / "q1_theta_diagnostics_summary.csv")

# ---------------------------------------------------------------- gradient variance at random initialisation
GV = pd.DataFrame([{k: v for k, v in pickle.load(open(f, "rb")).items() if k not in ("var_per_param", "mean_abs")} for f in sorted((RV / "stageI/tasks").glob("gradvar__*.pkl"))])
GV.to_csv(OUT / "gradient_variance.csv", index=False)

cols = ["family", "mode", "A", "B", "delta", "ci_lo", "ci_hi", "equiv_bound", "L1_p_holm", "L2_p_holm", "L3_p_holm", "classification"]
json.dump(dict(B=NB, seed=SEED, I1=I1.classification.value_counts().to_dict(), I1x=I1x.classification.value_counts().to_dict(), I2=I2.classification.value_counts().to_dict(),
               I6=I6.classification.value_counts().to_dict(), any_circuit_supported_better=ALLC[(ALLC.classification == "statistically supported") &
               (ALLC.A.str.startswith("q")) & (ALLC.delta > 0)][["family", "mode", "A", "B"]].to_dict("records")), open(OUT / "stageI_summary.json", "w"), indent=1)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(ALLC[cols].round(4).to_string()); print(MS.to_string()); print(PREC.round(4).to_string()); print(HS.round(4).to_string())
print(SWT.round(4).to_string()); print(SST.round(4).to_string()); print(DGS.round(5).to_string()); print(GV.round(8).to_string())
