"""recovery_v2 Stage C survival model: TVModel with decoupled ridge penalties (doc 11 Part A, A1.2).

Objective: NLL(b, g, d) + lam_cov * (||g||^2 + ||d||^2) + lam_spl * ||diff2(b)||^2
  b: calendar log-hazard spline coefficients, g: design (dummy) coefficients, d: standardised covariate coefficients.
With lam_cov == lam_spl == l2 it is exactly TVModel(l2) (same initialisation, optimiser and iterations).
survival.TVModel is not modified; prediction methods (interval_loglik, risk) are inherited unchanged.

Heading-anchored time (A3) is applied by the caller: shift every time (interval ends, origins) of a leaf by
SHIFT - heading_doy(plot), so the same calendar grid and spline are used on the new time scale.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
import torch
from .survival import TVModel, Design, GRID, DT, _fit, _idx

torch.set_default_dtype(torch.float64)


class TVModelC(TVModel):
    def __init__(self, kind: str, design: Design, lam_cov: float = 1.0, lam_spl: float = 1.0):
        super().__init__(kind, design, l2=float("nan"))
        self.lam_cov, self.lam_spl = float(lam_cov), float(lam_spl)

    def fit(self, rows: pd.DataFrame, Z: np.ndarray, meta_rows: pd.DataFrame):
        self.mu, self.sd = (Z.mean(0), Z.std(0) + 1e-9) if Z.shape[1] else (None, None)
        Zs = torch.tensor(self._zs(Z)); X = torch.tensor(self.d.X(meta_rows))
        self._B = torch.tensor(self.d.spl.transform(GRID[:, None]))
        self.b = torch.full((self._B.shape[1],), -3.0, requires_grad=True)
        self.g = torch.zeros(X.shape[1], requires_grad=True); self.dz = torch.zeros(Zs.shape[1], requires_grad=True)
        ia, ib = torch.tensor(_idx(rows.ta)), torch.tensor(_idx(rows.tb))
        gap = torch.tensor((rows.tb - rows.ta).to_numpy()); y = torch.tensor(rows.y.to_numpy(float))
        lc, ls = self.lam_cov, self.lam_spl

        def loss():
            lin = X @ self.g + Zs @ self.dz
            if self.kind == "B1_tv":
                H0 = self._H0(); lam = torch.exp(lin.clamp(max=20)) * (H0[ib] - H0[ia]).clamp(min=1e-12)
            else:
                lam = gap * torch.exp((self._B[ia] @ self.b + lin).clamp(max=20))
            nll = -(y * torch.log(-torch.expm1(-lam) + 1e-12) - (1 - y) * lam).sum()
            return nll + lc * ((self.g ** 2).sum() + (self.dz ** 2).sum()) + ls * (torch.diff(self.b, n=2) ** 2).sum()
        self.train_nll = _fit([self.b, self.g, self.dz], loss)
        return self


def heading_shift(leaf_hd: pd.Series, s_range: tuple[float, float], lo: float = GRID[0], hi: float = GRID[-1]) -> float:
    """Constant SHIFT placing s = t - hd (observed range s_range) at the centre of the grid; chosen from times only."""
    shift = float(np.floor(round((lo + hi) / 2 - (s_range[0] + s_range[1]) / 2, 6) + 0.5))  # half-up, float-noise safe
    assert s_range[0] + shift >= lo and s_range[1] + shift <= hi, "heading-anchored times do not fit the grid"
    return float(shift)
