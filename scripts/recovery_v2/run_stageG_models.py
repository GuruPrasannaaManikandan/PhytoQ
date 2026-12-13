"""Stage G model runner (doc 16 P4-P9; approved 2026-12-13). Writes only runs/recovery_v2/stageG/<family>/.

Families (one pickle per task, atomic writes, resumable):
  g1  14 covariate sets x 27 outer fits (25 grouped CV + 2 LOYO), B1_tv, decoupled 9x6 inner grid as Stage C   (378)
  g3  forward chaining: 2 seasons x 3 cutoffs x 5 sets, TVModelG (constant-hazard tail), lambda selected in the
      training window; plus 1 previous-season (2023 full) calendar model used as a 2024 baseline                 (31)
  g6  heading vs calendar time at common lam_spl in {0.01, 1, 100}: {cal, DR} x 27, complete-case heading cohort (324)
  g4  event-definition sensitivity at fixed penalties: {excl >5 d, excl >3 d, >=100 px} x {cal, R} x 27         (162)

  --family F --gate     g1 only: 6 reproduction tasks (cal, R, DR on r0f0 and loyo_2324) compared with Stage C
  --family F --smoke    2 tasks into stageG/smoke/ (kept apart, never used)
  --family F            full run;  --family F --assemble
Stage C helpers (data, folds, frames, inner-split rule) are imported from run_stageC_models; nothing there is modified.
"""
from pathlib import Path
import sys, json, os, time, pickle, argparse, hashlib
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
from joblib import Parallel, delayed
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from src.recovery.r1 import SEED
from src.recovery_v2.survival import Design, leaf_intervals, interval_rows, frac_doy
from src.recovery_v2.survival_c import TVModelC
from src.recovery_v2.survival_g import TVModelG, train_window_rows, train_base_rate
import run_stageC_models as C

OUT = ROOT / "runs/recovery_v2/stageG"; OUT.mkdir(parents=True, exist_ok=True)
S, meta, IR0, RG, SG, obs = C.S, C.meta, C.IR0, C.RG, C.SG, C.obs
PAIRS, LAM_COV, LAM_SPL = C.PAIRS, C.LAM_COV, C.LAM_SPL
F = OUT / "features"
R42 = np.load(F / "rgb_healthy42_full_cohort.npz", allow_pickle=True)
assert (R42["sample_id"] == S.sample_id.values).all() and [str(n) for n in R42["names"]] == C.RN
R42 = R42["X"].astype(float)
DMG = np.load(F / "dmg_full_cohort.npz", allow_pickle=True); assert (DMG["sample_id"] == S.sample_id.values).all(); DMG = DMG["X"].astype(float)
BLOCKS = {"R": RG, "R42": R42, "Dmg": DMG, "P": SG[:, [2]]}

# set -> (design tokens, covariate blocks). 'year' is dropped in LOYO (constant within a training season).
G1_SETS = {"cal": ([], []), "Y": (["year"], []), "D": (["D"], []), "R": ([], ["R"]), "YR": (["year"], ["R"]),
           "DR": (["D"], ["R"]), "P": ([], ["P"]), "R42": ([], ["R42"]), "YR42": (["year"], ["R42"]),
           "DR42": (["D"], ["R42"]), "Dmg": ([], ["Dmg"]), "DDmg": (["D"], ["Dmg"]), "DDmgR": (["D"], ["Dmg", "R"]),
           "DDmgR42": (["D"], ["Dmg", "R42"])}
FC_SETS = ["cal", "D", "R", "DR", "R42"]
FC_CUT = (154, 157, 160)
G6_LSPL = (0.01, 1.0, 100.0)
G6_LCOV = {"cal": 10.0, "DR": 10.0}   # cal has no penalised coefficients in these protocols; value is inert
G4_LAM = {"cal": (1000.0, 0.01), "R": (1.0, 1.0)}  # Stage D S0 fixed pairs
task_name = lambda j: "__".join(str(x) for x in j)


def cats_for(code, prot, within_season=False):
    toks = G1_SETS[code][0]; c = []
    if ("year" in toks or "D" in toks) and prot == "grouped_cv" and not within_season: c.append("year")
    if "D" in toks: c += ["trt", "genotype_name"]
    return c


