# GitHub Storage Audit (`docs/github/GITHUB_STORAGE_AUDIT.md`)

## 1. Git History Blob Audit
- `git rev-list --objects --all` + `git cat-file --batch-check`: **`0` blobs >= 50 MB** exist in local Git commit history (`[]`). No history rewrite is required.

## 2. Working Tree Files >= 50 MB
| Path | Size | Tracked / Staged | Reproducible / Acquisition | Policy Decision |
|---|---:|---|---|---|
| `data/raw/rgb/PlantDoc-Dataset.zip` | `938.81 MB` | Ignored (`/data/raw/`, `*.zip`) | External public dataset | EXCLUDE (document DOI/download) |
| `data/processed/phase4/results/feature_cache/rgb_supp_96x384_f16.npy` | `343.41 MB` | Ignored (`**/feature_cache/`, `*.npy`) | Regenerable from `src/data/resnet_cache.py` | EXCLUDE (regenerable cache) |

## 3. Staged Candidate Footprint
- All candidate untracked/modified files (`~354` files including `runs/final_phase16/*.csv`) total **`~31.6 MB`**.
- Largest single tracked/staged file: `data/processed/phase4/predictions/phase4_tabular_predictions.csv` (`9.01 MB`), well below GitHub's `50 MB` warning and `100 MB` hard limits.
- **Git LFS:** Not installed (`git lfs` unavailable) and not required given all tracked/staged files are `< 10 MB`.
