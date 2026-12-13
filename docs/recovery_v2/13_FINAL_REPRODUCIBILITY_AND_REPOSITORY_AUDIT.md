# 13 — Final Reproducibility and Repository Audit (Stage E)

**Authorisation.** On 2026-12-13 the user gave standing authorisation to complete the remaining stages.

**Constraints.** The audit is read-only. Nothing was moved, deleted, cleaned up or committed. It wrote only to `runs/recovery_v2/stageE/` and to this document.

**Evidence.**
- `scripts/recovery_v2/run_stageE_audit.py` produced `runs/recovery_v2/stageE/stageE_audit.json`, `E2_raw_checksum_verification.csv` and `E4_artifact_manifest.csv`.
- The full test suite produced `runs/recovery_v2/stageE/pytest_all.xml` and `pytest_all.log`.
- An independent fresh audit (§E6) was run by a separate agent with no access to this session's reasoning.

---

## E1. Repository audit

### E1.1 State

| Item | Finding |
|---|---|
| Branch | `recovery/full-scientific-remediation` |
| HEAD | `cc73955` (the only recovery commit, local, **not pushed**) |
| Remote | `origin/main` and `origin/audit/investigation-and-fixes` only |
| Commits on branch | 14 |
| Tracked files | 715 (132 MB) |
| Uncommitted | 36 paths: 7 modified docs, plus new docs 08–13 and 15, the Stage A audit, and the Stage B–E scripts, modules and tests. **All Stage B, C, D and E work is uncommitted.** |
| `runs/` and `data/raw/` | gitignored. No recovery_v2 run output is in git (0 of 8,479 files). |
| Scratch worktree | `…/scratchpad/wt_cc73955` (detached `cc73955`), from the Stage A clean-checkout test. Still registered. Remove it with `git worktree remove <path>` when convenient (not done: no deletions). |

### E1.2 Code health (recovery code: 53 files in `src/recovery_v2`, `src/recovery`, `scripts/recovery_v2`, `tests/recovery_v2`)

| Check | Result |
|---|---|
| `py_compile`, all 53 files | **0 errors** |
| Import of every `src.recovery_v2` module and `src.recovery.r1` | **All OK** |
| Hard-coded absolute paths | **None.** Every path is relative to `ROOT = Path(__file__).parents[…]`. |
| Broken imports | None. `download_extra_leaves.py` imports `download_r2` through a `sys.path` insert into `scripts/recovery/`, which exists and is tracked. |
| Missing dependencies | `requirements.txt` lists numpy, pandas, pillow, matplotlib, pyreadr, requests, urllib3, openpyxl and pytest. **It lacks torch, scikit-learn, scipy and joblib**, which the recovery code imports. PennyLane is used only by the legacy Phase 4 code; the recovery quantum simulator (`quantum_surv_b.py`) is pure torch. |
| `requirements-phase4.txt` | A UTF-16-encoded `pip freeze` from a different environment: numpy 2.5.5, pandas 3.1.1, torch 2.15.0+cpu, scikit-learn 1.9.1. **It does not match the environment that produced the recovery results** (E3.1). It should not be presented as the recovery environment. |
| Duplicate or superseded code | `survival.py` (coupled penalty, Stages 6–8) and `survival_c.py` (decoupled, Stage C) coexist on purpose; `TVModelC` subclasses `TVModel`, and a test proves the diagonal case reproduces the coupled model. Likewise `quantum_surv.py` (Stage 7) and `quantum_surv_b.py` (Stage B). The older script folders `scripts/recovery/` (R1, R2) and the legacy phase scripts in `scripts/*.py` are historical and kept. |
| Dead or legacy modules | `src/models`, `src/inference`, `src/pipeline.py`, `src/training`, `src/phase5` and `src/field_data` belong to the pre-recovery Phase 4–17 work. They include the non-wheat vine sensor (IoT) track, which is outside the remediated scope. Not used by any recovery_v2 result. Kept (no deletions), but **should be labelled as legacy in the README**. |
| Generated artifacts in git | Large legacy PDFs and figures (`docs/PHYTOQ_Phase_3_*.pdf`, 20 MB and 5.8 MB; `docs/phase5/paper/*.pdf`, 11 MB) and legacy prediction CSVs (`data/processed/phase4/predictions/*`, 9.4 MB). Historical, kept. |
| Incorrect docs | The pre-recovery manuscripts (`docs/phase5/paper/`, `paper/` earlier drafts, phase reports) contain claims withdrawn by the recovery: pre-symptomatic detection, quantum benefit, external validation. **They are superseded by docs 10–12 and the new manuscript draft.** See also §E6. |

