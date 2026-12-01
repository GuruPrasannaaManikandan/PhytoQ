# 10 — Complete Codebase Walkthrough

Organized in dependency order (see `docs/ultimate_audit/CODE_AUDIT/FUNCTION_AND_CLASS_CATALOG.csv` for all `570` symbols):

- **Configuration & Data (`src/data/`):**
  - `config.py`: `HORIZONS`, `MASK_CLASSES`, `WEATHER_CORE_VARS`, `FORBIDDEN_FEATURE_COLS`, `PROJECT_ROOT`.
  - `sequence_builder.py`: `CausalSequenceItem`, `build_causal_sequence_index`, `pad_sequence_metadata`.
  - `weather_loader.py` & `image_loader.py`: Causal weather loading & RGB-only loading (rejects mask paths).
  - `metadata_features.py`: `TrainOnlyScaler`, `MetadataEncoder` (fit on `train` only).
  - `track_b_iot.py`: Isolated AgriDataValue and Lecce loaders.
- **Models (`src/models/`):**
  - `classical_tabular.py`: `Dummy`, `LogisticRegression`, `RandomForest`, `LGBM`.
  - `quantum_layers.py`: `VariationalQuantumTransform`, `MatchedClassicalTransform`, `QuantumEnhancedAttentionBlock`.
  - `deep_models.py`: `WeatherSequenceEncoder`, `LightLeafCNN`, `TemporalSequenceHead`, `WeatherOnlyNet`, `RGBPrecomputedNet`, `RGBEndToEndCNNNet`, `MultimodalConcatNet`, `MultimodalTokenAttentionNet`, `TrackBSequenceAttentionNet`.
- **Validation, Inference & Evaluation:**
  - `src/validation/integrity.py`: `run_phase4_validation` (7 integrity checks).
  - `src/inference/predict.py`: `predict_from_manifest_sample_ids`, `predict_track_b_sample`.
  - `src/evaluation/metrics.py`: `compute_ece`, `select_validation_threshold`, `compute_binary_metrics`, cluster bootstrap.
  - `src/pipeline.py`: Unified CLI (`--stage validate|smoke|...`).
- **Offline Field-Data Platform (`src/field_data/`):** `35` modules (`schema.py`, `storage/store.py`, `ingestion/`, `quality/`, `temporal/`, `export/`, `cli.py` with `26` subcommands) for offline simulation/engineering.
- **Publication Scripts (`scripts/`):** `generate_phase17_artifacts.py`, `build_phase17_docs.py`, `audit_recompute_all.py`, `audit_recompute_p5.py`.
