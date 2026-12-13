"""recovery_v2 Stage C model runner (doc 11 Part A: A1.2, A2, A3, A4.1). Pre-registered; approved 2026-12-12.

Families (1,269 tasks; one pickle per task in runs/recovery_v2/stageC/tasks/, resumable):
  main    13 covariate sets x {B1_tv, A1_tv} x 27 outer fits (25 grouped CV + 2 LOYO), full cohort, calendar time   (702)
  group   D + feature group (9 groups) x B1_tv x 27                                                                    (243)
  hd_cc   {cal, D, R, DR} x {calendar, heading-anchored} x B1_tv x 27, complete-case heading leaves (379)               (216)
  hd_imp  {cal, DR} x {calendar, heading-anchored} x B1_tv x 27, full cohort, 2024 missing heading imputed               (108)
Every task: decoupled penalty, 54 (lam_cov, lam_spl) pairs, inner GroupKFold(5) on plots of the outer-training leaves
(perm rng(SEED + 1000)), criterion = mean inner held-out interval log-lik per leaf; ties -> larger lam_cov then larger lam_spl;
refit on outer-train; evaluate once on outer-test. ResNet PCA(16) refitted on every training set. Nothing selected on outer test.

  --gate      reproduction gate (A1.2): TVModelC(1, 1) vs Stage 8 lambda1 / Stage 6b DR fits; writes gate.json only
  --smoke     2 tasks into runs/recovery_v2/stageC/smoke/ (kept apart, never used)
  (default)   full run;  --assemble  build the combined tables from the task pickles
"""
from pathlib import Path
import sys, json, os, time, pickle, argparse, hashlib
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from joblib import Parallel, delayed
from sklearn.decomposition import PCA
from sklearn.model_selection import GroupKFold
from src.recovery.r1 import SEED
from src.recovery_v2.survival import leaf_intervals, interval_rows, Design, frac_doy
from src.recovery_v2.survival_c import TVModelC, heading_shift

OUT = ROOT / "runs/recovery_v2/stageC"; OUT.mkdir(parents=True, exist_ok=True)
REF = ROOT / "runs/recovery_v2/reference"
LAM_COV = [0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0]
LAM_SPL = [0.01, 0.1, 1.0, 10.0, 100.0, 1000.0]
PAIRS = [(c, s) for c in LAM_COV for s in LAM_SPL]

# ---------------------------------------------------------------- data (as Stage 8, plus layout design and heading dates)
obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
assert S.sample_id.tolist() == pd.read_csv(REF / "reference_eligible_origins.csv").sample_id.tolist()
RG = np.load(ROOT / "runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz", allow_pickle=True)
RN = [str(n) for n in RG["names"]]; RG = RG["X"].astype(float)
EM = np.load(ROOT / "runs/recovery_v2/feature_cache/resnet18_supp_96x384.npy").astype(float)
seg = S[["file_id"]].merge(obs[["file_id", "la_damaged_f", "la_insect", "placl", "n_pycn", "la_tot", "block", "leaf_nr"]], on="file_id", how="left")
assert seg[["la_damaged_f", "la_insect", "placl", "n_pycn", "la_tot"]].notna().all().all()
SG = np.column_stack([seg.la_damaged_f, np.log1p(seg.la_insect), seg.placl, (seg.n_pycn > 0).astype(float), np.log(seg.la_tot)])
S["block"] = seg.block.astype(str).values; S["leaf_nr"] = seg.leaf_nr.astype(str).values
S["placl0"] = (seg.placl == 0).values
S["t0f"] = frac_doy(S.t0); S["key"] = S.leaf_UID + "|" + S.t0f.round(7).astype(str)
meta = S.groupby("leaf_UID")[["plot_UID", "year", "trt", "genotype_name", "block", "leaf_nr"]].first().reset_index()
IR0 = interval_rows(leaf_intervals(obs, set(meta.leaf_UID))).merge(meta, on="leaf_UID")
IR0["origin_row"] = (IR0.leaf_UID + "|" + IR0.ta.round(7).astype(str)).map(pd.Series(np.arange(len(S)), index=S.key)).astype(int)

