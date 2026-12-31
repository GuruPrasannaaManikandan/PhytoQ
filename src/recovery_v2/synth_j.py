"""recovery_v2 Stage J (POST HOC, doc 39): controlled synthetic survival data in the exact interval format of the real model.

Construction (doc 39 §J1)
  covariates   x ~ N(0, S), S = (1 - rho) I + rho 11', p = 4, fixed per leaf
  hazard       h(u | x) = h0(u) exp{f(x)} on calendar time u in [140, 190]; H0(u) = ((u - 135) / 20)^3 (Weibull, shape 3)
  entry        e ~ U(140, 165) (delayed entry); given survival to e: H0(T) = H0(e) + E exp(-f(x)), E ~ Exp(1)
  inspections  daily from e for at most FOLLOW = 20 days (and <= 190); interval censoring between consecutive inspections
  dropout      C - e ~ Exp(rate) (random) or Exp(rate exp(0.8 x1)) (covariate-dependent); last inspection <= C
               rate calibrated by bisection to a target censoring fraction on a fixed 20,000-leaf pilot draw
  signal       f rescaled to population SD = snr (estimated on 100,000 draws of x)
Rows: (leaf_UID, ta, tb, y) with the leaf's covariates in Z (one row per interval), as run_stageB_architectures._split gives
them; leaves without a full inspection interval are dropped (as in the real cohort).
"""
from __future__ import annotations
import itertools, math
import numpy as np
import pandas as pd
import torch

T0, TMAX, FOLLOW, LAM, K = 135.0, 190.0, 20, 20.0, 3.0
MECHANISMS = ("linear", "additive", "pair_sparse", "pair_dense", "high_sparse", "high_dense", "teacher")


def _H0(u):
    return ((np.asarray(u) - T0) / LAM) ** K


def _H0inv(h):
    return T0 + LAM * np.asarray(h) ** (1.0 / K)


def raw_f(mech, x, teacher_seed=20261211):
    x1, x2, x3, x4 = x.T
    if mech == "linear":
        return x @ np.array([1.0, -0.8, 0.6, 0.4])
    if mech == "additive":
        return np.sin(1.5 * x1) + np.tanh(2 * x2) - 0.5 * x3 ** 2 + 0.5 * np.cos(2 * x4)
    if mech == "pair_sparse":
        return x1 * x2 - x3 * x4
    if mech == "pair_dense":
        w = np.random.default_rng(101).normal(size=6)
        return sum(wk * x[:, i] * x[:, j] for wk, (i, j) in zip(w, itertools.combinations(range(4), 2)))
    if mech == "high_sparse":
        return x1 * x2 * x3
    if mech == "high_dense":
        w = np.random.default_rng(102).normal(size=5)
        trip = [x[:, i] * x[:, j] * x[:, k] for i, j, k in itertools.combinations(range(4), 3)]
        return sum(wk * t for wk, t in zip(w[:4], trip)) + w[4] * x1 * x2 * x3 * x4
    if mech == "teacher":                                   # a random baseline circuit: inside the circuit's function class
        from .quantum_surv_b import circuit
        g = torch.Generator().manual_seed(teacher_seed)
        th = math.pi * (2 * torch.rand(2, 4, 2, generator=g, dtype=torch.float64) - 1)
        w = torch.randn(4, generator=g, dtype=torch.float64)
        with torch.no_grad():
            a = math.pi * torch.tanh(torch.tensor(x, dtype=torch.float64))
            return np.concatenate([(circuit(c, th) @ w).numpy() for c in torch.split(a, 50000)])
    raise ValueError(mech)


