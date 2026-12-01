# Temporal Leakage Report (`docs/ultimate_audit/DATA_AUDIT/TEMPORAL_LEAKAGE_REPORT.md`)

- **Sequence Causality (`src/data/sequence_builder.py`):** Every `CausalSequenceItem` enforces `r["t0_dt"] <= cur_t0` and `obs_index_in_seq <= target_obs_index`.
- **Pipeline Validation (`--stage validate`):** `longitudinal_sequence_causality.causal_errors = 0`, `weather_causality_and_shape.error_count = 0`, `horizon_censoring_exact.error_count = 0`.
- **Adversarial Future-Injection Test:** Appending a synthetic `2099-01-01 00:00:00` observation to `phase4_sample_manifest.csv` altered `0` of `1,628` historical `CausalSequenceItem` records.
- **Feature Guard:** `FORBIDDEN_FEATURE_COLS` (`src/data/config.py`) blocks identifiers, target labels, and `t0` mask counts.
