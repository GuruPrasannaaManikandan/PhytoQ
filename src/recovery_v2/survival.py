"""recovery_v2 survival designs for first segmenter-detected lesion onset (validation stage, not final models).

Time scale: calendar day-of-year t (fractional), shared by all leaves; covariates x fixed per leaf (year, trt, genotype).
Each leaf contributes (E, L, R) with E = first image (delayed entry), event in (L, R] (L = last lesion-free image,
R = first lesion image) or right-censored at C (R = inf, L = C).

All designs are expressed through a cumulative hazard H(t | x) on a fine grid, so they share one evaluation:
  leaf log-likelihood  = log(S(L) - S(R)) - log S(E)        (event)    | log S(C) - log S(E)  (censored)
  k-day risk at origin = 1 - S(t0 + k) / S(t0)

Designs
  A0_naive_logit   : v1-style discrete model. One row per image interval (t_j, t_j+1]; logistic, event dated at R,
                     log(gap) as a covariate. The implied daily hazard p(d) gives H = -sum log(1 - p).
  A1_interval_cll  : discrete-time hazard on observation intervals. P(event in gap) = 1 - exp(-gap * exp(eta(t_j))),
                     i.e. complementary log-log with a log(gap) offset; hazard constant within each interval.
  B_ic_spline      : interval-censored likelihood with delayed entry; log h(t) = spline(t) + x'g, integrated exactly
                     on a 0.05-day grid (flexible baseline, proportional hazards in x).
  B_ic_weibull     : same likelihood; Weibull baseline H0 = ((t - 140) / lam)^k (parametric).
"""
from __future__ import annotations
import numpy as np
import pandas as pd
import torch
from sklearn.preprocessing import SplineTransformer

T0, T1, DT = 140.0, 190.0, 0.05
GRID = np.arange(T0, T1 + DT / 2, DT)
torch.set_default_dtype(torch.float64)


def frac_doy(ts: pd.Series) -> np.ndarray:
    ts = pd.to_datetime(ts)
    return (ts.dt.dayofyear + ts.dt.hour / 24 + ts.dt.minute / 1440 + ts.dt.second / 86400).to_numpy(float)


def leaf_intervals(obs: pd.DataFrame, leaves) -> pd.DataFrame:
    o = obs[obs.leaf_UID.isin(leaves)].copy()
    o["t"] = frac_doy(o.timestamp)
    o = o.sort_values(["leaf_UID", "t"])
    rows = []
    for leaf, d in o.groupby("leaf_UID", sort=False):
        ev = (d.n_lesion > 0).to_numpy(); t = d.t.to_numpy()
        if ev[0]:
            continue
        if ev.any():
            j = int(np.argmax(ev)); E, L, R = t[0], t[j - 1], t[j]
        else:
            j = len(t); E, L, R = t[0], t[-1], np.inf
        rows.append(dict(leaf_UID=leaf, E=E, L=L, R=R, event=bool(ev.any()), img_t=t[:j + (1 if ev.any() else 0)]))
    return pd.DataFrame(rows)


class Design:
    def __init__(self, cat_cols: list[str], n_knots: int = 6, l2: float = 1.0):
        self.cat_cols, self.l2 = cat_cols, l2
        self.spl = SplineTransformer(n_knots=n_knots, degree=3, include_bias=True).fit(GRID[:, None])

    def X(self, meta: pd.DataFrame) -> np.ndarray:
        if not self.cat_cols:
            return np.zeros((len(meta), 0))
        if not hasattr(self, "levels"):
            self.levels = {c: sorted(meta[c].astype(str).unique())[1:] for c in self.cat_cols}  # drop-first
        return np.column_stack([(meta[c].astype(str) == lv).to_numpy(float)
                                for c in self.cat_cols for lv in self.levels[c]]) if any(self.levels.values()) else np.zeros((len(meta), 0))


def _fit(params, loss_fn, iters=300):
    opt = torch.optim.LBFGS(params, lr=1, max_iter=iters, line_search_fn="strong_wolfe")
    def closure():
        opt.zero_grad(); l = loss_fn(); l.backward(); return l
    opt.step(closure)
    return float(loss_fn().detach())


def _idx(t):
    return np.clip(np.round((np.asarray(t, float) - T0) / DT).astype(int), 0, len(GRID) - 1)


