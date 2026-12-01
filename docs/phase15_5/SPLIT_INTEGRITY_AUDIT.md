# Phase 15.5 — Split Integrity Audit

- **Plot & Leaf Isolation:** `src.pipeline --stage validate` and `tests/test_splits.py` confirm `primary_plot_overlap = 0`, `primary_leaf_overlap = 0`, and `cross_year_plot_overlap = 0` across `train`, `validation`, and `test`.
- **Train-Only Preprocessing:** `TrainOnlyScaler` (`src/data/weather_loader.py`) and `MetadataEncoder` (`src/data/metadata_features.py`) fit strictly on training-split arrays (`test_train_only_scaler_does_not_leak_val_mean`, `test_metadata_encoder_fit_train_only_and_allowlist`).
- **Cross-Year (`2023 -> 2024`):** Uses `2023` for training/validation and `2024` as an isolated held-out test year (`692` samples), with no test-year normalization leakage.