PM = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_plots_normalized.csv")[["plot_UID", "hd_iso"]]
meta = meta.merge(PM, on="plot_UID", how="left"); meta["hd"] = pd.to_datetime(meta.hd_iso).dt.dayofyear.astype(float)
meta["hd_complete"] = meta.hd.notna()
plot_hd = meta.drop_duplicates("plot_UID")
gmean = plot_hd[(plot_hd.year == 2024) & plot_hd.hd.notna()].groupby("genotype_name").hd.mean()
ymean = plot_hd[(plot_hd.year == 2024) & plot_hd.hd.notna()].hd.mean()
meta["hd_imp"] = meta.hd.fillna(meta.genotype_name.map(gmean)).fillna(ymean)
assert meta.hd_imp.notna().all() and (meta.hd_imp[meta.hd_complete] == meta.hd[meta.hd_complete]).all()
_hd = meta.set_index("leaf_UID").hd_imp
_s = np.concatenate([IR0.ta - IR0.leaf_UID.map(_hd), IR0.tb - IR0.leaf_UID.map(_hd), S.t0f + 7 - S.leaf_UID.map(_hd), S.t0f - S.leaf_UID.map(_hd)])
SHIFT = heading_shift(None, (float(_s.min()), float(_s.max())))

# ---------------------------------------------------------------- covariate sets
def ridx(names): return [RN.index(n) for n in names]
GROUPS = {
    "yellowing": ("R", ridx(["rgb_rgb_yellow_mean", "rgb_rgb_yellow_p90"])),
    "greenness": ("R", ridx(["rgb_rgb_exg_mean", "rgb_rgb_exg_p10", "rgb_rgb_vari_mean", "rgb_rgb_ngrdi_mean"])),
    "colour_distribution": ("R", ridx(["rgb_rgb_r_mean", "rgb_rgb_g_mean", "rgb_rgb_b_mean"])),
    "heterogeneity": ("R", ridx(["rgb_rgb_r_std", "rgb_rgb_g_std", "rgb_rgb_b_std", "rgb_rgb_exg_std"])),
    "geometry": ("R", ridx(["rgb_rgb_fg_canvas_frac"])),
    "change": ("R", [i for i, n in enumerate(RN) if n.startswith("rgbd_")] + ridx(["rgb_has_hist"])),
    "placl": ("SG", [2]),
    "segmenter_other": ("SG", [0, 1, 3, 4]),
    "resnet": ("E", None),
}
MAIN_SETS = ["cal", "X", "D", "RP", "P", "R", "E", "RX", "DXR", "DR", "DRP", "DXRE", "DXREP"]


def cats_for(code, prot):
    c = []
    if "D" in code or "X" in code:
        if prot == "grouped_cv": c.append("year")
    if "D" in code: c += ["trt", "genotype_name"]
    if "X" in code: c += ["block", "leaf_nr"]
    return c


def zfun(code, train_leaves):
    """code: a main set name, or 'D+<group>'. ResNet PCA fitted on the training set's origins only."""
    grp = code.split("+", 1)[1] if "+" in code else None
    need_E = (grp == "resnet") or (grp is None and "E" in code)
    EP = PCA(16, random_state=SEED).fit(EM[np.flatnonzero(S.leaf_UID.isin(train_leaves))]).transform(EM) if need_E else None
    def Z(rows):
        parts = []
        if grp is not None:
            src, idx = GROUPS[grp]
            parts.append(EP[rows] if src == "E" else (RG[rows][:, idx] if src == "R" else SG[rows][:, idx]))
        else:
            for ch in code:
                if ch == "R": parts.append(RG[rows])
                elif ch == "E": parts.append(EP[rows])
                elif ch == "P": parts.append(SG[rows][:, [2]])
        return np.hstack(parts) if parts else np.zeros((len(rows), 0))
    return Z


# ---------------------------------------------------------------- folds
def outer_folds(leaf_subset=None):
    keep = set(meta.leaf_UID) if leaf_subset is None else set(leaf_subset)
    ref = pd.read_csv(REF / "reference_grouped_cv_fold_map.csv")
    for (rep, f), g in ref.groupby(["repeat", "fold"]):
        te = set(g.leaf_UID) & keep; tr = keep - set(g.leaf_UID)
        yield "grouped_cv", f"r{rep}f{f}", tr, te
    for prot, a, b in (("loyo_2324", 2023, 2024), ("loyo_2423", 2024, 2023)):
        yield prot, "fixed", set(meta[meta.year == a].leaf_UID) & keep, set(meta[meta.year == b].leaf_UID) & keep


def all_jobs():
    J = []
    for p, f, tr, te in outer_folds():
        for k in ("B1_tv", "A1_tv"):
            for c in MAIN_SETS: J.append(("main", k, c, "cal", p, f))
        for g in GROUPS: J.append(("group", "B1_tv", f"D+{g}", "cal", p, f))
        for c in ("cal", "DR"):
            for ts in ("cal", "hd"): J.append(("hd_imp", "B1_tv", c, ts, p, f))
        for c in ("cal", "D", "R", "DR"):
            for ts in ("cal", "hd"): J.append(("hd_cc", "B1_tv", c, ts, p, f))
    return J


