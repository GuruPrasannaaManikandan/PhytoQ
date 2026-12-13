"""Stage B: alternative circuits reduce to the Stage 7 circuit where they should; feature maps are deterministic; heads fit."""
import numpy as np
import pandas as pd
import pytest
import torch
from src.recovery_v2.quantum_surv import vqc_expz
from src.recovery_v2.quantum_surv_b import meyer_wallach, circuit, iqp_features, fixed_features, HeadSurv, gate_counts
from src.recovery_v2.survival import Design


def test_q1_equals_stage7_circuit():
    g = torch.Generator().manual_seed(0); a = torch.rand(64, 4, generator=g) * 6 - 3; th = torch.randn(2, 4, 2, generator=g)
    assert torch.allclose(circuit(a, th)[:, :4], vqc_expz(a, th, final_rz=False), atol=1e-12)


def test_no_entanglement_is_product_of_single_qubit_functions():
    g = torch.Generator().manual_seed(1); a = torch.rand(32, 4, generator=g) * 6 - 3; th = torch.randn(2, 4, 2, generator=g)
    out = circuit(a, th, ent="none"); a2 = a.clone(); a2[:, 1:] = torch.rand(32, 3, generator=g)
    assert torch.allclose(out[:, 0], circuit(a2, th, ent="none")[:, 0], atol=1e-12)   # qubit 0 depends only on a_0


def test_zz_readout_bounds_and_iqp_shape():
    g = torch.Generator().manual_seed(2); a = torch.rand(16, 4, generator=g) * 6 - 3; th = torch.randn(2, 4, 2, generator=g)
    o = circuit(a, th, obs="zz"); assert o.shape == (16, 10) and o.abs().max() <= 1 + 1e-12
    f = iqp_features(a); assert f.shape == (16, 10) and f.abs().max() <= 1 + 1e-12


def test_dense_encoding_uses_8_inputs():
    g = torch.Generator().manual_seed(3); a = torch.rand(16, 8, generator=g) * 6 - 3; th = torch.randn(2, 4, 2, generator=g)
    o1 = circuit(a, th, encoding="dense"); a2 = a.clone(); a2[:, 1] += 0.7
    assert (o1 - circuit(a2, th, encoding="dense")).abs().max() > 1e-3


def test_fixed_features_deterministic():
    P = np.random.default_rng(0).normal(size=(20, 4))
    for k in ("iqp", "frozen_reupload", "rff", "poly2"):
        assert np.array_equal(fixed_features(k, P), fixed_features(k, P))


def test_gate_counts_q1():
    assert gate_counts() == dict(encoding_gates=8, trainable_rotations=12, cnot=8, total=28, depth_upper_bound=13)


@pytest.mark.parametrize("hk,spec,k", [("lin", None, 4), ("mlp", None, 4), ("q", dict(L=1), 4), ("q", dict(encoding="dense"), 8), ("q_frozen", None, 4), ("fx_iqp", None, 4), ("fx_rff", None, 4), ("fx_poly2", None, 4), ("q", dict(fixed_scale=0.5), 4)])
def test_headsurv_fits(hk, spec, k):
    rng = np.random.default_rng(0); rows = []
    for i in range(80):
        t = 145.0
        while t < 170:
            tb = t + rng.uniform(1, 3); y = int(rng.random() < 0.2); rows.append((f"l{i}", t, tb, y, "a" if i % 2 else "b")); t = tb
            if y: break
    df = pd.DataFrame(rows, columns=["leaf_UID", "ta", "tb", "y", "trt"]); Z = rng.normal(size=(len(df), 10))
    m = HeadSurv("B1_tv", Design(["trt"]), hk, spec, mode="add", k=k, iters=40).fit(df, Z, df)
    assert np.isfinite(m.interval_loglik(df, Z, df)).all()


def test_meyer_wallach_product_and_ghz():
    psi = torch.zeros(2, 2, 2, 2, 2, dtype=torch.complex128); psi[0, 0, 0, 0, 0] = 1
    psi[1, 0, 0, 0, 0] = psi[1, 1, 1, 1, 1] = 2 ** -0.5
    q = meyer_wallach(psi); assert abs(q[0]) < 1e-12 and abs(q[1] - 1) < 1e-12


def test_no_entanglement_state_has_zero_mw():
    g = torch.Generator().manual_seed(4); a = torch.rand(8, 4, generator=g) * 6 - 3; th = torch.randn(2, 4, 2, generator=g)
    assert meyer_wallach(circuit(a, th, ent="none", return_state=True)).abs().max() < 1e-12
