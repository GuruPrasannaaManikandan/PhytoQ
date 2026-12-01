# PhytoQ — Repository Baseline Audit (Stage 1)

**Audit Date:** 2026-11-30  
**Git HEAD:** `236b99b28fd980d60a67468d7337e3a82da7afd2` (`main`, remote `origin = https://github.com/GuruPrasannaaManikandan/PhytoQ.git`)

## 1. Repository Inventory
- **Source Code (`src/`):** `src/data/` (`8` modules), `src/models/` (`classical_tabular.py`, `deep_models.py`, `quantum_layers.py`), `src/training/` (`6` scripts), `src/inference/` (`4` modules), `src/evaluation/` (`7` modules), `src/phase5/` (`8` modules), `src/validation/` (`integrity.py`), `src/pipeline.py`, and `src/field_data/` (`28` modules across Phases 11–15).
- **Configurations & Data (`configs/`, `config/`, `data/`):** `configs/phase4_base.yaml`, `config/phase11/field_data_schema.json`, `data/` (`13,700` files including ETH *SympAtique* longitudinal wheat RGB/masks, MeteoSwiss KLO weather windows, Track B AgriDataValue & Lecce IoT datasets, and Phase 4/5 processed manifests/predictions).
- **Saved Model Artifacts (`runs/`):** `69` Phase 4 bundles, `634` Phase 5 bundles, `58` Track B bundles (`507` `.pt` checkpoints, `368` `.joblib` models).
- **Pre-Existing Verified Result Tables:**
  - Phase 4: `deep_and_quantum_summary.csv` (`675` rows), `deep_and_quantum_comparisons.csv` (`21` rows), `tabular_baselines_summary.csv` (`996` rows), `track_b_agridatavalue_results.csv` (`66` rows), `track_b_lecce_results.csv` (`5` rows).
  - Phase 5: `phase5_cohort_manifest.csv` (`1,628` rows), `p5_str02_03_strict_retrained_cv.csv` (`104` rows), `p5_ext01_zenodo_wheat_oof.csv` (`14` rows), `p5_qml_ablations.csv` (`116` rows), `p5_qml_paired_comparisons.csv` (`12` rows), `p5_gen02_window_and_noise.csv` (`36` rows), `p5_gen03_image_geometry.csv` (`48` rows), `p5_int01_modality_drop.csv` (`72` rows), `p5_gen04_subgroups.csv` (`444` rows).
- **Tests (`tests/`):** `97` passing tests (`32` core/Track A/B/Phase 5 + `65` `tests/field_data/`).

## 2. Key Baseline Gaps & Scope Discrepancies Identified
1. **Hardware/Field Scope Overreach (Phases 10–15):** Phases 10–15 planned physical IoT/field/qPCR deployment (`TEROS 12`, `PHYTOS 31`, `SHT45`, `LoRaWAN`, `qPCR`), which is **now overridden by the Software-Only Scope Decision (Phase 14.5)**.
2. **CSV Parsing Defect Found During Inspection:** `reports/dataset_compatibility_matrix.csv` failed `pd.read_csv()` with `ParserError: Expected 19 fields in line 24, saw 20` (historical Phase 9 artifact; noted without altering raw research data).
3. **PDF/DOCX Tooling:** `reportlab` and `matplotlib` are installed in `.venv`; `python-docx`, `pandoc`, `wkhtmltopdf`, and `soffice` are not installed (DOCX will be generated via standard Python `zipfile` OOXML if needed).
4. **Scientific Boundaries:** Track A (`ETH SympAtique` + `MeteoSwiss KLO`) provides longitudinal RGB + weather + human/toolkit segmentation masks (`class 85` lesions), **not** plot-level soil IoT or biological qPCR infection timestamps; `PennyLane default.qubit` is a classical statevector simulator, not physical quantum hardware.
