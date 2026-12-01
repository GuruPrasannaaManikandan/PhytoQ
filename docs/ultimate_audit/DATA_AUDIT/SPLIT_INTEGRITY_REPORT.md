# Split Integrity Report (`docs/ultimate_audit/DATA_AUDIT/SPLIT_INTEGRITY_REPORT.md`)

Verified via `src.pipeline --stage validate` and `tests/test_splits.py`:
- `primary_plot_overlap = 0`
- `primary_leaf_overlap = 0`
- `cross_year_plot_overlap = 0`
- `build_causal_sequence_index` raises `ValueError` if any `leaf_UID` spans multiple splits.
