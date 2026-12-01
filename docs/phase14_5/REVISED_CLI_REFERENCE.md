# Phase 14.5 — Revised Software-Only CLI Reference

## Primary Research Pipeline (`src/pipeline.py` & `src/inference/predict.py`)
- `.venv\Scripts\python.exe -m src.pipeline --stage validate` — Data & weather causality validation (`1,628` origins).
- `.venv\Scripts\python.exe -m src.pipeline --stage bundles` — Export/verify Phase 4 bundles.
- `.venv\Scripts\python.exe -m src.pipeline --stage ablations` — Track A ablations.
- `.venv\Scripts\python.exe -m src.pipeline --stage track-b` — Isolated Track B IoT bundles.
- `.venv\Scripts\python.exe -m src.pipeline --stage phase5-external` / `phase5-robustness` / `phase5-strict-cv` / `phase5-qml`
- `.venv\Scripts\python.exe -m src.inference.predict --bundle <path> --sample-ids <ids>` — Standalone bundle inference.

## Optional Software-Only Data Platform (`src/field_data/cli.py`)
All `26` subcommands operate locally on SQLite + JSON/CSV fixtures with zero physical hardware required (`init-experiment`, `init-season`, `register-field`, `register-plot`, `register-leaf`, `register-camera`, `register-weather-station`, `import-rgb`, `import-weather`, `validate`, `qc`, `cross-qc`, `central-dashboard`, `daily-plan`, `dataset-acceptance`, `export`, `export-features`, `manifest`).
