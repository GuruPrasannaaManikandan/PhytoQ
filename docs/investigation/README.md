# PhytoQ investigation and paper package (December 2026)

| # | Deliverable (from the brief) | File |
|---|---|---|
| — | Running investigation log (batches 1–5, findings F1–F20) | INVESTIGATION_LOG.md |
| 1, 2 | Repository architecture report, model inventory | 01_ARCHITECTURE_AND_MODEL_INVENTORY.md |
| 3, 4 | Quantum implementation, mathematics, defect audit (Q1–Q9) | 02_QUANTUM_AUDIT.md |
| 5, 6, 7, 11 | Reproducibility, verified result tables, novelty, threats to validity | 03_VERIFIED_RESULTS_REPRODUCIBILITY_NOVELTY.md |
| 8, 9, 10 | Revised paper with architecture diagram and verified references | ../../paper/PHYTOQ_MANUSCRIPT_v2_DRAFT.md |
| 12 | Defence questions and answers | 04_DEFENCE_QA.md |
| 13 | Learning documents (quizzes and answer keys) | LEARNING_01_QUANTUM_BASICS.md, LEARNING_02_TO_06.md |

## Most important findings, in order
1. **F8:** a metadata or observation-index baseline matches every model on the full cohort.
2. **F9:** 59 % of "pre-lesion" origins already show necrotic pixels. Use the Cohort_B results.
3. Cohort_B CV: weather is the strongest early-warning modality.
4. **Q2:** attention is uniform, so the quantum Q/K path is inert. E5 ≈ E6 (TOST ±0.05).
5. **Q1:** 8 of 48 quantum parameters are dead (final-layer RZ).
6. **F15/F19:** p-values for Zenodo and AgriDataValue are stored in mislabeled columns, and the original manuscript omitted these secondary pro-quantum results.

## Code fixes applied (2026-12-11, approved by the user)
Existing result CSVs and checkpoints are untouched. The fixes only affect future reruns.
1. **p-value columns (F15, F19, plus a third case found while fixing):** comparison rows now write `pr_p_value` and `roc_p_value` instead of reusing `brier` / `val_pr_auc`. Files: `src/phase5/run_external_zenodo_wheat.py`, `src/phase5/run_strict_cohort_eval.py`, `src/training/run_track_b_iot.py`. The strict-cohort CSV also hid its p-values in `brier`: Cohort_B E6 − E5 p = 0.735 / 0.230 / 0.375 (H3/H5/H7), C2 0.240 / 0.385 / 0.365, B_strict_target 0.130 / 0.595. None are significant.
2. **Test-fold fallback (F14):** `run_strict_cohort_eval.py` now skips a fold whose inner validation lacks a class, instead of early-stopping on the test fold. This does not affect published results (the branch never triggered).
3. **Seeded shuffling (Q8):** `make_seeded_loader` and an optional `shuffle_seed` were added to `_train_binary_model`. They are used for all E5/E6 runs (main suite, 6q / no-reupload ablations, phase-5 ablations, year-gen multiseed, strict-cohort CV), and Zenodo and Track B loaders get a seeded generator. Paired E5/E6 runs now see identical batch order. **Consequence:** reruns will not bit-match the original (unseeded-order) runs. Report any rerun as a new, labelled experiment.
4. **Tests:** `tests/models/test_audit_fixes.py` covers the inactive final-layer RZ (Q1), the p-value keys, and loader determinism (the last is skipped without lightgbm).

Test run on this machine:
- `tests/models`: 7 passed, 1 skipped.
- Full suite excluding 3 modules that need `lightgbm`: 85 passed, 5 failed.
- All 5 failures are pre-existing `FileNotFoundError`s for data/raw, processed images, weather files and bundles that are not on this machine.
