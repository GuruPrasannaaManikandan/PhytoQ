"""recovery_v2: frozen ImageNet ResNet-18 embeddings (512-d) for all 2,023 origins, via the historical extractor.
The cache is redirected to runs/recovery_v2/ (the historical cache location is not touched). Verified vs recovery_v1."""
from pathlib import Path
import sys, json
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
import src.data.resnet_cache as rc
rc.PHASE4_RESULTS_DIR = ROOT / "runs/recovery_v2"
P = pd.read_csv(ROOT / "runs/recovery_v2/data_quality/preprocess_manifest.csv")
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
assert (P.sample_id.values == S.sample_id.values).all()
E = rc.extract_or_load_resnet18_features(P, base=ROOT, suppress_marks=True)
v1 = pd.read_csv(ROOT / "data/processed/metadata/samples_labeled.csv"); v1["t0"] = pd.to_datetime(v1.t0)
S["t0d"] = pd.to_datetime(S.t0)
key = S.reset_index().merge(v1.reset_index(), left_on=["leaf_UID", "t0d"], right_on=["leaf_UID", "t0"], suffixes=("", "_v1"))
V = np.load(ROOT / "runs/recovery_v1/feature_cache/resnet18_supp_96x384.npy")
d = np.abs(E[key["index"].values] - V[key["index_v1"].values])
rep = {"shape": list(E.shape), "nan_or_inf": int((~np.isfinite(E)).sum()), "v1_overlap": len(key),
       "max_abs_diff_vs_v1": float(d.max()), "mean_abs_diff_vs_v1": float(d.mean())}
json.dump(rep, open(ROOT / "runs/recovery_v2/data_quality/resnet_feature_verification.json", "w"), indent=1)
print(rep)
