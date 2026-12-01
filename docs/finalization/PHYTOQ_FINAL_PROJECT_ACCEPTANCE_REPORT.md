# PHYTOQ — Final Project Acceptance Report

**Scope:** 100% Software-Only Computational Research Framework & Publication Package  
**Acceptance Verdict:** **ACCEPTED (SOFTWARE-ONLY RESEARCH & PUBLICATION READY)**

---

## 1. Final Architecture & Scope Correction (Phase 14.5)
PhytoQ operates strictly as a software-only, offline, reproducible research framework with two strictly separated modeling tracks and an offline data-engineering toolkit:

- **Track A (ETH SympAtique Wheat Foliar Disease Forecasting):** Longitudinal RGB leaf imagery (`seq_len <= 4`) and strictly causal meteorological dynamics (`WEATHER_CORE_VARS`, `H3` / `H5` / `H7` horizons) across `1,628` origins (`260` leaves, `72` plots; `2023`: `936`, `2024`: `692`).
- **Track B (Independent IoT Microclimate/Soil Benchmarks):** Evaluated independently without cross-dataset fusion against Track A (`runs/track_b/`, `table06_zenodo_external_oof.csv`).
- **Offline Field-Data Engineering Package (`src/field_data/`):** SQLite/JSONL/CSV ingestion, QC, causal alignment, and experimental layout utilities (`26` CLI subcommands via `python -m src.field_data.cli --help`) retained strictly as offline software simulation/engineering tooling, with **zero** claims of physical hardware deployment, live LoRaWAN telemetry, or molecular qPCR field validation (`README.md` lines 115–121, `docs/phase14_5/`).

---

## 2. Dataset, Experiment, and Model Inventories
- **Validation (`python -m src.pipeline --stage validate`):** `overall_passed: true`, `total_samples: 1628`, `primary_plot_overlap: 0`, `primary_leaf_overlap: 0`, `cross_year_plot_overlap: 0`, `horizon_censoring_exact: true (error_count: 0)`, `mask_integrity_and_exclusion: true (n_other_pixels: 0, non_rgb_image_paths: 0)`, `longitudinal_sequence_causality: true (causal_errors: 0)`, `weather_causality_and_shape: true (error_count: 0)`.
- **Historical & Finalized Artifacts Preserved:** `69` Phase 4 bundles, `634` Phase 5 bundles, `58` Track B bundles (`507` `.pt`, `368` `.joblib`), and `runs/final_phase16/` (`51` summary rows in `docs/phase16/FINAL_RESULTS_TABLES.csv`).

---

## 3. Verification & Reproducibility Results
- **Full Test Suite (`pytest tests -v`):** **97 passed, 0 failed, 0 skipped** (`1 warning` in `tests/integration/test_phase7_acceptance.py::test_multimodal_tensor_shapes_and_quantum_output_bounds`, `228.62s` / `0:03:48`).
- **Reproducibility Manifests (SHA-256 verified, 0 mismatches):**
  - `docs/phase7/reproducibility_manifest.json`: `8 / 8` intact
  - `docs/phase14_5/PHASE14_5_REPRODUCIBILITY_MANIFEST.json`: `8 / 8` intact
  - `docs/phase15_5/PHASE15_5_REPRODUCIBILITY_MANIFEST.json`: `11 / 11` intact
  - `docs/phase16/PHASE16_REPRODUCIBILITY_MANIFEST.json`: `30 / 30` intact
  - `docs/phase17/PHASE17_REPRODUCIBILITY_MANIFEST.json`: `27 / 27` intact

---

## 4. Headline Scientific & Quantum Findings
1. **Primary `S0` Test (`n = 238`) Performance:**
   - **`H3`:** `E2_rgb_handcrafted_supp logreg PR-AUC = 0.6402, ROC-AUC = 0.7914`; `E2_rgb_resnet_seq4_unsupp PR-AUC = 0.6464, ROC-AUC = 0.7559`; `E4_multimodal_concat PR-AUC = 0.5999, ROC-AUC = 0.7421`; `E5_matched_cattn_4d PR-AUC = 0.5877, ROC-AUC = 0.7270` (`68,507` params, `21.9s`); `E6_quantum_attn_4q PR-AUC = 0.6033, ROC-AUC = 0.7340` (`68,475` params, `36.9s`).
   - **`H5`:** `E6_quantum_attn_6q PR-AUC = 0.8471, ROC-AUC = 0.7762` (`139.4s`) vs `E5_matched_cattn_6d PR-AUC = 0.8159, ROC-AUC = 0.7577` (`52.2s`).
   - **`H7`:** `E2_rgb_resnet_seq4 PR-AUC = 0.9191, ROC-AUC = 0.7587`; `E4_multimodal_concat PR-AUC = 0.9089, ROC-AUC = 0.7447`.
   - **6-Decimal Prediction Parity Check:** `H3 E6_quantum_attn_4q s42` recomputed vs reported `PR-AUC = 0.608408, ROC-AUC = 0.736671, Brier = 0.267303`.
