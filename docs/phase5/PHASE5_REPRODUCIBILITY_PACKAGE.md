# PHYTOQ — PHASE 5 REPRODUCIBILITY PACKAGE & EXECUTION GUIDE

> **Repository Branch:** `main` (base commit `e45cc70`, preserved untouched during Phase 5)  
> **Directory Isolation Guarantee:** All Phase 5 code, intermediate artifacts, result CSVs, figures, figure source CSVs, and publication documents live strictly inside [`src/phase5/`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/phase5/), [`data/processed/phase5/`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/processed/phase5/), [`runs/phase5/`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/runs/phase5/), [`tests/phase5/`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/tests/phase5/), and [`docs/phase5/`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase5/). Immutable upstream inputs ([`samples.csv`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/processed/metadata/samples.csv), `splits/*.csv`, `data/raw/`, Phase 3 PDFs/MDs, and Phase 4 result CSVs/checkpoints) remain unaltered.

---

## 1. Verified Computational Environment

All Phase 4 and Phase 5 experiments run inside the local Python virtual environment at `.venv\Scripts\python.exe` on Windows:

- **Python:** `3.13.14`
- **Deep Learning & Vision:** `torch 2.15.0+cpu`, `torchvision` (`ResNet-18` default ImageNet-1K pretrained weights), `Pillow`
- **Quantum Simulation:** `pennylane 0.45.1` (`default.qubit` statevector simulator with `diff_method="backprop"` and PyTorch interface)
- **Classical ML & Statistics:** `scikit-learn 1.9.1`, `lightgbm 4.7.0`, `scipy 1.18.1`, `numpy`, `pandas`
- **Visualization & Publication PDF:** `matplotlib 3.11.2`, `reportlab 5.1.2`
- **Configuration & Determinism:** Core hyperparameters and feature bounds reside in [`configs/phase4_base.yaml`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/configs/phase4_base.yaml). Multi-seed runs pin Python/NumPy/PyTorch RNGs across `{42, 1337, 2026}`.

Exact dependency specification: [`requirements-phase4.txt`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/requirements-phase4.txt).

---

## 2. Exact Phase 5 Execution Sequence (From Raw/Processed Data to Manuscript)

All commands execute from repository root (`C:\Users\CH.SC.U4CSE24138\PhytoQ`):

### Step 1 — Cohort Manifest, Temporal Audit & Saved-Model Audit (`P5-STR-01/02/03`)
```powershell
.venv\Scripts\python.exe -m src.phase5.strict_cohorts
.venv\Scripts\python.exe -m src.phase5.run_strict_cohort_eval
```
Produces:
- `data/processed/phase5/phase5_cohort_manifest.csv` (`1,628` rows with strict `cohort_A..D3` & `strict_label_H3/H5/H7`)
- `data/processed/phase5/results/p5_temporal_and_cohort_audit.json`
- `data/processed/phase5/results/p5_str01_saved_model_cohorts.csv`
- `data/processed/phase5/results/p5_str02_03_strict_retrained_cv.csv`
- `docs/phase5/figures/p5_fig02_strict_cohort_examples.png`

### Step 2 — Generalization, Shift, Calibration & Robustness (`P5-GEN-01..04`)
```powershell
.venv\Scripts\python.exe -m src.phase5.run_generalization_and_robustness
```
Produces `p5_gen01_year_distribution_shift.csv`, `p5_gen01_calibration_recheck.csv`, `p5_gen02_window_and_noise.csv`, `p5_gen03_image_geometry.csv`, and `p5_gen04_subgroups.csv`.

### Step 3 — Critical Multi-Seed Quantum-Classical Ablations (`P5-QML-01/02`)
```powershell
.venv\Scripts\python.exe -m src.phase5.run_quantum_critical_ablations
```
Produces `p5_qml_ablations.csv` and `p5_qml_paired_comparisons.csv` (`4q vs 6q`, `L=1,2,3`, `ring/linear/none` entanglement, `reupload`, wider classical `d=16/32`, `qml.specs` gate/depth counts, `tracemalloc` peak Python heap MB, QNode evaluations).

