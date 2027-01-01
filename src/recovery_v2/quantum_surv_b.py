"""recovery_v2 Stage B: alternative simulated-quantum and classical representation heads inside the B1/A1 survival model.

Classical CPU simulation of ideal (noise-free) state vectors only. Stage 7 code (quantum_surv.py) is left unchanged; this
module reuses its gate primitives.

Trainable circuits (CircuitSpec):
  n qubits, L layers; encoding 'rx' (angle a_q -> RX on qubit q) or 'dense' (2 angles per qubit: RY(a_2q) RZ(a_2q+1), 8 inputs
  on 4 qubits); reupload (encode before every layer) or once; trainable block RY(theta) RZ(theta) (RZ dropped in the last layer:
  provably inert under Z readout); entanglement none | chain | ring (CNOT); readout 'z' (<Z_q>) or 'zz' (<Z_q> and <Z_i Z_j>, i<j).
Fixed (non-trainable) quantum feature maps -> features for the convex survival model:
  'iqp'   : Havlicek-style ZZ feature map, 2 repetitions: H, RZ(2a_i), CNOT-RZ(2(pi-a_i)(pi-a_j))-CNOT on ring pairs; observables Z, ZZ
  'frozen_reupload' : the Q1 circuit with random fixed theta (seeded); observables Z, ZZ
Classical feature maps for the same convex model: 'rff' (random Fourier features cos(Omega x + b)), 'poly2' (x, x_i x_j).
"""
from __future__ import annotations
import itertools, math, os
import numpy as np
import torch
from .quantum_surv import _apply_1q, _rx, _ry, _rz, _cnot, C
from .survival import GRID, DT, _idx, _fit

torch.set_default_dtype(torch.float64)
# Stage H (post hoc): opt-in GPU execution. Default cpu leaves every Stage B result bit-for-bit unchanged.
DEVICE = torch.device(os.environ.get("PHYTOQ_DEVICE", "cpu"))


def _h():
    return torch.tensor([[1, 1], [1, -1]], dtype=C) / math.sqrt(2)


def _pairs(n, ent):
    if ent == "none" or n < 2: return []
    if ent == "all": return list(itertools.combinations(range(n), 2))      # Stage I: CNOT on every pair (i < j)
    p = [(q, q + 1) for q in range(n - 1)]
    return p + ([(n - 1, 0)] if ent == "ring" and n > 2 else [])


def _readout(psi, n, obs):
    N = psi.shape[0]; p = (psi.abs() ** 2).reshape(N, -1)
    bits = torch.tensor([[(i >> (n - 1 - q)) & 1 for q in range(n)] for i in range(2 ** n)], dtype=torch.float64, device=psi.device)
    z = 1 - 2 * bits; out = [p @ z]
    if obs == "zz":
        out.append(p @ torch.stack([z[:, i] * z[:, j] for i, j in itertools.combinations(range(n), 2)], 1))
    return torch.cat(out, 1)