class SurvModel:
    """Fitted model exposes H(t, X) -> cumulative hazard array (n, len(t)) or (n,) for per-row t."""

    def __init__(self, kind: str, design: Design):
        self.kind, self.d = kind, design

    # ---- fit
    def fit(self, iv: pd.DataFrame, meta: pd.DataFrame):
        X = torch.tensor(self.d.X(meta)); p = X.shape[1]
        B = torch.tensor(self.d.spl.transform(GRID[:, None]))
        self.g = torch.zeros(p, requires_grad=True)
        if self.kind == "B_ic_weibull":
            self.lk = torch.tensor([np.log(3.0)], requires_grad=True); self.ll = torch.tensor([np.log(15.0)], requires_grad=True)
            params = [self.g, self.lk, self.ll]
        else:
            self.b = torch.full((B.shape[1],), -3.0, requires_grad=True); params = [self.g, self.b]
            if self.kind == "A0_naive_logit":
                self.dg = torch.zeros(1, requires_grad=True); params.append(self.dg)
        self._B = B
        if self.kind.startswith("B_"):
            E, L = (torch.tensor(_idx(iv[c])) for c in ("E", "L"))
            R = torch.tensor(_idx(np.where(np.isinf(iv.R), T1, iv.R)))
            ev = torch.tensor(iv.event.to_numpy())
            def loss():
                Hg = self._H0grid()  # (G,)
                lin = torch.exp(X @ self.g)
                HE, HL, HR = Hg[E] * lin, Hg[L] * lin, Hg[R] * lin
                ll = torch.where(ev, torch.log(-torch.expm1(-(HR - HL)) + 1e-12) - (HL - HE), -(HL - HE))
                return -ll.sum() + self._pen()
        else:  # person-interval rows
            rows = [(i, a, b_, int(b_ == r.R)) for i, r in enumerate(iv.itertuples()) for a, b_ in zip(r.img_t[:-1], r.img_t[1:]) if b_ - a > 1e-6]
            ri, ta, tb, y = (np.array(z) for z in zip(*rows))
            Ba = B[_idx(ta)]; Xr = X[ri]; gap = torch.tensor(tb - ta); y = torch.tensor(y, dtype=torch.float64)
            def loss():
                eta = Ba @ self.b + Xr @ self.g
                if self.kind == "A1_interval_cll":
                    lam = gap * torch.exp(eta.clamp(max=20))
                    return -(y * torch.log(-torch.expm1(-lam) + 1e-12) - (1 - y) * lam).sum() + self._pen()
                else:
                    q = torch.sigmoid(eta + self.dg * torch.log(gap)).clamp(1e-12, 1 - 1e-12)
                return -(y * torch.log(q) + (1 - y) * torch.log(1 - q)).sum() + self._pen()
        self.train_nll = _fit(params, loss)
        return self

    def _pen(self):
        pen = (self.g ** 2).sum()
        if hasattr(self, "b"):
            pen = pen + (torch.diff(self.b, n=2) ** 2).sum()  # smoothness of the log baseline
        return self.d.l2 * pen

    def _H0grid(self):
        if self.kind == "B_ic_weibull":
            k, lam = torch.exp(self.lk), torch.exp(self.ll)
            return ((torch.tensor(GRID) - T0).clamp(min=0) / lam) ** k
        logh = self._B @ self.b
        if self.kind == "B_ic_spline":
            return torch.cat([torch.zeros(1), torch.cumsum(torch.exp(logh[:-1]) * DT, 0)])
        # discrete models: hazard piecewise-constant per calendar day (value at the day's start)
        day0 = np.floor(GRID).astype(int); first = _idx(day0)
        lh = logh[torch.tensor(first)]
        if self.kind == "A1_interval_cll":
            rate = torch.exp(lh)
        else:  # A0: daily probability with gap = 1 day -> rate = -log(1 - p)
            rate = -torch.log1p(-torch.sigmoid(lh))
        return torch.cat([torch.zeros(1), torch.cumsum(rate[:-1] * DT, 0)])

    # ---- predict
    @torch.no_grad()
    def H(self, t, meta):
        lin = torch.exp(torch.tensor(self.d.X(meta)) @ self.g).numpy()
        return self._H0grid().numpy()[_idx(t)] * lin

    def leaf_loglik(self, iv, meta):
        HE, HL = self.H(iv.E, meta), self.H(iv.L, meta)
        HR = self.H(np.where(np.isinf(iv.R), T1, iv.R), meta)
        ev = iv.event.to_numpy()
        return np.where(ev, np.log(-np.expm1(-(HR - HL)) + 1e-12) - (HL - HE), -(HL - HE))

    def risk(self, t0, k, meta):
        return -np.expm1(-(self.H(np.asarray(t0) + k, meta) - self.H(t0, meta)))

    def coefs(self):
        names = [f"{c}={lv}" for c in self.d.cat_cols for lv in self.d.levels.get(c, [])] if self.d.cat_cols else []
        return dict(zip(names, self.g.detach().numpy().round(4).tolist()))