def zfun(code):
    blocks = G1_SETS[code][1]
    return lambda rows: np.hstack([BLOCKS[b][rows] for b in blocks]) if blocks else np.zeros((len(rows), 0))


def fit_eval(IR, cls, code, cats, trL, teL, lc, ls, rows_tr=None):
    tr = (IR[IR.leaf_UID.isin(trL)] if rows_tr is None else rows_tr).reset_index(drop=True)
    te = IR[IR.leaf_UID.isin(teL)].reset_index(drop=True)
    Z = zfun(code)
    m = cls("B1_tv", Design(cats), lam_cov=lc, lam_spl=ls).fit(tr, Z(tr.origin_row.values), tr)
    return m, Z, te, m.interval_loglik(te, Z(te.origin_row.values), te)


def inner_select(IR, cls, code, cats, trL):
    """Stage C rule: GroupKFold(5) on plots of the training leaves (perm rng(SEED+1000)); mean held-out ll per leaf;
    ties -> larger lam_cov then larger lam_spl. IR must already contain only rows the training data may use."""
    trm = meta[meta.leaf_UID.isin(trL)].reset_index(drop=True); plots = trm.plot_UID.unique()
    perm = {p: i for i, p in enumerate(np.random.default_rng(SEED + 1000).permutation(plots))}
    inner = list(GroupKFold(5).split(trm, groups=trm.plot_UID.map(perm)))
    scores = np.empty(len(PAIRS))
    for i, (lc, ls) in enumerate(PAIRS):
        tot, n = 0.0, 0
        for a, b in inner:
            _, _, te_i, ll = fit_eval(IR, cls, code, cats, set(trm.leaf_UID.iloc[a]), set(trm.leaf_UID.iloc[b]), lc, ls)
            tot += ll.sum(); n += te_i.leaf_UID.nunique()
        scores[i] = tot / n
    ok = [i for i in range(len(PAIRS)) if scores[i] >= scores.max() - 1e-9]
    best = max(ok, key=lambda i: PAIRS[i])
    return PAIRS[best], scores


def outputs(m, Z, te, ll, So, teL):
    ivl = te[["leaf_UID", "ta", "tb", "y", "origin_row"]].assign(ll=ll)
    lls = ivl.groupby("leaf_UID", as_index=False).ll.sum()
    so = So[So.leaf_UID.isin(teL)]; oi = so.index.values; som = so[["leaf_UID"]].merge(meta, on="leaf_UID")
    Zo = Z(oi)
    preds = pd.DataFrame({"sample_id": so.sample_id.values, "row": oi, **{f"risk_H{k}": m.risk(so.t0f.values, k, Zo, som) for k in (3, 5, 7)}})
    return ivl, lls, preds


def save(fn, d):
    tmp = fn.with_suffix(".tmp"); pickle.dump(d, open(tmp, "wb")); os.replace(tmp, fn)


# ---------------------------------------------------------------- G1
def g1_jobs():
    return [("g1", c, p, f) for (p, f) in C.FOLDS["full"] for c in G1_SETS]


def run_g1(j, d):
    _, code, prot, fold = j
    trL, teL = C.FOLDS["full"][(prot, fold)]; cats = cats_for(code, prot)
    (lc, ls), scores = inner_select(IR0, TVModelC, code, cats, trL)
    m, Z, te, ll = fit_eval(IR0, TVModelC, code, cats, trL, teL, lc, ls)
    ivl, lls, preds = outputs(m, Z, te, ll, S, teL)
    row = dict(family="g1", covset=code, protocol=prot, fold=fold, lam_cov=lc, lam_spl=ls,
               boundary_cov=lc in (LAM_COV[0], LAM_COV[-1]), boundary_spl=ls in (LAM_SPL[0], LAM_SPL[-1]),
               n_train_leaves=len(trL), n_test_leaves=len(teL), n_test_leaves_ll=len(lls), n_test_intervals=len(ivl),
               n_test_origins=len(preds), n_cov=int(Z(np.arange(2)).shape[1]), cats="|".join(cats),
               train_nll=float(m.train_nll), test_ll_per_leaf=float(lls.ll.mean()))
    return dict(row=row, inner_scores=scores, pairs=PAIRS, lls=lls, ivl=ivl, preds=preds)