### E1.3 Historical results preserved

All 109 artifacts in the Stage A manifest (`audit/ARTIFACT_MANIFEST_runs_recovery_v2.csv`, Stages 3–8) were re-hashed: **109/109 present, 0 changed**. Defective intermediate outputs found during later stages were kept and renamed, never overwritten:
- `stageC_image_*_POOLED_DEFECTIVE.*`
- `stageD/fits_DEFECTIVE_fc_D_included_RGB/`

---

## E2. Data provenance

| Dataset | Source | Location | Licence | Downloaded | Files (verified) | Use | Limitations |
|---|---|---|---|---|---|---|---|
| ETH wheat leaf image sequences (SympAtique; ETH 739194) | ETH Research Collection, doi 10.3929/ethz-b-000739194, public libdrive WebDAV share. Dataset record: Anderegg, J. (2025), *High-resolution leaf image sequences with geometric alignment for dynamic trait extraction* (DataCite-verified). Data descriptor: Anderegg & McDonald (2026), *Scientific Data* 13:247, doi 10.1038/s41597-026-06567-y (Crossref-verified). | `data/raw/longitudinal/eth_739194/` (gitignored) | **CC BY 4.0**, confirmed in the DataCite record (SPDX cc-by-4.0) on 2026-12-13 | 2026-12-11 (2,023 RGB + 2,023 masks in two batches: v1 1,628 + extra-leaf 395 on 2026-12-12) | 4,046 files, 2.88 GB. **SHA-256 re-verified: 4,046/4,046 OK** | Images and segmenter masks at every lesion-free prediction origin | One ETH Zurich field site, two seasons. Segmenter labels, not pathology. Tagged-leaf sampling design. |
| ETH 739194 tabular metadata (leaf observations, plots, design, heading dates) | Same share (`meta/…`) | Normalised copies tracked in `data/processed/metadata/eth_739194_*_normalized.csv` (commit `d217caa`, 2026-11-27, produced by `scripts/inspect_metadata.py`) | CC BY 4.0 (same dataset) | Before 2026-11-27 (original raw files **not present on disk**; re-downloadable with `scripts/download_datasets.py`) | 15 files, 12.4 MB (hashes in E4 manifest) | **Label source** (`n_lesion`, PLACL, pycnidia) and design | Raw-to-normalised step not re-run in the recovery; normalised table hash recorded (Stage A) |
| ETH 739194 weather covariates | Same share (`meta/weather_covariates.csv`) | `data/raw/metadata/eth_739194/` | CC BY 4.0 | 2026-12-11 | 1 file, SHA-256 verified | Stage 4 weather (exploratory) | 181 unique vectors across 2,023 origins |
| MeteoSwiss SwissMetNet, station Kloten (KLO), hourly, 2020–2029 file | `https://data.geo.admin.ch/ch.meteoschweiz.ogd-smn/klo/ogd-smn_klo_h_historical_2020-2029.csv` (MeteoSwiss Open Government Data) | `data/raw/weather/` (gitignored); derived `data/processed/weather/` | **Open government data. The exact terms of use were not verified in this audit; reported as unverified, not invented.** | 2026-12-11 | 1 file, 7.7 MB, SHA-256 verified | Weather windows (exploratory; excluded from final model) | Station about 10 km from the field |
| Processed RGB crops | Derived from ETH images | `data/processed/recovery_v2/rgb/` (2,023 files, 2.77 GB, gitignored) | Derivative of CC BY 4.0 data | 2026-12-12 | Hashes in E4 manifest | Hand-crafted RGB features, ResNet embeddings | — |

