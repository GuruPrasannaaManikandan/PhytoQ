# 23 — Final Reproducibility Package and Stage G Consolidated Review (G11)

**Status:** written 2026-12-13.

Nothing has been committed, pushed, merged or deleted. This document extends doc 13 (Stages A–F); doc 13 remains valid for those stages.

## 1. Environment and dependencies

**Environment:** `requirements-recovery_v2.txt` (new) pins the environment that produced every recovery_v2 result:
- Python 3.13.9, CPU only;
- numpy 2.4.6, pandas 2.3.3, scipy 1.17.1, scikit-learn 1.7.2, torch 2.13.0, joblib 1.5.2, pillow 12.3.0, matplotlib 3.10.6, pytest 8.4.2;
- pyreadr, requests, urllib3 and openpyxl for the data scripts.

**Other dependency files**
- PennyLane 0.45.1 is optional and used only by the legacy Phase 4 code.
- `requirements.txt` lacks torch, scikit-learn, scipy and joblib (doc 13 E1).
- `requirements-phase4.txt` describes a different environment. **Neither should be cited as the recovery environment.**

**Compute:** Windows 11, 20 joblib workers, `OMP_NUM_THREADS = 1`, single-threaded torch per task.

## 2. Datasets (all public; no credentials needed)

| Dataset | Licence | Location | Notes |
|---|---|---|---|
| ETH 739194 leaf image sequences, masks and tables (Anderegg 2025; Anderegg & McDonald 2026) | CC BY 4.0 | `data/raw/longitudinal/eth_739194/` (2.8 GB, gitignored); normalised tables in `data/processed/metadata/` (tracked) | 4,048 raw files re-hashed in Stage E. **The local download holds aligned masks for the origin (lesion-free) images only. Masks of counted first-lesion images are absent (1 / 456 present)**, so G4's ≥ 100-px variant used origin masks plus the ETH table for first-lesion images (doc 16 P10 D5). |
| ETH weather covariates | CC BY 4.0 | `data/raw/metadata/eth_739194/` | exploratory only |
| MeteoSwiss SMN Kloten hourly | open government data; **terms not verified** (doc 13) | `data/raw/weather/` | exploratory only |
| Derived RGB crops | derivative of CC BY 4.0 | `data/processed/recovery_v2/rgb/` (2.6 GB, gitignored) | regenerable (`run_image_features.py`) |

## 3. Reproduction procedure (from a clean checkout)

1. Steps 0–11 of doc 13 §E5 reproduce Stages 3–8 and A–F.
2. Stage G, in order (times measured on this machine):

| Step | Command | Output | Time |
|---|---|---|---|
| G-0 | `python scripts/recovery_v2/stageG_diag_masks.py` | `stageG/diag/origin_mask_classes.csv` | ~2 min |
| G-1 | `python scripts/recovery_v2/run_stageG_features.py` | `stageG/features/` (R42, Dmg, exclusion accounting) | 66 s |
| G-2 | `python scripts/recovery_v2/run_stageG_models.py --family g1 --gate`, then `--family g1` | `stageG/g1/` (378 tasks) | 1 min + 41 min |
| G-3 | `python scripts/recovery_v2/stageG_reproduction_check.py` | `stageG/g1/reproduction_check.json` | ~1 min |
| G-4 | `python scripts/recovery_v2/run_stageG_models.py --family g3`, then `g6`, then `g4 --prep` and `g4` | `stageG/g3/`, `g6/`, `g4/` | 4 min / 0.5 min / 0.6 min |
| G-5 | `python scripts/recovery_v2/run_stageG_analysis.py --family g1` (and `g3`, `g6`, `g4`) | `stageG/analysis/` | ~5 min (g1) |
| G-6 | `python scripts/recovery_v2/verify_stageG.py` | `stageG/verify_stageG.json` | ~6 min (includes the integrity re-hash) |
| G-7 | `python scripts/recovery_v2/stageG_diag_resize_boundary.py` | `stageG/diag/resize_boundary*` | ~2 min |
| G-8 | `python -m pytest tests/recovery_v2` | 67 tests | 20 s |

**Expected outcome for G3:** the 2024 cutoff-154 tasks are expected to fail (optimiser divergence) and to be recorded as `*.failed.json`. That is the documented, pre-declared non-evaluable window.