# ---------------------------------------------------------------- G3
def fc_split(year):
    """Same 50/50 plot split as Stage D (GroupShuffleSplit, SEED)."""
    m = meta[meta.year == year].reset_index(drop=True)
    a, b = next(GroupShuffleSplit(1, test_size=0.5, random_state=SEED).split(m, groups=m.plot_UID))
    return set(m.leaf_UID.iloc[a]), set(m.leaf_UID.iloc[b])


def g3_jobs():
    return [("g3", f"{y}_{c}", code) for y in (2023, 2024) for c in FC_CUT for code in FC_SETS] + [("g3", "prev2023", "cal")]


def run_g3(j, d):
    _, sid, code = j
    if sid == "prev2023":   # previous-season calendar model: all 2023 data, own inner CV, constant tail
        trL = set(meta[meta.year == 2023].leaf_UID); IR = IR0[IR0.leaf_UID.isin(trL)]
        (lc, ls), scores = inner_select(IR, TVModelG, code, [], trL)
        m = TVModelG("B1_tv", Design([]), lam_cov=lc, lam_spl=ls).fit(IR.reset_index(drop=True), np.zeros((len(IR), 0)), IR.reset_index(drop=True))
        so = S[S.year == 2024]
        preds = pd.DataFrame({"sample_id": so.sample_id.values, "row": so.index.values,
                              **{f"risk_H{k}": m.risk(so.t0f.values, k, np.zeros((len(so), 0)), so[["leaf_UID"]].merge(meta, on="leaf_UID")) for k in (3, 5, 7)}})
        return dict(row=dict(family="g3", sid=sid, covset=code, lam_cov=lc, lam_spl=ls, t_last=m.t_last, n_train_leaves=len(trL)),
                    inner_scores=scores, pairs=PAIRS, preds=preds, logh=m.log_hazard_grid())
    y, cut = map(int, sid.split("_")); trP, teP = fc_split(y)
    IRy = IR0[IR0.year == y]
    tr = train_window_rows(IRy, trP, cut)                    # tb <= cut, training plots only
    trL = set(tr.leaf_UID)
    te_rows = IRy[IRy.leaf_UID.isin(teP) & (IRy.ta >= cut)]
    teL = set(te_rows.leaf_UID)
    assert not (trL & teL) and (tr.tb <= cut).all()
    cats = cats_for(code, "grouped_cv", within_season=True)
    (lc, ls), scores = inner_select(tr, TVModelG, code, cats, trL)  # inner CV sees training-window rows only
    IRc = pd.concat([tr, te_rows])
    m, Z, te, ll = fit_eval(IRc, TVModelG, code, cats, trL, teL, lc, ls, rows_tr=tr)
    So = S[(S.t0f >= cut)]
    ivl, lls, preds = outputs(m, Z, te, ll, So, teP)
    base = {k: train_base_rate(IRy, S, trP, k, cut) for k in (3, 5, 7)}
    unseen = sorted(set(meta[meta.leaf_UID.isin(teP)].genotype_name) - set(meta[meta.leaf_UID.isin(trL)].genotype_name))
    row = dict(family="g3", sid=sid, year=y, cutoff=cut, covset=code, lam_cov=lc, lam_spl=ls, t_last=m.t_last,
               boundary_spl=ls in (LAM_SPL[0], LAM_SPL[-1]), n_train_leaves=len(trL), n_train_intervals=len(tr),
               n_train_events=int(tr.y.sum()), n_test_leaves=len(teL), n_test_intervals=len(te), n_test_events=int(te.y.sum()),
               n_test_origins=len(preds), max_train_tb=float(tr.tb.max()), unseen_test_genotypes="|".join(unseen),
               **{f"base_rate_H{k}": v[0] for k, v in base.items()}, **{f"base_n_H{k}": v[1] for k, v in base.items()})
    return dict(row=row, inner_scores=scores, pairs=PAIRS, lls=lls, ivl=ivl, preds=preds, logh=m.log_hazard_grid())


# ---------------------------------------------------------------- G6
def g6_jobs():
    return [("g6", c, ts, f"{ls:g}", p, f) for (p, f) in C.FOLDS["hd_cc"] for c in ("cal", "DR") for ts in ("cal", "hd") for ls in G6_LSPL]


