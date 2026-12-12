"""recovery_v2: reconcile the downloaded RGB images and masks against the expected observation list."""
from pathlib import Path
import json, hashlib
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "runs/recovery_v2/data_quality"
obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
L = pd.read_csv(OUT / "leaf_event_table.csv")
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
base = ROOT / "data/raw/longitudinal/eth_739194/processed/reg"
extra = set(L[L.at_risk_cohort & ~L.selected_v1].leaf_UID)
v1 = set(L[L.selected_v1].leaf_UID)

def paths(leaf, fid):
    stem = fid.rsplit(".", 1)[0]
    return base / leaf / "result/piecewise" / f"{stem}.JPG", base / leaf / "mask_aligned/piecewise" / f"{stem}.png"

rows = []
for r in S.itertuples():  # every prediction origin of the 461-leaf cohort
    img, msk = paths(r.leaf_UID, r.file_id)
    rows.append(dict(sample_id=r.sample_id, leaf_UID=r.leaf_UID, t0=r.t0, file_id=r.file_id,
                     group="extra_201" if r.leaf_UID in extra else "v1_260",
                     img_path=str(img.relative_to(ROOT)), img_exists=img.exists(), img_bytes=img.stat().st_size if img.exists() else 0,
                     mask_path=str(msk.relative_to(ROOT)), mask_exists=msk.exists(), mask_bytes=msk.stat().st_size if msk.exists() else 0))
M = pd.DataFrame(rows)
man = json.load(open(ROOT / "data/raw/recovery_v2_download_manifest_extra_leaves.json"))
mf = pd.DataFrame(man["files"])
# re-verify checksums of the extra-leaf files against the manifest
bad = 0
for f in mf.itertuples():
    if hashlib.sha256((ROOT / f.path).read_bytes()).hexdigest() != f.sha256: bad += 1
sha_dupes = int(mf.sha256.duplicated().sum())
E = M[M.group == "extra_201"]
rep = {
    "extra_201_all_observations_any_status": int(obs.leaf_UID.isin(extra).sum()),
    "extra_201_lesion_free_observations_expected": int(len(E)),
    "extra_201_images_present": int(E.img_exists.sum()), "extra_201_masks_present": int(E.mask_exists.sum()),
    "extra_201_leaves_covered": int(E[E.img_exists & E.mask_exists].leaf_UID.nunique()), "extra_201_leaves_expected": len(extra),
    "extra_201_image_GB": round(E.img_bytes.sum() / 1e9, 3), "extra_201_mask_GB": round(E.mask_bytes.sum() / 1e9, 3),
    "manifest_files": len(mf), "manifest_failures": man["n_fail"], "checksum_mismatches": bad, "duplicate_sha256_in_manifest": sha_dupes,
    "zero_byte_files": int(((E.img_bytes == 0) | (E.mask_bytes == 0)).sum()),
    "v1_260_origins": int((M.group == "v1_260").sum()), "v1_260_images_present": int(M[M.group == "v1_260"].img_exists.sum()),
    "v1_260_masks_present": int(M[M.group == "v1_260"].mask_exists.sum()),
    "full_cohort_origins": len(M), "full_cohort_with_image_and_mask": int((M.img_exists & M.mask_exists).sum()),
    "duplicate_sample_ids": int(M.sample_id.duplicated().sum()), "duplicate_file_ids": int(M.file_id.duplicated().sum()),
}
M.to_csv(OUT / "image_mask_reconciliation.csv", index=False)
json.dump(rep, open(OUT / "image_mask_reconciliation.json", "w"), indent=1)
print(json.dumps(rep, indent=1))
