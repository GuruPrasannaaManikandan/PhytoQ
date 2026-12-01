# Phase 15.5 — Data Integrity Audit

Verified directly via `.venv\Scripts\python.exe -m src.pipeline --stage validate` and independent inspection of `data/processed/phase4/phase4_sample_manifest.csv`:
- **Track A Sample Counts:** `1,628` pre-lesion origins across `260` unique leaves and `72` unique plots (`2023`: `936`, `2024`: `692`).
- **Horizon Label Distributions:**
  - `H3`: `0`: `1,018`, `1`: `596`, censored (`NaN`): `14`
  - `H5`: `0`: `609`, `1`: `998`, censored (`NaN`): `21`
  - `H7`: `0`: `378`, `1`: `1,224`, censored (`NaN`): `26`
- **Mask Integrity:** `n_other_pixels = 0`, `non_rgb_image_paths = 0`, upstream `samples.csv` SHA-256 `69bead687bd54fad9095b11a5fbca9434a80ffd7bf608970691de871cd39a3ab`.
- **Mask Semantics Boundary:** Zero `class 85` pixels does **not** establish absence of biological infection (subthreshold/latent infection is unmeasured without molecular assays).
