from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parent.parent


def test_horizon_labels_match_future_lesion_and_censoring():
    samples = pd.read_csv(
        BASE / "data/processed/metadata/samples.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    for k in [3, 5, 7]:
        for _, r in samples.iterrows():
            lbl = r[f"label_H{k}"]
            has_les = bool(r["has_future_lesion"])
            dt_end = float(r["days_until_seq_end"])
            if has_les:
                dt_les = float(r["days_until_first_lesion"])
                assert dt_les > 0
                expected = 1 if dt_les <= k else 0
                assert pd.notna(lbl) and int(lbl) == expected
            else:
                if dt_end >= k:
                    assert pd.notna(lbl) and int(lbl) == 0
                else:
                    assert pd.isna(lbl), f"Censored sample {r['sample_id']} for H{k} was assigned non-null label {lbl}"
