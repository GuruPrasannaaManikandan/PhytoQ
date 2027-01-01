"""recovery_v2 Stage K3 (POST HOC, doc 44): inference of the trained baseline circuit by sampling a compiled circuit.

For each requested outer fold (default r0f0): refit q1 (additive mode) at its stored Stage B penalty and seed (must reproduce the
stored held-out log-likelihood), export the trained encoding (s, c) and circuit angles (theta), build the same circuit in Qiskit
(checked against the PyTorch simulator on every held-out input), sample it with S shots (one measurement setting: all qubits in
Z), estimate <Z_q>, and evaluate the trained survival model on the held-out intervals with these estimates in place of the
exact expectations.

Backends
  local            Qiskit StatevectorSampler (exact state, finite shots): the dry run; no account needed.
  ibm:<name>       IBM Quantum device through qiskit-ibm-runtime SamplerV2 (needs an account saved by the user with
                   QiskitRuntimeService.save_account in their own terminal; this script never handles the token).
Use --estimate to print the job size and an execution-time estimate without submitting anything.
Outputs: runs/recovery_v2/stageK/hardware/<backend>__<fold>.json and .csv.gz (per-interval estimates and log-likelihoods).
"""
from pathlib import Path
import sys, os, json, pickle, argparse, time
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
# Qiskit lives in .venv-qiskit; it is appended AFTER the project environment so numpy/scipy/torch stay those of the benchmark.
_QS = os.environ.get("PHYTOQ_QISKIT_SITE") or next(iter(sorted((ROOT / ".venv-qiskit/lib").glob("python*/site-packages"))), None)
if _QS: sys.path.append(str(_QS))
import run_stageB_architectures as B
import run_stageH_quantum_rigour as H

OUT = ROOT / "runs/recovery_v2/stageK/hardware"; OUT.mkdir(parents=True, exist_ok=True)
N_Q, L = 4, 2


def refit(fold, mode="add"):
    import torch; torch.set_default_dtype(torch.float64)
    st = pickle.load(open(B.TASKS_DIR / f"q1__{mode}__grouped_cv__{fold}.pkl", "rb"))["row"]
    ff = {f: (a, b) for (f, a, b) in H.grouped_folds()}[fold]; tr, te = B._split(*ff)
    m = H._model("q", {}, mode, 4, st["lam_selected"], st["seed_selected"]).fit(tr, B.RG[tr.origin_row.values], tr)
    ll = m.interval_loglik(te, B.RG[te.origin_row.values], te); nte = te.leaf_UID.nunique()
    return m, te, ll, st, float(ll.sum() / nte), nte


def angles_and_exact(m, te):
    import torch
    with torch.no_grad():
        Zs, P = m._prep(B.RG[te.origin_row.values])
        a = (np.pi * torch.tanh(P * m.head.s + m.head.c)).cpu().numpy()
        G = m.head(P).cpu().numpy()
    return a, m.head.theta.detach().cpu().numpy(), G


def qiskit_circuit(theta, measure=True):
    """The q1 circuit (RX encoding re-uploaded in both layers; RY, RZ in layer 1; RY in layer 2; CNOT ring 0-1, 1-2, 2-3, 3-0)."""
    from qiskit import QuantumCircuit
    from qiskit.circuit import ParameterVector
    a = ParameterVector("a", N_Q); qc = QuantumCircuit(N_Q)
    for l in range(L):
        for q in range(N_Q):
            qc.rx(a[q], q); qc.ry(float(theta[l, q, 0]), q)
            if l < L - 1: qc.rz(float(theta[l, q, 1]), q)
        for c, t in [(0, 1), (1, 2), (2, 3), (3, 0)]:
            qc.cx(c, t)
    if measure: qc.measure_all()
    return qc, a