Inclusion and exclusion criteria are in docs 02 and 14 and doc 12 C.1:
- 1,029 raw leaves; 568 excluded as lesion-positive at the first image;
- 461 at-risk leaves (456 events, 5 censored);
- 2,023 lesion-free prediction origins, 81 plots.

No other dataset is used. Rice, tomato, vine, IoT and any sensor data are outside the recovery scope.

---

## E3. Reproducible workflow

### E3.1 Environment actually used (recorded from the running interpreter)

Python 3.13.9 on Windows 11, CPU only:

| Package | Version |
|---|---|
| torch | 2.13.0+cpu |
| torchvision | 0.28.0 |
| numpy | 2.4.6 |
| pandas | 2.3.3 |
| scipy | 1.17.1 |
| scikit-learn | 1.7.2 |
| joblib | 1.5.2 |
| matplotlib | 3.10.6 |
| statsmodels | 0.14.5 |
| pillow | 12.3.0 |
| pytest | 8.4.2 |
| pennylane | 0.45.1 (legacy only) |

**Recommended fix (not applied):** add a `requirements-recovery_v2.txt` pinning the versions above.

### E3.2 Commands (run from the repository root, in order)

| Step | Command | Inputs | Outputs | Notes |
|---|---|---|---|---|
| 0 | Environment | — | — | `pip install` the E3.1 versions |
| 1 | Data download | ETH share, MeteoSwiss | `data/raw/…` | `python scripts/download_datasets.py`, then `python scripts/recovery_v2/download_extra_leaves.py` |
| 2 | Dataset verification | manifests | `stageE/E2_raw_checksum_verification.csv` | `python scripts/recovery_v2/run_stageE_audit.py` (re-hashes all 4,048 raw files) |
| 3 | Cohort and labels | normalised metadata | `runs/recovery_v2/recovery_v2_samples_full_cohort.csv` | `python scripts/recovery_v2/run_stage3_labels.py`; `make_reference.py` (fold map) |
| 4 | Features | images, weather | `runs/recovery_v2/feature_cache/*`, `stage4/*` | `run_image_features.py`, `run_resnet_features.py`, `run_stage4_leakage.py` |
| 5 | Classical survival models (historical) | 3–4 | `stage5`–`stage8` | `run_stage5_*`, `run_stage6*`, `run_stage8_lambda_nested.py` (about 12 min) |
| 6 | Quantum models | 3–4 | `stage7`, `stageB` | `run_stage7_quantum.py` (16 min); `run_stageB1_circuit_audit.py`, `run_stageB2_trainability.py`, `run_stageB_architectures.py` (hours on 20 workers), then `run_stageB_analysis.py`, `run_stageB_sensitivity_B20000.py` |
| 7 | Final classical and multimodal model | 3–4 | `stageC` | `run_stageC_spec_check.py`; `run_stageC_models.py --gate`; `run_stageC_models.py` (1,269 tasks, 135 min on 20 workers); `--assemble`; `run_stageC_analysis.py`; `run_stageC_image_diagnostics.py` |
| 8 | Robustness | 7 | `stageD` | `run_stageD.py --fit` (714 fits, under 1 min); `run_stageD.py --analyse` |
| 9 | Verification | all | `*/verification/`, `verify_stageD.json` | `verify_stageB.py`, `verify_stageC.py --phase tasks`, `verify_stageC.py --phase analysis`, `verify_stageD.py` |
| 10 | Tables and figures | 7–8 | CSVs, `stageD/fig_*.png`, `paper/figures/` | Produced by the analysis scripts; manuscript figures by `scripts/recovery_v2/make_paper_figures.py` (Stage F) |
| 11 | Tests | — | `stageE/pytest_all.xml` | `python -m pytest tests/recovery_v2` (42 tests) |

**What has been demonstrated:**
- Stages 3 and the fold map were regenerated byte-identically from a clean checkout (Stage A D4).
- Every result table from Stage 5 onwards was **recomputed independently from preserved raw outputs**:
  - Stage A: 131/132 values;
  - Stage B: verify_stageB;
  - Stage C: 117 contrasts, max deviation 4e-16;
  - Stage D: max deviation 5e-5, from rounding.
