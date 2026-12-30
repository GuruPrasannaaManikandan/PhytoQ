"""recovery_v2 Stage H: noisy and finite-shot simulation of the Stage B circuits (post hoc robustness, doc 35).

Two additions to the exact state-vector simulator in quantum_surv_b.circuit, both differentiable where used for training:
  * density-matrix simulation with local depolarizing noise: after every single-qubit gate the acted-on qubit
    receives a depolarizing channel of strength p1, and after every CNOT both qubits receive one of strength p2
    (rho -> (1-p) rho + p * Tr_q(rho) (x) I/2). With p1 = p2 = 0 it reproduces the state-vector circuit exactly.
  * finite-shot readout (evaluation only): every <Z_q> is replaced by the mean of S single-shot outcomes sampled from
    the exact (or noisy) computational-basis distribution of each input row.
circuit_any(angles, theta, noise=(p1, p2), shots=S, shot_seed=..., **spec) dispatches between them; with neither key it
is quantum_surv_b.circuit. install() points quantum_surv_b.circuit at circuit_any so that HeadB uses it unchanged.
"""
from __future__ import annotations
import torch
from . import quantum_surv_b as qb
from .quantum_surv import _apply_1q, _rx, _ry, _rz, _cnot, C

_exact = qb.circuit


def _u(rho, U, q, n):
    rho = _apply_1q(rho, U, q)
    return _apply_1q(rho, U.conj(), n + q)


def _cx(rho, a, b, n):
    return _cnot(_cnot(rho, a, b), n + a, n + b)


def _depol(rho, q, n, p):
    if p <= 0:
        return rho
    r = torch.movedim(rho, (q + 1, n + q + 1), (-2, -1))
    tr = r[..., 0, 0] + r[..., 1, 1]
    eye = torch.eye(2, dtype=C)
    r = (1 - p) * r + (p / 2) * tr[..., None, None] * eye
    return torch.movedim(r, (-2, -1), (q + 1, n + q + 1))


def probs_dm(angles, theta, p1, p2, n=4, L=2, encoding="rx", reupload=True, ent="ring"):
    """Computational-basis probabilities (N, 2**n) of the noisy circuit."""
    N = angles.shape[0]
    rho = torch.zeros((N,) + (2,) * (2 * n), dtype=C); rho[(slice(None),) + (0,) * (2 * n)] = 1

    def g1(rho, U, q):
        return _depol(_u(rho, U, q, n), q, n, p1)
    for l in range(L):
        if l == 0 or reupload:
            for q in range(n):
                if encoding == "rx":
                    rho = g1(rho, _rx(angles[:, q]), q)
                else:
                    rho = g1(rho, _ry(angles[:, 2 * q]), q); rho = g1(rho, _rz(angles[:, 2 * q + 1]), q)
        for q in range(n):
            rho = g1(rho, _ry(theta[l, q, 0]), q)
            if l < L - 1:
                rho = g1(rho, _rz(theta[l, q, 1]), q)
        for a, b in qb._pairs(n, ent):
            rho = _depol(_depol(_cx(rho, a, b, n), a, n, p2), b, n, p2)
    m = rho.reshape(N, 2 ** n, 2 ** n)
    return torch.diagonal(m, dim1=1, dim2=2).real.clamp(min=0)


def _z_from_probs(p, n):
    bits = torch.tensor([[(i >> (n - 1 - q)) & 1 for q in range(n)] for i in range(2 ** n)], dtype=torch.float64)
    return p @ (1 - 2 * bits)


def circuit_any(angles, theta, n=4, L=2, encoding="rx", reupload=True, ent="ring", obs="z", return_state=False,
                noise=None, shots=None, shot_seed=0):
    if noise is None and shots is None:
        return _exact(angles, theta, n=n, L=L, encoding=encoding, reupload=reupload, ent=ent, obs=obs, return_state=return_state)
    if obs != "z" or return_state:
        raise ValueError("noisy / finite-shot simulation is implemented for <Z_q> readout only")
    if noise is not None:
        p = probs_dm(angles, theta, float(noise[0]), float(noise[1]), n=n, L=L, encoding=encoding, reupload=reupload, ent=ent)
    else:
        psi = _exact(angles, theta, n=n, L=L, encoding=encoding, reupload=reupload, ent=ent, return_state=True)
        p = (psi.abs() ** 2).reshape(angles.shape[0], -1)
    if shots is None:
        return _z_from_probs(p, n)
    g = torch.Generator().manual_seed(int(shot_seed))
    p = p.detach(); p = p / p.sum(1, keepdim=True)
    idx = torch.multinomial(p, int(shots), replacement=True, generator=g)          # (N, S) basis-state indices
    bits = torch.stack([(idx >> (n - 1 - q)) & 1 for q in range(n)], -1).to(torch.float64)
    return (1 - 2 * bits).mean(1)


def install():
    qb.circuit = circuit_any
