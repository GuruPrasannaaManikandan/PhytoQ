"""recovery_v2 Stage I (POST HOC, doc 38, block I5): classical-simulation cost of the circuits and of the classical heads.

For a batch of N = 1,600 inputs (about one training fold of intervals) and L = 2 unless stated: wall time of one forward plus
backward pass (median of repeats after warm-up) and peak memory, for
  * the state-vector simulator, n = 2 ... 12 qubits; depth L in {1, 2, 4, 6} at n = 4;
  * the density-matrix simulator with depolarizing noise, n = 2 ... 6 (n = 7 would need > 25 GB with autograd, n = 8 > 80 GB);
  * the classical heads lin, trig, trig_full, mlp16 (n = 4),
on CPU (one thread) and, if available, GPU (float64). Each configuration runs in a fresh subprocess so that peak resident
memory (CPU, ru_maxrss) or peak allocated memory (GPU, torch.cuda.max_memory_allocated) is per configuration.
Also writes analytic resource counts per circuit (gates, CNOTs, depth bound, trainable angles) and the circuit executions
needed for a held-out prediction at shot precision eps (S = 1/eps^2 shots per observable group, one group for Z readout).
These are SIMULATION costs on classical hardware; they are not quantum-hardware run times.
"""
from pathlib import Path
import sys, os, json, subprocess, time
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "runs/recovery_v2/stageI/resources"; OUT.mkdir(parents=True, exist_ok=True)

CHILD = r'''
import sys, time, math, json, resource, torch
sys.path.insert(0, ROOT)
torch.set_num_threads(1); torch.set_default_dtype(torch.float64)
from src.recovery_v2.quantum_surv_b import circuit, HeadB
from src.recovery_v2 import quantum_noise_h as nh
dev = torch.device(DEV); N = 1600; g = torch.Generator().manual_seed(0)
def step():
    if KIND in ("sv", "dm"):
        a = (math.pi * (2 * torch.rand(N, NQ, generator=g) - 1)).to(dev); th = (0.1 * torch.randn(LL, NQ, 2, generator=g)).to(dev).requires_grad_(True)
        y = circuit(a, th, n=NQ, L=LL) if KIND == "sv" else nh.circuit_any(a, th, n=NQ, L=LL, noise=(0.001, 0.01))
    else:
        h = HeadB(KIND, NQ, seed=0).to(dev); x = torch.randn(N, NQ, generator=g).to(dev); y = h(x)
    y.sum().backward()
    if dev.type == "cuda": torch.cuda.synchronize()
for _ in range(2): step()
if dev.type == "cuda": torch.cuda.reset_peak_memory_stats()
ts = []
for _ in range(REPS):
    t0 = time.perf_counter(); step(); ts.append(time.perf_counter() - t0)
ts.sort(); peak = torch.cuda.max_memory_allocated() / 2**20 if dev.type == "cuda" else resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
print(json.dumps(dict(kind=KIND, n=NQ, L=LL, device=DEV, sec_median=ts[len(ts) // 2], sec_min=ts[0], reps=REPS, peak_mib=peak)))
'''


def child(kind, n, L, dev, reps):
    code = CHILD.replace("ROOT", repr(str(ROOT))).replace("DEV", repr(dev)).replace("KIND", repr(kind)).replace("NQ", str(n)).replace("LL", str(L)).replace("REPS", str(reps))
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=3600)
    if r.returncode: return dict(kind=kind, n=n, L=L, device=dev, error=r.stderr.strip().splitlines()[-1][:200])
    return json.loads(r.stdout.strip().splitlines()[-1])


if __name__ == "__main__":
    import torch
    devs = ["cpu"] + (["cuda"] if torch.cuda.is_available() else [])
    if len(sys.argv) > 1: devs = sys.argv[1].split(",")
    rows = []
    for dev in devs:
        for n in range(2, 13): rows.append(child("sv", n, 2, dev, 20 if n <= 8 else 5)); print(rows[-1], flush=True)
        for L in (1, 4, 6): rows.append(child("sv", 4, L, dev, 20)); print(rows[-1], flush=True)
        for n in range(2, 7): rows.append(child("dm", n, 2, dev, 10 if n <= 5 else 3)); print(rows[-1], flush=True)   # n >= 7: > 25 GB with autograd
        for k in ("lin", "trig", "trig_full", "mlp16"): rows.append(child(k, 4, 0, dev, 20)); print(rows[-1], flush=True)
    import pandas as pd
    tag = "_".join(devs); pd.DataFrame(rows).to_csv(OUT / f"sim_cost_{tag}.csv", index=False)
    sys.path.insert(0, str(ROOT)); from src.recovery_v2.quantum_surv_b import gate_counts
    spec = {"q1": {}, "q2_L1": {"L": 1}, "q3_noreup": {"reupload": False}, "q4_none": {"ent": "none"}, "q4_chain": {"ent": "chain"},
            "q_all": {"ent": "all"}, "q_L3": {"L": 3}, "q1_L4": {"L": 4}, "q_L6": {"L": 6}, "q_n2": {"n": 2}, "q1_n6": {"n": 6}, "q_n8": {"n": 8}}
    A = []
    for name, sp in spec.items():
        gc = gate_counts(n=sp.get("n", 4), L=sp.get("L", 2), reupload=sp.get("reupload", True), ent=sp.get("ent", "ring"))
        A.append(dict(circuit=name, n=sp.get("n", 4), L=sp.get("L", 2), **gc, **{f"executions_per_prediction_eps{e}": int(round(1 / e ** 2)) for e in (0.1, 0.03, 0.01)}))
    pd.DataFrame(A).to_csv(OUT / "circuit_resources.csv", index=False); print(pd.DataFrame(A).to_string())
