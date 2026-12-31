"""recovery_v2 Stage J1/J5 (POST HOC, doc 39): controlled synthetic survival benchmark and synthetic shift tests.

Reuses HeadSurv / HeadB (src/recovery_v2/quantum_surv_b.py) and the interval format of the real pipeline; the data come from
src/recovery_v2/synth_j.py. One task = (cell, replicate, head). Every head of a cell-replicate sees identical training and
test data (seeds derived from cell and replicate only). Tuning, identical for every head: lambda from LAMS by inner 3-fold
leaf-grouped CV (one seed), then 3 outer seeds, lowest training objective kept. Replacement mode, no PCA rotation.
Outputs: runs/recovery_v2/stageJ/synthetic/tasks/<cell>__r<rep>__<head>.pkl. Device: PHYTOQ_DEVICE (cpu default).
"""
from pathlib import Path
import sys, os, time, pickle, argparse, json, zlib
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
os.environ["PYTHONPATH"] = os.pathsep.join([str(ROOT), os.environ.get("PYTHONPATH", "")])
from joblib import Parallel, delayed

OUT = ROOT / "runs/recovery_v2/stageJ/synthetic"; TD = OUT / "tasks"; TD.mkdir(parents=True, exist_ok=True)
SEED = 20261211
LAMS = [1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0, 3000.0]
SEEDS_OUTER = [SEED, SEED + 1, SEED + 2]
N_REP, N_TEST = 10, 2000
HEADS = {"lin": ("lin", {}), "trig": ("trig", {}), "trig_full": ("trig_full", {"contract": True}), "trig_rp24": ("trig_rp24", {"contract": True}),
         "trig_pair": ("trig_pair", {}), "fx_rff200": ("fx_rff200", {}), "mlp16": ("mlp16", {}),
         "q1": ("q", {"fast": True}), "q4_none": ("q", {"ent": "none", "fast": True}), "q_tf": ("q", {"tf": True, "fast": True}),
         "gbm": ("tree", {}), "rf": ("tree", {})}                      # discrete-time tree baselines (src/recovery_v2/tree_surv_j.py)
CORE = ["lin", "trig", "trig_full", "trig_rp24", "q1"]
BASE = dict(N=460, snr=0.75, rho=0.0, cens=0.30, cmech="random")
MECHS = ["linear", "additive", "pair_sparse", "pair_dense", "high_sparse", "high_dense", "teacher"]
VARY = {"N150": dict(N=150), "N1000": dict(N=1000), "snr03": dict(snr=0.3), "snr15": dict(snr=1.5), "cens05": dict(cens=0.05),
        "cens60": dict(cens=0.60), "censcov": dict(cmech="covariate"), "rho06": dict(rho=0.6)}
SHIFTS = {"mean_shift": dict(mean=0.75), "scale_shift": dict(scale=1.5), "heavy_cens": dict(cens=0.60), "snr_x2": "snr_x2", "rho_shift": dict(rho=0.6)}


def cells():
    C = {f"{m}__base": dict(BASE, mech=m, heads=list(HEADS), shifts=True) for m in MECHS}
    for m in ["linear", "pair_sparse", "teacher"]:
        for v, d in VARY.items(): C[f"{m}__{v}"] = dict(BASE, mech=m, heads=CORE, shifts=False, **d)
    return C


def _seed(*parts):
    return zlib.crc32("|".join(map(str, parts)).encode()) & 0x7FFFFFFF


def _scen(c, **over):
    from src.recovery_v2.synth_j import Scenario
    p = dict(mech=c["mech"], snr=c["snr"], rho=c["rho"], cens=c["cens"], cmech=c["cmech"]); p.update(over)
    return Scenario(**p)


def _model(hk, spec, lam, seed):
    from src.recovery_v2.quantum_surv_b import HeadSurv
    from src.recovery_v2.survival import Design
    return HeadSurv("B1_tv", Design([]), hk, spec, mode="replace", k=4, l2=lam, seed=seed, pca=False)


def _sub(R, Z, leaves):
    m = R.leaf_UID.isin(leaves).values; return R[m].reset_index(drop=True), Z[m]


def _evaluate(m, sc, R, Z, L):
    import torch
    ll = m.interval_loglik(R, Z, R); orc = sc.oracle_ll(R, Z); n = R.leaf_UID.nunique()
    by = pd.DataFrame(dict(leaf_UID=R.leaf_UID, ll=ll, oracle=orc)).groupby("leaf_UID", sort=False).sum()
    from src.recovery_v2.synth_j import harrell_c
    t_end = R.groupby("leaf_UID", sort=False).tb.max(); t_beg = R.groupby("leaf_UID", sort=False).ta.max()
    Lx = L.set_index("leaf_UID").loc[t_end.index]
    X = Lx[["x1", "x2", "x3", "x4"]].values
    if hasattr(m, "clf"):                                                   # trees: risk = event probability over a reference day (155, 156]
        ref = pd.DataFrame(dict(ta=np.full(len(X), 155.0), tb=np.full(len(X), 156.0), y=np.zeros(len(X), int)))
        eta = m.clf.predict_proba(m._X(ref, X, ref))[:, 1]
    else:
        with torch.no_grad():
            Zs, P = m._prep(X); eta = m._lin(torch.zeros((len(X), 0), device=Zs.device), Zs, P).cpu().numpy()
    tmid = np.where(Lx.event.values, (t_end.values + t_beg.values) / 2, t_end.values)
    return dict(ll_per_leaf=float(ll.sum() / n), oracle_per_leaf=float(orc.sum() / n), regret=float((orc.sum() - ll.sum()) / n), n_leaves=int(n),
                cens_frac=float(1 - Lx.event.mean()), cindex=float(harrell_c(eta, tmid, Lx.event.values)), cindex_oracle=float(harrell_c(Lx.f.values, tmid, Lx.event.values))), by


