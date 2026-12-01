# Phase 15.5 — Statistical Validity Audit

- **Unit of Analysis:** Track A evaluation (`src/evaluation/metrics.py`) uses **plot-cluster bootstrap** (`1,000` resamples grouped by `plot_UID`) and paired plot-cluster permutation/bootstrap tests, avoiding leaf/frame pseudoreplication.
- **Calibration & Metrics:** Reports AUROC, PR-AUC (AUPRC), F1, Brier score, and Expected Calibration Error (ECE) with validation-calibrated thresholds.
- **Software-Only RCBD Module:** Phase 13.5/14/15 `analysis_framework.py` enforces `aggregate_to_experimental_unit()` (`plot_id`) before Type-III factorial ANOVA.
- **Paired Quantum vs. Classical Comparisons (`p5_qml_paired_comparisons.csv`):** All `12` paired comparisons show `p > 0.10` (e.g., `E6_qattn_4q_L2_ring_reup` vs `E5_cattn_4d` at `H3`: `delta_pr_auc = -0.0029`, `95% CI [-0.0480, +0.0541]`, `p = 0.857`), establishing **statistical equivalence** rather than quantum superiority.
