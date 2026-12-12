import numpy as np, pandas as pd
from src.recovery_v2.cohort import binary_label, interval_status, build_samples


def test_binary_label_rule():
    assert binary_label(2.0, 10, 3) == 1.0
    assert binary_label(4.0, 10, 3) == 0.0
    assert binary_label(np.nan, 5, 3) == 0.0
    assert np.isnan(binary_label(np.nan, 2, 3))


def test_interval_status():
    assert interval_status(1, 2, 3) == "certain_pos"
    assert interval_status(4, 5, 3) == "certain_neg"
    assert interval_status(2, 5, 3) == "ambiguous"
    assert interval_status(np.nan, np.nan, 3) == "no_event"


def _obs(rows):
    return pd.DataFrame(rows, columns=["leaf_UID", "plot_UID", "year", "trt", "genotype_name", "timestamp", "file_id", "n_lesion"])


def test_build_samples_excludes_lesioned_at_entry_and_post_onset():
    o = _obs([
        ("a", "p", 2023, "t", "g", "2023-06-01 10:00", "f1", 0),
        ("a", "p", 2023, "t", "g", "2023-06-02 10:00", "f2", 0),
        ("a", "p", 2023, "t", "g", "2023-06-06 10:00", "f3", 2),
        ("a", "p", 2023, "t", "g", "2023-06-07 10:00", "f4", 3),
        ("b", "p", 2023, "t", "g", "2023-06-01 10:00", "f5", 1),
    ])
    s = build_samples(o)
    assert set(s.leaf_UID) == {"a"} and len(s) == 2  # only pre-onset origins of the at-risk leaf
    r0 = s.iloc[0]
    assert r0.dt_R == 5 and r0.dt_L == 1 and r0.label_H3 == 0 and r0.label_H5 == 1
    assert r0.interval_H3 == "ambiguous" and r0.interval_H5 == "certain_pos"
    assert not s[["leaf_UID", "t0"]].duplicated().any()