def run(cell, rep, head):
    import torch; torch.set_num_threads(1); torch.set_default_dtype(torch.float64)
    fn = TD / f"{cell}__r{rep}__{head}.pkl"
    if fn.exists(): return str(fn)
    c = cells()[cell]; hk, spec = HEADS[head]; t0 = time.time()
    sc = _scen(c); R, Z, L = sc.sample(c["N"], _seed(cell, rep, "train"))
    leaves = L.leaf_UID.values; perm = np.random.default_rng(_seed(cell, rep, "inner")).permutation(len(leaves)); folds = np.array_split(perm, 3)
    scores = []
    if hk == "tree":
        from src.recovery_v2.tree_surv_j import TreeSurv, GRIDS
        grid = GRIDS[head]; mk = lambda prm: TreeSurv(head, prm, mode="replace", k=4, design_cols=(), synthetic=True)
    else:
        grid = LAMS; mk = lambda lam: _model(hk, spec, lam, SEED)
    for g_ in grid:
        tot, n = 0.0, 0
        for k in range(3):
            te_l = set(leaves[folds[k]]); tr_l = set(leaves) - te_l
            Rt, Zt = _sub(R, Z, tr_l); Rv, Zv = _sub(R, Z, te_l)
            mm = mk(g_).fit(Rt, Zt, Rt); tot += mm.interval_loglik(Rv, Zv, Rv).sum(); n += len(te_l)
        scores.append(tot / n)
    sc_ = np.array(scores); lam = LAMS[max(i for i in range(len(LAMS)) if sc_[i] >= sc_.max() - 1e-9)] if hk != "tree" else int(np.argmax(scores))
    if hk == "tree":
        from src.recovery_v2.tree_surv_j import TreeSurv, GRIDS
        m = TreeSurv(head, GRIDS[head][lam], mode="replace", k=4, design_cols=(), synthetic=True).fit(R, Z, R); obj, sd = float("nan"), SEED
    else:
        fits = []
        for sd in SEEDS_OUTER:
            m = _model(hk, spec, lam, sd).fit(R, Z, R); fits.append((float(m.train_obj), sd, m))
        fits.sort(key=lambda f: f[0]); obj, sd, m = fits[0]
    tr_eval, _ = _evaluate(m, sc, R, Z, L)
    Rte, Zte, Lte = sc.sample(N_TEST, _seed(cell, rep, "test")); res, by = _evaluate(m, sc, Rte, Zte, Lte)
    out = dict(cell=cell, rep=rep, head=head, mech=c["mech"], N=c["N"], snr=c["snr"], rho=c["rho"], cens=c["cens"], cmech=c["cmech"],
               lam=lam, lam_at_top=bool(lam == LAMS[-1]), inner_scores=sc_.tolist(), seed=sd, train_obj=obj, n_train_leaves=int(len(leaves)),
               train=tr_eval, test=res, leaf_test=by, n_effective=m.head.n_effective() if hasattr(m, "head") else None, scenario=sc.meta(),
               device=os.environ.get("PHYTOQ_DEVICE", "cpu"), spec=dict(spec))
    if c["shifts"]:
        out["shift"] = {}
        for nm, d in SHIFTS.items():
            s2 = _scen(c, snr=2 * c["snr"]) if d == "snr_x2" else _scen(c, **d)
            Rs, Zs_, Ls = s2.sample(N_TEST, _seed(cell, rep, "shift", nm)); out["shift"][nm] = _evaluate(m, s2, Rs, Zs_, Ls)[0]
    out["sec"] = time.time() - t0
    pickle.dump(out, open(fn, "wb")); return str(fn)


def jobs(heads=None, exclude=None):
    J = [(cell, r, h) for cell, c in cells().items() for r in range(N_REP) for h in c["heads"]]
    if heads: J = [j for j in J if j[2] in heads]
    if exclude: J = [j for j in J if j[2] not in exclude]
    cost = {"trig_full": 0, "q_tf": 1, "trig_rp24": 2, "trig_pair": 2, "q1": 3, "q4_none": 3}
    J.sort(key=lambda j: (cost.get(j[2], 5), 0 if "N1000" in j[0] else 1)); return J


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=20); ap.add_argument("--heads", default=None)
    ap.add_argument("--exclude", default=None); ap.add_argument("--reverse", action="store_true"); ap.add_argument("--only", default=None)
    a = ap.parse_args()
    if a.only:
        cell, r, h = a.only.split(":"); print(run(cell, int(r), h))
    else:
        J = jobs(a.heads.split(",") if a.heads else None, a.exclude.split(",") if a.exclude else None)
        if a.reverse: J = J[::-1]
        pend = [j for j in J if not (TD / f"{j[0]}__r{j[1]}__{j[2]}.pkl").exists()]
        print("tasks", len(J), "pending", len(pend), flush=True); t0 = time.time()
        Parallel(n_jobs=a.jobs, verbose=5, batch_size=1)(delayed(run)(*j) for j in pend)
        json.dump(dict(cells=cells(), heads=HEADS, lams=LAMS, seeds_outer=SEEDS_OUTER, n_rep=N_REP, n_test=N_TEST, shifts=SHIFTS,
                       seconds=time.time() - t0, device=os.environ.get("PHYTOQ_DEVICE", "cpu")),
                  open(OUT / f"stageJ_synth_meta_{os.environ.get('PHYTOQ_DEVICE', 'cpu')}.json", "w"), indent=1, default=str)