FOLDS = {fam: {(p, f): (tr, te) for p, f, tr, te in outer_folds(None if fam != "hd_cc" else meta[meta.hd_complete].leaf_UID)} for fam in ("full", "hd_cc")}
task_name = lambda j: "__".join(j).replace("+", "-")


# ---------------------------------------------------------------- one task
def frames(fam, ts):
    """Interval rows, origin table and leaf meta on the requested time scale."""
    IR, So = IR0.copy(), S.copy()
    if ts == "hd":
        h = meta.set_index("leaf_UID")["hd" if fam == "hd_cc" else "hd_imp"]
        IR["ta"] = IR.ta - IR.leaf_UID.map(h) + SHIFT; IR["tb"] = IR.tb - IR.leaf_UID.map(h) + SHIFT
        So["t0f"] = So.t0f - So.leaf_UID.map(h) + SHIFT
    return IR, So


def fit_eval(IR, kind, code, cats, trL, teL, lc, ls):
    tr, te = IR[IR.leaf_UID.isin(trL)].reset_index(drop=True), IR[IR.leaf_UID.isin(teL)].reset_index(drop=True)
    Z = zfun(code, trL)
    m = TVModelC(kind, Design(cats), lam_cov=lc, lam_spl=ls).fit(tr, Z(tr.origin_row.values), tr)
    return m, Z, te, m.interval_loglik(te, Z(te.origin_row.values), te)


def run_task(j, tasks_dir):
    import torch; torch.set_num_threads(1)
    fam, kind, code, ts, prot, fold = j
    fn = tasks_dir / f"{task_name(j)}.pkl"
    if fn.exists():
        return
    t0 = time.time()
    trL, teL = FOLDS["hd_cc" if fam == "hd_cc" else "full"][(prot, fold)]
    IR, So = frames(fam, ts)
    if ts == "hd": assert IR.ta.min() >= 140 and IR.tb.max() <= 190 and So.t0f.min() >= 140 and (So.t0f + 7).max() <= 190
    cats = cats_for(code.split("+")[0], prot)
    trm = meta[meta.leaf_UID.isin(trL)].reset_index(drop=True); plots = trm.plot_UID.unique()
    perm = {p: i for i, p in enumerate(np.random.default_rng(SEED + 1000).permutation(plots))}
    inner = list(GroupKFold(5).split(trm, groups=trm.plot_UID.map(perm)))
    scores = np.empty(len(PAIRS))
    for i, (lc, ls) in enumerate(PAIRS):
        tot, n = 0.0, 0
        for a, b in inner:
            _, _, te_i, ll = fit_eval(IR, kind, code, cats, set(trm.leaf_UID.iloc[a]), set(trm.leaf_UID.iloc[b]), lc, ls)
            tot += ll.sum(); n += te_i.leaf_UID.nunique()
        scores[i] = tot / n
    ok = [i for i in range(len(PAIRS)) if scores[i] >= scores.max() - 1e-9]
    best = max(ok, key=lambda i: PAIRS[i]); lc, ls = PAIRS[best]
    m, Z, te, ll = fit_eval(IR, kind, code, cats, trL, teL, lc, ls)
    lls = pd.DataFrame(dict(leaf_UID=te.leaf_UID.values, ll=ll)).groupby("leaf_UID", as_index=False).ll.sum()
    so = So[So.leaf_UID.isin(teL)]; oi = so.index.values; som = so[["leaf_UID"]].merge(meta, on="leaf_UID")
    Zo = Z(oi)
    preds = pd.DataFrame({"sample_id": so.sample_id.values, **{f"risk_H{k}": m.risk(so.t0f.values, k, Zo, som) for k in (3, 5, 7)}})
    row = dict(family=fam, model=kind, covset=code, timescale=ts, protocol=prot, fold=fold, lam_cov=lc, lam_spl=ls,
               boundary_cov=lc in (LAM_COV[0], LAM_COV[-1]), boundary_spl=ls in (LAM_SPL[0], LAM_SPL[-1]),
               n_train_leaves=len(trL), n_test_leaves=len(teL), n_test_leaves_ll=len(lls), n_test_origins=len(so),
               n_cov=int(Zo.shape[1]), n_design=int(Design(cats).X(trm).shape[1]),
               train_nll=float(m.train_nll), test_ll_per_leaf=float(lls.ll.mean()), shift=SHIFT if ts == "hd" else 0.0,
               sec=time.time() - t0)
    tmp = fn.with_suffix(".tmp")
    pickle.dump(dict(row=row, inner_scores=scores, pairs=PAIRS, lls=lls, preds=preds), open(tmp, "wb")); os.replace(tmp, fn)


