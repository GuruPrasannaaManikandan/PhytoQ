"""Stage G independent verification (doc 16 P8 step 5). Separate code from run_stageG_analysis.py; writes
runs/recovery_v2/stageG/verify_stageG.json. Checks:
  1 completeness: every expected task pickle exists and loads; log-liks finite; risks finite and in [0, 1]
  2 G1 reproduction: cal, D, R, DR, P refits (all 27 outer fits) vs Stage C main B1_tv: same selected pair and per-leaf
    log-lik within 1e-6
  3 G1 primary family recomputed: leaf Deltas, plot-bootstrap CI (independent loop), corrected t and Holm
  4 G3: Brier, BSS and dBS recomputed from predictions and labels; training window re-derived (tb <= cutoff,
    training plots only, interval counts) and baseline recomputed with an independent implementation
  5 historical integrity: every file in the pre-Stage-G SHA-256 baseline re-hashed
"""
from pathlib import Path
import sys, json, pickle, hashlib
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from scipy import stats
from sklearn.model_selection import GroupShuffleSplit
from src.recovery.r1 import SEED

G = ROOT / "runs/recovery_v2/stageG"; A = G / "analysis"
EXPECT = {"g1": 378, "g3": 31, "g6": 324, "g4": 162}
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
plot_of = S.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID
rep = {}


def completeness(fam):
    fs = sorted((G / fam / "tasks").glob("*.pkl")); bad = []
    failed = sorted(f.name for f in (G / fam / "tasks").glob("*.failed.json"))
    for f in fs:
        try:
            r = pickle.load(open(f, "rb"))
            if "ivl" in r and not np.isfinite(r["ivl"].ll).all(): bad.append((f.name, "ll"))
            if "preds" in r:
                P = r["preds"][[c for c in r["preds"] if c.startswith("risk_")]].values
                if not (np.isfinite(P).all() and (P >= 0).all() and (P <= 1).all()): bad.append((f.name, "risk"))
        except Exception as e:
            bad.append((f.name, repr(e)))
    return dict(expected=EXPECT[fam], found=len(fs), failed_recorded=failed, bad=bad, ok=(len(fs) + len(failed) == EXPECT[fam]) and not bad)


def g1_reproduction():
    cf = pd.read_csv(ROOT / "runs/recovery_v2/stageC/stageC_fits.csv"); cl = pd.read_csv(ROOT / "runs/recovery_v2/stageC/stageC_leaf_loglik.csv.gz")
    cf = cf[(cf.family == "main") & (cf.model == "B1_tv")].set_index(["covset", "protocol", "fold"])
    cl = cl[(cl.family == "main") & (cl.model == "B1_tv")].set_index(["covset", "protocol", "fold", "leaf_UID"]).ll
    F = pd.read_csv(G / "g1/g1_fits.csv").set_index(["covset", "protocol", "fold"]); L = pd.read_csv(G / "g1/g1_leaf_loglik.csv.gz").set_index(["covset", "protocol", "fold", "leaf_UID"]).ll
    out = {}
    for cs in ("cal", "D", "R", "DR", "P"):
        f = F.loc[cs]; c = cf.loc[cs].loc[f.index]
        same = int(((f.lam_cov == c.lam_cov) & (f.lam_spl == c.lam_spl)).sum())
        dev = float((L.loc[cs] - cl.loc[cs].loc[L.loc[cs].index]).abs().max())
        out[cs] = dict(n_fits=len(f), same_pair=same, max_abs_leaf_ll_diff=dev, ok=same == len(f) and dev <= 1e-6)
    return out


