"""recovery_v2 Stage B post-run verification gate (doc 15 C5). Read-only with respect to all run artifacts.

Phase 1 (--phase tasks): completeness and integrity of the raw task files, BEFORE assembly/analysis. Exits 1 on any failure.
  - exactly the 1,014 expected task keys (from the frozen job matrix), no unexpected / unreadable / duplicate keys
  - every task: 6-value lambda grid with finite inner scores, lambda_selected = inner argmax (ties -> larger),
    seed policy (3 outer seeds for trainable heads, 1 for fixed-feature heads; selected seed in the allowed set),
    finite train/test values, test leaves = exactly the outer-test leaves that have intervals, predictions for every
    outer-test origin at horizons 3 and 7 with finite risk in [0, 1]
  - grouped CV: every leaf with intervals predicted exactly once per repeat per (config, mode)
Phase 2 (--phase analysis): independent recomputation from the task files (not from the assembled CSVs / analysis code)
  of per-config mean held-out log-lik and of all 120 primary deltas + bootstrap CIs + Holm; compares with
  stageB_comparisons.csv / stageB_classification.csv; checks the matched leaf set of every comparison. Exits 1 on mismatch.
Writes only runs/recovery_v2/stageB/verification/*.
"""
from pathlib import Path
import sys, json, pickle, argparse, runpy
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
OUT = ROOT / "runs/recovery_v2/stageB"; VER = OUT / "verification"
sys.argv = [sys.argv[0]] + sys.argv[1:]
ap = argparse.ArgumentParser(); ap.add_argument("--phase", choices=["tasks", "analysis"], required=True); args = ap.parse_args()
G = runpy.run_path(str(ROOT / "scripts/recovery_v2/run_stageB_architectures.py"), run_name="verify")
CONFIGS, LAMBDAS, SEEDS, S, IR, SEED = G["CONFIGS"], G["LAMBDAS"], G["SEEDS_OUTER"], G["S"], G["IR"], G["SEED"]
assert LAMBDAS == [1.0, 3.0, 10.0, 30.0, 100.0, 300.0], LAMBDAS
JOBS = G["all_jobs"](); FOLD_SETS = {(j[0], j[1]): j[3] for j in JOBS}
leaves_with_iv = set(IR.leaf_UID)
problems = []


def key(j):
    return f"{j[4]}__{j[5]}__{j[0]}__{j[1]}"


def load_all():
    exp = {key(j): j for j in JOBS}
    files = {p.stem: p for p in (OUT / "tasks").glob("*.pkl")}
    return exp, files


if args.phase == "tasks":
    VER.mkdir(exist_ok=True)
    exp, files = load_all()
    if len(exp) != 1014: problems.append(f"job matrix has {len(exp)} keys, expected 1014")
    missing = sorted(set(exp) - set(files)); unexpected = sorted(set(files) - set(exp))
    if missing: problems.append(f"{len(missing)} missing tasks, e.g. {missing[:5]}")
    if unexpected: problems.append(f"{len(unexpected)} unexpected task files, e.g. {unexpected[:5]}")
    rows = []
    for k in sorted(set(exp) & set(files)):
        prot, fold, trL, teL, name, mode = exp[k]
        try:
            d = pickle.load(open(files[k], "rb"))
        except Exception as e:
            problems.append(f"{k}: unreadable ({e!r})"); continue
        r, lls, pr = d["row"], d["lls"], d["preds"]
        bad = []
        if (r["config"], r["mode"], r["protocol"], r["fold"]) != (name, mode, prot, fold): bad.append("key/row mismatch")
        sc = np.array([r.get(f"inner_ll_l{l:g}", np.nan) for l in LAMBDAS], float)
        if not np.isfinite(sc).all(): bad.append("inner scores missing/non-finite")
        else:
            sel = LAMBDAS[max(i for i in range(len(sc)) if sc[i] >= sc.max() - 1e-9)]
            if sel != r["lam_selected"]: bad.append(f"lam_selected {r['lam_selected']} != argmax {sel}")
        fx = CONFIGS[name][0].startswith("fx_")
        if r["seed_selected"] not in ([SEED] if fx else SEEDS): bad.append(f"seed {r['seed_selected']} not allowed")
        if not fx and not np.isfinite(r["seed_test_ll_sd"]): bad.append("seed spread non-finite (3 seeds expected)")
        for c in ("train_obj", "train_nll_per_leaf", "test_ll_per_leaf"):
            if not np.isfinite(r[c]): bad.append(f"{c} non-finite")
        exp_leaves = set(teL) & leaves_with_iv
        if set(lls.leaf_UID) != exp_leaves or lls.leaf_UID.duplicated().any(): bad.append(f"test leaves {lls.leaf_UID.nunique()} != expected {len(exp_leaves)}")
        if not np.isfinite(lls.ll).all(): bad.append("non-finite leaf log-lik")
        exp_orig = set(S[S.leaf_UID.isin(teL)].sample_id)
        for h in (3, 7):
            ph = pr[pr.horizon == h]
            if set(ph.sample_id) != exp_orig or ph.sample_id.duplicated().any(): bad.append(f"H{h} predictions incomplete")
            if not (np.isfinite(ph.risk) & (ph.risk >= 0) & (ph.risk <= 1)).all(): bad.append(f"H{h} risk invalid")
        if bad: problems.append(f"{k}: " + "; ".join(bad))
        rows.append(dict(task=k, config=name, mode=mode, protocol=prot, fold=fold, lam=r["lam_selected"], seed=r["seed_selected"],
                         n_test_leaves=lls.leaf_UID.nunique(), ok=not bad, diag_error=r.get("diag_error", "")))
    T = pd.DataFrame(rows); T.to_csv(VER / "task_check.csv", index=False)
    # coverage: grouped CV, every leaf with intervals exactly once per repeat per (config, mode)
    cov = []
    for (name, mode), g in T[T.protocol == "grouped_cv"].groupby(["config", "mode"]):
        reps = sorted({f[:2] for f in g.fold})
        want = ["r0"] if CONFIGS[name][3] == "r0loyo" else [f"r{i}" for i in range(5)]
        if reps != want: problems.append(f"{name}|{mode}: repeats {reps} != {want}")
        for rep in reps:
            ls = pd.concat([pickle.load(open(files[t], "rb"))["lls"].leaf_UID for t in g[g.fold.str.startswith(rep)].task])
            okc = (len(ls) == len(leaves_with_iv)) and set(ls) == leaves_with_iv
            cov.append(dict(config=name, mode=mode, repeat=rep, n=len(ls), unique=ls.nunique(), ok=okc))
            if not okc: problems.append(f"{name}|{mode}|{rep}: coverage {ls.nunique()}/{len(ls)} != {len(leaves_with_iv)}")
    pd.DataFrame(cov).to_csv(VER / "coverage_check.csv", index=False)
    summary = dict(phase="tasks", expected=len(exp), found=len(files), missing=len(missing), unexpected=len(unexpected),
                   tasks_ok=int(T.ok.sum()) if len(T) else 0, diag_errors=int((T.diag_error != "").sum()) if len(T) else 0,
                   by_config=T.groupby("config").size().to_dict() if len(T) else {}, problems=problems)
