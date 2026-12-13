"""Stage G (G3-E1): forward-chaining survival model with a constant-hazard tail, and training-window helpers.

TVModelG(TVModelC), B1_tv only:
  * Fitting is exactly TVModelC.fit (same objective, initialisation and optimiser). Then t_last = max(tb) over the training
    rows is stored.
  * For prediction the calendar log-hazard beyond t_last is held at its value at t_last:
        log h0(u) = s(u) for u <= t_last,  s(t_last) for u > t_last.
    The fitted spline is never extrapolated past the training data. Training is unaffected, because H0 on grid indices
    <= idx(t_last) uses log-hazard values at indices < idx(t_last) only.
  * The linear predictor is clamped at 20 in prediction, as in training, so predictions are finite. k-day risks are
    1 - exp(-lam) with lam >= 0, so they lie in [0, 1].

Training-window helpers (no future information):
  train_window_rows : intervals of training leaves with tb <= cutoff
  window_labels     : H_k labels of origins re-derived from images at or before the cutoff only
  train_base_rate   : prevalence of resolvable training labels for horizon k (baseline (i), doc 16 P6/P9.1)
"""
from __future__ import annotations
import numpy as np
import pandas as pd
import torch
from .survival import DT, _idx
from .survival_c import TVModelC

torch.set_default_dtype(torch.float64)
LIN_MAX = 20.0


class TVModelG(TVModelC):
    def __init__(self, kind: str, design, lam_cov: float = 1.0, lam_spl: float = 1.0):
        if kind != "B1_tv":
            raise ValueError("TVModelG supports B1_tv only")
        super().__init__(kind, design, lam_cov, lam_spl)
        self.t_last = None

    def fit(self, rows: pd.DataFrame, Z: np.ndarray, meta_rows: pd.DataFrame):
        self.t_last = None
        super().fit(rows, Z, meta_rows)
        self.t_last = float(np.max(rows.tb.to_numpy(float)))
        return self

    def _logh(self):
        logh = self._B @ self.b
        if self.t_last is None:
            return logh
        k = int(_idx(self.t_last))
        return torch.cat([logh[:k + 1], logh[k].expand(len(logh) - k - 1)])

    def _H0(self):
        return torch.cat([torch.zeros(1), torch.cumsum(torch.exp(self._logh()[:-1]) * DT, 0)])

    @torch.no_grad()
    def _lam(self, ta, tb, Z, meta):
        lin = (torch.tensor(self.d.X(meta)) @ self.g + torch.tensor(self._zs(Z)) @ self.dz).clamp(max=LIN_MAX).numpy()
        H0 = self._H0().numpy()
        return np.exp(lin) * np.clip(H0[_idx(tb)] - H0[_idx(ta)], 0, None)

    @torch.no_grad()
    def log_hazard_grid(self) -> np.ndarray:
        return self._logh().numpy()


def train_window_rows(IR: pd.DataFrame, train_leaves, cutoff: float) -> pd.DataFrame:
    r = IR[IR.leaf_UID.isin(train_leaves) & (IR.tb <= cutoff)].reset_index(drop=True)
    assert (r.tb <= cutoff).all()
    return r


def window_labels(IR: pd.DataFrame, origins: pd.DataFrame, k: float, cutoff: float = np.inf) -> pd.Series:
    """H_k label (1, 0 or NaN = unresolved) of each origin (leaf_UID, t0f), using only images at or before `cutoff`.

    Interval rows (ta, tb, y) list the leaf's images up to the first lesion image. Within the window:
      R  = tb of the event row if tb <= cutoff (event observed), else none
      Lc = latest lesion-free image time <= cutoff
    positive if R - t0 <= k; negative if Lc - t0 >= k; otherwise unresolved.
    With cutoff = inf this is the historical certain-label rule (dt_R <= k positive; dt_L >= k negative).
    """
    w = IR[IR.tb <= cutoff]
    ev = w[w.y == 1].groupby("leaf_UID").tb.min()
    lf = pd.concat([w[["leaf_UID", "ta"]].rename(columns={"ta": "t"}), w[w.y == 0][["leaf_UID", "tb"]].rename(columns={"tb": "t"})])
    lf = pd.concat([lf, IR[(IR.ta <= cutoff)][["leaf_UID", "ta"]].rename(columns={"ta": "t"})])
    Lc = lf.groupby("leaf_UID").t.max()
    t0 = origins.t0f.to_numpy(float)
    R = origins.leaf_UID.map(ev).to_numpy(float); L = origins.leaf_UID.map(Lc).to_numpy(float)
    out = np.full(len(origins), np.nan)
    out[np.nan_to_num(L, nan=-np.inf) - t0 >= k - 1e-9] = 0.0
    out[np.nan_to_num(R, nan=np.inf) - t0 <= k + 1e-9] = 1.0
    return pd.Series(out, index=origins.index)


def train_base_rate(IR: pd.DataFrame, origins: pd.DataFrame, train_leaves, k: float, cutoff: float) -> tuple[float, int]:
    """Prevalence of H_k among training-leaf origins with t0 <= cutoff whose label is resolvable from images <= cutoff."""
    o = origins[origins.leaf_UID.isin(train_leaves) & (origins.t0f <= cutoff)]
    lab = window_labels(IR[IR.leaf_UID.isin(train_leaves)], o, k, cutoff).dropna()
    return (float(lab.mean()) if len(lab) else float("nan")), int(len(lab))
