"""recovery_v2 Stage H (POST HOC, doc 35): Fourier decomposition of the trained circuit heads.

With two RX uploads, the scalar circuit contribution f(a) = g(a)^T w is a trigonometric polynomial in the angles
a = pi tanh(s z + c), with integer frequencies omega in {-2..2}^4 [Schuld et al. 2021]. f is evaluated on the 5^4 grid
a_q = 2 pi j / 5, which recovers every coefficient exactly by a discrete Fourier transform. The spectrum is split into
  additive terms   : one nonzero frequency component (what the trigonometric head can represent),
  interaction terms: two or more nonzero components (products across inputs, which need entanglement to appear).
Reported per fit: the interaction share of the spectral variance (uniform measure on the angle torus), and, on the
held-out inputs actually seen, the R^2 of f regressed on the 16 additive trigonometric features plus a constant.
Fits: Stage B outer fits refitted at the stored penalty and seed (exactly reproduced, see stage H refits), grouped CV,
all 25 folds, both modes, for the entangled four-input circuits q1, q2_L1, q3_noreup, q4_chain, q_zz (Z part), q_frozen,
and q4_none as a check (its interaction share must be 0).
"""
from pathlib import Path
import sys, os, itertools, math, pickle
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
os.environ["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(ROOT / "scripts/recovery_v2"), os.environ.get("PYTHONPATH", "")])
import run_stageB_architectures as B
from joblib import Parallel, delayed

OUT = ROOT / "runs/recovery_v2/stageH/fourier"; OUT.mkdir(parents=True, exist_ok=True)
CIRC = ["q1", "q2_L1", "q3_noreup", "q4_none", "q4_chain", "q_zz", "q_frozen"]


def one(name, mode, fold, trL, teL):
    import torch; torch.set_num_threads(1); torch.set_default_dtype(torch.float64)
    from src.recovery_v2.quantum_surv_b import HeadSurv, circuit
    from src.recovery_v2.survival import Design
    st = pickle.load(open(B.TASKS_DIR / f"{name}__{mode}__grouped_cv__{fold}.pkl", "rb"))["row"]
    hk, spec, k, _, _ = B.CONFIGS[name]
    tr, te = B._split(trL, teL)
    m = HeadSurv("B1_tv", Design(["year", "trt", "genotype_name"]), hk, spec, mode=mode, k=k, l2=st["lam_selected"], seed=st["seed_selected"]).fit(tr, B.RG[tr.origin_row.values], tr)
    ll = m.interval_loglik(te, B.RG[te.origin_row.values], te); tl = float(ll.sum() / te.leaf_UID.nunique())
    w = m.w.detach().cpu(); th = m.head.theta.detach().cpu();   # spectrum evaluated on the cpu
    sp = {kk: v for kk, v in spec.items() if kk != "fixed_scale"}
    nz = 4 if sp.get("obs", "z") == "zz" else None
    f = lambda a: (circuit(a, th, **sp) @ w).numpy() if nz is None else (circuit(a, th, **sp) @ w).numpy()
    grid = torch.tensor(list(itertools.product(range(5), repeat=4)), dtype=torch.float64) * (2 * math.pi / 5)
    vals = f(grid).reshape(5, 5, 5, 5); c = np.fft.fftn(vals) / 625
    fr = np.array(list(itertools.product(range(5), repeat=4))); fr = np.where(fr > 2, fr - 5, fr)
    pw = (np.abs(c) ** 2).reshape(-1); nnz = (fr != 0).sum(1)
    total = pw[nnz > 0].sum(); inter = pw[nnz >= 2].sum()
    with torch.no_grad():
        P = torch.tensor(m.pca.transform(B.RG[te.origin_row.values])); a = math.pi * torch.tanh(P * m.head.s.cpu() + m.head.c.cpu())
        y = f(a); X = torch.cat([torch.sin(a), torch.cos(a), torch.sin(2 * a), torch.cos(2 * a)], 1).numpy()
    X = np.column_stack([np.ones(len(X)), X]); beta = np.linalg.lstsq(X, y, rcond=None)[0]; r2 = 1 - ((y - X @ beta) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    # the readout weight on circuit features and the head's held-out spread (how much the circuit moves the hazard at all)
    # deviation H-D1: compared with the same-machine Stage H refit (exact), not with the stored Stage B value
    href = pickle.load(open(ROOT / f"runs/recovery_v2/stageH/tasks/refit__{name}__{mode}__{fold}.pkl", "rb"))["test_ll_per_leaf"]
    return dict(config=name, mode=mode, fold=fold, test_ll=tl, stored_test_ll=href, stageB_test_ll=st["test_ll_per_leaf"], interaction_share=float(inter / total) if total > 0 else 0.0,
                additive_r2_heldout=float(r2), f_sd_heldout=float(np.std(y)), max_order=int(nnz[pw > 1e-12 * pw.max()].max()))


if __name__ == "__main__":
    J = [(c, m, f, a, b) for (p, f, a, b) in B.folds() if p == "grouped_cv" for m in ("add", "replace") for c in CIRC]
    R = pd.DataFrame(Parallel(n_jobs=int(sys.argv[1]) if len(sys.argv) > 1 else 20, verbose=2)(delayed(one)(*j) for j in J))
    R["abs_diff"] = (R.test_ll - R.stored_test_ll).abs(); assert R.abs_diff.max() < 1e-9, R.abs_diff.max()
    R.to_csv(OUT / "fourier_per_fit.csv", index=False)
    S = R.groupby(["config", "mode"]).agg(interaction_share_median=("interaction_share", "median"), interaction_share_max=("interaction_share", "max"),
                                          additive_r2_median=("additive_r2_heldout", "median"), additive_r2_min=("additive_r2_heldout", "min"),
                                          f_sd_median=("f_sd_heldout", "median"))
    S.to_csv(OUT / "fourier_summary.csv"); print(S.round(4).to_string())
