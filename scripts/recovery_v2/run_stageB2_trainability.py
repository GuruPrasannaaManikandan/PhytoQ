"""recovery_v2 Stage B2 (data-free): gradient variance of the Q1 circuit family vs qubit count (barren-plateau context).
Var over 200 random theta ~ U(-pi,pi) and inputs a ~ U(-pi,pi) of d<Z_0>/d theta[0,0,0] (first-layer RY on qubit 0) and of
d<Z_0>/d theta[L-1,0,0] (last-layer RY), for n in {2,4,6,8}, L=2, ring / none entanglement; also small-angle init (0.1 N(0,1)).
"""
from pathlib import Path
import sys, json
import numpy as np, torch
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); torch.set_default_dtype(torch.float64); torch.set_num_threads(1)
from src.recovery_v2.quantum_surv_b import circuit
OUT = ROOT / "runs/recovery_v2/stageB"; OUT.mkdir(parents=True, exist_ok=True)
g = torch.Generator().manual_seed(20261211); rows = []
for n in (2, 4, 6, 8):
    for ent in ("ring", "none"):
        for init in ("uniform", "small"):
            gf, gl = [], []
            for _ in range(200):
                th = (np.pi * (2 * torch.rand(2, n, 2, generator=g) - 1)) if init == "uniform" else 0.1 * torch.randn(2, n, 2, generator=g)
                th.requires_grad_(True); a = np.pi * (2 * torch.rand(1, n, generator=g) - 1)
                circuit(a, th, n=n, L=2, ent=ent)[0, 0].backward()
                gf.append(float(th.grad[0, 0, 0])); gl.append(float(th.grad[1, 0, 0]))
            rows.append(dict(n_qubits=n, ent=ent, init=init, var_grad_first_RY=float(np.var(gf)), var_grad_last_RY=float(np.var(gl))))
json.dump(rows, open(OUT / "stageB2_trainability.json", "w"), indent=1)
for r in rows: print(r)