class Scenario:
    def __init__(self, mech, snr=0.75, rho=0.0, cens=0.30, cmech="random", mean=0.0, scale=1.0):
        self.mech, self.snr, self.rho, self.cens, self.cmech, self.mean, self.scale = mech, snr, rho, cens, cmech, mean, scale
        xs = self._x(np.random.default_rng(7), 100000, ref=True)
        fr = raw_f(mech, xs); self.mu_f, self.sd_f = float(fr.mean()), float(fr.std())
        self.rate = self._calibrate() if cens > 0.06 else 0.0

    def _x(self, rng, n, ref=False):
        S = (1 - self.rho) * np.eye(4) + self.rho * np.ones((4, 4))
        z = rng.multivariate_normal(np.zeros(4), S, size=n)
        return z if ref else self.mean + self.scale * z

    def f(self, x):
        return self.snr * (raw_f(self.mech, x) - self.mu_f) / self.sd_f

    def _draw(self, rng, n, rate):
        x = self._x(rng, n); f = self.f(x)
        e = rng.uniform(140.0, 165.0, n)
        T = _H0inv(_H0(e) + rng.exponential(size=n) * np.exp(-f))
        if rate > 0:
            r = rate * (np.exp(0.8 * x[:, 0]) if self.cmech == "covariate" else 1.0)
            C = e + rng.exponential(size=n) / r
        else:
            C = np.full(n, np.inf)
        return x, f, e, T, C

    def _cens_frac(self, rate, n=20000):
        x, f, e, T, C = self._draw(np.random.default_rng(11), n, rate)
        last = np.minimum(np.minimum(e + FOLLOW, TMAX), C)
        return float((T > np.floor(last - e) + e).mean())

    def _calibrate(self):
        lo, hi = 0.0, 5.0
        for _ in range(40):
            mid = (lo + hi) / 2
            (lo, hi) = (mid, hi) if self._cens_frac(mid) < self.cens else (lo, mid)
        return (lo + hi) / 2

    def sample(self, n, seed):
        """Returns rows (DataFrame: leaf_UID, ta, tb, y), Z (n_rows x 4), leaves (DataFrame: leaf_UID, x1..x4, f, event)."""
        rng = np.random.default_rng(seed)
        x, f, e, T, C = self._draw(rng, n, self.rate)
        rows, keep = [], []
        for i in range(n):
            nlast = int(min(FOLLOW, math.floor(min(TMAX, C[i]) - e[i])))
            if nlast < 1:
                continue
            insp = e[i] + np.arange(nlast + 1)
            j = int(np.searchsorted(insp, T[i]))                           # first inspection at or after T
            if j == 0:
                continue                                                   # cannot happen (T > e); kept for safety
            if j <= nlast:
                for a in range(j - 1): rows.append((i, insp[a], insp[a + 1], 0))
                rows.append((i, insp[j - 1], insp[j], 1)); ev = True
            else:
                for a in range(nlast): rows.append((i, insp[a], insp[a + 1], 0))
                ev = False
            keep.append((i, ev))
        R = pd.DataFrame(rows, columns=["leaf", "ta", "tb", "y"])
        R["leaf_UID"] = "s" + R.leaf.astype(str); Z = x[R.leaf.values]
        L = pd.DataFrame([(f"s{i}", *x[i], f[i], ev) for i, ev in keep], columns=["leaf_UID", "x1", "x2", "x3", "x4", "f", "event"])
        return R[["leaf_UID", "ta", "tb", "y"]].reset_index(drop=True), Z, L

    def oracle_ll(self, rows, Z):
        """Interval log-likelihood under the true f and H0 (the best any model can do in expectation)."""
        lam = np.exp(self.f(Z)) * (_H0(rows.tb.values) - _H0(rows.ta.values))
        return np.where(rows.y.values == 1, np.log(-np.expm1(-lam) + 1e-12), -lam)

    def meta(self):
        return dict(mech=self.mech, snr=self.snr, rho=self.rho, cens=self.cens, cmech=self.cmech, mean=self.mean, scale=self.scale,
                    rate=self.rate, mu_f=self.mu_f, sd_f=self.sd_f)


def harrell_c(eta, leaves_time, leaves_event):
    """Harrell's C: risk exp(eta) against event time (interval midpoint) with right censoring."""
    t, ev, r = np.asarray(leaves_time), np.asarray(leaves_event, bool), np.asarray(eta)
    o = np.argsort(t); t, ev, r = t[o], ev[o], r[o]
    num = den = 0.0
    for i in np.nonzero(ev)[0]:
        later = t > t[i]
        den += later.sum(); num += (r[i] > r[later]).sum() + 0.5 * (r[i] == r[later]).sum()
    return num / den if den else float("nan")
