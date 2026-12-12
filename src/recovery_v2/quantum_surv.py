"""recovery_v2 Stage 7: simulated variational quantum circuit (VQC) as a representation head inside the frozen B1/A1
time-varying survival reference (src/recovery_v2/survival.py::TVModel).

Everything here is classical CPU simulation of an ideal (noise-free) 4-qubit state vector. No quantum hardware.

Circuit (identical to src/models/quantum_layers.py::VariationalQuantumTransform with final_rz=False, reupload=True,
entanglement='ring'): per layer l = 1..L: RX(a_q) on every qubit, RY(theta[l,q,0]), RZ(theta[l,q,1]) (skipped in the last
layer: provably no effect on <Z>), CNOT ring 0->1->2->3->0. Readout <Z_q>, q = 0..3. Angles a = pi * tanh(W z + c).

Heads h(z) -> R^m entering the log-hazard as h(z)'w:
  lin    : h = W z                                  (rank-4 linear; with linear readout this is a linear model in z)
  tanh   : h = tanh(W z + c)                        (encoding nonlinearity only; v1 'noVQC' analogue)
  mlp    : h = tanh(A u + u), u = tanh(W z + c)     (one residual 4x4 layer; parameter-matched classical control)
  trig   : h = [sin a, cos a, sin 2a, cos 2a]       (classical Fourier features of the same per-qubit frequencies)
  vqc    : h = <Z>(a; theta), theta trained
  vqc_frozen : same, theta fixed at its random initialisation (tests whether training the circuit matters)
Mode 'replace': log-hazard = baseline + design + h(z)'w.  Mode 'add': ... + z'dz (full linear RGB) + h(z)'w.
"""
from __future__ import annotations
import math
import numpy as np
import torch
from .survival import GRID, DT, _idx, _fit

torch.set_default_dtype(torch.float64)
C = torch.complex128


# ---------------------------------------------------------------- state-vector simulator (batched, differentiable)
def _apply_1q(psi, U, q):
    """psi (N, 2,...,2); U (N,2,2) per-sample or (2,2) shared, acting on qubit q."""
    psi = torch.movedim(psi, q + 1, -1); shp = psi.shape
    flat = psi.reshape(shp[0], -1, 2)
    flat = torch.einsum("nkj,nij->nki", flat, U) if U.dim() == 3 else flat @ U.transpose(0, 1)
    return torch.movedim(flat.reshape(shp), -1, q + 1)


def _rx(a):
    c, s = torch.cos(a / 2).to(C), torch.sin(a / 2).to(C)
    return torch.stack([torch.stack([c, -1j * s], -1), torch.stack([-1j * s, c], -1)], -2)


def _ry(a):
    c, s = torch.cos(a / 2).to(C), torch.sin(a / 2).to(C)
    return torch.stack([torch.stack([c, -s], -1), torch.stack([s, c], -1)], -2)


def _rz(a):
    e = torch.exp(-0.5j * a.to(C)); z = torch.zeros_like(e)
    return torch.stack([torch.stack([e, z], -1), torch.stack([z, e.conj()], -1)], -2)


def _cnot(psi, c, t):
    """Flip target t where control c = 1 (axes offset by the batch axis)."""
    psi = psi.clone()
    idx1 = [slice(None)] * psi.dim(); idx1[c + 1] = 1
    sub = psi[tuple(idx1)]                                   # control=1 slice; target axis shifts if t > c
    tt = t + 1 - (1 if t > c else 0)
    psi[tuple(idx1)] = torch.flip(sub, dims=[tt])
    return psi


def vqc_expz(angles: torch.Tensor, theta: torch.Tensor, final_rz: bool = False, ring: bool = True) -> torch.Tensor:
    """angles (N, n) in radians; theta (L, n, 2). Returns <Z_q> (N, n). Exact, differentiable."""
    N, n = angles.shape; L = theta.shape[0]
    psi = torch.zeros((N,) + (2,) * n, dtype=C); psi[(slice(None),) + (0,) * n] = 1
    for l in range(L):
        for q in range(n):
            psi = _apply_1q(psi, _rx(angles[:, q]), q)
        for q in range(n):
            psi = _apply_1q(psi, _ry(theta[l, q, 0]), q)
            if final_rz or l < L - 1:
                psi = _apply_1q(psi, _rz(theta[l, q, 1]), q)
        for q in range(n - 1):
            psi = _cnot(psi, q, q + 1)
        if ring and n > 2:
            psi = _cnot(psi, n - 1, 0)
    p = (psi.abs() ** 2).reshape(N, -1)
    bits = torch.tensor([[(i >> (n - 1 - q)) & 1 for q in range(n)] for i in range(2 ** n)], dtype=torch.float64)
    return p @ (1 - 2 * bits)


