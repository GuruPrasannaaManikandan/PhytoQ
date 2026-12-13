"""Stage G G1 features (doc 16 P4/P6): healthy-pixel RGB (R42) and existing-damage covariates (Dmg) for the 2,023 origins.

Historical feature cache (runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz) is read, never written.
Outputs (runs/recovery_v2/stageG/features/):
  rgb_healthy42_full_cohort.npz  X (2023 x 29: 14 at origin, 14 causal deltas, has_hist), names, sample_id
  rgb_healthy42_exclusion.csv    per-origin excluded-pixel counts and proportions
  dmg_full_cohort.npz            Dmg (2023 x 5): log1p(px85/la_tot), log1p(px127/la_tot), log1p(px212/la_tot),
                                 log1p(px255/la_tot), 1[n_pycn > 0]
  features_meta.json             checks, timings, SHA-256 of inputs and outputs
Pre-declared handling of an empty healthy region: the script stops before writing (no imputation was specified).
"""
from pathlib import Path
import sys, json, time, hashlib
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from src.recovery_v2.images_g import healthy_features, add_causal_deltas, NAMES

OUT = ROOT / "runs/recovery_v2/stageG/features"; OUT.mkdir(parents=True, exist_ok=True)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
M = pd.read_csv(ROOT / "runs/recovery_v2/data_quality/image_mask_reconciliation.csv")
P = pd.read_csv(ROOT / "runs/recovery_v2/data_quality/preprocess_manifest.csv")
D = pd.read_csv(ROOT / "runs/recovery_v2/stageG/diag/origin_mask_classes.csv")
H = np.load(ROOT / "runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz", allow_pickle=True)
assert (S.sample_id == M.sample_id).all() and (S.sample_id == P.sample_id).all() and (S.sample_id == D.sample_id).all()
assert (H["sample_id"] == S.sample_id.values).all()

t0 = time.time()
with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(lambda i: healthy_features(P.image_path[i], M.mask_path[i].replace("\\", "/")), range(len(S))))
X0 = np.stack([r[0] for r in res]); info = pd.DataFrame([r[1] for r in res]); info.insert(0, "sample_id", S.sample_id.values)
empty = int(info.empty_healthy.sum())
if empty or not np.isfinite(X0).all():
    print("STOP: empty healthy region or non-finite features", empty); sys.exit(2)
X, names = add_causal_deltas(X0, S)
hist_names = [str(n) for n in H["names"]]
assert names == hist_names, "feature names differ from historical layout"
dmg_px = (D.px_lesion + D.px_insect + D.px_mildew + D.px_pycnidia + D.px_rust).values
clean = dmg_px == 0
eq_clean = float(np.abs(X0[clean] - H["X"][clean, :14]).max())
info["full_px_damage_check_vs_diag"] = info.full_px_damage.values - dmg_px
assert (info.full_px_damage_check_vs_diag == 0).all()
np.savez(OUT / "rgb_healthy42_full_cohort.npz", X=X, names=np.array(names), sample_id=S.sample_id.values)
info.to_csv(OUT / "rgb_healthy42_exclusion.csv", index=False)

lt = D.la_tot.values.astype(float)
Dmg = np.column_stack([np.log1p(D.px_lesion / lt), np.log1p(D.px_insect / lt), np.log1p(D.px_pycnidia / lt),
                       np.log1p(D.px_rust / lt), (D.n_pycn > 0).astype(float)])
dnames = ["log1p_frac85_lesion", "log1p_frac127_insect", "log1p_frac212_pycnidia", "log1p_frac255_rust", "pycn_present"]
assert np.isfinite(Dmg).all()
np.savez(OUT / "dmg_full_cohort.npz", X=Dmg, names=np.array(dnames), sample_id=S.sample_id.values)

ex = info.canvas_excluded_frac
meta = dict(n=len(S), seconds=round(time.time() - t0, 1), empty_healthy=empty,
            max_abs_diff_vs_historical_on_undamaged_origins=eq_clean, n_undamaged_origins=int(clean.sum()),
            excluded_canvas_frac=dict(mean=float(ex.mean()), median=float(ex.median()), p90=float(ex.quantile(.9)), max=float(ex.max()),
                                      n_origins_with_exclusion=int((info.canvas_excluded > 0).sum())),
            r_vs_r42_corr_t0={n: float(np.corrcoef(H["X"][:, j], X[:, j])[0, 1]) for j, n in enumerate(names[:13])},
            dmg_definition=dnames, dmg_note="log1p of a fraction <= 0.003 is numerically ~identity; frozen definition kept (doc 16 P4); covariates are standardised in fit",
            inputs={p: sha(ROOT / p) for p in ["runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz",
                                               "runs/recovery_v2/stageG/diag/origin_mask_classes.csv",
                                               "runs/recovery_v2/data_quality/preprocess_manifest.csv", "src/recovery_v2/images_g.py"]},
            outputs={f.name: sha(f) for f in [OUT / "rgb_healthy42_full_cohort.npz", OUT / "rgb_healthy42_exclusion.csv", OUT / "dmg_full_cohort.npz"]})
json.dump(meta, open(OUT / "features_meta.json", "w"), indent=1)
print(json.dumps({k: meta[k] for k in ("n", "seconds", "empty_healthy", "max_abs_diff_vs_historical_on_undamaged_origins", "n_undamaged_origins", "excluded_canvas_frac")}, indent=1))
