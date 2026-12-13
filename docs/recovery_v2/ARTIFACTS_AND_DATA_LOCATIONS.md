# Artifacts and data locations (recovery_v2; consolidation 2026-12-13)

This file states what is in Git, what is hosted externally, and what is held locally or archived, with checksums and retrieval instructions.

## 1. Tracked in Git (branch `main`)

- Source code: `src/` (recovery code in `src/recovery_v2/`, `src/recovery/`).
- Scripts: `scripts/recovery_v2/` (runners, analysis, verification, generators).
- Tests: `tests/` (recovery_v2: `tests/recovery_v2/`).
- Research documentation: `docs/recovery_v2/` 00–26, the tracker and `audit/`.
- Authoritative manuscript and supplement: `paper/PHYTOQ_MANUSCRIPT_DRAFT.md` and `paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md`, with `paper/figures_recovery_v2/` and `paper/REFERENCES_VERIFIED_recovery_v2.md`.
- Archived Stage F drafts: `paper/archive_preG10/`. Superseded pre-recovery manuscripts are listed in `paper/SUPERSEDED.md`.
- Environment: `requirements-recovery_v2.txt`.
- Normalised dataset metadata: `data/processed/metadata/eth_739194_*_normalized.csv`.
- Checksum and verification records: `docs/recovery_v2/artifacts/`.
- Historical pre-recovery results already tracked, kept unchanged: `runs/final_phase16/`, `runs/recovery_v1/*.csv`, `data/processed/phase4/` and others.

## 2. Hosted externally (public; re-downloadable; not in Git)

| Dataset | Source | Licence | Local path (gitignored) | Verification |
|---|---|---|---|---|
| ETH 739194 leaf image sequences, aligned masks and tables (Anderegg 2025; Anderegg & McDonald 2026) | doi 10.3929/ethz-b-000739194 (ETH Research Collection) | CC BY 4.0 | `data/raw/longitudinal/eth_739194/` | `docs/recovery_v2/artifacts/raw_data_checksum_verification_stageE.csv` (4,048 files re-hashed against the download manifests) |
| MeteoSwiss SwissMetNet, Kloten, hourly | data.geo.admin.ch (Open Government Data) | terms not verified (doc 13) | `data/raw/weather/` | same record |

**Retrieval:** `python scripts/download_datasets.py`, then `python scripts/recovery_v2/download_extra_leaves.py`, then `python scripts/recovery_v2/run_stageE_audit.py`, which re-hashes the files. See doc 13 §E5 and doc 23 §3.

**Limitation of the local download:** aligned masks are present for the lesion-free origin images only (doc 23 §2).

## 3. Local-only experiment outputs (gitignored; archived outside Git)

| Path | Size | Files | Content | Checksums (committed) |
|---|---|---|---|---|
| `runs/recovery_v2/` | 353 MB | 4,170 | every recovery_v2 fit, prediction, analysis and verification output, Stages 3–8 and A–G, including the 978 Stage G files | `docs/recovery_v2/artifacts/runs_recovery_v2_SHA256.tsv` |
| `runs/recovery_v1/feature_cache/` | 3.4 MB | — | v1 feature cache used to cross-check the v2 features | in the backup manifests |

**Why these are not in Git**
- They are large binary or intermediate files (pickles, compressed CSVs).
- Every number in the paper is regenerable from code plus the public data (doc 23 §3).
- Their integrity is established by the committed checksum manifest.

**Archive copies (outside the repository, on the author's storage):**
- `PhytoQ_backups\pre_stageG_20261213_114717`: full tree before Stage G;
- `PhytoQ_backups\pre_G10_20261213_134430`: full tree including the Stage G outputs;
- `PhytoQ_backups\pre_consolidation_<ts>`: all-refs bundle, full-tree manifest, and the files changed since `pre_G10`.

Each archive has SHA-256 manifests. **Before any submission, deposit `runs/recovery_v2/` in a citable archive (for example a data repository or a release asset), together with `runs_recovery_v2_SHA256.tsv`.** That decision rests with the authors and has not been made.

## 4. Regenerable derived data (gitignored; not archived separately)

- `data/processed/recovery_v2/` (2.6 GB): masked RGB crops. Regenerate with `scripts/recovery_v2/run_image_features.py`.
- `data/processed/rgb/` (2.1 GB): legacy crops.
- `data/processed/weather/` (80 MB): derived weather.
- `data/processed/images/`.
- Caches: `.pytest_cache/`, `__pycache__/`.

## 5. Known working-tree exception

`data/processed/phase4/predictions/smoke_workflow_report.json` is tracked. A legacy smoke test overwrites it locally (doc 23 §5). The committed version is the historical one, and the locally modified copy is deliberately **not** committed.