def run_g6(j, d):
    _, code, ts, ls, prot, fold = j
    trL, teL = C.FOLDS["hd_cc"][(prot, fold)]; IR, So = C.frames("hd_cc", ts)
    if ts == "hd": assert IR.ta.min() >= 140 and IR.tb.max() <= 190
    cats = cats_for(code, prot)
    m, Z, te, ll = fit_eval(IR, TVModelC, code, cats, trL, teL, G6_LCOV[code], float(ls))
    ivl, lls, preds = outputs(m, Z, te, ll, So, teL)
    return dict(row=dict(family="g6", covset=code, timescale=ts, lam_spl=float(ls), lam_cov=G6_LCOV[code], protocol=prot, fold=fold,
                         n_test_leaves_ll=len(lls), test_ll_per_leaf=float(lls.ll.mean())), lls=lls, ivl=ivl, preds=preds)


# ---------------------------------------------------------------- G4
def _g4_variants():
    iv = leaf_intervals(obs, set(meta.leaf_UID))
    width = (iv.R - iv.L).where(iv.event)
    V = {"excl_gt5d": set(iv.leaf_UID[~(width > 5)]), "excl_gt3d": set(iv.leaf_UID[~(width > 3)])}
    return iv, V


def g4_threshold_rows(thr=100):
    """Alternative event: first image of the leaf whose aligned mask has >= thr class-85 pixels. Uses the origin mask
    counts (lesion-free images) and the counted first-lesion image masks (checked separately). Returns (IR, origins kept, info)."""
    D = pd.read_csv(OUT / "diag/origin_mask_classes.csv")
    fl = pd.read_csv(OUT / "g4/first_lesion_area_table.csv")   # written by --prep
    flagged = sorted(fl.leaf_UID[fl.px85_212_table < thr])       # counted event image below thr in the table: event kept, flagged
    D["t0f"] = S.t0f.values
    hit = D[D.px_lesion >= thr].groupby("leaf_UID").t0f.min()          # earliest origin image reaching the threshold
    first = D.groupby("leaf_UID").t0f.min()
    excluded = set(hit.index[hit.values <= first.loc[hit.index].values + 1e-9])  # threshold already met at entry
    rows = []
    for leaf, g in IR0.groupby("leaf_UID"):
        if leaf in excluded: continue
        g = g.sort_values("ta")
        if leaf in hit.index:
            th = hit[leaf]; g = g[g.ta < th - 1e-9].copy(); g["y"] = ((g.tb - th).abs() < 1e-6).astype(int)
        rows.append(g)
    IR = pd.concat(rows).reset_index(drop=True)
    keep_orig = S.index[S.leaf_UID.isin(set(IR.leaf_UID)) & ~(S.leaf_UID.map(hit).notna() & (S.t0f >= S.leaf_UID.map(hit) - 1e-9))]
    info = dict(threshold=thr, leaves_excluded_threshold_at_entry=len(excluded), leaves_with_earlier_event=int((~hit.index.isin(excluded)).sum()),
                leaves=IR.leaf_UID.nunique(), events=int(IR.y.sum()), intervals=len(IR), origins=len(keep_orig),
                censored=int(IR.leaf_UID.nunique() - IR.y.sum()), counted_event_below_thr_in_table_kept=flagged)
    return IR, keep_orig, info


def g4_jobs():
    return [("g4", v, c, p, f) for v in ("excl_gt5d", "excl_gt3d", "thr100") for c in ("cal", "R") for (p, f) in C.FOLDS["full"]]


def run_g4(j, d):
    _, var, code, prot, fold = j
    trA, teA = C.FOLDS["full"][(prot, fold)]
    if var == "thr100":
        IR, keep, _ = g4_threshold_rows(); So = S.loc[keep]
    else:
        _, V = _g4_variants(); IR = IR0[IR0.leaf_UID.isin(V[var])]; So = S[S.leaf_UID.isin(V[var])]
    kl = set(IR.leaf_UID); trL, teL = trA & kl, teA & kl
    lc, ls = G4_LAM[code]
    m, Z, te, ll = fit_eval(IR, TVModelC, code, [], trL, teL, lc, ls)
    ivl, lls, preds = outputs(m, Z, te, ll, So, teL)
    return dict(row=dict(family="g4", variant=var, covset=code, protocol=prot, fold=fold, n_train_leaves=len(trL), n_test_leaves=len(teL),
                         n_test_events=int(te.y.sum()), test_ll_per_leaf=float(lls.ll.mean())), lls=lls, ivl=ivl, preds=preds)


