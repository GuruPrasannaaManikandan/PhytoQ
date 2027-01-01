"""recovery_v2 Stage K2 (POST HOC, doc 44): quantum-kernel baseline on the real benchmark.

fx_qk = exact IQP fidelity-kernel features (Nystrom on 300 fixed landmarks; the kernel has rank <= 256); fx_gk = the matched
Gaussian-kernel control on the same landmarks. The unchanged Stage H/J 'full' protocol (nested penalty selection on the Stage B
grid, 3 outer seeds, grouped CV 5 x 5, both modes) via run_stageH_quantum_rigour.run; writes only to stageK/qkernel/tasks.
"""
from pathlib import Path
import sys, os, argparse, time, json
os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
os.environ["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(ROOT / "scripts/recovery_v2"), os.environ.get("PYTHONPATH", "")])
from joblib import Parallel, delayed
import run_stageH_quantum_rigour as H

TDK = ROOT / "runs/recovery_v2/stageK/qkernel/tasks"; TDK.mkdir(parents=True, exist_ok=True)
FULL_K = {"fx_qk": ("fx_qk", {}, 4), "fx_gk": ("fx_gk", {}, 4)}


def one(j):
    H.FULL.update(FULL_K); H.TD = TDK
    return H.run(*j)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=2); ap.add_argument("--only", default=None)
    a = ap.parse_args()
    J = [("full", c, m, f, tr, te) for (f, tr, te) in H.grouped_folds() for m in H.MODES for c in FULL_K]
    if a.only:
        c, m, f = a.only.split(":"); J = [j for j in J if (j[1], j[2], j[3]) == (c, m, f)]
    pend = [j for j in J if not (TDK / f"full__{j[1]}__{j[2]}__{j[3]}.pkl").exists()]
    print("tasks", len(J), "pending", len(pend), flush=True); t0 = time.time()
    Parallel(n_jobs=a.jobs, verbose=5, batch_size=1)(delayed(one)(j) for j in pend)
    if not a.only:
        json.dump(dict(full=FULL_K, seconds=time.time() - t0), open(TDK.parent / "stageK_qkernel_meta.json", "w"), indent=1)