def check_against_simulator(theta, A, G):
    from qiskit.quantum_info import Statevector, Pauli
    qc, a = qiskit_circuit(theta, measure=False); err = 0.0
    obs = [Pauli("".join("Z" if k == q else "I" for k in reversed(range(N_Q)))) for q in range(N_Q)]   # qiskit: rightmost = qubit 0
    for i in range(len(A)):
        sv = Statevector(qc.assign_parameters({a: A[i]}))
        ez = np.array([sv.expectation_value(o).real for o in obs]); err = max(err, float(np.abs(ez - G[i]).max()))
    return err


def z_from_counts(counts_list):
    out = np.zeros((len(counts_list), N_Q))
    for i, cnt in enumerate(counts_list):
        tot = sum(cnt.values())
        for bitstr, c in cnt.items():
            b = bitstr.replace(" ", "")
            for q in range(N_Q):
                out[i, q] += c * (1 - 2 * int(b[-1 - q]))
        out[i] /= tot
    return out


def loglik_with_outputs(m, te, G):
    """The trained model's interval log-likelihood with head outputs G in place of the exact <Z_q> (B1_tv hazard)."""
    import torch
    from src.recovery_v2.survival import _idx
    with torch.no_grad():
        Zs, P = m._prep(B.RG[te.origin_row.values]); X = torch.tensor(m.d.X(te))
        lin = (X @ m.g + torch.tensor(G) @ m.w + (Zs @ m.dz if m.mode == "add" else 0)).numpy()
        H0 = m._H0().numpy()
    lam = np.exp(lin) * np.clip(H0[_idx(te.tb.values)] - H0[_idx(te.ta.values)], 0, None)
    return np.where(te.y.values == 1, np.log(-np.expm1(-lam) + 1e-12), -lam)


def _service(key_file=None):
    """IBM Quantum service: the account saved with QiskitRuntimeService.save_account, or the API key read at run time from the
    JSON file that IBM lets the user download (field 'apikey'). The key is never printed, logged or copied anywhere."""
    from qiskit_ibm_runtime import QiskitRuntimeService
    if not key_file:
        return QiskitRuntimeService()
    d = json.load(open(Path(key_file).expanduser()))
    key = next((d[k] for k in ("apikey", "api_key", "apiKey", "token") if k in d), None)
    if not key: raise SystemExit(f"no API key field in {key_file} (fields: {sorted(d)})")
    return QiskitRuntimeService(channel="ibm_quantum_platform", token=key, instance=os.environ.get("PHYTOQ_IBM_INSTANCE") or None)


