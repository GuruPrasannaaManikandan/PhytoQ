"""recovery_v2 Stage J4 (POST HOC, doc 39): software-only hardware-feasibility analysis. No circuit is executed on hardware.

Every simulated architecture is rebuilt gate for gate (as quantum_surv_b.circuit: RX(a_q) uploads, RY(theta) and RZ(theta)
except in the last layer, CNOTs of _pairs(n, ent), Z-basis measurement of all qubits) as a parameterised qiskit circuit and
transpiled with qiskit's preset pass manager (optimization_level 3, seed_transpiler fixed) to the basis {rz, sx, x, cx} on
four connectivities: all-to-all (no coupling map), the circuit's own ring, a line, and a heavy-hex lattice (distance 3,
19 qubits). Reported: depth, two-qubit depth, 1q and 2q gate counts, extra CNOTs relative to all-to-all (SWAP overhead,
3 CNOTs per SWAP), and the measurement budget: one measurement setting suffices for Z and ZZ readout (all in the computational
basis); shots S for |delta loss| <= 0.001 nats come from the Stage I sweep; circuit executions per training run =
evaluations x distinct training inputs x S x (2 x shifted-gate count + 1) for parameter-shift gradients.
Run with .venv-qiskit. Output: runs/recovery_v2/stageJ/transpile/.
"""
from pathlib import Path
import json, itertools, sys
import pandas as pd
import qiskit
from qiskit import QuantumCircuit, transpile
from qiskit.circuit import ParameterVector
from qiskit.transpiler import CouplingMap

ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "runs/recovery_v2/stageJ/transpile"; OUT.mkdir(parents=True, exist_ok=True)
SEED = 20261211
ARCH = {"q1": {}, "q2_L1": {"L": 1}, "q3_noreup": {"reupload": False}, "q4_none": {"ent": "none"}, "q4_chain": {"ent": "chain"},
        "q_all": {"ent": "all"}, "q_zz": {"obs": "zz"}, "q_L3": {"L": 3}, "q1_L4": {"L": 4}, "q_L6": {"L": 6}, "q_n2": {"n": 2},
        "q1_n6": {"n": 6}, "q_n8": {"n": 8}, "q_tf": {"tf": True}}


def pairs(n, ent):
    if ent == "none" or n < 2: return []
    if ent == "all": return list(itertools.combinations(range(n), 2))
    p = [(q, q + 1) for q in range(n - 1)]
    return p + ([(n - 1, 0)] if ent == "ring" and n > 2 else [])


def build(sp):
    n, L, ent, reup = sp.get("n", 4), sp.get("L", 2), sp.get("ent", "ring"), sp.get("reupload", True)
    a = ParameterVector("a", n * (L if sp.get("tf") else 1)); th = ParameterVector("t", 2 * L * n)
    qc = QuantumCircuit(n); shifted = 0
    for l in range(L):
        if l == 0 or reup:
            for q in range(n): qc.rx(a[l * n + q] if sp.get("tf") else a[q], q); shifted += 1
        for q in range(n):
            qc.ry(th[2 * (l * n + q)], q); shifted += 1
            if l < L - 1: qc.rz(th[2 * (l * n + q) + 1], q); shifted += 1
        for c, t in pairs(n, ent): qc.cx(c, t)
    qc.measure_all()
    return qc, shifted


def stats(qc):
    ops = dict(qc.count_ops()); two = ops.get("cx", 0)
    one = sum(v for k, v in ops.items() if k in ("rz", "sx", "x", "rx", "ry"))
    d2 = qc.depth(lambda ins: ins.operation.num_qubits == 2)
    return dict(depth=qc.depth(), depth_2q=d2, n_1q=one, n_2q=two)


if __name__ == "__main__":
    sweep = pd.read_csv(ROOT / "runs/recovery_v2/stageI/analysis/noise_shot_sweep.csv")
    sh = sweep[sweep.channel == "shots"].groupby("level").delta_vs_exact.apply(lambda v: v.abs().max())
    S = int(min(lv for lv, d in sh.items() if d <= 0.001 and all(sh[l2] <= 0.001 for l2 in sh.index if l2 >= lv)))
    fe = {}
    fits = sorted((ROOT / "runs/recovery_v2/stageJ/approx").glob("fits_*.csv"))
    if fits:
        F = pd.concat([pd.read_csv(f) for f in fits]); fe = F.groupby("config").func_evals.median().to_dict()
    n_inputs = 1600                                                       # about one training fold of distinct origin images
    rows = []
    for name, sp in ARCH.items():
        qc, shifted = build(sp); n = sp.get("n", 4)
        maps = {"all_to_all": None, "ring": CouplingMap.from_ring(n) if n > 2 else CouplingMap.from_line(n), "line": CouplingMap.from_line(n),
                "heavy_hex": CouplingMap.from_heavy_hex(3)}
        logical = stats(qc)
        base_2q = None
        for mname, cm in maps.items():
            t = transpile(qc, basis_gates=["rz", "sx", "x", "cx"], coupling_map=cm, optimization_level=3, seed_transpiler=SEED)
            s = stats(t); base_2q = s["n_2q"] if mname == "all_to_all" else base_2q
            evals = fe.get(name)
            rows.append(dict(circuit=name, n=n, L=sp.get("L", 2), coupling=mname, logical_depth=logical["depth"], logical_2q=logical["n_2q"],
                             **{f"tr_{k}": v for k, v in s.items()}, extra_cx_vs_all_to_all=s["n_2q"] - base_2q, swap_equiv=(s["n_2q"] - base_2q) / 3,
                             shifted_gates=shifted, shots_for_1e3_nats=S, measurement_settings=1,
                             lbfgs_evals_median=evals, executions_per_training_run=(evals * n_inputs * S * (2 * shifted + 1)) if evals else None))
    R = pd.DataFrame(rows); R.to_csv(OUT / "transpile_resources.csv", index=False)
    json.dump(dict(qiskit=qiskit.__version__, basis=["rz", "sx", "x", "cx"], optimization_level=3, seed_transpiler=SEED,
                   coupling={"heavy_hex": "CouplingMap.from_heavy_hex(3), 19 qubits", "line": "from_line(n)", "ring": "from_ring(n)"},
                   shots_rule="smallest S in the Stage I sweep with |delta| <= 0.001 nats at S and all larger S, both modes", S=S, n_inputs=n_inputs),
              open(OUT / "transpile_meta.json", "w"), indent=1)
    pd.set_option("display.width", 250); print(R.drop(columns=["executions_per_training_run"]).to_string())
