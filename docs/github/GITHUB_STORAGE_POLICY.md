# GitHub Storage Policy (`docs/github/GITHUB_STORAGE_POLICY.md`)

- **Class A (Normal Git):** `src/`, `tests/`, `scripts/`, `config/`, `configs/`, `docs/`, `README.md`, `LICENSE`, `requirements*.txt`, `.gitignore`.
- **Class B (Model Checkpoints):** `*.pt` (`507`) and `*.joblib` (`368`) under `runs/phase4/`, `runs/phase5/`, `runs/track_b/` remain git-ignored (`runs/`, `*.pt`, `*.joblib`); `runs/final_phase16/` (`161.4 KB` of curated CSV summaries) is explicitly whitelisted (`!runs/final_phase16/`).
- **Class C (Regenerable Caches):** `**/feature_cache/`, `*.npy`, `*.npz` excluded via `.gitignore` (regenerable via `src/data/resnet_cache.py`).
- **Class D (Raw Datasets):** `/data/raw/`, `/data/extracted/`, `/data/interim/`, `*.zip` excluded via `.gitignore`; provenance & checksums documented in `README.md` and `docs/ultimate_audit/DATA_AUDIT/`.
- **Class E (Publication & Prediction Evidence):** `paper/` (`MD`, `PDF`, `DOCX`, `5` figures, `7` tables, `BibTeX`, manifest) and `data/processed/phase*/predictions/*.csv` (`<= 9.01 MB`) committed to normal Git.