def sample(backend, qc, a, A, shots, seed, key_file=None):
    from qiskit.transpiler import generate_preset_pass_manager
    info = {}
    if backend == "local":
        from qiskit.primitives import StatevectorSampler
        job = StatevectorSampler(seed=seed).run([(qc, A)], shots=shots); res = job.result()[0]; info["job_id"] = None
    else:
        from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2
        name = backend.split(":", 1)[1]; svc = _service(key_file); dev = svc.backend(name)
        isa = generate_preset_pass_manager(optimization_level=3, backend=dev).run(qc)
        ops = isa.count_ops(); info.update(backend=name, isa_depth=isa.depth(), isa_ops={k: int(v) for k, v in ops.items()},
                                           layout=list(isa.layout.final_index_layout()) if isa.layout else None)
        job = SamplerV2(mode=dev).run([(isa, A)], shots=shots); info["job_id"] = job.job_id()
        json.dump(info, open(OUT / f"pending_{name}_{int(time.time())}.json", "w"), indent=1)   # job id saved before waiting
        res = job.result()[0]
        try: info["usage_seconds"] = job.usage()
        except Exception: pass
    bits = res.data.meas
    counts = [bits[i].get_counts() for i in range(len(A))] if hasattr(bits[0] if bits.ndim else bits, "get_counts") else None
    if counts is None:
        counts = [dict(zip(*np.unique(np.array(bits.get_bitstrings())[i::len(A)], return_counts=True))) for i in range(len(A))]
    return z_from_counts(counts), info


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--folds", default="r0f0"); ap.add_argument("--backend", default="local")
    ap.add_argument("--shots", type=int, default=512); ap.add_argument("--seed", type=int, default=20261211)
    ap.add_argument("--estimate", action="store_true"); ap.add_argument("--rep_delay_us", type=float, default=250.0)
    ap.add_argument("--key_file", default=None, help="IBM API-key JSON downloaded by the user (read at run time, never printed)")
    ap.add_argument("--list_backends", action="store_true", help="list the IBM devices the account can use and exit")
    a_ = ap.parse_args(); tot_rows = 0
    if a_.list_backends:
        svc = _service(a_.key_file)
        for b in sorted(svc.backends(operational=True, simulator=False), key=lambda b: b.name):
            st = b.status(); print(f"{b.name}: {b.num_qubits} qubits, pending jobs {st.pending_jobs}")
        raise SystemExit(0)
    for fold in a_.folds.split(","):
        m, te, ll_exact, st, tl, nte = refit(fold)
        A, theta, G = angles_and_exact(m, te); tot_rows += len(A)
        print(f"{fold}: refit held-out ll/leaf {tl:.6f} vs stored {st['test_ll_per_leaf']:.6f} (diff {abs(tl - st['test_ll_per_leaf']):.2e}); "
              f"{len(A)} intervals, {nte} leaves", flush=True)
        if a_.estimate: continue
        err = check_against_simulator(theta, A, G); print(f"  qiskit vs pytorch <Z_q>: max abs diff {err:.2e}", flush=True)
        assert err < 1e-10, "circuit mismatch"
        plug = loglik_with_outputs(m, te, G); assert np.abs(plug - ll_exact).max() < 1e-9, "plug-in evaluation mismatch"
        qc, a = qiskit_circuit(theta); t0 = time.time()
        Zhat, info = sample(a_.backend, qc, a, A, a_.shots, a_.seed, a_.key_file)
        ll_hat = loglik_with_outputs(m, te, Zhat)
        res = dict(fold=fold, backend=a_.backend, shots=a_.shots, n_intervals=len(A), n_leaves=int(nte), lam=st["lam_selected"], seed=st["seed_selected"],
                   ll_exact_per_leaf=float(ll_exact.sum() / nte), ll_sampled_per_leaf=float(ll_hat.sum() / nte),
                   delta_per_leaf=float((ll_hat.sum() - ll_exact.sum()) / nte), z_mae=float(np.abs(Zhat - G).mean()),
                   z_bias=(Zhat - G).mean(0).tolist(), z_shrink=float(np.polyfit(G.ravel(), Zhat.ravel(), 1)[0]),
                   seconds=time.time() - t0, when=time.strftime("%Y-%m-%d %H:%M:%S"), **info)
        tag = a_.backend.replace(":", "_")
        json.dump(res, open(OUT / f"{tag}__{fold}.json", "w"), indent=1)
        pd.DataFrame(np.c_[G, Zhat], columns=[f"z{q}_exact" for q in range(N_Q)] + [f"z{q}_hat" for q in range(N_Q)]).assign(
            leaf_UID=te.leaf_UID.values, ta=te.ta.values, y=te.y.values, ll_exact=ll_exact, ll_hat=ll_hat).to_csv(OUT / f"{tag}__{fold}.csv.gz", index=False)
        print(json.dumps({k: res[k] for k in ("ll_exact_per_leaf", "ll_sampled_per_leaf", "delta_per_leaf", "z_mae", "z_shrink")}), flush=True)
    if a_.estimate:
        shots = tot_rows * a_.shots
        print(f"job size: {tot_rows} circuits x {a_.shots} shots = {shots:,} shots; at ~{a_.rep_delay_us:.0f} us per shot about "
              f"{shots * a_.rep_delay_us * 1e-6 / 60:.1f} min of device time (estimate; IBM reports the actual usage)")
