"""recovery_v2 Stage D (doc 12 Part A): event/censoring audit, leakage audit, survival forward chaining, bootstrap-unit
comparison, calibration tables/figures and sensitivity analyses S0-S11. Writes only runs/recovery_v2/stageD/.

  --fit       S0-S10 + forward-chaining fits (one pickle per fit in stageD/fits/, resumable)
  --analyse   all tables and figures from the fit pickles and Stage C outputs
"""
from pathlib import Path
import sys, json, os, time, pickle, argparse, re, hashlib
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
from joblib import Parallel, delayed
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.metrics import roc_auc_score, average_precision_score
from scipy import stats
from src.recovery.r1 import SEED, holm
from src.recovery_v2.survival import leaf_intervals, interval_rows, Design, frac_doy
from src.recovery_v2.survival_c import TVModelC
import run_stageC_models as C

OUT = ROOT / "runs/recovery_v2/stageD"; OUT.mkdir(parents=True, exist_ok=True); FD = OUT / "fits"; FD.mkdir(exist_ok=True)
S, meta, IR0, RG, obs = C.S, C.meta, C.IR0, C.RG, C.obs
LAM = {"cal": (1000.0, 0.01), "R": (1.0, 1.0), "D": (10.0, 0.1), "DR": (10.0, 1.0)}  # Stage C grouped-CV medians (B1_tv, main)
T0_IDX = [i for i, n in enumerate(C.RN) if n.startswith("rgb_rgb_")]

# ---------------------------------------------------------------- interval variants
iv0 = leaf_intervals(obs, set(meta.leaf_UID))
o = obs.copy(); o["t"] = frac_doy(o.timestamp); o = o.sort_values(["leaf_UID", "t"])


def persistence():
    out = {}
    for r in iv0[iv0.event].itertuples():
        a = o[(o.leaf_UID == r.leaf_UID) & (o.t > r.R + 1e-9)]
        out[r.leaf_UID] = "last_image" if a.empty else ("confirmed" if a.n_lesion.iloc[0] > 0 else "transient")
    return pd.Series(out)


PERS = persistence()


def ir_exact(where):
    """Exact-time approximation: event interval (L, R] -> (L, X - w] y=0 + (X - w, X] y=1 (w = one 0.05-day grid step)."""
    IR = IR0.copy(); ev = IR[IR.y == 1]; keep = IR[IR.y == 0]; add = []
    for r in ev.itertuples():
        X = r.tb if where == "right" else (r.ta + r.tb) / 2 + 0.025
        X = max(X, r.ta + 0.10)
        add.append(dict(r._asdict(), tb=X - 0.05, y=0)); add.append(dict(r._asdict(), ta=X - 0.05, tb=X, y=1))
    A = pd.DataFrame(add).drop(columns=["Index"])
    return pd.concat([keep, A], ignore_index=True)


def ir_thin():
    iv = iv0.copy()
    iv["img_t"] = [np.array([t for j, t in enumerate(ts) if j == 0 or j == len(ts) - 1 or j % 2 == 0]) for ts in iv.img_t]
    IR = interval_rows(iv).merge(meta.drop(columns=["hd_iso"], errors="ignore"), on="leaf_UID")
    IR["origin_row"] = (IR.leaf_UID + "|" + IR.ta.round(7).astype(str)).map(pd.Series(np.arange(len(S)), index=S.key)).astype(int)
    return IR


def folds_for(leaves, seed_offset=None):
    keep = set(leaves)
    if seed_offset is None:
        for p, f, tr, te in C.outer_folds(): yield p, f, tr & keep, te & keep
        return
    m = meta[meta.leaf_UID.isin(keep)].reset_index(drop=True); plots = m.plot_UID.unique()
    for rep in range(5):
        perm = {p: i for i, p in enumerate(np.random.default_rng(SEED + seed_offset * 10 + rep).permutation(plots))}
        for f, (a, b) in enumerate(GroupKFold(5).split(m, groups=m.plot_UID.map(perm))):
            yield "grouped_cv", f"s{seed_offset}r{rep}f{f}", set(m.leaf_UID.iloc[a]), set(m.leaf_UID.iloc[b])


