"""recovery_v2 Stage J2/J3 on the real data (POST HOC, doc 39): parameter-matched Fourier control trig_rp24 and the
trainable-frequency ansatz q_tf, with the unchanged full protocol of Stages H/I (nested penalty selection on the Stage B grid,
3 outer seeds, grouped CV 5 x 5, both modes). Reuses run_stageH_quantum_rigour.run; writes only to stageJ/real/tasks.
"""
from pathlib import Path
import sys, os, argparse, time, json
os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
os.environ["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(ROOT / "scripts/recovery_v2"), os.environ.get("PYTHONPATH", "")])
from joblib import Parallel, delayed
import run_stageH_quantum_rigour as H

TDJ = ROOT / "runs/recovery_v2/stageJ/real/tasks"; TDJ.mkdir(parents=True, exist_ok=True)
FULL_J = {"trig_rp24": ("trig_rp24", {}, 4), "q_tf": ("q", {"tf": True, "fast": True}, 4)}


def one(j):
    H.FULL.update(FULL_J); H.TD = TDJ                     # re-applied in every worker (shipped by value)
    return H.run(*j)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=8); ap.add_argument("--configs", default="trig_rp24,q_tf")
    ap.add_argument("--reverse", action="store_true"); a = ap.parse_args()
    J = [("full", c, m, f, tr, te) for (f, tr, te) in H.grouped_folds() for m in H.MODES for c in a.configs.split(",")]
    if a.reverse: J = J[::-1]
    pend = [j for j in J if not (TDJ / f"full__{j[1]}__{j[2]}__{j[3]}.pkl").exists()]
    print("tasks", len(J), "pending", len(pend), flush=True); t0 = time.time()
    Parallel(n_jobs=a.jobs, verbose=5, batch_size=1)(delayed(one)(j) for j in pend)
    json.dump(dict(full=FULL_J, seconds=time.time() - t0, device=os.environ.get("PHYTOQ_DEVICE", "cpu")),
              open(TDJ.parent / f"stageJ_real_meta_{os.environ.get('PHYTOQ_DEVICE', 'cpu')}.json", "w"), indent=1)
