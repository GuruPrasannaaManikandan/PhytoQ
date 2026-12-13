"""recovery_v2: regenerate the frozen classical-reference files (fold map and eligible origins) that were originally written
by inline session commands (Stage A audit finding D-3). Writes to --out (default: a new folder, never over the originals).

Usage: python scripts/recovery_v2/make_reference.py --out <dir>
The fold map is re-derived exactly as in run_stage6b_models.py: 5 repeats x GroupKFold(5) on plots permuted with
np.random.default_rng(20261211 + repeat), test-role rows only.
"""
from pathlib import Path
import argparse, sys
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from sklearn.model_selection import GroupKFold
from src.recovery.r1 import SEED

ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); a = ap.parse_args()
out = Path(a.out); out.mkdir(parents=True, exist_ok=False)
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
meta = S.groupby("leaf_UID")[["plot_UID", "year", "trt", "genotype_name"]].first().reset_index()
fm = []
for rep in range(5):
    perm = {p: i for i, p in enumerate(np.random.default_rng(SEED + rep).permutation(meta.plot_UID.unique()))}
    for f, (_, b) in enumerate(GroupKFold(5).split(meta, groups=meta.plot_UID.map(perm))):
        fm.extend(dict(repeat=rep, fold=f, leaf_UID=u, role="test") for u in meta.leaf_UID.iloc[b])
pd.DataFrame(fm).to_csv(out / "reference_grouped_cv_fold_map.csv", index=False)
S[["sample_id", "leaf_UID", "plot_UID", "year", "t0", "label_H3", "label_H5", "label_H7", "interval_H3", "interval_H5", "interval_H7"]] \
    .to_csv(out / "reference_eligible_origins.csv", index=False)
print("written to", out)
