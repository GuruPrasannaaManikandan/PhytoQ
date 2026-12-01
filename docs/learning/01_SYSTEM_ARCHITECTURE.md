# 01 — System Architecture

## 1. High-Level Software Architecture
PhytoQ separates **core research modeling** (`src/data`, `src/models`, `src/training`, `src/evaluation`, `src/inference`, `src/pipeline.py`) from the **offline field-data engineering toolkit** (`src/field_data/`).

```mermaid
flowchart TD
  Raw["ETH SympAtique RGB + MeteoSwiss Weather"] --> Data["src/data/: sequence_builder, weather_loader, metadata_features"]
  Data --> Val["src/validation/integrity.py (--stage validate)"]
  Data --> Classical["src/models/classical_tabular.py (LogReg, RF, LGBM)"]
  Data --> Deep["src/models/deep_models.py + quantum_layers.py (GRU, ResNet18, E5, E6)"]
  Classical --> Bundles["runs/ (.pt, .joblib, .bundle.json)"]
  Deep --> Bundles
  Bundles --> Infer["src/inference/predict.py (--stage smoke)"]
  Bundles --> Eval["src/evaluation/metrics.py (PR-AUC, ROC-AUC, ECE, Bootstrap)"]
  Eval --> P16["runs/final_phase16/"]
  P16 --> Pub["scripts/generate_phase17_artifacts.py + build_phase17_docs.py -> paper/"]
```

## 2. Major Directories
- `src/`: Core Python package (`82` `.py` files).
- `tests/`: Automated `pytest` suite (`17` files, `97` tests).
- `scripts/`: Experiment/audit/publication scripts (`19` files).
- `data/`: Raw, extracted, processed manifests, weather windows, and raw predictions.
- `runs/`: `875` saved model bundles (`507` `.pt`, `368` `.joblib`) and `runs/final_phase16/` CSVs.
- `paper/`: Manuscript (`MD`, `PDF`, `DOCX`), `5` figures, `7` tables, `REFERENCES.bib`.
