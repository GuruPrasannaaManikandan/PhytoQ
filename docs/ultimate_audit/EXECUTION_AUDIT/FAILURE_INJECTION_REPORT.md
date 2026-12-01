# Failure Injection Report (`docs/ultimate_audit/EXECUTION_AUDIT/FAILURE_INJECTION_REPORT.md`)

Verified via `tests/` and standalone adversarial checks:
- **Adversarial Future Injection:** Appending `2099-01-01 00:00:00` to `phase4_sample_manifest.csv` altered `0` historical `CausalSequenceItem` entries.
- **Mask Path Rejection:** `load_leaf_rgb_image` & `predict` reject mask files (`test_mask_path_rejected_by_image_loader`, `test_inference_blocks_mask_image_and_future_dt`).
- **Field-Data Failure Suite (`tests/field_data/`):** Covers corrupt/missing RGB images, invalid units, `NaN`/`Inf` strings, SQL identifier injection, empty CSV batches, expired calibration, and DST gaps.
