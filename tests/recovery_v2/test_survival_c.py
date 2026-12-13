import numpy as np
import pandas as pd
import pytest
import torch

from src.recovery_v2.survival import TVModel, Design
from src.recovery_v2.survival_c import TVModelC, heading_shift


def _toy(n_leaves=60, seed=0):
    rng = np.random.default_rng(seed)
    rows, meta = [], []
    for i in range(n_leaves):
        t = 146 + rng.uniform(0, 4) + np.cumsum(rng.uniform(1, 3, size=6))
        z = rng.normal()
        onset = 150 + rng.exponential(8) - 3 * z
        j = int(np.searchsorted(t, onset))
        for a, b in zip(t[:-1], t[1:]):
            if a >= onset:
                break
            rows.append(dict(leaf_UID=f"L{i}", ta=a, tb=b, y=int(b >= onset), z=z))
        meta.append(dict(leaf_UID=f"L{i}", trt="A" if i % 2 else "B"))
    R = pd.DataFrame(rows).merge(pd.DataFrame(meta), on="leaf_UID")
    return R, R[["z"]].to_numpy(float)


@pytest.mark.parametrize("kind", ["B1_tv", "A1_tv"])
@pytest.mark.parametrize("lam", [0.1, 1.0, 10.0])
def test_diagonal_reproduces_coupled(kind, lam):
    R, Z = _toy()
    a = TVModel(kind, Design(["trt"]), l2=lam).fit(R, Z, R)
    b = TVModelC(kind, Design(["trt"]), lam_cov=lam, lam_spl=lam).fit(R, Z, R)
    assert np.allclose(a.interval_loglik(R, Z, R), b.interval_loglik(R, Z, R), atol=1e-10)
    assert np.allclose(a.risk(R.ta.values, 3, Z, R), b.risk(R.ta.values, 3, Z, R), atol=1e-10)


def test_penalties_act_separately():
    R, Z = _toy()
    base = TVModelC("B1_tv", Design(["trt"]), 1.0, 1.0).fit(R, Z, R)
    smooth = TVModelC("B1_tv", Design(["trt"]), 1.0, 1000.0).fit(R, Z, R)
    shrink = TVModelC("B1_tv", Design(["trt"]), 1000.0, 1.0).fit(R, Z, R)
    d2 = lambda m: float((torch.diff(m.b.detach(), n=2) ** 2).sum())
    assert d2(smooth) < d2(base)
    assert abs(float(shrink.dz.detach()[0])) < abs(float(base.dz.detach()[0]))
    assert abs(float(smooth.dz.detach()[0])) == pytest.approx(abs(float(base.dz.detach()[0])), rel=0.5)


def test_heading_shift():
    assert heading_shift(None, (-15.0, 32.0)) == 157.0  # 165 - 8.5 rounded half-up
    assert heading_shift(None, (-15.0, 31.0)) == 157.0
    with pytest.raises(AssertionError):
        heading_shift(None, (-40.0, 40.0))
