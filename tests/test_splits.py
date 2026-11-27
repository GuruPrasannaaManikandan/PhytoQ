from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parent.parent


def test_plot_and_leaf_isolation_across_splits():
    samples = pd.read_csv(BASE / "data/processed/metadata/samples.csv")
    tr = pd.read_csv(BASE / "data/processed/splits/train.csv")
    va = pd.read_csv(BASE / "data/processed/splits/validation.csv")
    te = pd.read_csv(BASE / "data/processed/splits/test.csv")

    assert len(tr) + len(va) + len(te) == len(samples)
    assert len(tr) > 0 and len(va) > 0 and len(te) > 0

    # Zero plot_UID leakage
    assert set(tr["plot_UID"]).isdisjoint(set(va["plot_UID"]))
    assert set(tr["plot_UID"]).isdisjoint(set(te["plot_UID"]))
    assert set(va["plot_UID"]).isdisjoint(set(te["plot_UID"]))

    # Zero leaf_UID leakage
    assert set(tr["leaf_UID"]).isdisjoint(set(va["leaf_UID"]))
    assert set(tr["leaf_UID"]).isdisjoint(set(te["leaf_UID"]))
    assert set(va["leaf_UID"]).isdisjoint(set(te["leaf_UID"]))

    # Both years represented in every split
    for sp in [tr, va, te]:
        assert set(sp["year"].unique()) == {2023, 2024}
