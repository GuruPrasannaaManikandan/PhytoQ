"""recovery_v2: preprocess all 2,023 origins' images (separate output dir) and compute RGB features; verify vs v1."""
from pathlib import Path
import sys, json
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from src.recovery_v2.images import preprocess, rgb_features

S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
M = pd.read_csv(ROOT / "runs/recovery_v2/data_quality/image_mask_reconciliation.csv")
assert (S.sample_id.values == M.sample_id.values).all()
P = preprocess(M)
P.to_csv(ROOT / "runs/recovery_v2/data_quality/preprocess_manifest.csv", index=False)
cache = ROOT / "runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz"
if cache.exists():
    zc = np.load(cache, allow_pickle=True); X, names = zc["X"], list(zc["names"])
else:
    X, names = rgb_features(S, P.image_path)
out = ROOT / "runs/recovery_v2/feature_cache"; out.mkdir(parents=True, exist_ok=True)
np.savez(out / "rgb_handcrafted_supp_full_cohort.npz", X=X, names=np.array(names), sample_id=S.sample_id.values)

# verification against v1 cached features (t0 part only; v1 delta used the v1 manifest's previous frame)
z = np.load(ROOT / "runs/recovery_v1/feature_cache/rgb_handcrafted_supp.npz", allow_pickle=True)
v1 = pd.read_csv(ROOT / "data/processed/metadata/samples_labeled.csv")
v1["t0"] = pd.to_datetime(v1.t0); S["t0d"] = pd.to_datetime(S.t0)
key = S.reset_index().merge(v1.reset_index(), left_on=["leaf_UID", "t0d"], right_on=["leaf_UID", "t0"], suffixes=("", "_v1"))
k = len(names) // 2
vX = z["x"]; d_t0 = np.abs(X[key["index"].values, :k] - vX[key["index_v1"].values, :k]).max()
d_all = np.abs(X[key["index"].values] - vX[key["index_v1"].values]).max()
rep = {"n_preprocessed": len(P), "status_counts": P.status.value_counts().to_dict(), "n_features": len(names),
       "nan_or_inf": int((~np.isfinite(X)).sum()), "v1_overlap": len(key), "max_abs_diff_t0_features_vs_v1": float(d_t0),
       "max_abs_diff_all_features_vs_v1": float(d_all), "v1_feature_dim": int(vX.shape[1])}
json.dump(rep, open(ROOT / "runs/recovery_v2/data_quality/rgb_feature_verification.json", "w"), indent=1)
print(json.dumps(rep, indent=1))
