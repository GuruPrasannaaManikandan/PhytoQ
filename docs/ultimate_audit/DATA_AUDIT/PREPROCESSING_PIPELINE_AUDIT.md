# Preprocessing Pipeline Audit (`docs/ultimate_audit/DATA_AUDIT/PREPROCESSING_PIPELINE_AUDIT.md`)

- **Train-Only Fitting:** `TrainOnlyScaler` and `MetadataEncoder` (`src/data/metadata_features.py`) fit strictly on `train` rows and transform `validation`/`test` deterministically (verified by `tests/data/test_phase4_data.py`).
- **RGB Caching (`src/data/resnet_cache.py`):** Precomputes ResNet-18 `512`-d frame embeddings deterministically per `sample_id` (`img_t0` only, no future frames).
- **Sequence Padding (`pad_sequence_metadata`):** Left-pads shorter sequences with the earliest observed frame, `dt_days = 0.0`, and `valid_mask = 0.0` for padded slots.
