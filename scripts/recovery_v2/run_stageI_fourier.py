"""recovery_v2 Stage I (POST HOC, doc 38): Fourier decomposition of every trained circuit, any width n and depth L.

With L RX uploads, f(a) = g(a)^T w is a trigonometric polynomial with integer frequencies in {-L..L}^n [Schuld et al. 2021];
evaluating f on the (2L+1)^n grid a_q = 2 pi j / (2L+1) recovers every coefficient exactly by a discrete Fourier transform.
Reported per fit (as in run_stageH_fourier.py, which this generalises): the interaction share of the spectral variance
(terms with two or more nonzero frequency components), the R^2 on the held-out inputs of f regressed on the additive
harmonics {sin ja_q, cos ja_q : j <= L} plus a constant, the held-out SD of f, and the highest interaction order present.
Fits: Stage H / Stage I full-protocol circuits, refitted at their selected penalty and seed on the device that produced them
(the refit must reproduce the stored test log-likelihood).
"""
from pathlib import Path
import sys, os, itertools, math, pickle
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
os.environ["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(ROOT / "scripts/recovery_v2"), os.environ.get("PYTHONPATH", "")])
import run_stageB_architectures as B
import run_stageH_quantum_rigour as H
from joblib import Parallel, delayed

OUT = ROOT / "runs/recovery_v2/stageI/fourier"; OUT.mkdir(parents=True, exist_ok=True)
SRC = {"q1_L4": ("stageH", ("q", {"L": 4}, 4)), "q1_n6": ("stageH", ("q", {"n": 6}, 6)), "q_n2": ("stageI", ("q", {"n": 2, "fast": True}, 2)),
       "q_n8": ("stageI", ("q", {"n": 8, "fast": True}, 8)), "q_L3": ("stageI", ("q", {"L": 3, "fast": True}, 4)), "q_L6": ("stageI", ("q", {"L": 6, "fast": True}, 4)),
       "q_all": ("stageI", ("q", {"ent": "all", "fast": True}, 4))}


def one(name, mode, fold, trL, teL):
    import torch; torch.set_num_threads(1); torch.set_default_dtype(torch.float64)
    from src.recovery_v2.quantum_surv_b import circuit
    stage, (hk, spec, k) = SRC[name]
    st = pickle.load(open(ROOT / f"runs/recovery_v2/{stage}/tasks/full__{name}__{mode}__{fold}.pkl", "rb"))
    if st.get("device", "cpu") != os.environ.get("PHYTOQ_DEVICE", "cpu"):
        raise RuntimeError(f"{name} {mode} {fold} was fitted on {st.get('device', 'cpu')}; run this script on that device")
    tr, te = B._split(trL, teL)
    m = H._model(hk, spec, mode, k, st["lam"], st["seed"]).fit(tr, B.RG[tr.origin_row.values], tr)
    ll = m.interval_loglik(te, B.RG[te.origin_row.values], te); tl = float(ll.sum() / te.leaf_UID.nunique())
    spec = {kk: vv for kk, vv in spec.items() if kk != "fast"}               # spectrum evaluated with the reference simulator
    n, L = spec.get("n", 4), spec.get("L", 2); w = m.w.detach().cpu(); th = m.head.theta.detach().cpu(); M = 2 * L + 1
    grid = torch.tensor(list(itertools.product(range(M), repeat=n)), dtype=torch.float64) * (2 * math.pi / M)
    vals = torch.cat([circuit(g, th, **spec) @ w for g in torch.split(grid, 20000)]).numpy().reshape((M,) * n)
    c = np.fft.fftn(vals) / M ** n
    fr = np.array(list(itertools.product(range(M), repeat=n))); fr = np.where(fr > L, fr - M, fr)
    pw = (np.abs(c) ** 2).reshape(-1); nnz = (fr != 0).sum(1)
    total = pw[nnz > 0].sum(); inter = pw[nnz >= 2].sum()
    with torch.no_grad():
        P = torch.tensor(m.pca.transform(B.RG[te.origin_row.values])); a = math.pi * torch.tanh(P * m.head.s.cpu() + m.head.c.cpu())
        y = (circuit(a, th, **spec) @ w).numpy()
        X = torch.cat([f(j * a) for j in range(1, L + 1) for f in (torch.sin, torch.cos)], 1).numpy()
    X = np.column_stack([np.ones(len(X)), X]); beta = np.linalg.lstsq(X, y, rcond=None)[0]; r2 = 1 - ((y - X @ beta) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    order_share = {f"share_order{o}": float(pw[nnz == o].sum() / total) if total > 0 else 0.0 for o in range(1, n + 1)}
    return dict(config=name, mode=mode, fold=fold, n=n, L=L, test_ll=tl, stored_test_ll=st["test_ll_per_leaf"],
                interaction_share=float(inter / total) if total > 0 else 0.0, additive_r2_heldout=float(r2), f_sd_heldout=float(np.std(y)),
                max_order=int(nnz[pw > 1e-12 * pw.max()].max()), **order_share)


if __name__ == "__main__":
    names = sys.argv[2].split(",") if len(sys.argv) > 2 else list(SRC)
    J = [(c, m, f, a, b) for (f, a, b) in H.grouped_folds() for m in ("add", "replace") for c in names]
    R = pd.DataFrame(Parallel(n_jobs=int(sys.argv[1]) if len(sys.argv) > 1 else 20, verbose=2)(delayed(one)(*j) for j in J))
    R["abs_diff"] = (R.test_ll - R.stored_test_ll).abs(); assert R.abs_diff.max() < 1e-9, R.abs_diff.max()
    tag = os.environ.get("PHYTOQ_DEVICE", "cpu"); R.to_csv(OUT / f"fourier_per_fit_{tag}_{'_'.join(names)}.csv", index=False)
    print(R.groupby(["config", "mode"])[["interaction_share", "additive_r2_heldout", "f_sd_heldout", "max_order"]].median().round(4).to_string())