- The Stage C reproduction gate refitted Stage 6b/8 models to 3e-9.

**What has not been demonstrated:** full regeneration of Stages 5–D from raw data on a different machine.

---

## E4. Artifact preservation

| Item | Where | In git? | Preservation |
|---|---|---|---|
| Folds | `runs/recovery_v2/reference/` (fold map, origins) | No | SHA-256 in the E4 manifest; regenerable with `make_reference.py` (byte-identical) |
| Configurations and hyperparameters | `stageB/stageB_fits.csv`, `stageC/stageC_fits.csv` (per fold: λ pair, inner objective), `stageD/stageD_meta.json` (fixed λ), `stageC/spec_check.json` | No | Hashed |
| Predictions | `stageC_predictions.csv.gz` (555,174 rows), Stage B/D fit pickles | No | Hashed |
| Held-out log-likelihoods | `stageC_leaf_loglik.csv.gz` (125,784 rows), Stage B/D | No | Hashed |
| Statistical outputs | `*_comparisons.csv`, `*_classification.csv`, `D4`–`D6` CSVs | No | Hashed |
| Logs | `runs/recovery_v2/*.log`, `stageC/stageC_run.log`, `stageD/*.log` | No | Hashed |
| Code identity | Stage C/D meta files record SHA-256 of producing scripts; Stage A `CODE_PROVENANCE.csv` | Docs yes; scripts **uncommitted** | **Gap:** runs after `cc73955` were produced from uncommitted code. Commit before release so a hash can be cited. |
| Dependency versions | E3.1; `stageE_audit.json` | Doc only | — |

**Totals:**
- E4 manifest: **8,479 files, 3.15 GB**, SHA-256 each, in `runs/recovery_v2/stageE/E4_artifact_manifest.csv`. This covers the run outputs (`runs/recovery_v2`, 279 MB) and processed inputs (`data/processed/{metadata, recovery_v2, weather}`).
- The raw data (2.9 GB) is verified separately (E2).

**Storage recommendation (not acted on; needs your decision):**
- The 279 MB of run outputs exist as **one local copy**. This is the largest preservation risk.
- Options:
  - an external backup;
  - a release archive (for example a Zenodo deposit of `runs/recovery_v2` without the per-task pickles, about 60 MB);
  - Git LFS.
- Derived image crops are CC BY 4.0 derivatives. Redistribution needs attribution, and is unnecessary because they can be regenerated.
- Do not commit the 2.8 GB of processed crops.

---

## E5. Tests (`python -m pytest tests`, 147 tests, 122 s; `pytest_all.xml`)

| Category | Tests | Passed | Failed | Blocked | Skipped |
|---|---|---|---|---|---|
| Recovery unit and model tests (`tests/recovery_v2`: survival likelihood, B1 integral vs numerical, delayed entry, decoupled penalty, heading shift, quantum circuit unitarity and gradients, cohort labels) | 42 | **42** | 0 | 0 | 0 |
| Recovery R1/R2 (`tests/recovery`) | 4 | 4 | 0 | 0 | 0 |
| Legacy data, labels, splits, temporal alignment, evaluation (`tests/`, `tests/data`, `tests/evaluation`) | 15 | 15 | 0 | 0 | 0 |
| Legacy field-data (vine and IoT track, out of scope) | 65 | 65 | 0 | 0 | 0 |
| Legacy model and integration (Phase 4–7) | 21 | 11 | **3** | **7** | 0 |
| **Total** | **147** | **137** | **3** | **7** | **0** |

**Details:**
- **Failed (3), legacy Phase 4/7 deep-quantum models:** `RuntimeError: mat1 and mat2 must have the same dtype (Float vs Double)` in:
  - `test_models_and_quantum::test_track_a_deep_and_quantum_forward_shapes_and_determinism`
  - `test_end_to_end_smoke::test_track_a_mini_end_to_end_checkpoint_roundtrip`
  - `test_phase7_acceptance::test_multimodal_tensor_shapes_and_quantum_output_bounds`

  This is a real defect, probably a dtype-promotion change in the newer PennyLane/torch stack. It affects only the retired Quantum Model V1 code, which is kept but not used by any recovery result. Not fixed: historical code.