2. **Strict Cohort & Modality-Drop Ablation (`Cohort_B`, `n = 663` OOF `H3`):**
   - `E4_multimodal_concat PR-AUC = 0.4078`.
   - Modality-drop `H3`: `Full = 0.5406` vs `Drop_RGB = 0.4162`, confirming RGB imagery carries the primary predictive signal.
3. **Null Quantum Advantage:**
   - Across all `12` paired comparisons (`p5_qml_paired_comparisons.csv`), `E6` variational quantum attention (`default.qubit`, `diff_method="backprop"`) is statistically indistinguishable from parameter-matched classical `E5` (`p > 0.10`; e.g., `H3 4q vs 4d delta_pr_auc = -0.0029, 95% CI [-0.0480, 0.0541], p = 0.857`) while incurring substantially higher runtime.
4. **Interpretability Audit:**
   - ResNet Grad-CAM (`N = 71`, `p5_int01_gradcam_cohort_stats.csv`) shows background reliance (`cam_mean_leaf = 0.2001` vs `cam_mean_bg = 0.2448`, `hot20_in_leaf_frac = 0.3034`).
   - Temporal attention exhibits near-uniform weights (`attn_entropy = 1.382–1.385` in `p5_int01_attention_diagnostics.csv`).

---

## 5. Publication Package Status (Phase 17)
- `paper/PHYTOQ_MANUSCRIPT.md`
- `paper/PHYTOQ_MANUSCRIPT.pdf` (`726,377` bytes, ReportLab, figures embedded)
- `paper/PHYTOQ_MANUSCRIPT.docx` (`7,822` bytes, OOXML validated)
- `paper/SUPPLEMENTARY_MATERIAL.md`, `paper/REFERENCES.bib` (`10` verified BibTeX entries), `paper/COVER_LETTER.md`, `paper/AUTHOR_CHECKLIST.md`, `paper/REPRODUCIBILITY_GUIDE.md`
- `paper/FIGURES/` (`5` PNGs) & `paper/TABLES/` (`7` CSVs)
- `docs/phase17/` (`6` audit/manifest deliverables)

---

## 6. Known Limitations & Master Completion Matrix
- **Limitations:** Software-only evaluation (no physical QPU, no live field hardware/LoRaWAN/qPCR); Track A and Track B remain separate; Grad-CAM background attribution bias; historical Phase 9 `reports/dataset_compatibility_matrix.csv` line 24 retains 20 vs 19 CSV fields (preserved untouched and logged in `docs/phase15_5/DEFECT_REGISTER.csv`).

| Stage / Phase | Deliverable Directory | Manifest / Checksums | Status |
|---|---|---|---|
| Baseline Audit | `docs/finalization/REPOSITORY_BASELINE_AUDIT.md` | — | COMPLETE |
| Phase 14.5 Scope Correction | `docs/phase14_5/` (9 files) + `README.md` | `8 / 8` verified | COMPLETE |
| Phase 15.5 Independent Audit | `docs/phase15_5/` (12 files) | `11 / 11` verified | COMPLETE |
| Phase 16 Final Experiments | `runs/final_phase16/` + `docs/phase16/` (16 files) | `30 / 30` verified | COMPLETE |
| Phase 17 Publication Package | `paper/` + `docs/phase17/` (6 files) | `27 / 27` verified | COMPLETE |
| Final Verification & Acceptance | `pytest tests -v` (`97 passed`) + `docs/finalization/PHYTOQ_FINAL_PROJECT_ACCEPTANCE_REPORT.md` | `Phase 7 (8/8)` + all above | COMPLETE |
