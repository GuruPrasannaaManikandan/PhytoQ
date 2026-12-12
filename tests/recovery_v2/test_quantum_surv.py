"""Stage 7: the torch state-vector simulator equals PennyLane; circuit facts used in doc 06; head=None equals TVModel."""
import itertools
import numpy as np
import pandas as pd
import pytest
import torch
from src.recovery_v2.quantum_surv import vqc_expz, HeadTVModel
from src.recovery_v2.survival import Design, TVModel


def test_simulator_matches_pennylane():
    pytest.importorskip("pennylane")
    from src.models.quantum_layers import VariationalQuantumTransform
    torch.manual_seed(1)
    for frz in (True, False):
        vq = VariationalQuantumTransform(4, 2, final_rz=frz)
        x = torch.randn(32, 4)
        ang = np.pi * torch.tanh(x * vq.in_scale + vq.in_shift)
        assert torch.allclose(vq(x).detach(), vqc_expz(ang.detach(), vq.theta.detach(), final_rz=frz), atol=1e-12)


def test_last_layer_rz_has_no_effect_and_earlier_rz_does():
    g = torch.Generator().manual_seed(0)
    th = torch.randn(2, 4, 2, generator=g); a = torch.rand(128, 4, generator=g) * 6 - 3
    base = vqc_expz(a, th, final_rz=True)
    th2 = th.clone(); th2[1, :, 1] = torch.randn(4, generator=g) * 5
    assert torch.allclose(base, vqc_expz(a, th2, final_rz=True), atol=1e-12)
    assert torch.allclose(base, vqc_expz(a, th, final_rz=False), atol=1e-12)
    th3 = th.clone(); th3[0, :, 1] += 1.0
    assert (base - vqc_expz(a, th3, final_rz=True)).abs().max() > 1e-2


def test_circuit_is_finite_fourier_series():
    g = torch.Generator().manual_seed(0)
    th = torch.randn(2, 4, 2, generator=g); A = (torch.rand(3000, 4, generator=g) * 2 - 1) * np.pi
    out = vqc_expz(A, th).numpy(); An = A.numpy()
    terms = [(0, 0), (1, 0), (1, 1), (2, 0), (2, 1)]
    cols = [np.prod([np.ones(len(An)) if k == 0 else (np.cos(k * An[:, q]) if f == 0 else np.sin(k * An[:, q]))
                     for q, (k, f) in enumerate(ks)], axis=0) for ks in itertools.product(terms, repeat=4)]
    B = np.column_stack(cols); coef, *_ = np.linalg.lstsq(B, out, rcond=None)
    assert np.abs(out - B @ coef).max() < 1e-10


def _toy():
    rng = np.random.default_rng(0); rows = []
    for i in range(120):
        t = 145.0; z = rng.normal(size=3)
        while t < 175:
            tb = t + rng.uniform(1, 3); y = int(rng.random() < 0.15 + 0.1 * (z[0] > 0)); rows.append((f"l{i}", t, tb, y, *z, "a" if i % 2 else "b"))
            t = tb
            if y: break
    df = pd.DataFrame(rows, columns=["leaf_UID", "ta", "tb", "y", "z0", "z1", "z2", "trt"])
    Z = df[["z0", "z1", "z2"]].to_numpy() + rng.normal(scale=0.1, size=(len(df), 3)); Z = np.hstack([Z, Z[:, :1] ** 2])
    return df, Z


@pytest.mark.parametrize("kind", ["B1_tv", "A1_tv"])
def test_head_none_equals_tvmodel(kind):
    df, Z = _toy()
    a = TVModel(kind, Design(["trt"])).fit(df, Z, df); b = HeadTVModel(kind, Design(["trt"])).fit(df, Z, df)
    assert np.allclose(a.interval_loglik(df, Z, df), b.interval_loglik(df, Z, df), atol=1e-10)


@pytest.mark.parametrize("head", ["lin", "tanh", "mlp", "trig", "vqc", "vqc_frozen"])
def test_heads_fit_and_frozen_theta_does_not_move(head):
    df, Z = _toy()
    m = HeadTVModel("B1_tv", Design(["trt"]), head, "replace", seed=3, iters=60).fit(df, Z, df)
    assert np.isfinite(m.interval_loglik(df, Z, df)).all() and np.isfinite(m.train_nll)
    if head == "vqc_frozen":
        assert torch.equal(m.head.theta.detach(), m.theta0)