def g1_family():
    L = pd.read_csv(G / "g1/g1_leaf_loglik.csv.gz"); L = L[L.protocol == "grouped_cv"]
    P = pd.read_csv(A / "g1_primary_family.csv")
    piv = L.pivot_table(index=["fold", "leaf_UID"], columns="covset", values="ll")
    lf = piv.groupby(level="leaf_UID").mean()
    dev = {}
    for r in P.itertuples():
        d = (lf[r.A] - lf[r.B]).dropna()
        # independent plot bootstrap: resample plot labels with numpy choice
        g = pd.DataFrame(dict(d=d.values, p=plot_of.loc[d.index].values)).groupby("p").d.agg(["sum", "count"])
        rng = np.random.default_rng(SEED); bs = []
        for _ in range(2000):
            k = rng.integers(0, len(g), len(g)); bs.append(g["sum"].values[k].sum() / g["count"].values[k].sum())
        fd = (piv[r.A] - piv[r.B]).groupby(level="fold").mean(); nte = piv[r.A].groupby(level="fold").count().mean()
        se = np.sqrt(fd.var(ddof=1) * (1 / len(fd) + nte / (460 - nte))); t = fd.mean() / se; p3 = 2 * stats.t.sf(abs(t), len(fd) - 1)
        dev[r.contrast] = dict(delta=abs(d.mean() - r.delta), ci_lo=abs(np.quantile(bs, .025) - r.L1_ci_lo), ci_hi=abs(np.quantile(bs, .975) - r.L1_ci_hi),
                               L3_p=abs(p3 - r.L3_p))
    m = pd.DataFrame(dev).T
    # Holm recomputed
    def holm2(p):
        p = np.asarray(p); o = np.argsort(p); out = np.empty_like(p); mx = 0
        for i, j in enumerate(o): mx = max(mx, min(1, (len(p) - i) * p[j])); out[j] = mx
        return out
    hd = max(float(np.abs(holm2(P[f"{lv}_p"].values) - P[f"{lv}_p_holm"].values).max()) for lv in ("L1", "L2", "L3"))
    return dict(max_dev=m.max().to_dict(), holm_max_dev=hd, ok=bool(m.max().max() < 1e-9 and hd < 1e-12))


def g1_pigeonhole():
    """Independent re-implementation of requirement 2 (explicit per-replicate draws, separate code) for all nine
    contrasts; also checks that every contrast uses the same plot and date draws (identical level sets and seed)."""
    I = pd.read_csv(G / "g1/g1_interval_loglik.csv.gz"); I = I[I.protocol == "grouped_cv"]
    P = pd.read_csv(A / "g1_primary_family.csv")
    I["date"] = pd.to_datetime(S.t0.values[I.origin_row.values]).strftime("%Y-%m-%d"); I["plot"] = plot_of.loc[I.leaf_UID].values
    I["key"] = I.leaf_UID + "|" + I.ta.round(7).astype(str)
    W = I.pivot_table(index=["key", "plot", "date"], columns="covset", values="ll", aggfunc="mean").reset_index()
    plots = np.array(sorted(W["plot"].unique())); dates = np.array(sorted(W.date.unique()))
    pi = np.searchsorted(plots, W["plot"].values); di = np.searchsorted(dates, W.date.values)
    rng = np.random.default_rng(SEED); draws = []
    for _ in range(2000):
        a = rng.integers(0, len(plots), len(plots)); b = rng.integers(0, len(dates), len(dates))   # same call order as inference_g
        wp = np.zeros(len(plots)); np.add.at(wp, a, 1); wd = np.zeros(len(dates)); np.add.at(wd, b, 1)
        draws.append(wp[pi] * wd[di])
    Wt = np.array(draws); usable = Wt.sum(1) > 0
    dev = {}
    for r in P.itertuples():
        v = (W[r.A] - W[r.B]).values; st = (Wt[usable] @ v) / Wt[usable].sum(1)
        dev[r.contrast] = dict(est=abs(v.mean() - r.L2_delta_per_interval), lo=abs(np.quantile(st, .025) - r.L2_ci_lo), hi=abs(np.quantile(st, .975) - r.L2_ci_hi))
    m = pd.DataFrame(dev).T
    return dict(n_intervals=len(W), n_plots=len(plots), n_dates=len(dates), unusable_replicates=int((~usable).sum()),
                same_replicates_all_contrasts=bool(P.n_intervals.nunique() == 1 and P.n_leaves.nunique() == 1),
                max_dev=m.max().to_dict(), ok=bool(m.max().max() < 1e-9))


