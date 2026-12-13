"""recovery_v2 Stage C verification gate (doc 11 Part A, A8). Read-only on task outputs; writes runs/recovery_v2/stageC/verification/.

  --phase tasks     completeness and integrity of the 1,269 task pickles + reconciliation with the assembled tables
  --phase analysis  independent recomputation of every primary and secondary log-lik contrast from the task pickles,
                    compared with stageC_comparisons.csv (separate code path: pandas pivot + numpy bootstrap written here)
Exit 1 on any failure.
"""
from pathlib import Path
import sys, json, pickle, argparse, re
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
OUT = ROOT / "runs/recovery_v2/stageC"; V = OUT / "verification"; V.mkdir(exist_ok=True)
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
fails = []


def need(ok, msg):
    print(("ok   " if ok else "FAIL ") + msg)
    if not ok: fails.append(msg)


def phase_tasks():
    import run_stageC_models as R  # loads the same data / job list / fold maps as the run
    jobs = R.all_jobs(); names = {R.task_name(j): j for j in jobs}
    files = {f.stem: f for f in (OUT / "tasks").glob("*.pkl")}
    need(len(jobs) == 1269 and len(names) == 1269, f"expected job list 1269 unique ({len(names)})")
    need(not (set(names) - set(files)), f"missing tasks: {len(set(names) - set(files))}")
    need(not (set(files) - set(names)), f"unexpected task files: {len(set(files) - set(names))}")
    need(not list((OUT / "tasks").glob("*.tmp")), "no partial (.tmp) task files")
    rows, bad, cov = [], [], []
    leaves_with_iv = set(R.IR0.leaf_UID)
    for nm, j in names.items():
        if nm not in files: continue
        try: d = pickle.load(open(files[nm], "rb"))
        except Exception as e: bad.append((nm, f"unreadable {e}")); continue
        r, sc, lls, pr = d["row"], np.asarray(d["inner_scores"]), d["lls"], d["preds"]
        fam, kind, code, ts, prot, fold = j
        trL, teL = R.FOLDS["hd_cc" if fam == "hd_cc" else "full"][(prot, fold)]
        exp_ll = len(teL & leaves_with_iv); exp_or = int(S.leaf_UID.isin(teL).sum())
        ok_pairs = list(map(tuple, d["pairs"])) == R.PAIRS and len(sc) == 54 and np.isfinite(sc).all()
        cand = [i for i in range(54) if sc[i] >= sc.max() - 1e-9]; bi = max(cand, key=lambda i: R.PAIRS[i])
        checks = dict(
            keys=(r["family"], r["model"], r["covset"], r["timescale"], r["protocol"], r["fold"]) == j,
            grid=ok_pairs, argmax=(r["lam_cov"], r["lam_spl"]) == R.PAIRS[bi],
            ll_finite=bool(np.isfinite(lls.ll).all()), ll_leaves=len(lls) == exp_ll and set(lls.leaf_UID) <= teL,
            preds_n=len(pr) == exp_or and pr.sample_id.is_unique,
            preds_ok=bool(np.isfinite(pr[["risk_H3", "risk_H5", "risk_H7"]]).all().all() and pr.risk_H3.between(0, 1).all() and pr.risk_H7.between(0, 1).all()
                          and (pr.risk_H3 <= pr.risk_H5 + 1e-12).all() and (pr.risk_H5 <= pr.risk_H7 + 1e-12).all()),
            mean_ll=abs(r["test_ll_per_leaf"] - lls.ll.mean()) < 1e-12)
        for k, v in checks.items():
            if not v: bad.append((nm, k))
        rows.append(dict(task=nm, **checks, lam_cov=r["lam_cov"], lam_spl=r["lam_spl"], sec=r["sec"]))
        if prot == "grouped_cv": cov.append(dict(family=fam, model=kind, covset=code, timescale=ts, rep=fold[:2], leaves=set(lls.leaf_UID)))
    pd.DataFrame(rows).to_csv(V / "task_check.csv", index=False)
    need(not bad, f"per-task checks: {len(bad)} failures {bad[:5]}")
    C = pd.DataFrame(cov); covrows = []
    for k, g in C.groupby(["family", "model", "covset", "timescale", "rep"]):
        u = set().union(*g.leaves); dup = sum(len(x) for x in g.leaves) - len(u)
        exp = leaves_with_iv if k[0] != "hd_cc" else leaves_with_iv & set(R.meta[R.meta.hd_complete].leaf_UID)
        covrows.append(dict(zip(["family", "model", "covset", "timescale", "rep"], k), n_folds=len(g), n_leaves=len(u), expected=len(exp), duplicates=dup, ok=(u == exp and dup == 0 and len(g) == 5)))
    CV = pd.DataFrame(covrows); CV.to_csv(V / "coverage_check.csv", index=False)
    need(CV.ok.all(), f"grouped-CV coverage per repeat: {int((~CV.ok).sum())} failures of {len(CV)} (full cohort expects 460 leaves)")
    # reconciliation with assembled tables
    F = pd.read_csv(OUT / "stageC_fits.csv"); L = pd.read_csv(OUT / "stageC_leaf_loglik.csv.gz"); P = pd.read_csv(OUT / "stageC_predictions.csv.gz")
    key = ["family", "model", "covset", "timescale", "protocol", "fold"]
    need(len(F) == 1269 and not F.duplicated(key).any(), f"fits table rows {len(F)}, no duplicates")
    exp_L = sum(len(pickle.load(open(files[n], "rb"))["lls"]) for n in names if n in files)
    need(len(L) == exp_L and not L.duplicated(key + ["leaf_UID"]).any(), f"leaf-loglik rows {len(L)} = {exp_L}")
    need(not P.duplicated(key + ["sample_id"]).any(), f"prediction rows {len(P)}, no duplicates")
    tl = L.groupby(key).ll.mean().rename("m").reset_index().merge(F[key + ["test_ll_per_leaf"]], on=key)
    need(np.allclose(tl.m, tl.test_ll_per_leaf, atol=1e-12), "fits table mean = leaf table mean for every task")
    json.dump(dict(n_tasks=len(files), failures=fails, boundary_cov=int(F.boundary_cov.sum()), boundary_spl=int(F.boundary_spl.sum()),
                   leaf_rows=len(L), pred_rows=len(P), total_task_hours=round(F.sec.sum() / 3600, 2)), open(V / "verify_tasks.json", "w"), indent=1)


