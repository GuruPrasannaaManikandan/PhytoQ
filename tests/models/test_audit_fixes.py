"""Regression tests for the December 2026 audit (docs/investigation/02_QUANTUM_AUDIT.md)."""

import numpy as np
import pytest
import torch
from torch.utils.data import TensorDataset

from src.evaluation.metrics import paired_cluster_bootstrap_test
from src.models.quantum_layers import VariationalQuantumTransform


@pytest.mark.parametrize("reupload", [True, False])
def test_final_layer_rz_parameters_are_inactive(reupload):
    """Audit Q1: RZ in the last layer sits before only CNOTs + PauliZ readout, so it cannot
    change any expectation value. This test documents that 4 of 24 parameters per VQC are
    inactive; if the circuit is redesigned, update the reported effective parameter count."""
    torch.manual_seed(1)
    vqc = VariationalQuantumTransform(n_qubits=4, n_layers=2, reupload=reupload)
    x = torch.randn(32, 4)
    vqc(x).sum().backward()
    last_rz_grad = vqc.theta.grad[-1, :, 1].abs().max().item()
    other_grad = vqc.theta.grad[:-1].abs().max().item()
    assert last_rz_grad < 1e-6
    assert other_grad > 1e-3

    with torch.no_grad():
        y0 = vqc(x)
        vqc.theta[-1, :, 1] += 1.3
        y1 = vqc(x)
    assert (y1 - y0).abs().max().item() < 1e-5


def test_bootstrap_returns_both_p_values():
    """Audit F15/F19: comparison rows must store p-values in pr_p_value / roc_p_value."""
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 120)
    pa, pb = rng.random(120), rng.random(120)
    clusters = np.repeat(np.arange(12), 10)
    out = paired_cluster_bootstrap_test(y, pa, pb, clusters=clusters, n_boot=100, seed=0)
    assert {"pr_p_value", "roc_p_value", "delta_pr_auc", "delta_roc_auc"} <= set(out)
    assert 0.0 <= out["pr_p_value"] <= 1.0 and 0.0 <= out["roc_p_value"] <= 1.0


def test_seeded_loader_order_ignores_global_rng():
    """Audit Q8: batch order depends only on the shuffle seed, not on how much of the
    global RNG model initialisation consumed (E5 and E6 differ in parameter count)."""
    pytest.importorskip("lightgbm")  # run_deep_and_quantum imports the tabular stack
    from src.training.run_deep_and_quantum import make_seeded_loader

    ds = TensorDataset(torch.arange(100))

    def first_batch(burn: int) -> list:
        torch.manual_seed(42)
        torch.randn(burn)  # simulate different init RNG consumption
        return next(iter(make_seeded_loader(ds, 16, seed=7)))[0].tolist()

    assert first_batch(10) == first_batch(5000)
