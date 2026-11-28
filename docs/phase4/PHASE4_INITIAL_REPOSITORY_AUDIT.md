# PHYTOQ — PHASE 4 INITIAL REPOSITORY AUDIT

**Project:** PhytoQ — Hybrid Quantum-Classical Multimodal Temporal Framework for Pre-Symptomatic Plant Disease Risk Forecasting  
**Audit Date:** 2026-11-27  
**Repository Branch / Commit:** `main` at `e45cc70` (`clean`, with untracked verified Phase 3 deliverables in `docs/`)

---

## 1. Existing Repository & Environment Assessment (Part 1)

### 1.1 Existing Scripts, Data, and Tests Verified at Phase 4 Entry
- **Phase 2 Data Construction Scripts (`scripts/`):** `select_sequences.py`, `construct_samples.py`, `generate_labels.py`, `align_weather.py`, `preprocess_images.py`, `create_splits.py`, `validate_dataset.py`, `dataset_statistics.py`, `download_datasets.py`, `download_selected_sequences.py`.
- **Immutable Processed Track A Dataset:** `data/processed/metadata/samples.csv` (`1,628` pre-lesion origins across `260` leaves / `72` plots; `SHA-256: 69bead687bd54fad9095b11a5fbca9434a80ffd7bf608970691de871cd39a3ab`), aligned leaf-masked RGB `.jpg` crops (`data/processed/rgb/images/`), aligned masks (`data/processed/rgb/masks/`), `weather_7d` (`168h`), `weather_14d` (`336h`), and plot-grouped splits (`data/processed/splits/{train,validation,test}.csv` = `1,142 / 244 / 242`).
- **Existing Phase 2 Tests (`tests/`):** `test_data_integrity.py`, `test_labels.py`, `test_splits.py`, `test_temporal_alignment.py` (`5/5` passing baseline).
- **Phase 3 Scientific Audit Deliverables (`docs/`, preserved unmodified):** `PHYTOQ_Phase_3_Technical_Research_and_Documentation_v1.0.{md,pdf}`, `v1.1.{md,pdf}`, and `PHYTOQ_Phase_3_Final_Data_Integrity_Audit.{md,pdf}`.
- **Isolated Track B Raw/Cleaned Sensor Data:** `data/processed/sensors/agridatavalue_vine_real_only_cleaned.csv` (`1,511` real daily rows, `2020–2024`) and `data/raw/iot/mendeley_c837v6p8ph_lecce/dataset_zone_{1..5}_preprocessed.csv` (`9,531–12,676` hourly IoT rows in sectors `1, 2, 4, 5`).

### 1.2 Gaps Identified at Phase 4 Start
1. **No Modeling / Training / Evaluation Source Tree:** Zero `src/`, `configs/`, or model/training/quantum modules existed (`E1`–`E6` unimplemented).
2. **Missing Phase 4 Dependencies in Global Python (`C:\Program Files (x86)\python.exe`):** `scipy`, `scikit-learn`, `lightgbm`, `pyyaml`, `torch`, `torchvision`, and `pennylane` were absent.
3. **Phase 3 Audit Carry-Over Actions Pending Implementation:** Stratum slice tagging (`S3a`, `S3b`, `sym0`, `S3c`, `<0.5d`), constrained edge/chroma white-mark suppression (`Strategy S4`), aspect-preserving RGB pipeline, longitudinal sequence builder (`K<=4`), calibration (`Brier`/`ECE`), plot-cluster bootstrap inference, and Grad-CAM margin check.

### 1.3 Compute & Runtime Environment Provisioned
- **CPU / Memory / Storage:** Intel x64 `20`-CPU host; `Python 3.13.14` (`MSC v.1944`); `NVIDIA GeForce RTX 3070` (`8192 MiB` VRAM, CUDA UMD `13.3`) present on host; `167.39 GB` free disk on `C:\`.
- **Isolated Environment (`.venv/`, git-ignored):** Provisioned with verified package versions (`requirements-phase4.txt`):
  - `numpy 2.5.5`, `pandas 3.1.1`, `scipy 1.18.1`, `scikit-learn 1.9.1`, `lightgbm 4.7.0`, `pyyaml 6.0.4`, `matplotlib 3.11.2`, `pillow 13.0.0`, `pytest 9.2.0`
  - `torch 2.15.0+cpu`, `torchvision 0.29.2+cpu` *(CPU wheels chosen deliberately over `2.60 GB` `cu126` wheel due to download bandwidth constraints; `lightning.qubit`/`default.qubit` PennyLane quantum circuits and cached ResNet-18 embeddings train smoothly on multi-core CPU across `N=1,628` samples)*
  - `pennylane 0.45.1`, `pennylane-lightning 0.45.0`

---

## 2. Prioritized Phase 4 Execution Plan

1. **Modular Data & Validation (`src/data/`, `src/validation/`, `tests/data/`):** Stratum manifest (`S0`–`S3c`), strict anti-leakage checks, train-only scalers, causal longitudinal sequences (`K<=4`), constrained white-mark suppression, isolated Track B loaders.
2. **Track A Classical Baselines (`E0`–`E4`):** Tabular (`LogReg`, `RF`, `LightGBM`) and deep (`WeatherGRU` `7d`/`14d`, `ResNet-18` `t0` vs `Seq4`, `LightLeafCNN`, `MultimodalConcat`) across `H3/H5/H7` on both `primary_plot_grouped` and `year_generalization`.
3. **Matched Classical vs Quantum Evaluation (`E5` vs `E6`):** Exact bottleneck (`d=4, 6`) parameter-matched comparison over multi-seed runs, re-upload ablations, cluster bootstrap p-values, and Grad-CAM spatial inspection.
4. **Track B Real-Only IoT Benchmarks:** `AgriDataValue` real-only (`down_mildew`, `powdery_mildew`) and `Lecce` 5-sector `24h` soil moisture forecasting.
5. **Reproducibility, Documentation & Final Audit:** Expanded `pytest` suite, figure generation, technical PDF report, `README.md` commands, and per-component completion audit.
