# Training Pipeline Audit (`docs/ultimate_audit/MODEL_AUDIT/TRAINING_PIPELINE_AUDIT.md`)

- **Scripts:** `src/training/run_tabular_baselines.py`, `run_deep_and_quantum.py`, `run_phase4_missing_ablations.py`, `run_year_gen_multiseed.py`, `run_track_b_iot.py`.
- **Validation Thresholding:** `select_validation_threshold` (`src/evaluation/metrics.py`) sweeps `[0.10, 0.90]` strictly on the `validation` split (`0.5 * balanced_accuracy + 0.5 * f1`), never touching `test`.
- **Reproducibility:** Seeds `[42, 1337, 2026]` control PyTorch/NumPy/split sampling.