ALL = set(meta.leaf_UID)
SENS = {  # id: (description, leaves, IR builder, knots, z mode, cats override, seed offset)
    "S0": ("baseline, fixed penalty", ALL, None, 6, "full", None, None),
    "S1": ("persistence: exclude contradicted onsets", ALL - set(PERS[PERS == "transient"].index), None, 6, "full", None, None),
    "S2": ("onset dated at right end R", ALL, "right", 6, "full", None, None),
    "S3": ("onset dated at midpoint", ALL, "mid", 6, "full", None, None),
    "S4": ("treatment 0FI1 only", set(meta[meta.trt == "0FI1"].leaf_UID), None, 6, "full", None, None),
    "S5": ("R + genotype", ALL, None, 6, "full", ["genotype_name"], None),
    "S6": ("spline 4 knots", ALL, None, 4, "full", None, None),
    "S7": ("spline 10 knots", ALL, None, 10, "full", None, None),
    "S8": ("t0-only RGB (14 features)", ALL, None, 6, "t0", None, None),
    "S9": ("thinning: every second interior image dropped", ALL, "thin", 6, "full", None, None),
    "S10a": ("fold seed +100", ALL, None, 6, "full", None, 100), "S10b": ("fold seed +101", ALL, None, 6, "full", None, 101),
    "S10c": ("fold seed +102", ALL, None, 6, "full", None, 102),
}
_IR = {}


def get_ir(kind):
    if kind not in _IR: _IR[kind] = IR0 if kind is None else (ir_thin() if kind == "thin" else ir_exact("right" if kind == "right" else "mid"))
    return _IR[kind]


def zmat(code, zmode):
    def Z(rows):
        if "R" not in code: return np.zeros((len(rows), 0))  # fix D-D2: D (design only) has no image covariates
        X = RG[rows]; return X[:, T0_IDX] if zmode == "t0" else X
    return Z


def fit_one(IR, code, cats, trL, teL, knots, zmode, lam, So=None):
    tr, te = IR[IR.leaf_UID.isin(trL)].reset_index(drop=True), IR[IR.leaf_UID.isin(teL)].reset_index(drop=True)
    Z = zmat(code, zmode); d = Design(cats, n_knots=knots)
    m = TVModelC("B1_tv", d, lam_cov=lam[0], lam_spl=lam[1]).fit(tr, Z(tr.origin_row.values), tr)
    ll = m.interval_loglik(te, Z(te.origin_row.values), te)
    lls = pd.DataFrame(dict(leaf_UID=te.leaf_UID.values, ll=ll)).groupby("leaf_UID", as_index=False).ll.sum()
    So = S if So is None else So
    so = So[So.leaf_UID.isin(teL)]; oi = so.index.values; som = so[["leaf_UID"]].merge(meta, on="leaf_UID")
    preds = pd.DataFrame({"sample_id": so.sample_id.values, **{f"risk_H{k}": m.risk(so.t0f.values, k, Z(oi), som) for k in (3, 5, 7)}})
    return lls, preds


def sens_jobs():
    J = []
    for sid, (_, leaves, irk, knots, zm, cats, so) in SENS.items():
        for p, f, tr, te in folds_for(leaves, so):
            for code in ("cal", "R"): J.append(("sens", sid, code, p, f))
    return J


FC_CUT = (154, 157, 160)


def fc_split(year):
    m = meta[meta.year == year].reset_index(drop=True)
    a, b = next(GroupShuffleSplit(1, test_size=0.5, random_state=SEED).split(m, groups=m.plot_UID))
    return set(m.leaf_UID.iloc[a]), set(m.leaf_UID.iloc[b])


