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
    rho = qb._apply_1q_dev(rho, U, q)             # reference _apply_1q on the CPU; elementwise form on CUDA (Stage I, 1e-15)
    return qb._apply_1q_dev(rho, U.conj(), n + q)


def _cx(rho, a, b, n):
    return _cnot(_cnot(rho, a, b), n + a, n + b)


def _depol(rho, q, n, p):
    if p <= 0:
        return rho
    r = torch.movedim(rho, (q + 1, n + q + 1), (-2, -1))
    tr = r[..., 0, 0] + r[..., 1, 1]
    eye = torch.eye(2, dtype=C, device=rho.device)
    r = (1 - p) * r + (p / 2) * tr[..., None, None] * eye
    return torch.movedim(r, (-2, -1), (q + 1, n + q + 1))


def _ampdamp(rho, q, n, g):
    """Stage I: amplitude damping of strength g on qubit q (Kraus K0 = diag(1, sqrt(1-g)), K1 = sqrt(g)|0><1|)."""
    if g <= 0:
        return rho
    r = torch.movedim(rho, (q + 1, n + q + 1), (-2, -1)); f = (1 - g) ** 0.5
    r00 = r[..., 0, 0] + g * r[..., 1, 1]; r11 = (1 - g) * r[..., 1, 1]
    r = torch.stack([torch.stack([r00, f * r[..., 0, 1]], -1), torch.stack([f * r[..., 1, 0], r11], -1)], -2)
    return torch.movedim(r, (-2, -1), (q + 1, n + q + 1))


def probs_dm(angles, theta, p1, p2, n=4, L=2, encoding="rx", reupload=True, ent="ring", gamma=0.0):
    """Computational-basis probabilities (N, 2**n) of the noisy circuit (depolarizing p1/p2; Stage I: amplitude damping gamma
    after every gate on the acted-on qubits)."""
    N = angles.shape[0]
    rho = torch.zeros((N,) + (2,) * (2 * n), dtype=C, device=angles.device); rho[(slice(None),) + (0,) * (2 * n)] = 1

    def g1(rho, U, q):
        return _ampdamp(_depol(_u(rho, U, q, n), q, n, p1), q, n, gamma)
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
            rho = _ampdamp(_ampdamp(rho, a, n, gamma), b, n, gamma)
    m = rho.reshape(N, 2 ** n, 2 ** n)
    return torch.diagonal(m, dim1=1, dim2=2).real.clamp(min=0)


def _z_from_probs(p, n):
    bits = torch.tensor([[(i >> (n - 1 - q)) & 1 for q in range(n)] for i in range(2 ** n)], dtype=torch.float64, device=p.device)
    return p @ (1 - 2 * bits)


def circuit_any(angles, theta, n=4, L=2, encoding="rx", reupload=True, ent="ring", obs="z", return_state=False,
                noise=None, shots=None, shot_seed=0, gamma=None, readout=None):
    """Stage I additions: gamma = amplitude damping strength (density matrix); readout = symmetric bit-flip probability
    of every measured qubit (exact readout: <Z> -> (1 - 2e)<Z>; with shots each outcome bit is flipped with probability e)."""
    if noise is None and shots is None and gamma is None and readout is None:
        return _exact(angles, theta, n=n, L=L, encoding=encoding, reupload=reupload, ent=ent, obs=obs, return_state=return_state)
    if obs != "z" or return_state:
        raise ValueError("noisy / finite-shot simulation is implemented for <Z_q> readout only")
    if noise is not None or gamma is not None:
        p1, p2 = (0.0, 0.0) if noise is None else (float(noise[0]), float(noise[1]))
        p = probs_dm(angles, theta, p1, p2, n=n, L=L, encoding=encoding, reupload=reupload, ent=ent, gamma=float(gamma or 0.0))
    else:
        psi = _exact(angles, theta, n=n, L=L, encoding=encoding, reupload=reupload, ent=ent, return_state=True)
        p = (psi.abs() ** 2).reshape(angles.shape[0], -1)
    e = float(readout or 0.0)
    if shots is None:
        return (1 - 2 * e) * _z_from_probs(p, n)
    g = torch.Generator().manual_seed(int(shot_seed))
    dev = p.device; p = p.detach().cpu(); p = p / p.sum(1, keepdim=True)        # sample on the cpu: same draws on every device
    idx = torch.multinomial(p, int(shots), replacement=True, generator=g)          # (N, S) basis-state indices
    bits = torch.stack([(idx >> (n - 1 - q)) & 1 for q in range(n)], -1).to(torch.float64)
    if e > 0:
        bits = (bits + (torch.rand(bits.shape, generator=g) < e).to(torch.float64)) % 2
    return (1 - 2 * bits).mean(1).to(dev)


def install():
    qb.circuit = circuit_any
