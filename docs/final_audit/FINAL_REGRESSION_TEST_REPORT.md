# Final Regression Test Report (`docs/final_audit/FINAL_REGRESSION_TEST_REPORT.md`)

- **Command:** `.venv\Scripts\python.exe -m pytest tests -v`
- **Outcome:** **`97 passed, 0 failed, 0 skipped`** in `150.73s` (`0:02:30`)
- **Warnings (`1`):** `tests/integration/test_phase7_acceptance.py::test_multimodal_tensor_shapes_and_quantum_output_bounds` (`UserWarning: Converting a tensor with requires_grad=True to a scalar may lead to unexpected behavior.`).
- **Pipeline Validation (`.venv\Scripts\python.exe -m src.pipeline --stage validate`):** `overall_passed: true`, `total_samples: 1628`, `primary_plot_overlap: 0`, `primary_leaf_overlap: 0`, `cross_year_plot_overlap: 0`, `horizon_censoring_exact: true (error_count: 0)`, `mask_integrity_and_exclusion: true (n_other_pixels: 0, non_rgb_image_paths: 0)`, `longitudinal_sequence_causality: true (causal_errors: 0)`, `weather_causality_and_shape: true (error_count: 0)`.
- **CLI Startup (`.venv\Scripts\python.exe -m src.field_data.cli --help`):** Exit code `0`, `26` subcommands listed.