- **Blocked (7), missing artifacts (reported, not counted as passed):**
  - 4 tests need `runs/phase4/bundles/*.bundle.json`, which are not on disk (legacy checkpoints never regenerated);
  - 2 need `data/processed/sensors/agridatavalue_vine_real_only_cleaned.csv` (vine IoT data, outside the wheat scope);
  - 1 needs the Zenodo 22769969 archive (`Plant_Phenomics_Data_and_Models.zip`), a non-recovery dataset.
- **Leakage and statistics checks** are covered by the Stage C specification check (16/16) and the verification scripts, not by pytest.
  - Stage C: 0 missing; 117 contrasts recomputed.
  - Stage D: 714/714 fits; recomputation passed.
  - Stage B: verify_stageB.
- **CLI:** every recovery runner was executed end to end during its stage, with exit code 0 logged.

---

## E6. Independent fresh audit

**Method.** A separate agent with fresh context and read-only access read docs 08–12, the tracker, the core code and the Stage B–D outputs, and recomputed numbers with pandas.

**Overall.**
- About 45 headline numbers checked correct, including every Stage C primary contrast, the selection, the binary metrics, the λ boundary counts, all D3, D4 and D6 cells, the D1 counts and the doc 10 classification counts.
- Every cited file path exists.
- The problems found are in interpretation, not in the computations.

| # | Severity | Finding | Disposition |
|---|---|---|---|
| 1 | High | The cross-season heading-time gain (+1.455) is confounded with λ_spl selection: calendar fits chose 0.01, heading fits chose 1 or 1000. The standard used to dismiss the quantum LOYO gains (λ confound) was not applied here. | **Corrected in text:** doc 12 claim 7 → Inconclusive; manuscript §5.4 and abstract reworded. A common-λ_spl comparison was **not run** (open; would be a new analysis). |
| 2 | High | The Stage D LOYO sensitivity columns use penalties selected on folds that include the target season, with unequal smoothing between arms. | **Corrected:** doc 12 Part D item 1; only the within-season column is used for conclusions. The manuscript reports within-season sensitivities only. |
| 3 | Medium | "+0.09 PR-AUC" is the pooled metric; the registered fold-averaged gain is +0.057. | **Corrected** in doc 12 claim 1. The manuscript uses fold-averaged 0.724 → 0.781. Doc 11 C.4/C.9 still say +0.09: **open** (labelled here). |
| 4 | Medium | Net benefit gain is tiny (0.079 → 0.082 at threshold 0.4) and has no CI; "practical value" is overstated in doc 11. | Manuscript makes no practical-value claim. Doc 11 wording **open**. |
| 5 | Medium | "Calibrated within season" ignores positive intercepts and the outcome-dependent certain subset. | **Corrected:** doc 12 claim 9 and Part D; manuscript §5.1. |
| 6 | Medium | "Image gain vanishes on PLACL = 0" is false for R (0.439 → 0.533). | **Corrected** in doc 12 and manuscript. |
| 7 | Medium | RGB and ResNet features use a mask that includes lesion-class pixels; 63% of lesion-free origins have PLACL > 0 and 16% pycnidia. R is not independent of the label instrument. | **Verified** (1,268 and 319 of 2,023). Disclosed in manuscript §4.2, Discussion and Limitations, and doc 12 Part D. Recomputing features with lesion pixels excluded: **open**. |
| 8 | Medium | R − cal is partly season identification (shared baseline spline); doc 12 wrongly called the baseline season-specific. | **Corrected** doc 12 C.2. Manuscript presents DR − D (+0.108) as the cleaner image estimate. |
| 9 | Medium | LOYO bootstrap ignores training and season variability; significance language gives false precision. | **Corrected** in manuscript (Table 2 note). Doc 11 bolding **open**. |
| 10 | Medium | Doc 11's claim that λ_spl sits at the 0.01 floor "in both directions" is false for 2023→2024 (7 of 13 sets chose 0.1). | **Open** in doc 11 (recorded here). |
| 11 | Medium | Pre-registration is not verifiable: Part A sections and code are untracked. Stray shell lines in doc 12. Tracker header inaccurate. | Stray lines removed; tracker header corrected. **Commit needs the user's instruction** (not done). |
| 12 | Medium | Claims table applied standards unevenly (claim 3 Supported despite corrected-t Holm 0.23). | **Corrected:** claim 3 → Partially supported. |
| 13 | Medium | The trig control is separable (per-input frequencies), not function-class matched; ρ = 0.95 shows only a penalty *confound* (doc 09 also reports ρ = −0.83 for 2023→2024). | **Corrected** in manuscript §4.3, §5.2 and Discussion. Doc 10 wording **open**. |
| 14 | Low | Doc 12 C.4: the leaf bootstrap excludes 0 for two of the "other 7" contrasts. | **Corrected.** |
| 15 | Low | S10 seeds as implemented are +1000–1024, not +100–102; +1000 coincides with the inner-CV seed. | **Corrected** in doc 12 A6; the results are unchanged in meaning. |
| 16 | Low | Forward chaining uses λ from full-season data and extrapolates the spline; 2023 test windows have 12–22 events. | **Corrected:** doc 12 Part D item 2; manuscript §5.4. |
| 17 | Low | Heading imputation uses genotype means that include test plots; same-genotype delay is 2–8.75 days (median 7.5), not "6–9". | Disclosed in manuscript Limitations. Doc 11 figure **open**. |
| 18 | Low | In LOYO, genotypes unseen in training are coded as reference (22 and 7 test leaves). | Disclosed in manuscript Limitations. |
| 19 | Low | Dataset limitations not restated: pycnidia at 16% of origins; 55% of leaves excluded; 456/460 events; short imaging window. | Added to manuscript Limitations. |
| 20 | Low | Doc 10 §2 uses "worse"/"better" for cells that are not Holm-significant. | **Open** in doc 10 (recorded here). The manuscript uses Holm-significant counts only. |
| 21 | Low | `stageD_meta.json` overwritten by the D-D2 rerun; E log-likelihood −2.304 vs −2.305 in doc 11; no Stage E tracker row. | Meta noted in doc 12 Part D; tracker rows E and F added; the doc 11 rounding difference is **open**. |
| 22 | Low | The ±0.03 equivalence margin has no external justification, yet decides R vs DR. | Disclosed in manuscript Limitations. |
| 23 | Low | The Stage B `lin` head's scale parameter is unpenalised, so penalisation between heads is asymmetric. | **Open**; recorded as a limitation of the quantum comparison. |

