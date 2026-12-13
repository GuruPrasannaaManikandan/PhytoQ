"""Stage G Phase 1 (read-only diagnostic, no model fitting): per-origin mask class pixel counts for the 2,023 origins,
joined to the segmenter tabular outputs and labels. Writes runs/recovery_v2/stageG/diag/origin_mask_classes.csv."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "runs/recovery_v2/stageG/diag"; OUT.mkdir(parents=True, exist_ok=True)
CL = {0: "bg", 42: "leaf", 85: "lesion", 127: "insect", 170: "mildew", 212: "pycnidia", 255: "rust"}
M = pd.read_csv(ROOT / "runs/recovery_v2/data_quality/image_mask_reconciliation.csv")
def cnt(p):
    a = np.asarray(Image.open(ROOT / p.replace("\\", "/")))
    if a.ndim == 3: a = a[:, :, 0]
    u, n = np.unique(a, return_counts=True); d = dict(zip(u.tolist(), n.tolist()))
    r = {f"px_{v}": d.get(k, 0) for k, v in CL.items()}; r["px_other"] = sum(n for k, n in d.items() if k not in CL); r["h"], r["w"] = a.shape
    return r
with ThreadPoolExecutor(8) as ex: R = pd.DataFrame(list(ex.map(cnt, M.mask_path)))
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
o = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")[["file_id", "la_tot", "la_damaged", "la_insect", "n_pycn", "n_rust", "n_lesion", "placl"]]
D = pd.concat([S[["sample_id", "leaf_UID", "plot_UID", "year", "doy", "origin_index", "event", "label_H3", "interval_H3", "dt_L", "dt_R", "file_id"]].reset_index(drop=True), R], axis=1).merge(o, on="file_id", how="left")
assert len(D) == 2023 and D.n_lesion.notna().all()
D.to_csv(OUT / "origin_mask_classes.csv", index=False); print("rows", len(D))
