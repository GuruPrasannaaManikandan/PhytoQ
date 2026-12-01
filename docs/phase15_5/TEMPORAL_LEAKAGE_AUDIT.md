# Phase 15.5 — Temporal Leakage Audit

- **Track A Weather Windows:** `src.pipeline --stage validate` verified `1,628` samples / `3,256` weather windows with `0` causal errors (`hours_before_t0 < 0` enforced by `load_weather_window()` in `src/data/weather_loader.py`).
- **Track A Longitudinal Sequences & Inference:** `src/inference/predict.py` and `test_inference_blocks_mask_image_and_future_dt` verify rejection of `dt > 0` and mask paths.
- **Software-Only Data Platform (`src/field_data/`):** `export_three_modality_dataset` enforces `t < t0_utc` (`allow_equal=False`) for weather/telemetry, `t <= t0_utc` for RGB, `max_interp_gap_steps=0`, and exact `H3` (`+72h`), `H5` (`+120h`), `H7` (`+168h`) cutoffs. Adversarial future-data injection (`test_exporter_blocks_future_observations_and_preserves_train_only_scaler`) yields `0.0` tensor delta and identical `scalers.json`.
