# Metric Recomputation Report (`docs/ultimate_audit/EXPERIMENT_AUDIT/METRIC_RECOMPUTATION_REPORT.md`)

- **Phase 16 Summary (`51` rows):** `51 / 51` matched raw prediction recomputations (`max |diff| = 5.0e-5`, rounding tolerance) across `primary_plot_grouped` (`H3`: `n=238, n_pos=89`; `H5`: `n=236, n_pos=146`; `H7`: `n=234, n_pos=183`) and `year_generalization` (`H3`: `n=685, n_pos=296`; `H5`: `n=683, n_pos=445`; `H7`: `n=681, n_pos=502`).
- **Tabular Baselines (`S0` Test):** `H3 E2_rgb_handcrafted_supp logreg PR-AUC = 0.640182, ROC-AUC = 0.791418`; `H5 E2_rgb_handcrafted_supp logreg PR-AUC = 0.817739` (`unsupp = 0.821886`); `H7 E2_rgb_handcrafted_supp logreg PR-AUC = 0.904658`.
- **Strict `Cohort_B` (`H3` OOF, `n = 663, n_pos = 140, prev = 0.2112`):** `E4_multimodal_concat PR-AUC = 0.407797, ROC-AUC = 0.736343`.
- **External Zenodo (`5`-fold OOF, `n = 240, n_pos = 182, prev = 0.7583`):** `logreg PR-AUC = 0.987500`; `E6_QuantumAttn_4q` pooled `0.959107`, 3-seed probability ensemble `0.982557`.