def fc_jobs():
    return [("fc", f"{y}_{c}", code, "forward", "fixed") for y in (2023, 2024) for c in FC_CUT for code in ("cal", "D", "R", "DR")]


def run_job(j):
    import torch; torch.set_num_threads(1)
    fn = FD / ("__".join(j) + ".pkl")
    if fn.exists(): return
    t0 = time.time(); fam, sid, code, p, f = j
    if fam == "sens":
        _, leaves, irk, knots, zm, cats, so = SENS[sid]
        tr, te = next((a, b) for pp, ff, a, b in folds_for(leaves, so) if pp == p and ff == f)
        if cats is None: cats = []
        lam = LAM["D"] if (sid == "S5" and code == "cal") else LAM[code]  # cal + genotype uses the design-set pair (cal pair would shrink genotype away)
        lls, preds = fit_one(get_ir(irk), code, cats, tr, te, knots, zm, lam)
        extra = dict(n_train=len(tr), n_test=len(te))
    else:
        y, cut = map(int, sid.split("_")); trP, teP = fc_split(y)
        IR = IR0[IR0.year == y]
        IRtr = IR[IR.leaf_UID.isin(trP) & (IR.tb <= cut)]; IRte = IR[IR.leaf_UID.isin(teP) & (IR.ta >= cut)]
        IRc = pd.concat([IRtr, IRte]); trL, teL = set(IRtr.leaf_UID), set(IRte.leaf_UID)
        cats = (["trt", "genotype_name"] if code.startswith("D") else [])
        So = S[(S.t0f >= cut)]
        lls, preds = fit_one(IRc, code, cats, trL, teL, 6, "full", LAM[code], So=So)
        extra = dict(n_train=len(trL), n_test=len(teL), n_train_events=int(IRtr.y.sum()), n_test_events=int(IRte.y.sum()))
    tmp = fn.with_suffix(".tmp"); pickle.dump(dict(job=j, lls=lls, preds=preds, sec=time.time() - t0, **extra), open(tmp, "wb")); os.replace(tmp, fn)


# ---------------------------------------------------------------- analysis helpers
plot_of = S.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID
event_of = S.groupby("leaf_UID").event.any()


def boot_mean(d, leaves, nb=2000, unit="plot"):
    g = plot_of.loc[leaves].values if unit == "plot" else np.asarray(leaves)
    up = np.unique(g); pos = {p: i for i, p in enumerate(up)}; pi = np.array([pos[p] for p in g])
    sums = np.bincount(pi, weights=d, minlength=len(up)); cnt = np.bincount(pi, minlength=len(up))
    rng = np.random.default_rng(SEED); out = np.empty(nb)
    for b in range(nb):
        k = rng.integers(0, len(up), len(up)) if unit == "leaf" else np.searchsorted(up, rng.choice(up, len(up)))
        out[b] = sums[k].sum() / cnt[k].sum()
    return out


def certain(df, k):
    st, lab = df[f"interval_H{k}"], df[f"label_H{k}"]
    return st.isin(["certain_pos", "certain_neg"]) | ((st == "no_event") & (lab == 0))


def load_fits():
    rec = []
    for f in sorted(FD.glob("*.pkl")):
        d = pickle.load(open(f, "rb")); rec.append(d)
    return rec


