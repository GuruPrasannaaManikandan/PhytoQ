# Quantum-Classical Comparison (`docs/ultimate_audit/EXPERIMENT_AUDIT/QUANTUM_CLASSICAL_COMPARISON.md`)

Across all `12` paired plot-cluster bootstrap comparisons (`paper/TABLES/table03_qml_paired_comparisons.csv`):
- Raw `p`-values range `0.1000–0.9500` (`PR-AUC`) and `0.0700–0.8533` (`ROC-AUC`).
- Holm-Bonferroni adjusted `pr_p_holm = 1.000` for all `12` PR-AUC comparisons (`roc_p_holm >= 0.840`).
- BH-FDR adjusted `pr_p_bh_fdr = 0.5733–0.9500`.
- **Conclusion:** Simulated quantum-classical attention (`E6`) did not demonstrate a statistically significant predictive performance advantage over parameter-matched classical attention (`E5`), while incurring `1.7–2.7×` higher CPU training runtime (`36.9 s` vs. `21.9 s` at `4q/4d`; `139.4 s` vs. `52.2 s` at `6q/6d` at `H5`). Formal statistical equivalence is not claimed.