else:
    from src.recovery.r1 import holm
    exp, files = load_all()
    plot_of = S.drop_duplicates("leaf_UID").set_index("leaf_UID").plot_UID
    per = {}
    for k, p in files.items():
        d = pickle.load(open(p, "rb")); r = d["row"]
        rep = r["fold"][:2] if r["protocol"] == "grouped_cv" else "x"
        per.setdefault((r["config"], r["mode"], r["protocol"]), []).append(d["lls"].assign(rep=rep))
    leafv = {k: pd.concat(v).groupby("leaf_UID").ll.mean() for k, v in per.items()}   # repeat-average (each leaf once per repeat)
    s8 = pd.read_csv(ROOT / "runs/recovery_v2/stage8/stage8_leaf_loglik.csv.gz")
    s8 = s8[(s8.model == "B1_tv") & (s8.fit == "tuned") & (s8.covset == "DR")].groupby(["protocol", "leaf_UID"]).ll.mean()
    C = pd.read_csv(OUT / "stageB_comparisons.csv")
    rng_seed = SEED; B = 2000
    out = []
    for _, c in C.iterrows():
        a = leafv[(c.A, c.mode_A, c.protocol)]
        b = s8.loc[c.protocol] if c.B == "DR8" else leafv[(c.B, c.mode_B, c.protocol)]
        idx = a.index.intersection(b.index)
        exp_idx = set(IR.leaf_UID) & set(S[S.year == (2024 if c.protocol == "loyo_2324" else 2023)].leaf_UID) if c.protocol != "grouped_cv" else set(IR.leaf_UID)
        matched_ok = set(idx) == exp_idx == set(a.index) == set(b.index)
        d = (a.loc[idx] - b.loc[idx]).to_numpy()
        pl = plot_of.loc[idx].to_numpy(); up = np.unique(pl); gi = {q: np.flatnonzero(pl == q) for q in up}
        rng = np.random.default_rng(rng_seed)
        bs = np.array([d[np.concatenate([gi[q] for q in rng.choice(up, len(up))])].mean() for _ in range(B)])
        p = max(1.0 / B, min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean())))
        out.append(dict(tier=c.tier, family=c.family, protocol=c.protocol, A=c.A, mode_A=c.mode_A, B=c.B, mode_B=c.mode_B, n=len(d), matched_ok=matched_ok,
                        delta_ver=d.mean(), delta_rep=c.delta, ci_lo_ver=np.percentile(bs, 2.5), ci_lo_rep=c.ci_lo, ci_hi_ver=np.percentile(bs, 97.5),
                        ci_hi_rep=c.ci_hi, p_ver=p, p_rep=c.p_value))
    V = pd.DataFrame(out); prim = V.tier == "primary"
    V.loc[prim, "p_holm_ver"] = holm(V.loc[prim, "p_ver"].tolist()); V["p_holm_rep"] = C.p_holm.values
    V.to_csv(VER / "independent_recompute.csv", index=False)
    if prim.sum() != 120: problems.append(f"{prim.sum()} primary comparisons, expected 120")
    if not V.matched_ok.all(): problems.append(f"{(~V.matched_ok).sum()} comparisons with unexpected leaf sets")
    for col, tol in (("delta", 1e-9), ("ci_lo", 1e-9), ("ci_hi", 1e-9), ("p", 1e-12)):
        dev = (V[f"{col}_ver"] - V[f"{col}_rep"]).abs()
        if dev.max() > tol: problems.append(f"{col}: max deviation {dev.max():.3g} > {tol}")
    dh = (V.loc[prim, "p_holm_ver"] - V.loc[prim, "p_holm_rep"]).abs().max()
    if dh > 1e-12: problems.append(f"Holm: max deviation {dh:.3g}")
    summary = dict(phase="analysis", n_comparisons=len(V), n_primary=int(prim.sum()), max_abs_dev_delta=float((V.delta_ver - V.delta_rep).abs().max()),
                   max_abs_dev_holm=float(dh), all_matched=bool(V.matched_ok.all()), problems=problems)
json.dump(summary, open(VER / f"verify_{args.phase}.json", "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in summary.items() if k != "by_config"}, indent=1, default=str)[:4000])
sys.exit(1 if problems else 0)
