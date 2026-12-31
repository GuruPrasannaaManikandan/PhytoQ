"""recovery_v2 Stage J3 (POST HOC, doc 39): expressivity and trainability of the circuit families.

expressivity (per architecture):
  theoretical : number of integer frequency vectors available, (2L+1)^n with re-uploading, 3^n with one upload; for q_tf
                (separate angles per layer) the frequencies live on 2n angles, 3^(2n)
  numerical   : functional dimension = rank (relative tolerance 1e-8) of the matrix of output functions g_q(.; theta_j)
                over n_theta random theta ~ U(-pi, pi) (n_theta >= 1.25 x theoretical count / outputs, 400..3000), evaluated on M random
                input angles (M = 2 x functions, 4096..16384); lower_bound = True when the rank reaches min(M, functions)
gradients (training objective of the real model, fold r0f0, additive mode, lambda = 10, theta ~ U(-pi, pi), 200 draws):
  n in {2, 4, 6, 8, 10} x L in {1, 2, 4, 6, 8}, and q_tf (n = 4, L in {2, 4, 6}); per configuration the full gradient
  array is stored, with variance, median |grad|, quantiles and the fractions |grad| < 1e-3 and < 1e-2.
Outputs: runs/recovery_v2/stageJ/expressivity/.
"""
from pathlib import Path
import sys, os, math, pickle, time
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
os.environ["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(ROOT / "scripts/recovery_v2"), os.environ.get("PYTHONPATH", "")])
from joblib import Parallel, delayed

OUT = ROOT / "runs/recovery_v2/stageJ/expressivity"; OUT.mkdir(parents=True, exist_ok=True)
SEED = 20261211
ARCH = {"q1": {}, "q2_L1": {"L": 1}, "q3_noreup": {"reupload": False}, "q4_none": {"ent": "none"}, "q4_chain": {"ent": "chain"},
        "q_all": {"ent": "all"}, "q_zz": {"obs": "zz"}, "q_L3": {"L": 3}, "q1_L4": {"L": 4}, "q_L6": {"L": 6}, "q_n2": {"n": 2},
        "q1_n6": {"n": 6}, "q_n8": {"n": 8}, "q_tf": {"tf": True}}


def theory(sp):
    n, L = sp.get("n", 4), sp.get("L", 2)
    if sp.get("tf"): return 3 ** (2 * n)
    return (2 * L + 1) ** n if sp.get("reupload", True) else 3 ** n


def func_dim(name):
    import torch; torch.set_num_threads(1); torch.set_default_dtype(torch.float64)
    from src.recovery_v2.quantum_surv_b import circuit, circuit_fast
    sp = dict(ARCH[name]); n, L = sp.get("n", 4), sp.get("L", 2); dev = torch.device(os.environ.get("PHYTOQ_DEVICE", "cpu"))
    n_out = n + (n * (n - 1) // 2 if sp.get("obs") == "zz" else 0)
    n_theta = int(min(3000, max(400, np.ceil(1.25 * theory(sp) / n_out))))       # enough sampled functions to reach the theoretical count
    M = int(min(16384, max(4096, 2 * n_theta * n_out)))
    g = torch.Generator().manual_seed(SEED + 17)
    a = (math.pi * (2 * torch.rand(M, n, generator=g) - 1)).to(dev)
    cols = []
    t0 = time.time()
    for j in range(n_theta):
        th = (math.pi * (2 * torch.rand(L, n, 2, generator=g) - 1)).to(dev)
        if sp.get("tf"):
            a2 = (math.pi * (2 * torch.rand(M, n, generator=torch.Generator().manual_seed(SEED + 99)) - 1)).to(dev)
            ang = torch.stack([a, a2], 1); y = circuit_fast(ang, th, n=n, L=L)       # independent angles per layer
        else:
            y = circuit_fast(a, th, **{k: v for k, v in sp.items()})
        cols.append(y.detach().cpu().numpy())
    Mtx = np.concatenate(cols, 1); Mtx = np.column_stack([np.ones(M), Mtx])
    sv = np.linalg.svd(Mtx, compute_uv=False); r = int((sv > 1e-8 * sv[0]).sum())
    return dict(config=name, n=n, L=L, theory_freqs=theory(sp), func_dim=r, inputs=M, n_theta=n_theta, n_functions=Mtx.shape[1] - 1,
                lower_bound=bool(r >= min(M, Mtx.shape[1])), sec=time.time() - t0)


def gradvar(n, L, tf=False):
    import torch; torch.set_num_threads(1); torch.set_default_dtype(torch.float64)
    import run_stageB_architectures as B, run_stageH_quantum_rigour as H
    from src.recovery_v2 import quantum_surv_b as qbm
    from src.recovery_v2.survival import Design
    fn = OUT / f"gradvar2__n{n}_L{L}{'_tf' if tf else ''}.pkl"
    if fn.exists(): return str(fn)
    t0 = time.time(); f0 = next(x for x in H.grouped_folds() if x[0] == "r0f0"); tr, _ = B._split(f0[1], f0[2])
    spec = {"n": n, "L": L, "fast": True, **({"tf": True} if tf else {})}
    m = qbm.HeadSurv("B1_tv", Design(["year", "trt", "genotype_name"]), "q", spec, mode="add", k=n, l2=10.0, seed=SEED)
    fit0 = qbm._fit; qbm._fit = lambda params, loss, iters=0: float(loss().detach())
    try: m.fit(tr, B.RG[tr.origin_row.values], tr)
    finally: qbm._fit = fit0
    th = m.head.theta; g = torch.Generator().manual_seed(SEED + 31 * n + L + (1000 if tf else 0)); G = []
    for _ in range(200):
        with torch.no_grad(): th.copy_((math.pi * (2 * torch.rand(th.shape, generator=g) - 1)).to(qbm.DEVICE))
        G.append(torch.autograd.grad(m._loss(), th)[0].detach().cpu().numpy())
    G = np.stack(G); act = np.ones((L, n, 2), bool); act[L - 1, :, 1] = False; v = G[:, act]
    out = dict(n=n, L=L, tf=tf, grads=G, var_mean=float(v.var(0).mean()), median_abs=float(np.median(np.abs(v))),
               q05=float(np.quantile(np.abs(v), 0.05)), q95=float(np.quantile(np.abs(v), 0.95)), frac_lt_1e3=float((np.abs(v) < 1e-3).mean()),
               frac_lt_1e2=float((np.abs(v) < 1e-2).mean()), n_params=int(act.sum()), sec=time.time() - t0, device=os.environ.get("PHYTOQ_DEVICE", "cpu"))
    pickle.dump(out, open(fn, "wb")); return str(fn)


if __name__ == "__main__":
    part, jobs = sys.argv[1], int(sys.argv[2])
    if part == "funcdim":
        R = pd.DataFrame(Parallel(n_jobs=jobs, verbose=2)(delayed(func_dim)(a) for a in ARCH)); R.to_csv(OUT / "functional_dimension.csv", index=False); print(R.to_string())
    else:
        J = [(n, L, False) for n in (2, 4, 6, 8, 10) for L in (1, 2, 4, 6, 8)] + [(4, L, True) for L in (2, 4, 6)]
        J.sort(key=lambda j: -(2 ** j[0]) * j[1])
        Parallel(n_jobs=jobs, verbose=5)(delayed(gradvar)(*j) for j in J)
        rows = [{k: v for k, v in pickle.load(open(f, "rb")).items() if k != "grads"} for f in sorted(OUT.glob("gradvar2__*.pkl"))]
        R = pd.DataFrame(rows); R.to_csv(OUT / "gradient_variance_v2.csv", index=False); print(R.to_string())