# ---------------------------------------------------------------- heads
class Head(torch.nn.Module):
    def __init__(self, kind: str, d_in: int, m: int = 4, n_layers: int = 2, seed: int = 0):
        super().__init__()
        g = torch.Generator().manual_seed(seed)
        self.kind, self.m = kind, m
        assert d_in == m, "heads act on m fixed inputs (fold-fitted PCA scores)"
        self.s = torch.nn.Parameter(torch.ones(m))
        self.c = torch.nn.Parameter(torch.zeros(m))
        if kind == "mlp":
            self.A = torch.nn.Parameter(0.5 * torch.randn(m, m, generator=g) / math.sqrt(m))
        if kind.startswith("vqc"):
            self.theta = torch.nn.Parameter(0.1 * torch.randn(n_layers, m, 2, generator=g),
                                            requires_grad=(kind == "vqc"))
        self.out_dim = 4 * m if kind == "trig" else m

    def forward(self, z):
        u = z * self.s + self.c
        if self.kind == "lin":
            return u
        if self.kind == "tanh":
            return torch.tanh(u)
        if self.kind == "mlp":
            t = torch.tanh(u); return torch.tanh(t @ self.A.T + t)
        a = math.pi * torch.tanh(u)
        if self.kind == "trig":
            return torch.cat([torch.sin(a), torch.cos(a), torch.sin(2 * a), torch.cos(2 * a)], 1)
        return vqc_expz(a, self.theta)

    def penalised(self):
        return [p for n, p in self.named_parameters() if n == "A" and p.requires_grad]

    def n_params(self, effective=True):
        n = sum(p.numel() for p in self.parameters() if p.requires_grad)
        if effective and self.kind == "vqc":
            n -= self.m                                      # last-layer RZ angles are not even created as gates
        return n