def g4_prep():
    """Masks of counted first-lesion images are NOT in the local download (only lesion-free origin masks are), so the
    class-85 area at the first-lesion image is taken from the ETH table: px(85 + 212) = placl * la_healthy / (1 - placl)
    (identity verified on all 2,023 origins, doc 16 P1). Class 212 cannot be separated there; this is recorded."""
    iv = leaf_intervals(obs, set(meta.leaf_UID)); o = obs.copy(); o["t"] = frac_doy(o.timestamp)
    out = []
    for r in iv[iv.event].itertuples():
        g = o[(o.leaf_UID == r.leaf_UID) & ((o.t - r.R).abs() < 1e-6)]; assert len(g) == 1, r.leaf_UID; g = g.iloc[0]   # exact image (np.isclose would also match images ~1 min apart)
        p = ROOT / f"data/raw/longitudinal/eth_739194/processed/reg/{r.leaf_UID}/mask_aligned/piecewise/{g.file_id.replace('.txt', '.png')}"
        out.append(dict(leaf_UID=r.leaf_UID, file_id=g.file_id, n_lesion=int(g.n_lesion), n_pycn=int(g.n_pycn), placl=float(g.placl),
                        px85_212_table=float(g.placl * g.la_healthy / (1 - g.placl)), mask_available=p.exists()))
    (OUT / "g4").mkdir(exist_ok=True); f = pd.DataFrame(out); f.to_csv(OUT / "g4/first_lesion_area_table.csv", index=False)
    print("first-lesion images", len(f), "masks available", int(f.mask_available.sum()), "px(85+212) < 100:", int((f.px85_212_table < 100).sum()),
          "< 1000:", int((f.px85_212_table < 1000).sum()))


FAM = {"g1": (g1_jobs, run_g1), "g3": (g3_jobs, run_g3), "g6": (g6_jobs, run_g6), "g4": (g4_jobs, run_g4)}
N = {"g1": 378, "g3": 31, "g6": 324, "g4": 162}
CODE = ["scripts/recovery_v2/run_stageG_models.py", "scripts/recovery_v2/run_stageC_models.py", "src/recovery_v2/survival.py",
        "src/recovery_v2/survival_c.py", "src/recovery_v2/survival_g.py", "src/recovery_v2/images_g.py"]


def run_task(fam, j, d):
    import torch; torch.set_num_threads(1)
    fn = d / f"{task_name(j)}.pkl"
    if fn.exists(): return 0.0
    t0 = time.time()
    try:
        res = FAM[fam][1](j, d)
    except Exception as e:   # recorded per task (added 2026-12-13 after the G3 2024_154 optimiser divergence); never silently skipped
        import traceback
        json.dump(dict(job=list(j), error=repr(e), traceback=traceback.format_exc(), sec=time.time() - t0), open(d / f"{task_name(j)}.failed.json", "w"), indent=1)
        return 0.0
    res["job"] = j; res["sec"] = time.time() - t0; save(fn, res)
    return res["sec"]


def assemble(fam):
    d = OUT / fam / "tasks"; rows, lls, ivl, preds = [], [], [], []
    for f in sorted(d.glob("*.pkl")):
        r = pickle.load(open(f, "rb")); row = dict(r["row"]); row["sec"] = r["sec"]
        if "inner_scores" in r: row.update({f"inner_c{c:g}_s{s:g}": v for (c, s), v in zip(r["pairs"], r["inner_scores"])})
        rows.append(row); k = {c: v for c, v in r["row"].items() if c in ("family", "covset", "protocol", "fold", "timescale", "lam_spl", "variant", "sid")}
        if k.get("family") == "g6": k["lam_spl"] = r["row"]["lam_spl"]
        for nm, lst in (("lls", lls), ("ivl", ivl), ("preds", preds)):
            if nm in r: lst.append(r[nm].assign(**k))
    pd.DataFrame(rows).to_csv(OUT / fam / f"{fam}_fits.csv", index=False)
    for nm, lst in (("leaf_loglik", lls), ("interval_loglik", ivl), ("predictions", preds)):
        if lst: pd.concat(lst).to_csv(OUT / fam / f"{fam}_{nm}.csv.gz", index=False)
    print("assembled", fam, len(rows))


