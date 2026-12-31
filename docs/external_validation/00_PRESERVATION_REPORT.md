# 00 — Preservation report (external-validation extension)

Written 2026-12-31, before any external-validation work. Nothing listed here was changed by this extension.

## Repository state at start
| Item | Value |
|---|---|
| Branch | `research/stageHIJ-tqe-extensions` (not `main`, so no new branch was created; the prompt makes a new branch conditional on being on `main`) |
| HEAD | `0d64048ca42eef6f9bf6d9cd1b7ecd140b28ab9d` (2026-12-31 05:44 +0530), local only, not pushed |
| `main` | `22734fa`, one commit ahead of `origin/main` (unchanged) |
| Working tree | clean (0 entries in `git status --porcelain`) |

## Manuscript and supplement
| File | SHA-256 |
|---|---|
| `paper/ieee_latex/main.tex` (identical to the live Overleaf `main.tex`) | `12c6a65bda6fda10441e48f306e19fdab5877ae0bc496855ff46dcce806781ce` |
| `paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md` (supplement source) | `f52a50d85b2c868e0a977d58d38ca98d0656d21566a18bb427bdfa4b8302fb67` |
| `paper/ieee_latex/supplementary.pdf` (44 pages) | `d5bf690f95c8593ccd1463514b57dc9bb5cf5de69cccd32d7045ca00a980f3ea` |

Overleaf synchronisation mechanism (CLAUDE.md, doc 40): manual, through the built-in browser in a session the author signs in to;
the live editor text is hashed before and after each edit and the repo copy is made identical. There is no automated sync. The
Git history is itself the backup of the manuscript files (commit `0d64048` holds all three files above).

## Data
| Table (tracked, normalised copy of ETH 739194) | SHA-256 |
|---|---|
| `data/processed/metadata/eth_739194_leaf_observations_normalized.csv` (11,768 rows, 1,029 leaves) | `200e5034…e73f` |
| `data/processed/metadata/eth_739194_sequence_summary.csv` (1,029 rows) | `4aefa838…e279` |

Raw images (`data/raw/`) and derived images (`data/processed/recovery_v2/`) are not on this machine and are gitignored.

## Documents read before starting
* `docs/recovery_v2/40_STAGE_J_EXECUTION_LOG.md` (Stage J log, including the 23:35 external-data search).
* `docs/recovery_v2/39_STAGE_J_FIVE_EXTENSIONS_PLAN.md` (extension 5: generalisation / independent validation).
* Supplement S21.10 "External data feasibility" and manuscript Limitations ("Sites and seasons").
* `research/dataset_inventory/dataset_inventory.md` (26 candidate data sets; DS-01 is ETH 739194).

## Experiment scripts and configurations
Existing pipelines: `scripts/recovery_v2/` and `src/recovery_v2/` (Stages B–J). This extension adds only
`scripts/external_validation/check_candidate_provenance.py` and `docs/external_validation/`; no existing file is edited.