**Open items left for the authors:**
1. Text fixes in docs 10 and 11 (#3, #4, #9, #10, #13, #17, #20, #21). Those documents are approved stage records and were not silently edited.
2. A common-λ_spl heading comparison (#1).
3. RGB features recomputed without lesion-class pixels (#7).
4. Symmetric head penalisation (#23).
5. Commit (#11).

The last four need new computation or the user's instruction.

---

## Final top-to-bottom verification (2026-12-13; log: `runs/recovery_v2/stageF/final_verification.log`)

| Check | Result |
|---|---|
| `pytest tests/recovery_v2` | 42 passed |
| Stage C specification check | 16/16 PASS |
| Stage B verification, tasks | 1,014/1,014; 0 missing; 0 problems |
| Stage B verification, analysis | 291 comparisons recomputed; max deviation 1.4e-16; all matched |
| Stage C verification, tasks | 1,269/1,269; 555,174 prediction rows; 0 failures |
| Stage C verification, analysis | 117 contrasts; max deviation 4.4e-16 |
| Stage D verification | 33 + 13 rows recomputed; max deviation 5e-5 (table rounding) |
| Manuscript F3 check | 62 numbers matched; 5 figures present; 36 references verified |
| Raw data re-hash | 4,048/4,048 OK |
| Artifact manifest | 8,481 files hashed (now including stageF) |
| Recovery code compile and imports | 0 errors |
| Full legacy suite (from E5) | 137 pass, 3 fail, 7 blocked (not counted as passed) |

**Git.** HEAD `cc73955`. 45 uncommitted paths. Nothing committed, pushed, merged or deleted during Stages D–F.
