import numpy as np
import pandas as pd
import torch

from src.models.quantum_layers import VariationalQuantumTransform
from src.recovery import r1


def test_v2_circuit_without_final_rz_is_function_identical():
    torch.manual_seed(0)
    for ent in ("ring", "linear", "none"):
        v1 = VariationalQuantumTransform(4, 2, True, ent, final_rz=True)
        v2 = VariationalQuantumTransform(4, 2, True, ent, final_rz=False)
        v2.load_state_dict(v1.state_dict())
        with torch.no_grad():
            v1.theta[1, :, 1] = torch.randn(4) * 3  # arbitrary final-layer RZ angles
        x = torch.randn(16, 4)
        assert torch.allclose(v1(x), v2(x), atol=1e-6)


def test_horizon_label_rule():
    assert r1.horizon_label(2.0, 10.0, 3) == 1.0
    assert r1.horizon_label(3.0, 10.0, 3) == 1.0  # inclusive upper bound
    assert r1.horizon_label(4.0, 10.0, 3) == 0.0
    assert r1.horizon_label(np.nan, 3.0, 3) == 0.0
    assert np.isnan(r1.horizon_label(np.nan, 2.9, 3))


def test_rebuild_labels_toy():
    obs = pd.DataFrame({"leaf_UID": ["a"] * 4, "plot_UID": ["p"] * 4,
                        "timestamp": ["2023-06-01", "2023-06-02", "2023-06-05", "2023-06-09"],
                        "n_lesion": [0, 0, 1, 3], "n_pycn": [0, 0, 0, 1]})
    s = pd.DataFrame({"sample_id": ["a1"], "leaf_UID": ["a"], "plot_UID": ["p"], "t0": ["2023-06-01"]})
    a = r1.rebuild_labels(s, obs, "lesion_ge1").iloc[0]
    assert (a.label_H3, a.label_H5, a.label_H7) == (0.0, 1.0, 1.0)
    b = r1.rebuild_labels(s, obs, "pycnidia_ge1").iloc[0]
    assert (b.label_H3, b.label_H5, b.label_H7) == (0.0, 0.0, 0.0)  # event at day 8


def test_holm():
    assert r1.holm([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]
