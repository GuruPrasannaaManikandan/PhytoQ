# Inference Pipeline Audit (`docs/ultimate_audit/MODEL_AUDIT/INFERENCE_PIPELINE_AUDIT.md`)

- **Module:** `src/inference/predict.py` + `src/inference/checkpoint_bundle.py`.
- **Bundle Schema (`phytoq_torch_v1`):** Stores `model_class`, `model_kwargs`, `weights_path`, `n_params`, `val_threshold`, train-only `scalers`, `metadata_encoder`, `meta`, and `eval_metrics`.
- **Safety Guards:** Rejects mask image paths and future timestamps (`test_inference_blocks_mask_image_and_future_dt` passed).
