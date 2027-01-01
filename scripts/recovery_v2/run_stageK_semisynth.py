"""recovery_v2 Stage K1 (POST HOC, doc 44): semi-synthetic positive control on the REAL design.

Real leaves, plots, imaging dates, interval rows, time-varying color features and the real 5 x 5 plot-grouped fold map are
kept; only the outcome is simulated, from a known risk of the first four color PCs (mechanism 'teacher' = the random
baseline circuit of Stage J, inside the circuit's function class; 'linear' = the negative check). See doc 44 for the rules.

One task = (mechanism, replicate, head, outer fold). Tuning as the real benchmark: penalty by inner plot-grouped 5-fold CV of
the outer-training leaves (Stage J grid), then 3 outer seeds, lowest training objective kept. Replacement mode, no design
covariates, fold-fitted PCA (k = 4).
Outputs: runs/recovery_v2/stageK/semisynth/tasks/<mech>__r<rep>__<head>__<fold>.pkl
"""
from pathlib import Path
import sys, os, time, pickle, argparse, json, zlib
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
os.environ["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(ROOT / "scripts/recovery_v2"), os.environ.get("PYTHONPATH", "")])
from joblib import Parallel, delayed
from sklearn.model_selection import GroupKFold
import run_stageB_architectures as B

OUT = ROOT / "runs/recovery_v2/stageK/semisynth"; TD = OUT / "tasks"; TD.mkdir(parents=True, exist_ok=True)
SEED = 20261211
LAMS = [1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0, 3000.0]
SEEDS_OUTER = [SEED, SEED + 1, SEED + 2]
SNR, CENS, N_REP = 0.75, 0.30, 10
HEADS = {"lin": ("lin", {}), "trig": ("trig", {}), "trig_full": ("trig_full", {"contract": True}), "q1": ("q", {"fast": True})}
MECH_HEADS = {"teacher": ["lin", "trig", "trig_full", "q1"], "linear": ["lin", "trig_full", "q1"]}


def _seed(*parts):
    return zlib.crc32("|".join(map(str, parts)).encode()) & 0x7FFFFFFF


def _H0(u):
    return ((np.asarray(u, float) - 135.0) / 20.0) ** 3


class RealDesign:
    """The real interval rows with a simulated outcome."""

    def __init__(self, mech):
        from src.recovery_v2.quantum_surv_b import PCA
        from src.recovery_v2.synth_j import raw_f
        self.mech = mech
        self.IR = B.IR.sort_values(["leaf_UID", "ta"]).reset_index(drop=True)
        self.Zgen = PCA().fit(B.RG, 4).transform(B.RG)                        # full-cohort PCs, unit variance (generation only)
        fr = raw_f(mech, self.Zgen)                                            # per origin row
        self.f_origin = SNR * (fr - fr.mean()) / fr.std()
        self.f = self.f_origin[self.IR.origin_row.values]
        self.dH = _H0(self.IR.tb.values) - _H0(self.IR.ta.values)
        self.leaf_idx = pd.factorize(self.IR.leaf_UID)[0]
        self.c = self._calibrate()

    def _cens(self, c):
        S = np.bincount(self.leaf_idx, weights=c * np.exp(self.f) * self.dH)
        return float(np.exp(-S).mean())                                        # expected censored fraction

    def _calibrate(self):
        lo, hi = 1e-6, 1e3
        for _ in range(200):
            mid = np.sqrt(lo * hi)
            lo, hi = (mid, hi) if self._cens(mid) > CENS else (lo, mid)
        return float(np.sqrt(lo * hi))

    def sample(self, rep):
        rng = np.random.default_rng(_seed(self.mech, rep, "outcome"))
        lam = self.c * np.exp(self.f) * self.dH
        e = rng.random(len(lam)) < -np.expm1(-lam)                             # event in this interval given survival to its start
        R = self.IR.copy(); R["lam_true"] = lam; R["ev"] = e
        first = R[R.ev].groupby("leaf_UID").ta.min()
        R["first_ev_ta"] = R.leaf_UID.map(first)
        keep = R.first_ev_ta.isna() | (R.ta <= R.first_ev_ta)
        R = R[keep].copy(); R["y"] = (R.ta == R.first_ev_ta).astype(int)
        R["oracle_ll"] = np.where(R.y == 1, np.log(-np.expm1(-R.lam_true) + 1e-12), -R.lam_true)
        return R.drop(columns=["ev", "first_ev_ta"]).reset_index(drop=True)


def _model(hk, spec, lam, seed):
    from src.recovery_v2.quantum_surv_b import HeadSurv
    from src.recovery_v2.survival import Design
    return HeadSurv("B1_tv", Design([]), hk, spec, mode="replace", k=4, l2=lam, seed=seed)


def run(mech, rep, head, fold, trL, teL):
    import torch; torch.set_num_threads(1); torch.set_default_dtype(torch.float64)
    fn = TD / f"{mech}__r{rep}__{head}__{fold}.pkl"
    if fn.exists(): return str(fn)
    t0 = time.time(); D = RealDesign(mech); R = D.sample(rep); hk, spec = HEADS[head]
    tr = R[R.leaf_UID.isin(trL)].reset_index(drop=True); te = R[R.leaf_UID.isin(teL)].reset_index(drop=True)
    trm = B.meta[B.meta.leaf_UID.isin(trL)].reset_index(drop=True); plots = trm.plot_UID.unique()
    perm = {p: i for i, p in enumerate(np.random.default_rng(SEED + 1000).permutation(plots))}
    inner = list(GroupKFold(5).split(trm, groups=trm.plot_UID.map(perm))); scores = []
    for lam in LAMS:
        tot, n = 0.0, 0
        for a, b in inner:
            ti = tr[tr.leaf_UID.isin(set(trm.leaf_UID.iloc[a]))].reset_index(drop=True)
            vi = tr[tr.leaf_UID.isin(set(trm.leaf_UID.iloc[b]))].reset_index(drop=True)
            mm = _model(hk, spec, lam, SEED).fit(ti, B.RG[ti.origin_row.values], ti)
            tot += mm.interval_loglik(vi, B.RG[vi.origin_row.values], vi).sum(); n += vi.leaf_UID.nunique()
        scores.append(tot / n)
    sc = np.array(scores); n_bad = int((~np.isfinite(sc)).sum())
    sc = np.where(np.isfinite(sc), sc, -np.inf)                             # a non-finite inner fit counts as that penalty losing
    lam = LAMS[max(i for i in range(len(LAMS)) if sc[i] >= sc.max() - 1e-9)]
    fits = []
    for sd in SEEDS_OUTER:
        m = _model(hk, spec, lam, sd).fit(tr, B.RG[tr.origin_row.values], tr); fits.append((float(m.train_obj), sd, m))
    fits.sort(key=lambda f: f[0]); obj, sd, m = fits[0]
    ll = m.interval_loglik(te, B.RG[te.origin_row.values], te)
    ivl = pd.DataFrame(dict(leaf_UID=te.leaf_UID.values, ta=te.ta.values, origin_row=te.origin_row.values, y=te.y.values, ll=ll,
                            oracle=te.oracle_ll.values))
    nte = te.leaf_UID.nunique()
    out = dict(mech=mech, rep=rep, head=head, fold=fold, lam=lam, lam_at_top=bool(lam == LAMS[-1]), inner_scores=sc.tolist(), n_nonfinite_inner=n_bad,
               test_ll_finite=bool(np.isfinite(ll).all()), seed=sd,
               train_obj=obj, test_ll_per_leaf=float(ll.sum() / nte), oracle_per_leaf=float(te.oracle_ll.sum() / nte),
               cens_frac_all=float(1 - R.groupby("leaf_UID").y.max().mean()), c=D.c, n_test_leaves=int(nte), ivl=ivl,
               sec=time.time() - t0, device=os.environ.get("PHYTOQ_DEVICE", "cpu"))
    pickle.dump(out, open(fn, "wb")); return str(fn)


def grouped_folds():
    return [(f, a, b) for (p, f, a, b) in B.folds() if p == "grouped_cv"]


def jobs():
    J = [(m, r, h, f, a, b) for m, hs in MECH_HEADS.items() for r in range(N_REP) for h in hs for (f, a, b) in grouped_folds()]
    cost = {"trig_full": 0, "q1": 1, "trig": 2, "lin": 3}
    J.sort(key=lambda j: (cost[j[2]], j[0] != "teacher", j[1])); return J


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=18); ap.add_argument("--only", default=None)
    ap.add_argument("--check", action="store_true", help="print the design calibration and exit")
    ap.add_argument("--reverse", action="store_true", help="work from the end of the job list (second pool, e.g. on the GPU)")
    a = ap.parse_args()
    if a.check:
        for m in MECH_HEADS:
            D = RealDesign(m); R = D.sample(0)
            print(m, "c", round(D.c, 5), "expected cens", round(D._cens(D.c), 3), "rep0 cens", round(1 - R.groupby('leaf_UID').y.max().mean(), 3),
                  "rows", len(R), "leaves", R.leaf_UID.nunique(), "f sd", round(D.f_origin.std(), 3))
    elif a.only:
        m, r, h, f = a.only.split(":"); ff = {x[0]: x for x in grouped_folds()}[f]; print(run(m, int(r), h, f, ff[1], ff[2]))
    else:
        J = jobs()[::-1] if a.reverse else jobs(); pend = [j for j in J if not (TD / f"{j[0]}__r{j[1]}__{j[2]}__{j[3]}.pkl").exists()]
        print("tasks", len(J), "pending", len(pend), flush=True); t0 = time.time()
        Parallel(n_jobs=a.jobs, verbose=5, batch_size=1)(delayed(run)(*j) for j in pend)
        json.dump(dict(heads=HEADS, mech_heads=MECH_HEADS, lams=LAMS, seeds_outer=SEEDS_OUTER, snr=SNR, cens=CENS, n_rep=N_REP,
                       seconds=time.time() - t0), open(OUT / f"stageK_semisynth_meta_{os.environ.get('PHYTOQ_DEVICE', 'cpu')}.json", "w"), indent=1)