def analyse():
    res = {}
    # ---------------- D1 event / censoring audit
    o_first = o.groupby("leaf_UID").n_lesion.first()
    ivs = iv0
    d1 = dict(leaves_total_in_raw=int(o.leaf_UID.nunique()), excluded_positive_at_first_image=int((o_first > 0).sum()),
              at_risk_leaves=len(meta), event_leaves=int(ivs.event.sum()), right_censored_leaves=int((~ivs.event).sum()),
              leaves_single_image_no_interval=sorted(ALL - set(IR0.leaf_UID)), intervals=len(IR0),
              onset_window_days=dict(zip(["min", "q25", "median", "q75", "max"], np.round((ivs.R - ivs.L)[ivs.event].quantile([0, .25, .5, .75, 1]).values, 3).tolist())),
              image_gap_days=dict(zip(["median", "p90", "max"], np.round([(IR0.tb - IR0.ta).median(), (IR0.tb - IR0.ta).quantile(.9), (IR0.tb - IR0.ta).max()], 3).tolist())),
              onset_persistence=PERS.value_counts().to_dict(),
              origins_per_leaf=S.groupby("leaf_UID").size().value_counts().sort_index().to_dict(),
              ambiguous_labels={k: int((S[f"interval_H{k}"] == "ambiguous").sum()) for k in (3, 5, 7)},
              first_lesion_count=None)
    json.dump(d1, open(OUT / "D1_event_censoring_audit.json", "w"), indent=1, default=str); res["D1"] = d1

    # ---------------- D2 leakage: code scan of the Stage B/C runners for banned fields in covariate construction
    banned = ["n_pre_lesion_obs", "n_obs_total", "days_until_seq_end", "dt_R", "dt_L", "dt_end", "first_lesion", "label_H", "interval_H", "event"]
    scan = {}
    for p in ["scripts/recovery_v2/run_stageC_models.py", "scripts/recovery_v2/run_stageB_architectures.py", "scripts/recovery_v2/run_stage8_lambda_nested.py"]:
        src = (ROOT / p).read_text(encoding="utf-8")
        zsrc = "\n".join(re.findall(r"def zfun.*?(?=\ndef |\Z)", src, flags=re.S)) + "\n".join(re.findall(r"def cats_for.*?(?=\ndef |\Z)", src, flags=re.S))
        scan[p] = {b: bool(re.search(r"\b" + b, zsrc)) for b in banned}
    json.dump(scan, open(OUT / "D2_code_scan.json", "w"), indent=1); res["D2_scan_any_banned"] = any(any(v.values()) for v in scan.values())
    hd = meta.set_index("leaf_UID").hd; Sx = S.assign(hd=S.leaf_UID.map(hd))
    res["D2_heading_pre_origins"] = dict(complete_case_origins=int(Sx.hd.notna().sum()), before_heading=int((Sx.t0f < Sx.hd).sum()))

    # ---------------- fits: completeness
    recs = load_fits(); got = {tuple(r["job"]) for r in recs}; exp = set(sens_jobs()) | set(fc_jobs())
    res["fits"] = dict(expected=len(exp), present=len(got & exp), missing=len(exp - got), unexpected=len(got - exp))
    assert not (exp - got), f"missing fits: {len(exp - got)}"
    L = pd.concat([r["lls"].assign(fam=r["job"][0], sid=r["job"][1], code=r["job"][2], prot=r["job"][3], fold=r["job"][4]) for r in recs])
    P = pd.concat([r["preds"].assign(fam=r["job"][0], sid=r["job"][1], code=r["job"][2], prot=r["job"][3], fold=r["job"][4]) for r in recs])
    assert np.isfinite(L.ll).all() and np.isfinite(P[["risk_H3", "risk_H5", "risk_H7"]]).all().all()
    # coverage per grouped-CV repeat
    cov = []
    for (sid, code), g in L[(L.fam == "sens") & (L.prot == "grouped_cv")].groupby(["sid", "code"]):
        rep = g.fold.str.extract(r"(r\d)")[0]
        exp_leaves = set(SENS[sid][1]) & set(get_ir(SENS[sid][2]).leaf_UID)
        for rr, h in g.groupby(rep):
            cov.append(dict(sid=sid, code=code, rep=rr, ok=set(h.leaf_UID) == exp_leaves and not h.leaf_UID.duplicated().any()))
    res["coverage_ok"] = bool(pd.DataFrame(cov).ok.all()); assert res["coverage_ok"]
    # S0 vs Stage C fits where the Stage C selected pair equals the fixed pair
    CF = pd.read_csv(C.OUT / "stageC_fits.csv"); CL = pd.read_csv(C.OUT / "stageC_leaf_loglik.csv.gz")
    rep_chk = []
    for code in ("cal", "R"):
        sel = CF[(CF.family == "main") & (CF.model == "B1_tv") & (CF.covset == code) & (CF.lam_cov == LAM[code][0]) & (CF.lam_spl == LAM[code][1])]
        for r in sel.itertuples():
            a = CL[(CL.family == "main") & (CL.model == "B1_tv") & (CL.covset == code) & (CL.protocol == r.protocol) & (CL.fold == r.fold)].set_index("leaf_UID").ll
            b = L[(L.sid == "S0") & (L.code == code) & (L.prot == r.protocol) & (L.fold == r.fold)].set_index("leaf_UID").ll
            rep_chk.append(float((a - b.loc[a.index]).abs().max()))
    res["S0_reproduces_stageC"] = dict(n_fold_matches=len(rep_chk), max_abs_diff=max(rep_chk) if rep_chk else None)

    # ---------------- D6 sensitivity table
    SX = S[["sample_id", "leaf_UID", "plot_UID", "year", "doy"] + [f"label_H{k}" for k in (3, 5, 7)] + [f"interval_H{k}" for k in (3, 5, 7)]]
    rows = []
    for sid in SENS:
        for prot in ("grouped_cv", "loyo_2324", "loyo_2423"):
            g = L[(L.sid == sid) & (L.prot == prot)]
            if g.empty: continue
            lv = g.groupby(["code", "leaf_UID"]).ll.mean().unstack(0).dropna()
            d = (lv["R"] - lv["cal"]).values; bs = boot_mean(d, lv.index)
            pr = P[(P.sid == sid) & (P.prot == prot)]
            pr = pr[(pr.prot != "grouped_cv") | pr.fold.str.contains(r"r0f")].merge(SX, on="sample_id")
            cm = certain(pr, 3); q = pr[cm]
            pa = {c: np.mean([average_precision_score(x.label_H3.astype(int), x.risk_H3) for _, x in q[q.code == c].groupby("fold")]) for c in ("cal", "R")}
            rows.append(dict(sens=sid, description=SENS[sid][0], protocol=prot, n_leaves=len(lv), n_events=int(event_of.loc[lv.index].sum()),
                             ll_cal=lv["cal"].mean(), ll_R=lv["R"].mean(), delta_R_cal=d.mean(), ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5),
                             pr_auc_H3_cal=pa["cal"], pr_auc_H3_R=pa["R"]))
    SE = pd.DataFrame(rows); SE.round(4).to_csv(OUT / "D6_sensitivity.csv", index=False)
    s5 = []
    for prot in ("grouped_cv", "loyo_2324", "loyo_2423"):
        x = L[(L.sid == "S5") & (L.code == "R") & (L.prot == prot)].groupby("leaf_UID").ll.mean(); y0 = L[(L.sid == "S0") & (L.code == "R") & (L.prot == prot)].groupby("leaf_UID").ll.mean()
        ix = x.index.intersection(y0.index); d = (x.loc[ix] - y0.loc[ix]).values; bs = boot_mean(d, ix)
        s5.append(dict(protocol=prot, contrast="R+genotype - R", delta=d.mean(), ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5)))
    pd.DataFrame(s5).round(4).to_csv(OUT / "D6_S5_genotype.csv", index=False)
    w = SE[SE.protocol == "grouped_cv"]; res["D6_robust_within_season"] = bool(((w.ci_lo > 0)).all())
    # S11: origin selection (evaluation only, Stage C predictions, R vs cal, grouped CV r0 + LOYO)
    CP = pd.read_csv(C.OUT / "stageC_predictions.csv.gz")
    CP = CP[(CP.family == "main") & (CP.model == "B1_tv") & CP.covset.isin(["cal", "R"])]
    CP = CP[(CP.protocol != "grouped_cv") | CP.fold.str.startswith("r0")].merge(SX, on="sample_id").merge(S[["sample_id", "origin_index"]], on="sample_id")
    hist = pd.Series(RG[:, C.RN.index("rgb_has_hist")], index=S.sample_id)
    CP["has_hist"] = CP.sample_id.map(hist) > 0.5
    s11 = []
    for nm, sub in (("all", CP), ("first_origin", CP[CP.origin_index == 0]), ("with_history", CP[CP.has_hist])):
        for prot, g in sub.groupby("protocol"):
            q = g[certain(g, 3)]
            r_ = {c: q[q.covset == c] for c in ("cal", "R")}
            def prauc(x): return np.mean([average_precision_score(z.label_H3.astype(int), z.risk_H3) for _, z in x.groupby("fold") if z.label_H3.nunique() == 2])
            def bss(x): y = x.label_H3.astype(int); return 1 - ((x.risk_H3 - y) ** 2).mean() / (y.mean() * (1 - y.mean()))
            s11.append(dict(subset=nm, protocol=prot, n=len(r_["R"]), pr_auc_cal=prauc(r_["cal"]), pr_auc_R=prauc(r_["R"]), bss_cal=bss(r_["cal"]), bss_R=bss(r_["R"])))
    pd.DataFrame(s11).round(4).to_csv(OUT / "D6_S11_origin_selection.csv", index=False)

    # ---------------- D3 forward chaining
    fc = []
    for sid in sorted({j[1] for j in fc_jobs()}):
        y, cut = map(int, sid.split("_"))
        g = L[(L.fam == "fc") & (L.sid == sid)]; lv = g.pivot_table(index="leaf_UID", columns="code", values="ll").dropna()
        pr = P[(P.fam == "fc") & (P.sid == sid)].merge(SX, on="sample_id"); q = pr[certain(pr, 3)]
        meta_r = next(r for r in recs if tuple(r["job"]) == ("fc", sid, "R", "forward", "fixed"))
        row = dict(year=y, cutoff=cut, n_train_leaves=meta_r["n_train"], n_test_leaves=meta_r["n_test"], n_train_events=meta_r["n_train_events"],
                   n_test_events=meta_r["n_test_events"], n_test_origins_certain=int((q.code == "R").sum()), prevalence_H3=q[q.code == "R"].label_H3.mean())
        for c in ("cal", "D", "R", "DR"):
            row[f"ll_{c}"] = lv[c].mean(); x = q[q.code == c]; yy = x.label_H3.astype(int)
            row[f"pr_auc_{c}"] = average_precision_score(yy, x.risk_H3) if yy.nunique() == 2 else np.nan
            row[f"bss_{c}"] = 1 - ((x.risk_H3 - yy) ** 2).mean() / (yy.mean() * (1 - yy.mean())) if 0 < yy.mean() < 1 else np.nan
        for a, b in (("R", "cal"), ("DR", "D")):
            d = (lv[a] - lv[b]).values; bs = boot_mean(d, lv.index)
            row[f"d_{a}_{b}"] = d.mean(); row[f"d_{a}_{b}_lo"] = np.percentile(bs, 2.5); row[f"d_{a}_{b}_hi"] = np.percentile(bs, 97.5)
        fc.append(row)
    pd.DataFrame(fc).round(4).to_csv(OUT / "D3_forward_chaining.csv", index=False)

    # ---------------- D4 bootstrap unit (Stage C primary contrasts)
    CC = pd.read_csv(C.OUT / "stageC_comparisons.csv"); prim = CC[CC.family == "primary"]
    s8 = pd.read_csv(ROOT / "runs/recovery_v2/stage8/stage8_leaf_loglik.csv.gz"); s8 = s8[(s8.fit == "tuned")]
    CLg = CL[CL.protocol == "grouped_cv"]
    def fold_vals(key):
        p = key.split("|")
        if p[0] == "stage8":
            x = s8[(s8.model == p[1]) & (s8.covset == p[2]) & (s8.protocol == "grouped_cv")]
        else:
            x = CLg[(CLg.family == p[0]) & (CLg.model == p[1]) & (CLg.covset == p[2]) & (CLg.timescale == p[3])]
        return x.set_index(["fold", "leaf_UID"]).ll
    d4 = []
    for r in prim.itertuples():
        a, b = fold_vals(r.A_key), fold_vals(r.B_key); j = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna()
        fd = (j.a - j.b).groupby(level=0).mean(); ntest = j.groupby(level=0).size().mean(); ntrain = 460 - ntest
        k = len(fd); se = np.sqrt(fd.var(ddof=1) * (1 / k + ntest / ntrain)); tq = stats.t.ppf(0.975, k - 1)
        leafd = (j.a - j.b).groupby(level=1).mean(); bl = boot_mean(leafd.values, leafd.index, unit="leaf")
        tstat = fd.mean() / se; pnb = 2 * stats.t.sf(abs(tstat), k - 1)
        d4.append(dict(contrast=r.contrast, delta=r.delta, plot_ci_lo=r.ci_lo, plot_ci_hi=r.ci_hi, leaf_ci_lo=np.percentile(bl, 2.5), leaf_ci_hi=np.percentile(bl, 97.5),
                       nb_mean=fd.mean(), nb_ci_lo=fd.mean() - tq * se, nb_ci_hi=fd.mean() + tq * se, nb_p=pnb, n_folds=k,
                       plot_excl0=bool(r.ci_lo > 0 or r.ci_hi < 0), nb_excl0=bool(fd.mean() - tq * se > 0 or fd.mean() + tq * se < 0)))
    D4 = pd.DataFrame(d4); D4["nb_p_holm"] = holm(D4.nb_p.tolist()); D4["unit_robust"] = D4.plot_excl0 == D4.nb_excl0
    D4.round(5).to_csv(OUT / "D4_bootstrap_unit.csv", index=False)

    # ---------------- D5 calibration / reliability (Stage C predictions, main B1 cal / R / DR)
    CP2 = pd.read_csv(C.OUT / "stageC_predictions.csv.gz")
    CP2 = CP2[(CP2.family == "main") & (CP2.model == "B1_tv") & CP2.covset.isin(["cal", "R", "DR"])]
    CP2 = CP2[(CP2.protocol != "grouped_cv") | CP2.fold.str.startswith("r0")].merge(SX, on="sample_id")
    rel = []
    for (cs, prot), g in CP2.groupby(["covset", "protocol"]):
        for k in (3, 5, 7):
            q = g[certain(g, k)]; y = q[f"label_H{k}"].astype(int).values; p = q[f"risk_H{k}"].values
            bins = pd.qcut(p, 10, labels=False, duplicates="drop")
            for b_ in np.unique(bins):
                m_ = bins == b_; rel.append(dict(covset=cs, protocol=prot, horizon=k, bin=int(b_), n=int(m_.sum()), mean_pred=p[m_].mean(), obs_rate=y[m_].mean()))
    REL = pd.DataFrame(rel); REL.round(4).to_csv(OUT / "D5_reliability_bins.csv", index=False)
    BM = pd.read_csv(C.OUT / "stageC_binary_metrics.csv"); bm = BM[(BM.family == "main") & (BM.model == "B1_tv") & BM.covset.isin(["cal", "R", "DR"])]
    rk = bm.pivot_table(index=["protocol", "horizon"], columns="covset", values=["roc_auc", "within_day_auc", "bss", "cal_intercept", "cal_slope", "ece"])
    dec = pd.DataFrame({"d_roc_auc_R_cal": rk["roc_auc"]["R"] - rk["roc_auc"]["cal"], "d_within_day_auc_R_cal": rk["within_day_auc"]["R"] - rk["within_day_auc"]["cal"],
                        "d_bss_R_cal": rk["bss"]["R"] - rk["bss"]["cal"], "ece_cal": rk["ece"]["cal"], "ece_R": rk["ece"]["R"],
                        "slope_cal": rk["cal_slope"]["cal"], "slope_R": rk["cal_slope"]["R"], "int_cal": rk["cal_intercept"]["cal"], "int_R": rk["cal_intercept"]["R"]})
    dec.round(4).to_csv(OUT / "D5_ranking_vs_probability.csv")

    # ---------------- figures
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    COL = {"cal": "#257de0", "R": "#f47230", "DR": "#00b894"}; MK = {"cal": "o", "R": "s", "DR": "^"}
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6})
    fig, axs = plt.subplots(1, 3, figsize=(10, 3.4), sharey=True)
    for ax, prot, ttl in zip(axs, ("grouped_cv", "loyo_2324", "loyo_2423"), ("Within season (grouped CV)", "2023 → 2024", "2024 → 2023")):
        ax.plot([0, 1], [0, 1], color="#9c9c9c", lw=1, ls="--")
        for cs in ("cal", "R", "DR"):
            g = REL[(REL.covset == cs) & (REL.protocol == prot) & (REL.horizon == 3)]
            ax.plot(g.mean_pred, g.obs_rate, color=COL[cs], marker=MK[cs], ms=5, lw=2, label={"cal": "Calendar", "R": "Calendar + RGB", "DR": "Calendar + RGB + design"}[cs])
        ax.set_title(ttl); ax.set_xlabel("Mean predicted 3-day risk"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    axs[0].set_ylabel("Observed rate (certain labels)"); axs[0].legend(frameon=False, loc="upper left")
    fig.tight_layout(); fig.savefig(OUT / "fig_D5_reliability_H3.png", dpi=200); plt.close(fig)
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    pp = prim.iloc[::-1].reset_index(drop=True)
    for i, r in pp.iterrows():
        sig = r.p_holm < 0.05
        ax.plot([r.ci_lo, r.ci_hi], [i, i], color="#257de0" if sig else "#9c9c9c", lw=2)
        ax.plot(r.delta, i, marker="s" if sig else "o", color="#257de0" if sig else "#9c9c9c", ms=6)
    ax.axvline(0, color="#555555", lw=1); ax.axvspan(-0.03, 0.03, color="#f0f0f0", zorder=0)
    ax.set_yticks(range(len(pp))); ax.set_yticklabels(pp.contrast); ax.set_xlabel("Δ held-out log-likelihood per leaf (nats), 95% plot-bootstrap CI")
    ax.set_title("Stage C primary contrasts (blue squares: Holm p < 0.05; band: ±0.03 equivalence)", fontsize=8)
    fig.tight_layout(); fig.savefig(OUT / "fig_D_primary_forest.png", dpi=200); plt.close(fig)
    json.dump(res, open(OUT / "stageD_summary.json", "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--fit", action="store_true"); ap.add_argument("--analyse", action="store_true"); ap.add_argument("--jobs", type=int, default=20)
    a = ap.parse_args()
    if a.fit:
        J = sens_jobs() + fc_jobs(); t0 = time.time(); print("jobs", len(J), flush=True)
        code_sha = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:16] for p in ["scripts/recovery_v2/run_stageD.py", "src/recovery_v2/survival_c.py"]}
        Parallel(n_jobs=a.jobs, verbose=2, batch_size=1)(delayed(run_job)(j) for j in J)
        json.dump(dict(n_jobs=len(J), seconds=time.time() - t0, lam_fixed=LAM, code_sha256=code_sha, sens={k: v[0] for k, v in SENS.items()}), open(OUT / "stageD_meta.json", "w"), indent=1)
    if a.analyse: analyse()