def gate():
    """Reproduction gate: new runner, sets cal/R/DR, folds r0f0 and loyo_2324, vs Stage C main B1_tv."""
    d = OUT / "g1" / "tasks"; d.mkdir(parents=True, exist_ok=True)
    jobs = [("g1", c, p, f) for c in ("cal", "R", "DR") for p, f in (("grouped_cv", "r0f0"), ("loyo_2324", "fixed"))]
    Parallel(n_jobs=6)(delayed(run_task)("g1", j, d) for j in jobs)
    cf = pd.read_csv(ROOT / "runs/recovery_v2/stageC/stageC_fits.csv"); cl = pd.read_csv(ROOT / "runs/recovery_v2/stageC/stageC_leaf_loglik.csv.gz")
    res = {}
    for j in jobs:
        r = pickle.load(open(d / f"{task_name(j)}.pkl", "rb"))
        q = dict(family="main", model="B1_tv", covset=j[1], timescale="cal", protocol=j[2], fold=j[3])
        c = cf.loc[(cf[list(q)] == pd.Series(q)).all(1)].iloc[0]
        l = cl.loc[(cl[list(q)] == pd.Series(q)).all(1)].set_index("leaf_UID").ll
        mine = r["lls"].set_index("leaf_UID").ll
        dev = float((mine - l.loc[mine.index]).abs().max())
        res[task_name(j)] = dict(pair_new=[r["row"]["lam_cov"], r["row"]["lam_spl"]], pair_stageC=[float(c.lam_cov), float(c.lam_spl)],
                                 same_pair=bool(r["row"]["lam_cov"] == c.lam_cov and r["row"]["lam_spl"] == c.lam_spl),
                                 max_abs_leaf_ll_diff=dev, n=len(mine), passed=bool(r["row"]["lam_cov"] == c.lam_cov and r["row"]["lam_spl"] == c.lam_spl and dev <= 1e-6))
    res["all_passed"] = all(v["passed"] for k, v in res.items() if k != "all_passed")
    json.dump(res, open(OUT / "g1" / "gate.json", "w"), indent=1); print(json.dumps(res, indent=1))
    return res["all_passed"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--family", required=True, choices=list(FAM))
    ap.add_argument("--gate", action="store_true"); ap.add_argument("--smoke", action="store_true"); ap.add_argument("--prep", action="store_true")
    ap.add_argument("--assemble", action="store_true"); ap.add_argument("--jobs", type=int, default=20)
    a = ap.parse_args(); fam = a.family
    if a.prep: g4_prep(); sys.exit(0)
    if a.gate: sys.exit(0 if gate() else 3)
    jobs = FAM[fam][0](); assert len(jobs) == N[fam], (fam, len(jobs))
    if a.smoke:
        d = OUT / "smoke"; d.mkdir(exist_ok=True); t0 = time.time()
        Parallel(n_jobs=2)(delayed(run_task)(fam, j, d) for j in jobs[:1] + jobs[-1:]); print("smoke ok", round(time.time() - t0, 1), "s"); sys.exit(0)
    if not a.assemble:
        d = OUT / fam / "tasks"; d.mkdir(parents=True, exist_ok=True); t0 = time.time()
        code_sha = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in CODE}
        pending = [j for j in jobs if not (d / f"{task_name(j)}.pkl").exists()]
        print(fam, "tasks", len(jobs), "pending", len(pending), flush=True)
        secs = Parallel(n_jobs=a.jobs, verbose=5, batch_size=1)(delayed(run_task)(fam, j, d) for j in jobs)
        done = [j for j in jobs if (d / f"{task_name(j)}.pkl").exists()]
        failed = sorted(f.name for f in d.glob("*.failed.json"))
        json.dump(dict(family=fam, n_tasks=len(jobs), pending_at_launch=len(pending), completed=len(done), failed=len(jobs) - len(done), failed_tasks=failed,
                       wall_seconds=time.time() - t0, task_seconds_sum=float(sum(secs)), jobs=a.jobs, seed=SEED, code_sha256=code_sha,
                       g1_sets=G1_SETS, fc_sets=FC_SETS, fc_cut=FC_CUT, g6_lspl=G6_LSPL, g6_lcov=G6_LCOV, g4_lam=G4_LAM),
                  open(OUT / fam / f"{fam}_run_meta_{time.strftime('%Y%m%d_%H%M%S')}.json", "w"), indent=1)
    assemble(fam)