### Step 4 — External Longitudinal Wheat Validation (`P5-EXT-01`, Zenodo `22769969`)
```powershell
.venv\Scripts\python.exe -m src.phase5.run_external_zenodo_wheat
```
Reads [`data/raw/longitudinal/zenodo_22769969/Plant_Phenomics_Data_and_Models.zip`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/raw/longitudinal/zenodo_22769969/Plant_Phenomics_Data_and_Models.zip) directly (no manual pre-extraction required) and writes `p5_ext01_zenodo_wheat_oof.csv` and `p5_ext01_zenodo_wheat_folds.csv`.

### Step 5 — Quantitative Interpretability Suite (`P5-INT-01`)
```powershell
.venv\Scripts\python.exe -m src.phase5.run_interpretability_suite
```
Produces `p5_int01_gradcam_cohort_stats.csv`, `p5_int01_weather_temporal_saliency.csv`, `p5_int01_weather_perm_importance.csv`, `p5_int01_modality_drop.csv`, and `p5_int01_attention_diagnostics.csv`.

### Step 6 — Publication Figures, Source Data & Manuscript PDF Rendering
```powershell
.venv\Scripts\python.exe -m src.phase5.generate_publication_figures
```
Generates all publication figures under `docs/phase5/figures/` alongside machine-readable plotting tables under `data/processed/phase5/figure_source_data/`, and renders `docs/phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.pdf` via [`src/phase5/render_phase5_pdf.py`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/phase5/render_phase5_pdf.py).

### Step 7 — Full Automated Verification Suite
```powershell
.venv\Scripts\python.exe -m pytest tests -v
```
Executes all legacy Phase 2 (`5`), Phase 4 (`16`), and Phase 5 (`tests/phase5/test_phase5_pipeline.py`) verification checks.

---

## 3. Code & Artifact Directory Index

| Component | Path | Purpose |
|---|---|---|
| Core Phase 4 Pipeline | [`src/data/`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/data/), [`src/models/`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/models/), [`src/training/`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/training/) | Loaders, ResNet cache, classical baselines, VQC & `MultimodalTokenAttentionNet` (`entanglement="ring"` default) |
| Strict Cohorts & CV | [`src/phase5/strict_cohorts.py`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/phase5/strict_cohorts.py), [`run_strict_cohort_eval.py`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/phase5/run_strict_cohort_eval.py) | `Cohort A..D3` partitioning, temporal audit, `P5-STR-01/02/03` evaluation |
| Robustness & Shift | [`src/phase5/run_generalization_and_robustness.py`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/phase5/run_generalization_and_robustness.py) | `2023->2024` KS shift, Platt recalibration, `3d/7d/14d` window & noise, `96x384/128x512/224x224` geometry, subgroups |
| Quantum Ablations | [`src/phase5/run_quantum_critical_ablations.py`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/phase5/run_quantum_critical_ablations.py) | `P5-QML-01/02` multi-seed VQC depth/entanglement/width & compute profiling |
| External Validation | [`src/phase5/run_external_zenodo_wheat.py`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/phase5/run_external_zenodo_wheat.py) | Zero-leakage 5-fold spatial GroupKFold on Zenodo `22769969` |
| Interpretability | [`src/phase5/run_interpretability_suite.py`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/phase5/run_interpretability_suite.py) | Multi-image Grad-CAM stats, temporal weather gradients, permutation drop, modality-drop & attention routing |
| Tests | [`tests/`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/tests/) | Phase 2, Phase 4 & Phase 5 unit/integration tests |
| Phase 5 Reports & Paper | [`docs/phase5/`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase5/) | All technical audit reports, `12` PNG figures + manuscript MD/PDF |
