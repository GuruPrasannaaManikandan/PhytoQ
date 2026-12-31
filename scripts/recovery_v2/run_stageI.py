"""recovery_v2 Stage I (POST HOC, doc 38): function-class-matched controls, architecture scaling, noise and shot sweeps,
optimisation diagnostics and an alternative fold map, in response to a second (TQE-style) pre-submission review.

Reuses run_stageH_quantum_rigour.run unchanged for the "full" (nested penalty selection, 3 outer seeds) and "refit" (stored
Stage B penalty and seed) task kinds; adds
  sweep   : q1 refitted at its stored Stage B penalty and seed, evaluated (not retrained) under depolarizing noise, amplitude
            damping, readout bit-flip and finite shots (grids in doc 38);
  seed    : q1 / trig / lin (stored Stage B penalty) and trig_full (Stage I selected penalty) fitted with 10 seeds;
            for q1 also ||theta* - theta0|| and the gradient norm w.r.t. theta at theta0 and theta*;
  alt     : the full protocol on a second 5 x 5 plot-grouped fold map (permutation seeds SEED + 100 + r);
  gradvar : variance over 200 random initialisations of d(training objective)/d(theta), n x L grid, fold r0f0, additive.
Outputs: runs/recovery_v2/stageI/tasks/<kind>__<config>__<mode>__<fold>.pkl. Device: PHYTOQ_DEVICE (cpu default).
"""
from pathlib import Path
import sys, os, time, pickle, argparse, json, math
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
os.environ["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(ROOT / "scripts/recovery_v2"), os.environ.get("PYTHONPATH", "")])
from joblib import Parallel, delayed
from sklearn.model_selection import GroupKFold
import run_stageB_architectures as B
import run_stageH_quantum_rigour as H

OUT = ROOT / "runs/recovery_v2/stageI"; TD = OUT / "tasks"; TD.mkdir(parents=True, exist_ok=True)
SEED = B.SEED
FULL_I = {  # name: (head_kind, spec, k)
    "trig_full": ("trig_full", {}, 4), "trig_pair": ("trig_pair", {}, 4),
    "trig_full_xg": ("trig_full", {"lam_ext": True}, 4), "trig_pair_xg": ("trig_pair", {"lam_ext": True}, 4), "fx_rff200": ("fx_rff200", {}, 4), "mlp16": ("mlp16", {}, 4),
    "q_n2": ("q", {"n": 2, "fast": True}, 2), "lin2": ("lin", {}, 2), "trig2": ("trig", {}, 2), "q_n8": ("q", {"n": 8, "fast": True, "lam_grid": [10.0, 30.0, 100.0]}, 8),
    "q_L3": ("q", {"L": 3, "fast": True}, 4), "q_L6": ("q", {"L": 6, "fast": True}, 4), "q_all": ("q", {"ent": "all", "fast": True}, 4),
    # alternative fold map heads (Stage B configs re-run with the full protocol)
    "q1": ("q", {}, 4), "lin": ("lin", {}, 4), "trig": ("trig", {}, 4)}
REFIT_I = ["fx_poly2", "fx_rff", "lin8", "trig8"]
ALT = ["q1", "lin", "trig", "trig_full"]
DEPOL = [0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1]; GAMMA = [0.001, 0.01, 0.05]; READOUT = [0.01, 0.02, 0.05]
SHOTS = [128, 512, 1024, 4096, 10000]; N_DRAWS = 10; N_SEEDS = 10
GV_N = [2, 4, 6, 8]; GV_L = [1, 2, 4, 6]; GV_DRAWS = 200
MODES = ("add", "replace")
H.FULL.update(FULL_I); H.TD = TD                         # H.run reads these module globals


def alt_folds():
    plots = B.meta.plot_UID.unique()
    for rep in range(5):
        perm = {p: i for i, p in enumerate(np.random.default_rng(SEED + 100 + rep).permutation(plots))}
        for f, (a, b) in enumerate(GroupKFold(5).split(B.meta, groups=B.meta.plot_UID.map(perm))):
            yield f"a{rep}f{f}", set(B.meta.leaf_UID.iloc[a]), set(B.meta.leaf_UID.iloc[b])


def _stored(name, mode, fold):
    return pickle.load(open(B.TASKS_DIR / f"{name}__{mode}__grouped_cv__{fold}.pkl", "rb"))["row"]


def run_sweep(mode, fold, trL, teL):
    import torch; torch.set_num_threads(1); torch.set_default_dtype(torch.float64)
    from src.recovery_v2 import quantum_noise_h; quantum_noise_h.install()
    fn = TD / f"sweep__q1__{mode}__{fold}.pkl"
    if fn.exists(): return str(fn)
    t0 = time.time(); tr, te = B._split(trL, teL); st = _stored("q1", mode, fold); hk, spec, k, _, _ = B.CONFIGS["q1"]
    m = H._model(hk, spec, mode, k, st["lam_selected"], st["seed_selected"]).fit(tr, B.RG[tr.origin_row.values], tr)
    Zte = B.RG[te.origin_row.values]; rows = []

    def ev(tag, level, draw=0, **kw):
        m.head.spec = dict(spec, **kw); ll = m.interval_loglik(te, Zte, te); m.head.spec = dict(spec)
        rows.append(pd.DataFrame(dict(leaf_UID=te.leaf_UID.values, ll=ll)).groupby("leaf_UID", as_index=False).ll.sum().assign(channel=tag, level=level, draw=draw))
    ev("exact", 0.0)
    for p2 in DEPOL: ev("depolarizing", p2, noise=(p2 / 10, p2))
    for g in GAMMA: ev("amplitude_damping", g, gamma=g)
    for e in READOUT: ev("readout", e, readout=e)
    for S_ in SHOTS:
        for d in range(N_DRAWS): ev("shots", S_, d, shots=S_, shot_seed=SEED + 7919 * d + S_)
    out = dict(kind="sweep", config="q1", mode=mode, fold=fold, test_ll_per_leaf=float(rows[0].ll.sum() / te.leaf_UID.nunique()),
               stored_test_ll_per_leaf=st["test_ll_per_leaf"], leaf=pd.concat(rows), sec=time.time() - t0, device=os.environ.get("PHYTOQ_DEVICE", "cpu"))
    pickle.dump(out, open(fn, "wb")); return str(fn)


def run_seed(name, mode, fold, trL, teL):
    import torch; torch.set_num_threads(1); torch.set_default_dtype(torch.float64)
    fn = TD / f"seed__{name}__{mode}__{fold}.pkl"
    if fn.exists(): return str(fn)
    t0 = time.time(); tr, te = B._split(trL, teL); Ztr, Zte = B.RG[tr.origin_row.values], B.RG[te.origin_row.values]
    if name == "trig_full":
        lam = pickle.load(open(TD / f"full__trig_full__{mode}__{fold}.pkl", "rb"))["lam"]; hk, spec, k = FULL_I[name]
    else:
        lam = _stored(name, mode, fold)["lam_selected"]; hk, spec, k, _, _ = B.CONFIGS[name]
    nte = te.leaf_UID.nunique(); res = []
    for sd in range(SEED, SEED + N_SEEDS):
        m = H._model(hk, spec, mode, k, lam, sd)
        if name == "q1":
            from src.recovery_v2.quantum_surv_b import HeadB
            th0 = HeadB(hk, k, spec, seed=sd).theta.detach().clone()
        m.fit(tr, Ztr, tr); ll = m.interval_loglik(te, Zte, te); r = dict(seed=sd, train_obj=float(m.train_obj), test_ll_per_leaf=float(ll.sum() / nte),
                                                                    leaf_ll=pd.DataFrame(dict(leaf_UID=te.leaf_UID.values, ll=ll)).groupby("leaf_UID").ll.sum())
        if name == "q1":
            th = m.head.theta; r["theta_disp"] = float((th.detach().cpu() - th0).norm())
            g1 = torch.autograd.grad(m._loss(), th)[0]; r["grad_theta_opt"] = float(g1.norm())
            with torch.no_grad(): keep = th.detach().clone(); th.copy_(th0.to(th.device))
            g0 = torch.autograd.grad(m._loss(), th)[0]; r["grad_theta_init"] = float(g0.norm())
            gall = torch.autograd.grad(m._loss(), m._params, allow_unused=True); r["grad_all_init"] = float(sum((x.norm() ** 2 for x in gall if x is not None)) ** 0.5)
            with torch.no_grad(): th.copy_(keep)
        res.append(r)
    out = dict(kind="seed", config=name, mode=mode, fold=fold, lam=lam, fits=res, sec=time.time() - t0, device=os.environ.get("PHYTOQ_DEVICE", "cpu"))
    pickle.dump(out, open(fn, "wb")); return str(fn)


def run_gradvar(n, L):
    import torch; torch.set_num_threads(1); torch.set_default_dtype(torch.float64)
    from src.recovery_v2.quantum_surv_b import HeadSurv, DEVICE
    from src.recovery_v2.survival import Design
    fn = TD / f"gradvar__q_n{n}_L{L}__add__r0f0.pkl"
    if fn.exists(): return str(fn)
    t0 = time.time(); f0 = next(x for x in H.grouped_folds() if x[0] == "r0f0"); tr, _ = B._split(f0[1], f0[2])
    from src.recovery_v2 import quantum_surv_b as qbm
    m = HeadSurv("B1_tv", Design(["year", "trt", "genotype_name"]), "q", {"n": n, "L": L}, mode="add", k=n, l2=10.0, seed=SEED)
    fit0 = qbm._fit; qbm._fit = lambda params, loss, iters=0: float(loss().detach())   # build the objective without optimising
    try: m.fit(tr, B.RG[tr.origin_row.values], tr)
    finally: qbm._fit = fit0
    th = m.head.theta; g = torch.Generator().manual_seed(SEED + 31 * n + L); G = []
    for _ in range(GV_DRAWS):
        with torch.no_grad(): th.copy_((math.pi * (2 * torch.rand(th.shape, generator=g) - 1)).to(DEVICE))
        G.append(torch.autograd.grad(m._loss(), th)[0].detach().cpu().numpy())
    G = np.stack(G)                                                    # (draws, L, n, 2)
    act = np.ones((L, n, 2), bool); act[L - 1, :, 1] = False           # last-layer RZ inert
    out = dict(kind="gradvar", config=f"q_n{n}_L{L}", n=n, L=L, var_per_param=G.var(0)[act], mean_abs=np.abs(G).mean(0)[act],
               var_mean=float(G.var(0)[act].mean()), var_first_RY=float(G.var(0)[0, :, 0].mean()), sec=time.time() - t0)
    pickle.dump(out, open(fn, "wb")); return str(fn)


def jobs(parts, configs=None):
    J = []
    gf = H.grouped_folds()
    for f, a, b in gf:
        for mode in MODES:
            if "full" in parts: J += [("full", c, mode, f, a, b) for c in FULL_I if c not in ALT[:3]]
            if "refit" in parts: J += [("refit", c, mode, f, a, b) for c in REFIT_I]
            if "sweep" in parts: J += [("sweep", "q1", mode, f, a, b)]
            if "seed" in parts: J += [("seed", c, mode, f, a, b) for c in ALT]
    if "alt" in parts:
        for f, a, b in alt_folds():
            for mode in MODES: J += [("full", c, mode, f, a, b) for c in ALT]
    if "gradvar" in parts: J += [("gradvar", f"q_n{n}_L{L}", "add", "r0f0", n, L) for n in GV_N for L in GV_L]
    if configs: J = [j for j in J if j[1] in configs]
    cost = {"q_n8": 0, "q_L6": 1, "gradvar": 1, "sweep": 2, "q_L3": 3, "q_all": 4}
    J.sort(key=lambda j: cost.get(j[1], cost.get(j[0], 5)))
    return J


def one(j):
    H.FULL.update(FULL_I); H.TD = TD                   # re-applied in every worker (joblib ships this function by value)
    k = j[0]
    if k == "sweep": return run_sweep(*j[2:])
    if k == "seed": return run_seed(*j[1:])
    if k == "gradvar": return run_gradvar(j[4], j[5])
    return H.run(*j)


def done(j):
    return (TD / f"{j[0]}__{j[1]}__{j[2]}__{j[3]}.pkl").exists() if j[0] != "gradvar" else (TD / f"gradvar__{j[1]}__add__r0f0.pkl").exists()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--parts", default="full,refit,sweep,gradvar,alt,seed"); ap.add_argument("--jobs", type=int, default=20)
    ap.add_argument("--configs", default=None, help="comma list: only these configs"); ap.add_argument("--exclude", default=None)
    ap.add_argument("--only", default=None, help="smoke test: kind:config:mode:fold")
    ap.add_argument("--reverse", action="store_true", help="take tasks from the end (a second pool on another device)")
    a = ap.parse_args()
    if a.only:
        k, c, m, f = a.only.split(":")
        if k == "gradvar":
            n, L = c.replace("q_n", "").split("_L"); print(run_gradvar(int(n), int(L)))
        else:
            ff = {x[0]: x for x in list(H.grouped_folds()) + list(alt_folds())}[f]; print(one((k, c, m, f, ff[1], ff[2])))
    else:
        J = jobs(a.parts.split(","), a.configs.split(",") if a.configs else None)
        if a.exclude: J = [j for j in J if j[1] not in a.exclude.split(",")]
        if a.reverse: J = J[::-1]
        t0 = time.time(); print("tasks", len(J), "pending", sum(not done(j) for j in J), flush=True)
        Parallel(n_jobs=a.jobs, verbose=5, batch_size=1)(delayed(one)(j) for j in J if not done(j))
        json.dump(dict(parts=a.parts, configs=a.configs, full=FULL_I, refit=REFIT_I, depol=DEPOL, gamma=GAMMA, readout=READOUT, shots=SHOTS,
                       n_draws=N_DRAWS, n_seeds=N_SEEDS, gv=[GV_N, GV_L, GV_DRAWS], lambdas=B.LAMBDAS, seed=SEED, seconds=time.time() - t0,
                       device=os.environ.get("PHYTOQ_DEVICE", "cpu")), open(OUT / f"stageI_meta_{a.parts.replace(',', '_')}_{os.environ.get('PHYTOQ_DEVICE', 'cpu')}.json", "w"), indent=1, default=str)