def n_outputs(n, obs):
    return n + (n * (n - 1) // 2 if obs == "zz" else 0)


def circuit(angles, theta, n=4, L=2, encoding="rx", reupload=True, ent="ring", obs="z", return_state=False):
    """angles (N, n) for 'rx' or (N, 2n) for 'dense'; theta (L, n, 2). Exact, differentiable."""
    N = angles.shape[0]
    psi = torch.zeros((N,) + (2,) * n, dtype=C, device=angles.device); psi[(slice(None),) + (0,) * n] = 1
    for l in range(L):
        if l == 0 or reupload:
            for q in range(n):
                if encoding == "rx":
                    psi = _apply_1q(psi, _rx(angles[:, q]), q)
                else:
                    psi = _apply_1q(psi, _ry(angles[:, 2 * q]), q); psi = _apply_1q(psi, _rz(angles[:, 2 * q + 1]), q)
        for q in range(n):
            psi = _apply_1q(psi, _ry(theta[l, q, 0]), q)
            if l < L - 1:
                psi = _apply_1q(psi, _rz(theta[l, q, 1]), q)
        for a, b in _pairs(n, ent):
            psi = _cnot(psi, a, b)
    return psi if return_state else _readout(psi, n, obs)


_PERM = {}


def _apply_1q_dev(psi, U, q):
    """Stage I: single-qubit gate on qubit q. On CUDA the 2x2 update is written elementwise (u00 a + u01 b, u10 a + u11 b),
    about 4-10x faster there than a batched matmul; on the CPU the reference _apply_1q is used unchanged. Agreement 1e-15."""
    if not psi.is_cuda:
        return _apply_1q(psi, U, q)
    p = torch.movedim(psi, q + 1, 1); sh = (p.shape[0],) + (1,) * (p.dim() - 2)
    if U.dim() == 3:
        u00, u01, u10, u11 = (U[:, i, j].reshape(sh) for i, j in ((0, 0), (0, 1), (1, 0), (1, 1)))
    else:
        u00, u01, u10, u11 = U[0, 0], U[0, 1], U[1, 0], U[1, 1]
    a, b = p[:, 0], p[:, 1]
    return torch.movedim(torch.stack([u00 * a + u01 * b, u10 * a + u11 * b], 1), 1, q + 1)


def _cnot_perm(n, ent, device):
    """Basis permutation of one entangling block (CNOTs of _pairs applied in order): psi_out = psi_in[:, perm]."""
    key = (n, ent, str(device))
    if key not in _PERM:
        comb = np.arange(2 ** n)
        for c, t in _pairs(n, ent):
            x = np.arange(2 ** n); cbit = (x >> (n - 1 - c)) & 1
            comb = comb[np.where(cbit == 1, x ^ (1 << (n - 1 - t)), x)]
        _PERM[key] = torch.tensor(comb, device=device)
    return _PERM[key]


def circuit_fast(angles, theta, n=4, L=2, encoding="rx", reupload=True, ent="ring", obs="z", return_state=False):
    """Stage I: the same circuit as `circuit`, simulated with fused single-qubit gates (RZ RY RX composed into one 2x2 per qubit
    and layer) and each entangling block applied as one basis permutation. Identical mathematics; verified against `circuit`
    to 1e-12 (values and gradients) before use. RX encoding only."""
    if encoding != "rx":
        return circuit(angles, theta, n=n, L=L, encoding=encoding, reupload=reupload, ent=ent, obs=obs, return_state=return_state)
    N = angles.shape[0]
    psi = torch.zeros((N,) + (2,) * n, dtype=C, device=angles.device); psi[(slice(None),) + (0,) * n] = 1
    perm = _cnot_perm(n, ent, angles.device) if _pairs(n, ent) else None
    for l in range(L):
        for q in range(n):
            U = _ry(theta[l, q, 0])
            if l < L - 1:
                U = _rz(theta[l, q, 1]) @ U
            if l == 0 or reupload:
                aq = angles[:, l, q] if angles.dim() == 3 else angles[:, q]       # Stage J: (N, L, n) = per-layer angles (q_tf)
                U = U @ _rx(aq)                                                # (N, 2, 2): RZ RY RX(a)
            psi = _apply_1q_dev(psi, U, q)
        if perm is not None:
            psi = psi.reshape(N, -1)[:, perm].reshape((N,) + (2,) * n)
    return psi if return_state else _readout(psi, n, obs)


def meyer_wallach(psi):
    """Meyer-Wallach global entanglement Q in [0,1] of pure states psi (N, 2,...,2): Q = 2(1 - mean_q tr rho_q^2)."""
    N, n = psi.shape[0], psi.dim() - 1; pur = []
    for q in range(n):
        m = psi.movedim(q + 1, 1).reshape(N, 2, -1); rho = m @ m.conj().transpose(1, 2)
        pur.append((rho.abs() ** 2).sum((1, 2)).real)
    return 2 * (1 - torch.stack(pur, 1).mean(1))


def iqp_features(angles, reps=2, ent="ring"):
    N, n = angles.shape
    psi = torch.zeros((N,) + (2,) * n, dtype=C); psi[(slice(None),) + (0,) * n] = 1
    for _ in range(reps):
        for q in range(n):
            psi = _apply_1q(psi, _h(), q); psi = _apply_1q(psi, _rz(2 * angles[:, q]), q)
        for a, b in _pairs(n, ent):
            psi = _cnot(psi, a, b); psi = _apply_1q(psi, _rz(2 * (math.pi - angles[:, a]) * (math.pi - angles[:, b])), b); psi = _cnot(psi, a, b)
    return _readout(psi, n, "zz")


def iqp_state(angles, reps=2, ent="ring"):
    """Stage K2: the IQP feature state of iqp_features (same gates), returned as (N, 2**n) amplitudes."""
    N, n = angles.shape
    psi = torch.zeros((N,) + (2,) * n, dtype=C); psi[(slice(None),) + (0,) * n] = 1
    for _ in range(reps):
        for q in range(n):
            psi = _apply_1q(psi, _h(), q); psi = _apply_1q(psi, _rz(2 * angles[:, q]), q)
        for a, b in _pairs(n, ent):
            psi = _cnot(psi, a, b); psi = _apply_1q(psi, _rz(2 * (math.pi - angles[:, a]) * (math.pi - angles[:, b])), b); psi = _cnot(psi, a, b)
    return psi.reshape(N, -1)


N_LANDMARKS = 300                                                      # IQP fidelity kernel has rank <= 256, so 300 landmarks make it exact


def _landmarks(k, seed=20261211):
    """Stage K2: fixed, data-independent Nystrom landmarks in standardised PC-score space (no leakage across folds)."""
    return np.random.default_rng(seed).normal(size=(N_LANDMARKS, k))


def _qk(A, Bm):
    """Stage K2: IQP fidelity kernel |<psi(a)|psi(b)>|^2 on angles pi tanh(.)."""
    pa = iqp_state(math.pi * torch.tanh(torch.tensor(A))); pb = iqp_state(math.pi * torch.tanh(torch.tensor(Bm)))
    return ((pa.conj() @ pb.T).abs() ** 2).numpy()


def _gk(A, Bm, sigma):
    d2 = ((A[:, None, :] - Bm[None, :, :]) ** 2).sum(-1); return np.exp(-d2 / (2 * sigma ** 2))


def nystrom_features(kind, P):
    """Stage K2: Nystrom features K(P, L) K_LL^{-1/2} for kind in {qk, gk}; eigenvalues below 1e-10 x max dropped."""
    Lm = _landmarks(P.shape[1])
    if kind == "qk":
        kf = _qk
    else:
        dl = np.sqrt(((Lm[:, None] - Lm[None]) ** 2).sum(-1)); sigma = float(np.median(dl[np.triu_indices(len(Lm), 1)]))
        kf = lambda A, Bm: _gk(A, Bm, sigma)
    w, V = np.linalg.eigh(kf(Lm, Lm)); keep = w > 1e-10 * w.max()
    return kf(P, Lm) @ (V[:, keep] / np.sqrt(w[keep]))


def n_effective_theta(L, n, encoding, reupload, ent):
    """Trainable angles that can affect <Z>/<ZZ>: RY in every layer + RZ except the last layer."""
    return L * n + (L - 1) * n


def gate_counts(n=4, L=2, encoding="rx", reupload=True, ent="ring"):
    enc_per = n * (1 if encoding == "rx" else 2); enc = enc_per * (L if reupload else 1)
    rot = L * n + (L - 1) * n; cnot = L * len(_pairs(n, ent))
    depth = L * ((1 if encoding == "rx" else 2) + 2 + max(1, len(_pairs(n, ent)))) - 1
    return dict(encoding_gates=enc, trainable_rotations=rot, cnot=cnot, total=enc + rot + cnot, depth_upper_bound=depth)


# ---------------------------------------------------------------- trainable heads
class HeadB(torch.nn.Module):
    """kind in {lin, tanh, mlp, trig, q, q_frozen, fx_<map>}; q* take a CircuitSpec dict.
    fx_<map>: fixed, non-trainable feature map of the PC scores (fixed_features); only the linear readout is trained (convex)."""

    def __init__(self, kind, k, spec=None, seed=0):
        super().__init__()
        g = torch.Generator().manual_seed(seed)
        self.kind, self.k, self.spec = kind, k, spec or {}
        fx = kind.startswith("fx_")
        self.s = torch.nn.Parameter(torch.ones(k), requires_grad=not fx); self.c = torch.nn.Parameter(torch.zeros(k), requires_grad=not fx)
        self.fixed_scale = self.spec.get("fixed_scale")
        if self.spec.get("tf"):                                               # Stage J: trainable-frequency re-uploading
            L_ = self.spec.get("L", 2)
            self.s = torch.nn.Parameter(torch.ones(L_, k)); self.c = torch.nn.Parameter(torch.zeros(L_, k))
        if self.fixed_scale is not None:
            self.s.requires_grad_(False); self.s.data.fill_(float(self.fixed_scale))
        if kind == "mlp":
            self.A = torch.nn.Parameter(0.5 * torch.randn(k, k, generator=g) / math.sqrt(k))
        if kind == "mlp16":                                                   # Stage I: one hidden layer of 16 tanh units
            self.A = torch.nn.Parameter(0.5 * torch.randn(16, k, generator=g) / math.sqrt(k)); self.a0 = torch.nn.Parameter(torch.zeros(16))
        if kind in ("trig_full", "trig_pair", "trig_rp24"):                   # Stage I/J: products of per-input harmonics {1, cos, sin, cos2, sin2}
            j = torch.tensor(list(itertools.product(range(5), repeat=k)))      # column order of the outer product (first input slowest)
            order = (j > 0).sum(1)
            keep = (order >= 1) & (order <= 2) if kind == "trig_pair" else (order >= 1)
            self.register_buffer("_cols", torch.nonzero(keep).flatten())
            if kind == "trig_rp24":                                           # Stage J: parameter-matched random projection (624 -> 24)
                gp = torch.Generator().manual_seed(20261211)
                self.register_buffer("_proj", torch.randn(int(keep.sum()), 24, generator=gp) / math.sqrt(float(keep.sum())))
        if kind.startswith("q"):
            n, L = self.spec.get("n", 4), self.spec.get("L", 2)
            self.theta = torch.nn.Parameter(0.1 * torch.randn(L, n, 2, generator=g), requires_grad=(kind == "q"))
        if fx:
            self.out_dim = fixed_features(kind[3:], np.zeros((2, k))).shape[1]
        else:
            self.out_dim = {"trig": 4 * k, "mlp16": 16}.get(kind, n_outputs(self.spec.get("n", 4), self.spec.get("obs", "z")) if kind.startswith("q") else k)
            if kind in ("trig_full", "trig_pair"): self.out_dim = int(self._cols.numel())
            if kind == "trig_rp24": self.out_dim = 24

    def forward(self, x):
        if self.kind.startswith("fx_"):
            xn = x.detach().cpu().numpy(); key = hash(xn.tobytes())
            if getattr(self, "_cache_key", None) != key:
                self._cache_key, self._cache = key, torch.tensor(fixed_features(self.kind[3:], xn), device=x.device)
            return self._cache
        if self.spec.get("tf"):
            a = math.pi * torch.tanh(x[:, None, :] * self.s + self.c)          # (N, L, k)
            sp = {k: v for k, v in self.spec.items() if k not in ("fixed_scale", "fast", "tf")}
            return circuit_fast(a, self.theta, **sp)
        u = x * self.s + self.c
        if self.kind == "lin": return u
        if self.kind == "tanh": return torch.tanh(u)
        if self.kind == "mlp":
            t = torch.tanh(u); return torch.tanh(t @ self.A.T + t)
        if self.kind == "mlp16":
            return torch.tanh(torch.tanh(u) @ self.A.T + self.a0)
        a = math.pi * torch.tanh(u)
        if self.kind in ("trig_full", "trig_pair", "trig_rp24"):
            Bq = torch.stack([torch.ones_like(a), torch.cos(a), torch.sin(a), torch.cos(2 * a), torch.sin(2 * a)], -1)   # (N, k, 5)
            F = Bq[:, 0]
            for q in range(1, a.shape[1]):
                F = (F[:, :, None] * Bq[:, q, None, :]).reshape(a.shape[0], -1)
            F = F[:, self._cols]
            return F @ self._proj if self.kind == "trig_rp24" else F
        if self.kind == "trig":
            return torch.cat([torch.sin(a), torch.cos(a), torch.sin(2 * a), torch.cos(2 * a)], 1)
        sp = {k: v for k, v in self.spec.items() if k not in ("fixed_scale", "fast")}
        return (circuit_fast if self.spec.get("fast") else circuit)(a, self.theta, **sp)

    def contract_forward(self, x, w):
        """Stage J (opt-in, spec 'contract'): w . F(a) for trig_full / trig_rp24 by tensor contraction, without materialising the
        N x 625 feature matrix (identical to head(x) @ w within 2e-14; about 8x faster on the CPU)."""
        a = math.pi * torch.tanh(x * self.s + self.c)
        Bq = torch.stack([torch.ones_like(a), torch.cos(a), torch.sin(a), torch.cos(2 * a), torch.sin(2 * a)], -1)
        we = self._proj @ w if self.kind == "trig_rp24" else w
        W = torch.zeros(5 ** self.k, dtype=we.dtype, device=we.device).index_put((self._cols,), we).reshape((5,) * self.k)
        t = W
        for q in range(self.k - 1, 0, -1):
            t = torch.einsum("n" + "abcdefgh"[q] + ",n" + "abcdefgh"[:q + 1] + "->n" + "abcdefgh"[:q], Bq[:, q], t) if q < self.k - 1 else \
                torch.einsum("n" + "abcdefgh"[q] + "," + "abcdefgh"[:q + 1] + "->n" + "abcdefgh"[:q], Bq[:, q], t)
        return (Bq[:, 0] * t).sum(1)

    def penalised(self):
        return [self.A] if self.kind in ("mlp", "mlp16") else []

    def n_effective(self):
        if self.kind.startswith("fx_"):
            return self.out_dim
        n = (self.k if self.fixed_scale is not None else 2 * self.k) + self.out_dim + (self.k ** 2 if self.kind == "mlp" else 0) + (16 * self.k + 16 if self.kind == "mlp16" else 0)
        if self.spec.get("tf"):
            n += 2 * self.k * (self.spec.get("L", 2) - 1)                      # Stage J: per-layer scale and shift
        if self.kind == "q":
            sp = self.spec; n += n_effective_theta(sp.get("L", 2), sp.get("n", 4), sp.get("encoding", "rx"), sp.get("reupload", True), sp.get("ent", "ring"))
        return n


def fixed_features(kind, P, seed=20261211):
    """Deterministic feature maps of standardised PC scores P (N, k) -> numpy (N, m)."""
    x = torch.tensor(P)
    a = math.pi * torch.tanh(x)
    if kind == "iqp":
        if P.shape[1] != 4: raise ValueError("iqp map defined for 4 inputs")
        return iqp_features(a).numpy()
    if kind == "frozen_reupload":
        g = torch.Generator().manual_seed(seed); th = 0.1 * torch.randn(2, P.shape[1], 2, generator=g)
        return circuit(a, th, n=P.shape[1], L=2, obs="zz").numpy()
    if kind == "frozen_reupload_wide":
        g = torch.Generator().manual_seed(seed); th = math.pi * (2 * torch.rand(2, P.shape[1], 2, generator=g) - 1)
        return circuit(a, th, n=P.shape[1], L=2, obs="zz").numpy()
    if kind == "rff":
        rng = np.random.default_rng(seed); m = n_outputs(P.shape[1], "zz")
        Om = rng.normal(size=(P.shape[1], m)); b = rng.uniform(0, 2 * np.pi, m)
        return np.cos(P @ Om + b)
    if kind == "rff200":                                                      # Stage I: Gaussian-kernel random Fourier features
        rng = np.random.default_rng(seed + 200); m = 200
        Om = rng.normal(size=(P.shape[1], m)); b = rng.uniform(0, 2 * np.pi, m)
        return np.sqrt(2.0 / m) * np.cos(P @ Om + b)
    if kind in ("qk", "gk"):                                                  # Stage K2: quantum (IQP fidelity) / Gaussian kernel, Nystrom
        return nystrom_features(kind, np.asarray(P, float))
    if kind == "poly2":
        cols = [P[:, i] for i in range(P.shape[1])] + [P[:, i] * P[:, j] for i, j in itertools.combinations_with_replacement(range(P.shape[1]), 2)]
        return np.column_stack(cols)
    raise ValueError(kind)


class PCA:
    """PCA of standardised covariates fitted on training rows (deterministic sign); scores scaled to unit variance."""

    def fit(self, Z, k):
        self.mu, self.sd = Z.mean(0), Z.std(0) + 1e-9; X = (Z - self.mu) / self.sd
        self.m = X.mean(0); U, S, Vt = np.linalg.svd(X - self.m, full_matrices=False)
        Vt = Vt * np.sign(Vt[:, :1]); self.V = Vt[:k].T; self.psd = ((X - self.m) @ self.V).std(0)
        self.evr = float((S[:k] ** 2).sum() / (S ** 2).sum()); return self

    def transform(self, Z):
        return (((Z - self.mu) / self.sd) - self.m) @ self.V / self.psd


class StdScores:
    """Stage J: the first k columns of Z, standardised on the training rows (no rotation); drop-in for PCA."""

    def fit(self, Z, k):
        self.k = k; self.mu, self.sd = Z[:, :k].mean(0), Z[:, :k].std(0) + 1e-9; self.evr = 1.0; return self

    def transform(self, Z):
        return (Z[:, :self.k] - self.mu) / self.sd


class HeadSurv:
    """B1_tv / A1_tv survival model: log-hazard = baseline + design + [linear RGB if mode='add'] + head(P)'w,
    with P = fold-fitted k-PC scores. Penalty l2 on design, linear RGB, readout, mlp matrix, spline 2nd differences."""

    def __init__(self, kind, design, head_kind, spec=None, mode="add", k=4, l2=1.0, seed=0, iters=300, pca=True):
        self.kind, self.d, self.hk, self.spec, self.mode, self.k, self.l2, self.seed, self.iters = kind, design, head_kind, spec, mode, k, l2, seed, iters
        self.use_pca = pca                                                    # Stage J: pca=False -> standardised inputs, no rotation

    def _H0(self):
        logh = self._B @ self.b
        return torch.cat([torch.zeros(1, device=logh.device), torch.cumsum(torch.exp(logh[:-1]) * DT, 0)])

    def _lin(self, X, Zs, P):
        lin = X @ self.g + (self.head.contract_forward(P, self.w) if (self.spec or {}).get("contract") else self.head(P) @ self.w)
        return lin + Zs @ self.dz if self.mode == "add" else lin

    def _prep(self, Z):
        return torch.tensor((Z - self.mu) / self.sd, device=DEVICE), torch.tensor(self.pca.transform(Z), device=DEVICE)

    def fit(self, rows, Z, meta_rows):
        self.mu, self.sd = Z.mean(0), Z.std(0) + 1e-9; self.pca = PCA().fit(Z, self.k) if self.use_pca else StdScores().fit(Z, self.k)
        dv = DEVICE
        Zs, P = self._prep(Z); X = torch.tensor(self.d.X(meta_rows), device=dv)
        self._B = torch.tensor(self.d.spl.transform(GRID[:, None]), device=dv)
        self.b = torch.full((self._B.shape[1],), -3.0, device=dv, requires_grad=True)
        self.g = torch.zeros(X.shape[1], device=dv, requires_grad=True); self.dz = torch.zeros(Zs.shape[1], device=dv, requires_grad=True)
        self.head = HeadB(self.hk, self.k, self.spec, seed=self.seed).to(dv)     # initial values drawn on the cpu, then moved
        gw = torch.Generator().manual_seed(self.seed + 1000)
        self.w = (0.1 * torch.randn(self.head.out_dim, generator=gw)).to(dv).requires_grad_(True)
        ia, ib = torch.tensor(_idx(rows.ta), device=dv), torch.tensor(_idx(rows.tb), device=dv)
        gap = torch.tensor((rows.tb - rows.ta).to_numpy(), device=dv); y = torch.tensor(rows.y.to_numpy(float), device=dv)
        params = [self.b, self.g, self.w] + ([self.dz] if self.mode == "add" else []) + [p for p in self.head.parameters() if p.requires_grad]

        def loss():
            lin = self._lin(X, Zs, P)
            if self.kind == "B1_tv":
                H0 = self._H0(); lam = torch.exp(lin.clamp(max=20)) * (H0[ib] - H0[ia]).clamp(min=1e-12)
            else:
                lam = gap * torch.exp((self._B[ia] @ self.b + lin).clamp(max=20))
            nll = -(y * torch.log(-torch.expm1(-lam) + 1e-12) - (1 - y) * lam).sum()
            pen = (self.g ** 2).sum() + (self.dz ** 2).sum() + (torch.diff(self.b, n=2) ** 2).sum() + (self.w ** 2).sum() \
                + sum((p ** 2).sum() for p in self.head.penalised())
            return nll + self.l2 * pen
        self._loss, self._params = loss, params
        self.train_obj = _fit(params, loss, iters=self.iters)
        self.train_nll_per_leaf = float(-self.interval_loglik(rows, Z, meta_rows).sum() / rows.leaf_UID.nunique())
        return self

    @torch.no_grad()
    def _lam(self, ta, tb, Z, meta):
        Zs, P = self._prep(Z); lin = self._lin(torch.tensor(self.d.X(meta), device=DEVICE), Zs, P).cpu().numpy()
        if self.kind == "B1_tv":
            H0 = self._H0().cpu().numpy(); return np.exp(lin) * np.clip(H0[_idx(tb)] - H0[_idx(ta)], 0, None)
        logh = (self._B @ self.b).cpu().numpy(); day_first = _idx(np.floor(GRID))
        rate = np.exp(logh[day_first]); cum = np.concatenate([[0], np.cumsum(rate[:-1] * DT)])
        return np.exp(lin) * np.clip(cum[_idx(tb)] - cum[_idx(ta)], 0, None)

    def interval_loglik(self, rows, Z, meta_rows):
        lam = self._lam(rows.ta.to_numpy(), rows.tb.to_numpy(), Z, meta_rows); y = rows.y.to_numpy()
        return np.where(y == 1, np.log(-np.expm1(-lam) + 1e-12), -lam)

    def risk(self, t0, k, Z, meta):
        t0 = np.asarray(t0, float); return -np.expm1(-self._lam(t0, t0 + k, Z, meta))