def g3_check():
    sys.path.insert(0, str(ROOT / "scripts/recovery_v2")); import run_stageC_models as C
    IR0, meta = C.IR0, C.meta
    F = pd.read_csv(G / "g3/g3_fits.csv"); T = pd.read_csv(A / "g3_forward_chaining.csv"); PR = pd.read_csv(G / "g3/g3_predictions.csv.gz")
    out = {}; maxdev = 0.0
    for r in F[F.sid != "prev2023"].itertuples():
        m = meta[meta.year == r.year].reset_index(drop=True)
        a, b = next(GroupShuffleSplit(1, test_size=0.5, random_state=SEED).split(m, groups=m.plot_UID)); trP = set(m.leaf_UID.iloc[a])
        tr = IR0[(IR0.year == r.year) & IR0.leaf_UID.isin(trP) & (IR0.tb <= r.cutoff)]
        ok_win = (len(tr) == r.n_train_intervals) and (int(tr.y.sum()) == r.n_train_events) and (r.max_train_tb <= r.cutoff) and (r.t_last <= r.cutoff)
        # independent baseline: labels from first lesion time and last lesion-free time observed by the cutoff
        R = tr[tr.y == 1].groupby("leaf_UID").tb.min()
        lastfree = pd.concat([IR0[(IR0.year == r.year) & IR0.leaf_UID.isin(trP) & (IR0.ta <= r.cutoff)].groupby("leaf_UID").ta.max(),
                              tr[tr.y == 0].groupby("leaf_UID").tb.max()], axis=1).max(1)
        o = S[S.leaf_UID.isin(trP)].copy(); o["t"] = C.S.t0f[o.index]; o = o[o.t <= r.cutoff]
        for k in (3, 5, 7):
            rr = o.leaf_UID.map(R) - o.t; ll = o.leaf_UID.map(lastfree) - o.t
            y = np.where(rr <= k + 1e-9, 1.0, np.where(ll >= k - 1e-9, 0.0, np.nan)); y = y[~np.isnan(y)]
            maxdev = max(maxdev, abs(y.mean() - getattr(r, f"base_rate_H{k}")))
        out[f"{r.sid}|{r.covset}"] = ok_win
    # Brier recomputation
    bd = 0.0
    for t in T.itertuples():
        pr = PR[(PR.sid == t.sid) & (PR.covset == t.covset)].set_index("row"); so = S.loc[pr.index]
        h = so[f"interval_H{t.horizon}"]; lab = so[f"label_H{t.horizon}"]; c = h.isin(["certain_pos", "certain_neg"]) | (h.eq("no_event") & lab.eq(0))
        y = lab[c].values; p = pr.loc[c[c].index, f"risk_H{t.horizon}"].values
        bd = max(bd, abs(np.mean((p - y) ** 2) - t.BS_model), abs(np.mean((t.train_base_rate - y) ** 2) - t.BS_base),
                 abs((1 - np.mean((p - y) ** 2) / np.mean((t.train_base_rate - y) ** 2)) - t.BSS_vs_base))
    return dict(window_checks_all_ok=all(out.values()), n=len(out), baseline_max_dev=maxdev, brier_max_dev=bd,
                ok=all(out.values()) and maxdev < 1e-12 and bd < 1e-12)


def g6_check():
    """Independent recomputation of the G6 heading - calendar table, and reproduction against Stage C hd_cc fits where
    Stage C's inner selection happened to choose the same pair (cal: any lam_cov with the same lam_spl, since cal has no
    penalised coefficient; DR: lam_cov = 10 and the same lam_spl)."""
    L = pd.read_csv(G / "g6/g6_leaf_loglik.csv.gz"); T = pd.read_csv(A / "g6_heading_vs_calendar.csv")
    lf = L.groupby(["covset", "timescale", "lam_spl", "protocol", "leaf_UID"]).ll.mean().unstack("timescale")
    dev = 0.0
    for r in T.itertuples():
        x = lf.loc[(r.covset, r.lam_spl, r.protocol)].dropna(); d = x["hd"] - x["cal"]
        g = pd.DataFrame(dict(d=d.values, p=plot_of.loc[d.index].values)).groupby("p").d.agg(["sum", "count"])
        rng = np.random.default_rng(SEED); bs = []
        for _ in range(2000):
            k = rng.integers(0, len(g), len(g)); bs.append(g["sum"].values[k].sum() / g["count"].values[k].sum())
        dev = max(dev, abs(d.mean() - r.delta_hd_minus_cal), abs(np.quantile(bs, .025) - r.ci_lo), abs(np.quantile(bs, .975) - r.ci_hi))
    cf = pd.read_csv(ROOT / "runs/recovery_v2/stageC/stageC_fits.csv"); cf = cf[cf.family == "hd_cc"]
    cl = pd.read_csv(ROOT / "runs/recovery_v2/stageC/stageC_leaf_loglik.csv.gz"); cl = cl[cl.family == "hd_cc"].set_index(["covset", "timescale", "protocol", "fold", "leaf_UID"]).ll
    gl = L.set_index(["covset", "timescale", "lam_spl", "protocol", "fold", "leaf_UID"]).ll
    m = cf[cf.covset.isin(["cal", "DR"]) & cf.lam_spl.isin([0.01, 1.0, 100.0]) & ((cf.covset == "cal") | (cf.lam_cov == 10.0))]
    rd = 0.0
    for r in m.itertuples():
        a = gl.loc[(r.covset, r.timescale, r.lam_spl, r.protocol, r.fold)]; b = cl.loc[(r.covset, r.timescale, r.protocol, r.fold)]
        rd = max(rd, float((a - b.loc[a.index]).abs().max()))
    return dict(table_max_dev=dev, n_stageC_matching_fits=len(m), reproduction_max_leaf_ll_diff=rd, ok=bool(dev < 1e-9 and rd <= 1e-6))


