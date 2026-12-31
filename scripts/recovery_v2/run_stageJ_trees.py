"""recovery_v2 Stage J (POST HOC, directive 5.4): gradient-boosting and random-forest discrete-time hazard baselines on the
real data, same 25 grouped-CV folds x 2 modes, hyperparameters chosen by the inner plot-grouped 5-fold CV of the full protocol
(same permutation seed), the selected setting refitted on the whole training fold. Records have the Stage H format, so the
Stage J analysis applies the three-test rule unchanged. Output: runs/recovery_v2/stageJ/real/tasks/full__{gbm,rf}__*.pkl.
"""
from pathlib import Path
import sys, os, time, pickle
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
os.environ["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(ROOT / "scripts/recovery_v2"), os.environ.get("PYTHONPATH", "")])
from joblib import Parallel, delayed
from sklearn.model_selection import GroupKFold
import run_stageB_architectures as B
import run_stageH_quantum_rigour as H

TDJ = ROOT / "runs/recovery_v2/stageJ/real/tasks"; TDJ.mkdir(parents=True, exist_ok=True)


def run(kind, mode, fold, trL, teL):
    from src.recovery_v2.tree_surv_j import TreeSurv, GRIDS
    fn = TDJ / f"full__{kind}__{mode}__{fold}.pkl"
    if fn.exists(): return str(fn)
    t0 = time.time(); tr, te = B._split(trL, teL)
    trm = B.meta[B.meta.leaf_UID.isin(trL)].reset_index(drop=True); plots = trm.plot_UID.unique()
    perm = {p: i for i, p in enumerate(np.random.default_rng(B.SEED + 1000).permutation(plots))}
    inner = list(GroupKFold(5).split(trm, groups=trm.plot_UID.map(perm))); scores = []
    for prm in GRIDS[kind]:
        tot, n = 0.0, 0
        for a, b in inner:
            tri, tei = B._split(set(trm.leaf_UID.iloc[a]), set(trm.leaf_UID.iloc[b]))
            m = TreeSurv(kind, prm, mode=mode).fit(tri, B.RG[tri.origin_row.values], tri)
            tot += m.interval_loglik(tei, B.RG[tei.origin_row.values], tei).sum(); n += tei.leaf_UID.nunique()
        scores.append(tot / n)
    best = int(np.argmax(scores)); prm = GRIDS[kind][best]
    m = TreeSurv(kind, prm, mode=mode).fit(tr, B.RG[tr.origin_row.values], tr)
    ll = m.interval_loglik(te, B.RG[te.origin_row.values], te); tll = m.interval_loglik(tr, B.RG[tr.origin_row.values], tr)
    out = dict(kind="full", config=kind, mode=mode, fold=fold, lam=best, params=prm, inner_scores=scores, seed=B.SEED,
               test_ll_per_leaf=float(ll.sum() / te.leaf_UID.nunique()), train_ll_per_leaf=float(tll.sum() / tr.leaf_UID.nunique()),
               ivl=H._ivl(te, ll), sec=time.time() - t0, device="cpu")
    pickle.dump(out, open(fn, "wb")); return str(fn)


if __name__ == "__main__":
    J = [(k, m, f, a, b) for (f, a, b) in H.grouped_folds() for m in H.MODES for k in ("gbm", "rf")]
    if len(sys.argv) > 2: J = [j for j in J if j[1] == sys.argv[2]]
    pend = [j for j in J if not (TDJ / f"full__{j[0]}__{j[1]}__{j[2]}.pkl").exists()]
    print("tasks", len(J), "pending", len(pend), flush=True)
    Parallel(n_jobs=int(sys.argv[1]) if len(sys.argv) > 1 else 20, verbose=5, batch_size=1)(delayed(run)(*j) for j in pend)