**Code provenance**
- `runs/recovery_v2/stageG/integrity/code_sha256_final_stageG.csv` hashes all 70 recovery code, test and requirements files.
- Every Stage G run meta records the code hashes at launch.
- Code snapshots per family are in `stageG/analysis/code_snapshot_{G1,G3,G6,G4}/`.
- The G1-launch runner (`e4e08982…`) was reconstructed exactly by reversing the documented post-launch edits; its SHA-256 matches the run meta.

**Not yet done:** an end-to-end clean-checkout run of Stage G. The Stage A clean-checkout test covered Stages 3–8 only.

## 4. Verification summary

| Stage | Verification | Result |
|---|---|---|
| A–F | doc 13 (E5, E6) | passed |
| G1 | Reproduction of Stage C (135 fits: pairs, designs, folds, populations, events, objective, log-lik, risks) | exact (all differences 0) |
| G1 | Independent recomputation: requirement 1, requirement 3, Holm; requirement 2 re-implementation | ≤ 5e-16; ≤ 1e-16 |
| G3 | Training windows re-derived; base rates and Brier recomputed | ≤ 1e-16 |
| G6 | Table recomputed; 42 matching Stage C fits reproduced | 6e-16; exact |
| G4 | Cohorts rebuilt independently; contrasts recomputed | exact; 2e-16 |
| Features | 403 undamaged origins reproduce historical R | exact |
| Docs 17–23 | `scripts/recovery_v2/check_stageG_docs.py`: 90 quoted numbers checked against the outputs (5 last-digit rounding errors in doc 17 corrected) | 90 / 90 |

## 5. Tests

| Suite | Tests | Passed | Failed | Notes |
|---|---|---|---|---|
| `tests/recovery_v2` | 67 | **67** | 0 | 25 new Stage G tests (images_g 8, inference_g 6, survival_g 11) |
| Legacy (all other tests) | 105 | 95 | **10** | **Identical to Stage E** (`stageE/pytest_all.xml`): 3 Float/Double dtype errors in legacy deep/quantum models; 7 missing legacy artifacts (Phase 4 bundles, vine sensor CSV, Zenodo zip). None touches recovery_v2 code. |
| Total | 172 | 162 | 10 | log: `stageG/integrity/pytest_all_stageG.{log,xml}` |

**Defect found:** the legacy test `test_unified_pipeline_smoke_workflow` (via `src/pipeline.py:66`) **writes** `data/processed/phase4/predictions/smoke_workflow_report.json`, a tracked file.
- This run changed only a timing field (0.59 → 0.6 s) against the pre-Stage-G backup.
- The committed version in git HEAD (98 lines) had already been overwritten by an earlier test run, before Stage G.
- Restoring it (`git checkout -- <file>`) needs your approval. The test should be changed to write to a temporary directory.

## 6. Historical-output integrity and backup

**Integrity:** all 16,567 files of the pre-Stage-G baseline (`stageG/integrity/baseline_sha256_pre_stageG_20261213_114717.tsv`) were re-hashed. **0 missing.** The only changed files are:
- `docs/recovery_v2/10_*.md`, `11_*.md`, `12_*.md`: errata pointer appended (text above unchanged);
- `docs/recovery_v2/16_*.md` and the tracker: appended by Stage G;
- `data/processed/phase4/predictions/smoke_workflow_report.json`: legacy test by-product (§5);
- `.pytest_cache/*`.

No historical experiment output, feature cache, Stage A–F run file or raw data file changed.

**Backup:** `A:\PhytoQ_backups\pre_stageG_20261213_114717`, re-verified at the end of Stage G:
- git bundle verifies;
- meta checksums OK;
- all 16,567 working-tree files re-hashed: 0 mismatches.

**The Stage G outputs themselves** (`runs/recovery_v2/stageG/`: 975 files, 66 MB, gitignored, local only) are **not** in that backup. A post-Stage-G backup is recommended before any commit (§9).

**To verify before manuscript use:** the pigeonhole-bootstrap citation (Owen 2007, *Ann. Appl. Stat.* 1(2), 386–411). It has not been checked against the source in this session.

## 7. Changed and untracked files (git, 2026-12-13)

The complete list is in `runs/recovery_v2/stageG/integrity/git_inventory_final.txt`. Summary:
- **Modified tracked files (8):**
  - docs 00, 01, 02, 05, 06, 14 and the tracker (recovery text, Stages A–G);
  - `smoke_workflow_report.json` (legacy test by-product).