class HeadTVModel:
    """TVModel with an optional nonlinear head on the image covariates. head=None reproduces TVModel exactly."""

    def __init__(self, kind, design, head_kind=None, mode="replace", l2=1.0, seed=0, iters=300, k=4):
        self.kind, self.d, self.head_kind, self.mode, self.l2, self.seed, self.iters, self.k = kind, design, head_kind, mode, l2, seed, iters, k

    def _P(self, Zs):
        """Head inputs: first k principal components of the standardised image covariates (fitted on training rows), unit variance."""
        return (Zs - self.pc_mu) @ self.pc_V / self.pc_sd

    def _H0(self):
        logh = self._B @ self.b
        return torch.cat([torch.zeros(1), torch.cumsum(torch.exp(logh[:-1]) * DT, 0)])

    def _lin(self, X, Zs):
        lin = X @ self.g
        if self.head is None or self.mode == "add":
            lin = lin + Zs @ self.dz
        if self.head is not None:
            lin = lin + self.head(self._P(Zs)) @ self.w
        return lin

    def fit(self, rows, Z, meta_rows):
        self.mu, self.sd = Z.mean(0), Z.std(0) + 1e-9
        Zs = torch.tensor((Z - self.mu) / self.sd); X = torch.tensor(self.d.X(meta_rows))
        self._B = torch.tensor(self.d.spl.transform(GRID[:, None]))
        self.b = torch.full((self._B.shape[1],), -3.0, requires_grad=True)
        self.g = torch.zeros(X.shape[1], requires_grad=True); self.dz = torch.zeros(Zs.shape[1], requires_grad=True)
        if self.head_kind:
            self.pc_mu = Zs.mean(0); U, S_, Vt = torch.linalg.svd(Zs - self.pc_mu, full_matrices=False)
            Vt = Vt * torch.sign(Vt[:, :1])                    # deterministic sign
            self.pc_V = Vt[:self.k].T; self.pc_sd = ((Zs - self.pc_mu) @ self.pc_V).std(0)
            self.pc_evr = float((S_[:self.k] ** 2).sum() / (S_ ** 2).sum())
        self.head = Head(self.head_kind, self.k, m=self.k, seed=self.seed) if self.head_kind else None
        if self.head is not None:
            gw = torch.Generator().manual_seed(self.seed + 1000)
            self.w = (0.1 * torch.randn(self.head.out_dim, generator=gw)).requires_grad_(True)
        ia, ib = torch.tensor(_idx(rows.ta)), torch.tensor(_idx(rows.tb))
        gap = torch.tensor((rows.tb - rows.ta).to_numpy()); y = torch.tensor(rows.y.to_numpy(float))
        params = [self.b, self.g] + ([self.dz] if (self.head is None or self.mode == "add") else [])
        if self.head is not None:
            params += [self.w] + [p for p in self.head.parameters() if p.requires_grad]
        if self.head is not None and self.head_kind.startswith("vqc"):
            self.theta0 = self.head.theta.detach().clone()

        def loss():
            lin = self._lin(X, Zs)
            if self.kind == "B1_tv":
                H0 = self._H0(); lam = torch.exp(lin.clamp(max=20)) * (H0[ib] - H0[ia]).clamp(min=1e-12)
            else:
                lam = gap * torch.exp((self._B[ia] @ self.b + lin).clamp(max=20))
            nll = -(y * torch.log(-torch.expm1(-lam) + 1e-12) - (1 - y) * lam).sum()
            pen = (self.g ** 2).sum() + (self.dz ** 2).sum() + (torch.diff(self.b, n=2) ** 2).sum()
            if self.head is not None:
                pen = pen + (self.w ** 2).sum() + sum((p ** 2).sum() for p in self.head.penalised())
            return nll + self.l2 * pen
        self._loss = loss
        named = {"baseline": [self.b], "design": [self.g]}
        if self.head is None or self.mode == "add":
            named["linear_rgb"] = [self.dz]
        if self.head is not None:
            named["readout"] = [self.w]
            for n, p in self.head.named_parameters():
                if p.requires_grad:
                    named.setdefault({"s": "input_scale_shift", "c": "input_scale_shift"}.get(n, n), []).append(p)

        def gnorms():
            for p in params:
                p.grad = None
            loss().backward()
            out = {k: float(torch.sqrt(sum((p.grad ** 2).sum() for p in v))) for k, v in named.items()}
            for p in params:
                p.grad = None
            return out
        self.grad_init = gnorms()
        self.train_nll = _fit(params, loss, iters=self.iters)
        self.grad_final = gnorms()
        if self.head is not None and self.head_kind == "vqc":
            self.theta_change = float((self.head.theta.detach() - self.theta0).norm())
            self.theta_change_effective = float((self.head.theta.detach() - self.theta0)[:, :, 0].norm() ** 2
                                                + (self.head.theta.detach() - self.theta0)[:-1, :, 1].norm() ** 2) ** 0.5
        return self

    @torch.no_grad()
    def _lam(self, ta, tb, Z, meta):
        lin = self._lin(torch.tensor(self.d.X(meta)), torch.tensor((Z - self.mu) / self.sd)).numpy()
        if self.kind == "B1_tv":
            H0 = self._H0().numpy(); return np.exp(lin) * np.clip(H0[_idx(tb)] - H0[_idx(ta)], 0, None)
        logh = (self._B @ self.b).numpy(); day_first = _idx(np.floor(GRID))
        rate = np.exp(logh[day_first]); cum = np.concatenate([[0], np.cumsum(rate[:-1] * DT)])
        return np.exp(lin) * np.clip(cum[_idx(tb)] - cum[_idx(ta)], 0, None)

    def interval_loglik(self, rows, Z, meta_rows):
        lam = self._lam(rows.ta.to_numpy(), rows.tb.to_numpy(), Z, meta_rows); y = rows.y.to_numpy()
        return np.where(y == 1, np.log(-np.expm1(-lam) + 1e-12), -lam)

    def risk(self, t0, k, Z, meta):
        t0 = np.asarray(t0, float); return -np.expm1(-self._lam(t0, t0 + k, Z, meta))
