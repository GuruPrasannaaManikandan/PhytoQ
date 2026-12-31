"""recovery_v2 Stage H (POST HOC, doc 35): robustness of the Stage B quantum benchmark, in response to pre-submission review.

Within-season protocol only (grouped CV, 5 repeats x 5 plot-grouped folds, the Stage B fold map). Nothing in
runs/recovery_v2/stageB is read for model outputs except the stored per-fold penalty and seed, and nothing there is written.

Parts (task kinds)
  refit  : the Stage B outer fit refitted at its stored penalty and stored best seed, for the 7 four-input circuits and the
           lin / trig / tanh / mlp heads, in both modes. Must reproduce the stored test log-likelihood (checked); stores the
           per-INTERVAL log-likelihood that Stage B did not keep, so that the two-way plot x date bootstrap can be applied.
           For q1 it also evaluates the same fitted model with finite-shot readout, S in {100, 1000, 10000}, 10 draws each.
  noise  : q1 trained and tested under local depolarizing noise, (p1, p2) in {(0.001, 0.01), (0.005, 0.05)}, at the
           stored q1 penalty of the fold (not reselected), 3 seeds, lowest training objective kept.
  full   : new heads with the complete Stage B protocol (nested penalty selection on the Stage B grid, 3 outer seeds):
           q1_L4 (four layers), q1_n6 (six qubits, six components) with lin6 / trig6 matched controls, and lin_fs1
           (linear head with its input scale fixed at 1, removing the penalty asymmetry that favours the linear head).
Outputs: runs/recovery_v2/stageH/tasks/<kind>__<config>__<mode>__<fold>.pkl, assembled by --assemble.
"""
from pathlib import Path
import sys, os, time, pickle, argparse, json
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from joblib import Parallel, delayed
from sklearn.model_selection import GroupKFold

sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
os.environ["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(ROOT / "scripts/recovery_v2"), os.environ.get("PYTHONPATH", "")])  # for joblib workers
import run_stageB_architectures as B                                           # data, folds, configs (read only)
OUT = ROOT / "runs/recovery_v2/stageH"; TD = OUT / "tasks"; TD.mkdir(parents=True, exist_ok=True)
SEED = B.SEED
REFIT = ["q1", "q2_L1", "q3_noreup", "q4_none", "q4_chain", "q_zz", "q_frozen", "lin", "trig", "tanh", "mlp"]
SHOTS = [100, 1000, 10000]; N_DRAWS = 10
NOISE = {"lo": (0.001, 0.01), "hi": (0.005, 0.05)}
FULL = {"q1_L4": ("q", {"L": 4}, 4), "q1_n6": ("q", {"n": 6}, 6), "lin6": ("lin", {}, 6), "trig6": ("trig", {}, 6),
        "lin_fs1": ("lin", {"fixed_scale": 1.0}, 4)}
MODES = ("add", "replace")
LAMBDAS_EXT = [1000.0, 3000.0, 10000.0]


def grouped_folds():
    return [(f, a, b) for (p, f, a, b) in B.folds() if p == "grouped_cv"]


def _model(hk, spec, mode, k, lam, seed):
    from src.recovery_v2.quantum_surv_b import HeadSurv
    from src.recovery_v2.survival import Design
    return HeadSurv("B1_tv", Design(["year", "trt", "genotype_name"]), hk, spec, mode=mode, k=k, l2=lam, seed=seed)


def _ivl(te, ll):
    return pd.DataFrame(dict(leaf_UID=te.leaf_UID.values, ta=te.ta.values, origin_row=te.origin_row.values, y=te.y.values, ll=ll))


def run(kind, name, mode, fold, trL, teL):
    import torch; torch.set_num_threads(1); torch.set_default_dtype(torch.float64)
    from src.recovery_v2 import quantum_noise_h; quantum_noise_h.install()
    fn = TD / f"{kind}__{name}__{mode}__{fold}.pkl"
    if fn.exists():
        return str(fn)
    t0 = time.time(); tr, te = B._split(trL, teL); Ztr, Zte = B.RG[tr.origin_row.values], B.RG[te.origin_row.values]
    nte = te.leaf_UID.nunique(); out = dict(kind=kind, config=name, mode=mode, fold=fold)
    if kind in ("refit", "noise"):
        src = name if kind == "refit" else "q1"
        st = pickle.load(open(B.TASKS_DIR / f"{src}__{mode}__grouped_cv__{fold}.pkl", "rb"))["row"]
        hk, spec, k, _, _ = B.CONFIGS[src]; lam = st["lam_selected"]
        if kind == "refit":
            m = _model(hk, spec, mode, k, lam, st["seed_selected"]).fit(tr, Ztr, tr)
            ll = m.interval_loglik(te, Zte, te); tl = float(ll.sum() / nte)
            out.update(lam=lam, seed=st["seed_selected"], test_ll_per_leaf=tl, stored_test_ll_per_leaf=st["test_ll_per_leaf"],
                       abs_diff_vs_stored=abs(tl - st["test_ll_per_leaf"]), ivl=_ivl(te, ll))
            if name == "q1":
                shots = []
                for S_ in SHOTS:
                    for d in range(N_DRAWS):
                        m.head.spec = dict(spec, shots=S_, shot_seed=SEED + 7919 * d + S_)
                        lls = m.interval_loglik(te, Zte, te)
                        shots.append(pd.DataFrame(dict(leaf_UID=te.leaf_UID.values, ll=lls)).groupby("leaf_UID", as_index=False).ll.sum().assign(shots=S_, draw=d))
                m.head.spec = dict(spec); out["shots"] = pd.concat(shots)
        else:
            fits = []
            for sd in B.SEEDS_OUTER:
                m = _model(hk, dict(spec, noise=NOISE[name]), mode, k, lam, sd).fit(tr, Ztr, tr)
                fits.append((float(m.train_obj), sd, m.interval_loglik(te, Zte, te)))
            fits.sort(key=lambda f: f[0]); obj, sd, ll = fits[0]
            out.update(lam=lam, seed=sd, train_obj=obj, test_ll_per_leaf=float(ll.sum() / nte), p1=NOISE[name][0], p2=NOISE[name][1], ivl=_ivl(te, ll))
    else:
        hk, spec, k = FULL[name]
        trm = B.meta[B.meta.leaf_UID.isin(trL)].reset_index(drop=True); plots = trm.plot_UID.unique()
        perm = {p: i for i, p in enumerate(np.random.default_rng(SEED + 1000).permutation(plots))}
        inner = list(GroupKFold(5).split(trm, groups=trm.plot_UID.map(perm))); scores = []
        LAMS = list(spec["lam_grid"]) if spec.get("lam_grid") else B.LAMBDAS + (LAMBDAS_EXT if spec.get("lam_ext") else [])   # Stage I addenda A1/A2 (doc 38)
        spec = {kk: vv for kk, vv in spec.items() if kk not in ("lam_ext", "lam_grid")}
        for lam in LAMS:
            tot, n = 0.0, 0
            for a, b in inner:
                tri, tei = B._split(set(trm.leaf_UID.iloc[a]), set(trm.leaf_UID.iloc[b]))
                mm = _model(hk, spec, mode, k, lam, SEED).fit(tri, B.RG[tri.origin_row.values], tri)
                tot += mm.interval_loglik(tei, B.RG[tei.origin_row.values], tei).sum(); n += tei.leaf_UID.nunique()
            scores.append(tot / n)
        sc = np.array(scores); lam = LAMS[max(i for i in range(len(LAMS)) if sc[i] >= sc.max() - 1e-9)]
        fits = []
        for sd in B.SEEDS_OUTER:
            m = _model(hk, spec, mode, k, lam, sd).fit(tr, Ztr, tr)
            fits.append((float(m.train_obj), sd, m.interval_loglik(te, Zte, te), m))
        fits.sort(key=lambda f: f[0]); obj, sd, ll, m = fits[0]
        out.update(lam=lam, seed=sd, train_obj=obj, test_ll_per_leaf=float(ll.sum() / nte), lam_at_boundary=bool(lam == LAMS[-1]), inner_scores=sc.tolist(), lams=list(LAMS),
                   n_effective=m.head.n_effective(), pca_evr=m.pca.evr, ivl=_ivl(te, ll))
    out["sec"] = time.time() - t0; out["device"] = os.environ.get("PHYTOQ_DEVICE", "cpu")
    pickle.dump(out, open(fn, "wb"))
    return str(fn)


def jobs(parts):
    J = []
    for f, a, b in grouped_folds():
        for mode in MODES:
            if "refit" in parts: J += [("refit", c, mode, f, a, b) for c in REFIT]
            if "noise" in parts: J += [("noise", c, mode, f, a, b) for c in NOISE]
            if "full" in parts: J += [("full", c, mode, f, a, b) for c in FULL]
    cost = {"q1_n6": 0, "noise": 1, "q1_L4": 2}
    J.sort(key=lambda j: cost.get(j[1], cost.get(j[0], 3)))
    return J


def assemble():
    rows, ivl, shots = [], [], []
    for f in sorted(TD.glob("*.pkl")):
        d = pickle.load(open(f, "rb")); key = dict(kind=d["kind"], config=d["config"], mode=d["mode"], fold=d["fold"])
        ivl.append(d.pop("ivl").assign(**key))
        if "shots" in d: shots.append(d.pop("shots").assign(**key))
        rows.append(d)
    R = pd.DataFrame(rows); R.to_csv(OUT / "stageH_fits.csv", index=False)
    pd.concat(ivl).to_csv(OUT / "stageH_interval_loglik.csv.gz", index=False)
    if shots: pd.concat(shots).to_csv(OUT / "stageH_shots_leaf_loglik.csv.gz", index=False)
    print("assembled", len(R), R.groupby("kind").size().to_dict())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--parts", default="refit,noise,full"); ap.add_argument("--jobs", type=int, default=20)
    ap.add_argument("--assemble", action="store_true"); ap.add_argument("--only", default=None, help="smoke test: kind:config:mode:fold")
    a = ap.parse_args()
    if a.only:
        k, c, m, f = a.only.split(":"); ff = {x[0]: x for x in grouped_folds()}[f]; print(run(k, c, m, f, ff[1], ff[2]))
    elif not a.assemble:
        J = jobs(a.parts.split(",")); t0 = time.time()
        print("tasks", len(J), "pending", sum(not (TD / f"{j[0]}__{j[1]}__{j[2]}__{j[3]}.pkl").exists() for j in J), flush=True)
        Parallel(n_jobs=a.jobs, verbose=5, batch_size=1)(delayed(run)(*j) for j in J)
        json.dump(dict(parts=a.parts, refit=REFIT, shots=SHOTS, n_draws=N_DRAWS, noise=NOISE, full={k: list(v) for k, v in FULL.items()},
                       lambdas=B.LAMBDAS, seeds_outer=B.SEEDS_OUTER, seed=SEED, seconds=time.time() - t0), open(OUT / f"stageH_meta_{a.parts.replace(',', '_')}.json", "w"), indent=1)
        assemble()
    else:
        assemble()