class TVModel:
    """Survival models with time-varying covariates z(t) held constant between images (value at the interval start).

    One row per image interval (t_a, t_b] of a leaf, up to the first lesion image; y = 1 for the interval ending at R.
      B1_tv : lam = exp(x'g + z_a'd) * (H0(t_b) - H0(t_a)), H0 from a smooth calendar log-hazard spline (exact integral)
      A1_tv : lam = (t_b - t_a) * exp(spline(t_a) + x'g + z_a'd)  (hazard constant within the interval)
    Interval likelihood: y*log(1 - exp(-lam)) - (1 - y)*lam. Delayed entry is implicit: rows start at the first image.
    k-day risk at origin t0 uses z(t0) held fixed over (t0, t0 + k].
    """

    def __init__(self, kind: str, design: Design, l2: float = 1.0):
        self.kind, self.d, self.l2 = kind, design, l2

    def _H0(self):
        logh = self._B @ self.b
        if self.kind == "B1_tv":
            return torch.cat([torch.zeros(1), torch.cumsum(torch.exp(logh[:-1]) * DT, 0)])
        return None

    def fit(self, rows: pd.DataFrame, Z: np.ndarray, meta_rows: pd.DataFrame):
        self.mu, self.sd = (Z.mean(0), Z.std(0) + 1e-9) if Z.shape[1] else (None, None)
        Zs = torch.tensor(self._zs(Z)); X = torch.tensor(self.d.X(meta_rows))
        self._B = torch.tensor(self.d.spl.transform(GRID[:, None]))
        self.b = torch.full((self._B.shape[1],), -3.0, requires_grad=True)
        self.g = torch.zeros(X.shape[1], requires_grad=True); self.dz = torch.zeros(Zs.shape[1], requires_grad=True)
        ia, ib = torch.tensor(_idx(rows.ta)), torch.tensor(_idx(rows.tb))
        gap = torch.tensor((rows.tb - rows.ta).to_numpy()); y = torch.tensor(rows.y.to_numpy(float))
        def loss():
            lin = X @ self.g + Zs @ self.dz
            if self.kind == "B1_tv":
                H0 = self._H0(); lam = torch.exp(lin.clamp(max=20)) * (H0[ib] - H0[ia]).clamp(min=1e-12)
            else:
                lam = gap * torch.exp((self._B[ia] @ self.b + lin).clamp(max=20))
            nll = -(y * torch.log(-torch.expm1(-lam) + 1e-12) - (1 - y) * lam).sum()
            return nll + self.l2 * ((self.g ** 2).sum() + (self.dz ** 2).sum() + (torch.diff(self.b, n=2) ** 2).sum())
        self.train_nll = _fit([self.b, self.g, self.dz], loss)
        return self

    def _zs(self, Z):
        return (Z - self.mu) / self.sd if Z.shape[1] else np.zeros((len(Z), 0))

    @torch.no_grad()
    def _lam(self, ta, tb, Z, meta):
        lin = (torch.tensor(self.d.X(meta)) @ self.g + torch.tensor(self._zs(Z)) @ self.dz).numpy()
        if self.kind == "B1_tv":
            H0 = self._H0().numpy(); return np.exp(lin) * np.clip(H0[_idx(tb)] - H0[_idx(ta)], 0, None)
        # A1: integrate the daily piecewise hazard on the grid between ta and tb
        logh = (self._B @ self.b).numpy(); day_first = _idx(np.floor(GRID))
        rate = np.exp(logh[day_first]); cum = np.concatenate([[0], np.cumsum(rate[:-1] * DT)])
        return np.exp(lin) * np.clip(cum[_idx(tb)] - cum[_idx(ta)], 0, None)

    def interval_loglik(self, rows, Z, meta_rows):
        lam = self._lam(rows.ta.to_numpy(), rows.tb.to_numpy(), Z, meta_rows); y = rows.y.to_numpy()
        return np.where(y == 1, np.log(-np.expm1(-lam) + 1e-12), -lam)

    def risk(self, t0, k, Z, meta):
        t0 = np.asarray(t0, float); return -np.expm1(-self._lam(t0, t0 + k, Z, meta))


def interval_rows(iv: pd.DataFrame) -> pd.DataFrame:
    """Image-interval rows (ta, tb, y) from leaf_intervals output; drops repeat images (< 1e-6 day apart)."""
    out = [(r.leaf_UID, a, b, int(b == r.R)) for r in iv.itertuples()
           for a, b in zip(r.img_t[:-1], r.img_t[1:]) if b - a > 1e-6]
    return pd.DataFrame(out, columns=["leaf_UID", "ta", "tb", "y"])