def assemble(tasks_dir=OUT / "tasks"):
    rows, lls, preds = [], [], []
    for f in sorted(tasks_dir.glob("*.pkl")):
        d = pickle.load(open(f, "rb")); r = d["row"]; rows.append({**r, **{f"inner_c{c:g}_s{s:g}": v for (c, s), v in zip(d["pairs"], d["inner_scores"])}})
        k = {c: r[c] for c in ("family", "model", "covset", "timescale", "protocol", "fold")}
        lls.append(d["lls"].assign(**k)); preds.append(d["preds"].assign(**k))
    pd.DataFrame(rows).to_csv(OUT / "stageC_fits.csv", index=False)
    pd.concat(lls).to_csv(OUT / "stageC_leaf_loglik.csv.gz", index=False)
    pd.concat(preds).to_csv(OUT / "stageC_predictions.csv.gz", index=False)
    print("assembled", len(rows))


def gate():
    """TVModelC(1,1) on DR (B1_tv): grouped CV r0f0 and LOYO 2023->2024 vs Stage 8 lambda1 and Stage 6b leaf log-liks."""
    s8 = pd.read_csv(ROOT / "runs/recovery_v2/stage8/stage8_leaf_loglik.csv.gz"); s8 = s8[(s8.model == "B1_tv") & (s8.covset == "DR") & (s8.fit == "lambda1")]
    s6 = pd.read_csv(ROOT / "runs/recovery_v2/stage6/stage6b_leaf_loglik.csv"); s6 = s6[(s6.model == "B1_tv") & (s6.covset == "DR")]
    res = {}
    for prot, fold in (("grouped_cv", "r0f0"), ("loyo_2324", "fixed")):
        trL, teL = FOLDS["full"][(prot, fold)]
        _, _, te, ll = fit_eval(IR0, "B1_tv", "DR", cats_for("DR", prot), trL, teL, 1.0, 1.0)
        mine = pd.DataFrame(dict(leaf_UID=te.leaf_UID.values, ll=ll)).groupby("leaf_UID").ll.sum()
        for nm, ref in (("stage8_lambda1", s8), ("stage6b", s6)):
            r = ref[(ref.protocol == prot) & (ref.fold == fold)].set_index("leaf_UID").ll.loc[mine.index]
            res[f"{prot}|{nm}"] = dict(n=len(mine), max_abs_diff=float((mine - r).abs().max()), passed=bool((mine - r).abs().max() <= 1e-5))
    json.dump(res, open(OUT / "gate.json", "w"), indent=1); print(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--gate", action="store_true"); ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--assemble", action="store_true"); ap.add_argument("--jobs", type=int, default=20)
    a = ap.parse_args()
    if a.gate:
        gate(); sys.exit(0)
    jobs = all_jobs(); assert len(jobs) == 1269, len(jobs)
    if a.smoke:
        d = OUT / "smoke"; d.mkdir(exist_ok=True); t0 = time.time()
        sm = [("main", "B1_tv", "DXRE", "cal", "grouped_cv", "r0f0"), ("hd_cc", "B1_tv", "DR", "hd", "loyo_2324", "fixed")]
        Parallel(n_jobs=2)(delayed(run_task)(j, d) for j in sm); print("smoke ok", round(time.time() - t0, 1), "s"); sys.exit(0)
    if not a.assemble:
        td = OUT / "tasks"; td.mkdir(exist_ok=True); t0 = time.time()
        code_sha = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:16] for p in
                    ["scripts/recovery_v2/run_stageC_models.py", "src/recovery_v2/survival_c.py", "src/recovery_v2/survival.py"]}
        pending = [j for j in jobs if not (td / f"{task_name(j)}.pkl").exists()]
        jobs.sort(key=lambda j: (j[1] != "A1_tv", -len(j[2])))  # heavier first for load balance
        print("tasks", len(jobs), "pending", len(pending), "code", code_sha, "shift", SHIFT, flush=True)
        Parallel(n_jobs=a.jobs, verbose=5, batch_size=1)(delayed(run_task)(j, td) for j in jobs)
        json.dump(dict(lam_cov=LAM_COV, lam_spl=LAM_SPL, main_sets=MAIN_SETS, groups={k: [v[0], v[1]] for k, v in GROUPS.items()}, shift=SHIFT,
                       inner="GroupKFold(5) on plots of outer-train leaves, perm rng(SEED+1000)", ties="larger lam_cov, then larger lam_spl",
                       seed=SEED, code_sha256=code_sha, n_tasks=len(jobs), pending_at_launch=len(pending), seconds=time.time() - t0,
                       heading=dict(complete_leaves=int(meta.hd_complete.sum()), imputed_leaves=int((~meta.hd_complete).sum()), genotype_means_2024=gmean.round(3).to_dict(), cohort_mean_2024=float(ymean))),
                  open(OUT / "stageC_meta.json", "w"), indent=1, default=str)
    assemble()
