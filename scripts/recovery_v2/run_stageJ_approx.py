"""recovery_v2 Stage J2/J3 on the real data (POST HOC, doc 39): function-level approximability and per-architecture
optimisation / generalisation diagnostics.

Every model is refitted at the penalty and seed it selected (Stage B stored rows; Stage H/I/J full-protocol records), on the
device that produced it, and the refit must reproduce the recorded held-out log-likelihood (|diff| < 1e-9, same machine).
Per fit (25 grouped-CV folds x 2 modes):
  all heads   : held-out and training log-likelihood per leaf (gap), L-BFGS iterations and function evaluations (the
                optimiser call of survival._fit, instrumented, numerically unchanged), local effective dimension (Jacobian
                rank of head outputs w.r.t. trainable head parameters and readout on 400 training inputs, Stage B rule),
                and for circuits the distance travelled by theta from its initial value.
  q1 only     : (a) correlation, on held-out inputs, of the circuit contribution w.g(z) with the contribution of trig_full,
                trig_rp24, trig and lin; (b) distillation: least-squares fit (minimum norm) of the trained circuit contribution
                from n in {25, 50, 100, 200, 400, 800, all} training inputs onto trig (16), trig_pair (112) or trig_full (624)
                features of the circuit's own angles, R^2 on held-out inputs; (c) Fourier sparsity: number of the 624
                coefficients carrying 90% and 99% of the spectral variance.
Outputs: runs/recovery_v2/stageJ/approx/{fits_<device>.csv, q1_function_<device>.csv}.
"""
from pathlib import Path
import sys, os, math, pickle, itertools
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
os.environ["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(ROOT / "scripts/recovery_v2"), os.environ.get("PYTHONPATH", "")])
from joblib import Parallel, delayed
import run_stageB_architectures as B
import run_stageH_quantum_rigour as H

RV = ROOT / "runs/recovery_v2"; OUT = RV / "stageJ/approx"; OUT.mkdir(parents=True, exist_ok=True)
FI = {"trig_full": ("trig_full", {}, 4), "q_n2": ("q", {"n": 2, "fast": True}, 2), "q_n8": ("q", {"n": 8, "fast": True, "lam_grid": [10.0, 30.0, 100.0]}, 8),
      "q_L3": ("q", {"L": 3, "fast": True}, 4), "q_L6": ("q", {"L": 6, "fast": True}, 4), "q_all": ("q", {"ent": "all", "fast": True}, 4)}
FH = {"q1_L4": ("q", {"L": 4}, 4), "q1_n6": ("q", {"n": 6}, 6)}
FJ = {"trig_rp24": ("trig_rp24", {}, 4), "q_tf": ("q", {"tf": True, "fast": True}, 4)}
STORED = ["q1", "q2_L1", "q3_noreup", "q4_none", "q4_chain", "q_zz", "q_frozen", "lin", "trig"]
SRC = {**{c: "B" for c in STORED}, **{c: "I" for c in FI}, **{c: "H" for c in FH}, **{c: "J" for c in FJ}}
FIT_LOG = []


def _instrument():
    from src.recovery_v2 import quantum_surv_b as qbm
    import torch

    def _fit_rec(params, loss_fn, iters=300):                    # identical to survival._fit, plus iteration counts
        opt = torch.optim.LBFGS(params, lr=1, max_iter=iters, line_search_fn="strong_wolfe")
        def closure():
            opt.zero_grad(); l = loss_fn(); l.backward(); return l
        opt.step(closure)
        st = opt.state[opt._params[0]]; FIT_LOG.append((int(st.get("n_iter", -1)), int(st.get("func_evals", -1))))
        return float(loss_fn().detach())
    qbm._fit = _fit_rec


def _cfg(name, mode, fold):
    s = SRC[name]
    if s == "B":
        st = pickle.load(open(B.TASKS_DIR / f"{name}__{mode}__grouped_cv__{fold}.pkl", "rb"))["row"]; hk, spec, k, _, _ = B.CONFIGS[name]
        ref = pickle.load(open(RV / f"stageH/tasks/refit__{name}__{mode}__{fold}.pkl", "rb"))
        return hk, spec, k, st["lam_selected"], st["seed_selected"], ref["test_ll_per_leaf"], ref.get("device") or "laptop"
    d = {"I": (FI, RV / "stageI/tasks"), "H": (FH, RV / "stageH/tasks"), "J": (FJ, RV / "stageJ/real/tasks")}[s]
    rec = pickle.load(open(d[1] / f"full__{name}__{mode}__{fold}.pkl", "rb")); hk, spec, k = d[0][name]
    spec = {kk: vv for kk, vv in spec.items() if kk not in ("lam_grid", "lam_ext")}
    return hk, spec, k, rec["lam"], rec["seed"], rec["test_ll_per_leaf"], rec.get("device", "cpu")


def _jac_rank(m, Ptr):
    """Stage B rule (run_stageB_architectures._diagnostics), device-aware: rank (1e-8 relative) of the Jacobian of the head
    contribution w.g(z) on 400 training inputs w.r.t. trainable head parameters and the readout."""
    import torch, torch.func as tf
    dev = m.w.device; names = [n for n, p in m.head.named_parameters() if p.requires_grad]
    params = [p for n, p in m.head.named_parameters() if p.requires_grad] + [m.w]
    idx = np.random.default_rng(B.SEED).choice(len(Ptr), min(400, len(Ptr)), replace=False); x = torch.tensor(Ptr[idx], device=dev)
    def G(*vals):
        return tf.functional_call(m.head, {n: v for n, v in zip(names, vals[:-1])}, (x,)) @ vals[-1]
    J = torch.cat([j.reshape(len(idx), -1) for j in tf.jacrev(G, argnums=tuple(range(len(params))), chunk_size=1)(*[p.detach() for p in params])], 1)
    sv = torch.linalg.svdvals(J).cpu().numpy(); return int((sv > 1e-8 * sv[0]).sum()) if sv[0] > 0 else 0


def _contrib(m, Z):
    import torch
    with torch.no_grad():
        P = torch.tensor(m.pca.transform(Z), device=m.w.device); return (m.head(P) @ m.w).cpu().numpy()


def one(name, mode, fold, trL, teL):
    import torch; torch.set_num_threads(1); torch.set_default_dtype(torch.float64)
    from src.recovery_v2 import quantum_noise_h; quantum_noise_h.install()
    from src.recovery_v2.quantum_surv_b import HeadB
    _instrument(); FIT_LOG.clear()
    hk, spec, k, lam, seed, ref_ll, dev = _cfg(name, mode, fold)
    ref_origin = dev; dev = "cpu" if dev == "laptop" else dev               # two r0f0 Stage H refits were computed on the laptop (doc 36)
    if dev != os.environ.get("PHYTOQ_DEVICE", "cpu"): return None
    tr, te = B._split(trL, teL); Ztr, Zte = B.RG[tr.origin_row.values], B.RG[te.origin_row.values]
    th0 = HeadB(hk, k, spec, seed=seed).theta.detach().clone() if hk.startswith("q") else None
    m = H._model(hk, spec, mode, k, lam, seed).fit(tr, Ztr, tr)
    ll = m.interval_loglik(te, Zte, te); tl = float(ll.sum() / te.leaf_UID.nunique())
    it, fe = FIT_LOG[-1]
    jr = _jac_rank(m, m.pca.transform(Ztr))
    row = dict(config=name, mode=mode, fold=fold, lam=lam, seed=seed, test_ll=tl, ref_test_ll=ref_ll, abs_diff=abs(tl - ref_ll),
               train_ll=-float(m.train_nll_per_leaf), gap=-float(m.train_nll_per_leaf) - tl, lbfgs_iter=it, func_evals=fe,
               jac_rank=jr, n_effective=m.head.n_effective(), device=dev, ref_origin=ref_origin,
               theta_disp=float((m.head.theta.detach().cpu() - th0).norm()) if th0 is not None else None)
    fun = None
    if name == "q1":
        cq_te, cq_tr = _contrib(m, Zte), _contrib(m, Ztr)
        fun = dict(config=name, mode=mode, fold=fold)
        for c in ("trig_full", "trig_rp24", "trig", "lin"):
            try: hk2, sp2, k2, l2, s2, r2, d2 = _cfg(c, mode, fold)
            except FileNotFoundError: fun[f"corr_{c}"] = float("nan"); continue          # asserted absent in the final run
            m2 = H._model(hk2, sp2, mode, k2, l2, s2).fit(tr, Ztr, tr)
            fun[f"corr_{c}"] = float(np.corrcoef(cq_te, _contrib(m2, Zte))[0, 1])
        with torch.no_grad():
            a_tr = math.pi * torch.tanh(torch.tensor(m.pca.transform(Ztr)) * m.head.s.cpu() + m.head.c.cpu())
            a_te = math.pi * torch.tanh(torch.tensor(m.pca.transform(Zte)) * m.head.s.cpu() + m.head.c.cpu())
        def feats(a, kind):
            Bq = torch.stack([torch.ones_like(a), torch.cos(a), torch.sin(a), torch.cos(2 * a), torch.sin(2 * a)], -1); F = Bq[:, 0]
            for q in range(1, 4): F = (F[:, :, None] * Bq[:, q, None, :]).reshape(a.shape[0], -1)
            j = np.array(list(itertools.product(range(5), repeat=4))); order = (j > 0).sum(1)
            keep = {"trig": order <= 1, "trig_pair": order <= 2, "trig_full": order >= 0}[kind]
            return F[:, torch.tensor(keep)].numpy()
        rng = np.random.default_rng(B.SEED)
        u_tr = np.unique(tr.origin_row.values, return_index=True)[1]                   # distinct training images
        for kind in ("trig", "trig_pair", "trig_full"):
            Xtr, Xte = feats(a_tr, kind), feats(a_te, kind)
            for nn in (25, 50, 100, 200, 400, 800, len(u_tr)):
                idx = rng.choice(u_tr, min(nn, len(u_tr)), replace=False)
                beta = np.linalg.lstsq(Xtr[idx], cq_tr[idx], rcond=None)[0]; r = cq_te - Xte @ beta
                fun[f"distill_{kind}_n{nn if nn < len(u_tr) else 'all'}"] = float(1 - (r ** 2).sum() / ((cq_te - cq_te.mean()) ** 2).sum())
        grid = torch.tensor(list(itertools.product(range(5), repeat=4)), dtype=torch.float64) * (2 * math.pi / 5)
        from src.recovery_v2.quantum_surv_b import circuit
        vals = (circuit(grid, m.head.theta.detach().cpu()) @ m.w.detach().cpu()).numpy().reshape(5, 5, 5, 5)
        pw = (np.abs(np.fft.fftn(vals) / 625) ** 2).reshape(-1)[1:]; srt = np.sort(pw)[::-1]; cs = np.cumsum(srt) / srt.sum()
        fun.update(fourier_n90=int(np.searchsorted(cs, 0.90) + 1), fourier_n99=int(np.searchsorted(cs, 0.99) + 1),
                   fourier_nonzero=int((pw > 1e-12 * pw.max()).sum()))
    return row, fun


if __name__ == "__main__":
    names = sys.argv[2].split(",") if len(sys.argv) > 2 else list(SRC)
    J = [(c, m, f, a, b) for (f, a, b) in H.grouped_folds() for m in ("add", "replace") for c in names]
    R = [r for r in Parallel(n_jobs=int(sys.argv[1]) if len(sys.argv) > 1 else 20, verbose=2)(delayed(one)(*j) for j in J) if r is not None]
    tag = os.environ.get("PHYTOQ_DEVICE", "cpu"); F = pd.DataFrame([r[0] for r in R]); F.to_csv(OUT / f"fits_{tag}_{'_'.join(names) if len(names) < 4 else 'all'}.csv", index=False)
    same = F[F.ref_origin != "laptop"]                                     # laptop references differ by cross-machine rounding (H-D1)
    assert same.abs_diff.max() < 1e-9, same.sort_values("abs_diff").tail()
    Q = pd.DataFrame([r[1] for r in R if r[1]]);
    if len(Q): assert Q.filter(like="corr_").notna().all().all(), "a control was missing"; Q.to_csv(OUT / f"q1_function_{tag}.csv", index=False)
    print(F.groupby(["config", "mode"])[["gap", "lbfgs_iter", "jac_rank", "theta_disp"]].median().round(3).to_string())
    if len(Q): print(Q.drop(columns=["config", "fold"]).groupby("mode").median().round(3).T.to_string())