def g4_check():
    """Independent rebuild of the G4 cohorts from the raw observation table and origin mask counts (separate logic from
    run_stageG_models), and recomputation of the R - cal contrasts."""
    from src.recovery_v2.survival import leaf_intervals, frac_doy
    obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
    iv = leaf_intervals(obs, set(S.leaf_UID)); iv = iv[iv.img_t.map(len) > 1]
    cnt = json.load(open(A / "g4_counts.json"))
    out = {}
    for v, lim in (("excl_gt5d", 5), ("excl_gt3d", 3)):
        k = iv[~(iv.event & ((iv.R - iv.L) > lim))]
        n_int = int(sum(len(t) - 1 - int(np.sum(np.diff(t) <= 1e-6)) for t in k.img_t))
        out[v] = dict(leaves=len(k), events=int(k.event.sum()), intervals=n_int, censored=int((~k.event).sum()))
    D = pd.read_csv(G / "diag/origin_mask_classes.csv"); D["t"] = frac_doy(S.t0)
    byleaf = {l: (g.t.to_numpy(float), g.px_lesion.to_numpy()) for l, g in D.groupby("leaf_UID")}
    def pxat(leaf, x):   # tolerance match (rounded keys fail at half-way values such as 164.6846875)
        tt, pp = byleaf.get(leaf, (np.array([]), np.array([]))); k = np.flatnonzero(np.abs(tt - x) < 1e-6)
        return int(pp[k[0]]) if len(k) else 0
    lv = ev = ce = ni = ex = 0
    for r in iv.itertuples():
        t = np.asarray(r.img_t); hits = [x for x in (t[:-1] if r.event else t) if pxat(r.leaf_UID, x) >= 100]
        if hits and abs(hits[0] - t[0]) < 1e-9: ex += 1; continue
        if hits: tt = t[t <= hits[0] + 1e-9]; e = True
        else: tt = t; e = bool(r.event)
        lv += 1; ev += int(e); ce += int(not e); ni += int(np.sum(np.diff(tt) > 1e-6))
    out["thr100"] = dict(leaves=lv, events=ev, intervals=ni, censored=ce, excluded=ex)
    match = all(out[v][k] == cnt[v][k] for v in ("excl_gt5d", "excl_gt3d") for k in ("leaves", "events", "intervals", "censored")) and \
            all(out["thr100"][k] == cnt["thr100"][k] for k in ("leaves", "events", "intervals", "censored")) and out["thr100"]["excluded"] == cnt["thr100"]["leaves_excluded_threshold_at_entry"]
    L = pd.read_csv(G / "g4/g4_leaf_loglik.csv.gz"); T = pd.read_csv(A / "g4_sensitivity.csv")
    lf = L.groupby(["variant", "protocol", "covset", "leaf_UID"]).ll.mean().unstack("covset"); dev = 0.0
    for r in T.itertuples():
        x = lf.loc[(r.variant, r.protocol)].dropna(); d = x["R"] - x["cal"]
        dev = max(dev, abs(d.mean() - r.delta_R_cal), abs(len(d) - r.n_leaves))
    return dict(rebuilt_counts=out, counts_match=bool(match), delta_max_dev=dev, ok=bool(match and dev < 1e-9))


def integrity():
    base = pd.read_csv(sorted((G / "integrity").glob("baseline_sha256_pre_stageG_*.tsv"))[0], sep="\t")
    changed, missing = [], []
    for r in base.itertuples():
        p = ROOT / r.path
        if not p.exists(): missing.append(r.path); continue
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        if h != r.sha256: changed.append(r.path)
    return dict(n_baseline=len(base), changed=changed, missing=missing)


if __name__ == "__main__":
    fams = [f for f in EXPECT if (G / f / "tasks").exists()]
    rep["completeness"] = {f: completeness(f) for f in fams}
    if (G / "g1/g1_fits.csv").exists(): rep["g1_reproduction"] = g1_reproduction()
    if (A / "g1_primary_family.csv").exists(): rep["g1_family_recompute"] = g1_family(); rep["g1_pigeonhole_recompute"] = g1_pigeonhole()
    if (A / "g3_forward_chaining.csv").exists(): rep["g3"] = g3_check()
    if (A / "g6_heading_vs_calendar.csv").exists(): rep["g6"] = g6_check()
    if (A / "g4_sensitivity.csv").exists(): rep["g4"] = g4_check()
    rep["integrity"] = integrity()
    json.dump(rep, open(G / "verify_stageG.json", "w"), indent=1, default=str)
    print(json.dumps(rep, indent=1, default=str))