def phase_analysis():
    files = sorted((OUT / "tasks").glob("*.pkl")); recs = []
    for f in files:
        d = pickle.load(open(f, "rb")); r = d["row"]
        recs.append(d["lls"].assign(fam=r["family"], mod=r["model"], cs=r["covset"], ts=r["timescale"], prot=r["protocol"]))
    L = pd.concat(recs)
    W = L.groupby(["fam", "mod", "cs", "ts", "prot", "leaf_UID"]).ll.mean()  # grouped CV: mean over repeats; LOYO: single fit
    s8 = pd.read_csv(ROOT / "runs/recovery_v2/stage8/stage8_leaf_loglik.csv.gz"); s8 = s8[s8.fit == "tuned"]
    W8 = s8.groupby(["model", "covset", "protocol", "leaf_UID"]).ll.mean()
    plot = S.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID
    C = pd.read_csv(OUT / "stageC_comparisons.csv"); out = []
    for _, c in C.iterrows():
        a = W8.loc[tuple(c.A_key.split("|")[1:]) + (c.protocol,)] if c.A_key.startswith("stage8") else W.loc[tuple(c.A_key.split("|")) + (c.protocol,)]
        b = W8.loc[tuple(c.B_key.split("|")[1:]) + (c.protocol,)] if c.B_key.startswith("stage8") else W.loc[tuple(c.B_key.split("|")) + (c.protocol,)]
        idx = a.index.intersection(b.index); dd = (a.loc[idx] - b.loc[idx])
        g = pd.DataFrame(dict(d=dd.values, p=plot.loc[idx].values)).groupby("p").d.agg(["sum", "count"])
        up = np.array(sorted(g.index)); sums, cnt = g.loc[up, "sum"].values, g.loc[up, "count"].values
        rng = np.random.default_rng(20261211); bs = np.empty(int(c.B_boot))
        for i in range(len(bs)):
            k = np.searchsorted(up, rng.choice(up, len(up))); bs[i] = sums[k].sum() / cnt[k].sum()
        p = max(1 / len(bs), min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean())))
        out.append(dict(family=c.family, protocol=c.protocol, contrast=c.contrast, n=len(idx), delta=dd.mean(), ci_lo=np.percentile(bs, 2.5), ci_hi=np.percentile(bs, 97.5), p=p,
                        d_delta=abs(dd.mean() - c.delta), d_lo=abs(np.percentile(bs, 2.5) - c.ci_lo), d_hi=abs(np.percentile(bs, 97.5) - c.ci_hi), d_p=abs(p - c.p_value), d_n=len(idx) - c.n_leaves))
    O = pd.DataFrame(out)
    from src.recovery.r1 import holm
    for fam, g in O.groupby(["family", "protocol"]): O.loc[g.index, "p_holm"] = holm(g.p.tolist())
    O["d_holm"] = (O.p_holm - C.p_holm.values).abs()
    O.to_csv(V / "independent_recompute.csv", index=False)
    mx = {k: float(O[k].abs().max()) for k in ("d_delta", "d_lo", "d_hi", "d_p", "d_holm", "d_n")}
    need(all(v <= 1e-9 for v in mx.values()), f"independent recompute of {len(O)} contrasts: max deviations {mx}")
    json.dump(dict(n_contrasts=len(O), max_dev=mx, failures=fails), open(V / "verify_analysis.json", "w"), indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--phase", choices=["tasks", "analysis"], required=True); a = ap.parse_args()
    sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
    phase_tasks() if a.phase == "tasks" else phase_analysis()
    print("FAILED" if fails else "PASSED", len(fails)); sys.exit(1 if fails else 0)