- **Untracked (74 files):**
  - `docs/recovery_v2` 23 (docs 08–13 and 15–23, the Stage A audit, `audit/`);
  - `paper/` 13 (manuscript, supplement, references, 10 figure files);
  - `scripts/recovery_v2` 27;
  - `src/recovery_v2` 5;
  - `tests/recovery_v2` 5;
  - `requirements-recovery_v2.txt`.
- **Gitignored, local only:** `runs/` (recovery_v2 347 MB including Stage G), `data/raw/`, `data/processed/recovery_v2/`.
- **Scratch worktree** `…/scratchpad/wt_cc73955` is still registered (removal needs approval).
- **No secrets:** no credentials or `.env` files are among the changed or untracked files.

## 8. Consolidated Stage G conclusions (G1, G3, G4, G6 reconciled)

1. **What the target measures (G1, P1–P2).** The outcome is the first segmenter-counted lesion object; 80% of origins already carry detected damage.
2. **Image signal (G1).**
   - Within season, RGB gives a positive estimate (+0.15 nats per leaf) that is **inconclusive** under the agreed rule.
   - The estimate is unchanged when damage pixels are excluded.
   - It is indistinguishable from zero on origins without detected lesion pixels.
   - Year identity explains little of it.
3. **Event definition (G4).**
   - The estimate grows when wide onset windows are excluded.
   - It disappears under an earlier (≥ 100-px) threshold, where the cohort also changes.
   - Together with (2), the signal is most consistent with tracking progression of existing damage, not with early warning.
4. **Forecasting (G3).** Not established. Skill over a training-only base rate comes from calendar timing; calibration fails out of time; 2024 / 157 shows a severe within-season shift.
5. **Phenology (G6).** The heading-time gain is smoothing-dependent and inconclusive. Heading is unknown at 40% of origins, so it is retrospective only.
6. **Consistency.** G3 and G6 agree that temporal and cross-season transfer is the unsolved problem. G1 and G4 agree that the image estimate is tied to existing damage. No result contradicts another.
7. **Quantum (doc 20 §5).** The Stage B decision stands; no advantage.

No concrete defect invalidating a settled result was found. Two citation-level errors were corrected:
- the unverifiable "0.217 vs 0.128" gap (doc 16 P14);
- the Stage D forward-chaining evidence, withdrawn because of its oracle reference.

## 9. Readiness recommendation

**The manuscript is NOT ready for final preparation.** It needs one revision pass (G10). The blocking issues (doc 22 §2) are:

| # | Blocking issue |
|---|---|
| M1 | Outcome naming and the "lesion-free / symptom-free" wording throughout; title without "Forecasting" (title choice needs your approval) |
| M2 | Abstract and Table 2 significance claims for R − cal → inconclusive under the agreed rule |
| M3 | Label plot-bootstrap-only significance (ResNet, PLACL, feature groups) |
| M4 | Replace the Stage D forward-chaining text and Supplement S5 with the G3 results |
| M5 | Replace the phenological-offset reading with G6 |
| M6 | Rewrite the Discussion / Conclusions sentence about information on "lesion-free / symptom-free" leaves |
| M7 | Add the G1 results to the R / E caveat |
| M9 | Describe the three-part inference rule; verify the pigeonhole citation |
| M12 | Add the Stage G supplementary tables, then extend the F3 number check (M13) |

Non-blocking: M8 (BSS reference label), M10 (lin-head penalty asymmetry), M11 (limitations).

**Decisions needed from you before the revision**
1. Model framing (doc 21 §4): **(A) keep R with the revised scope (recommended)**, (B) cal primary, or (C) no selected model.
2. Approval to start the manuscript and supplement revision (G10) against doc 22 §2.
3. Title choice, after the M1 wording change.

**Housekeeping that needs your permission**
- Restore `smoke_workflow_report.json` from git.
- Make a post-Stage-G backup of `runs/recovery_v2/stageG/` and the working tree.
- Create a checkpoint commit (not authorised yet; the inventory is in §7).
- Remove the scratch worktree.


**Update 2026-12-13:** decision 1 is made: option (A), keep R with the revised scope (doc 21 §5). Decisions 2 and 3 are still open.
