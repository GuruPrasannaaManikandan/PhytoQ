# Final Statistical Claim Audit (`docs/final_audit/FINAL_STATISTICAL_CLAIM_AUDIT.md`)

1. **Quantum-Classical Comparisons (12 paired tests):**
   - Wording strictly enforces non-significance without claiming equivalence: *"the evaluated quantum-classical models (`E6`) did not demonstrate a statistically significant predictive performance advantage over their parameter-matched classical comparators (`E5`) under the tested experimental conditions, while incurring greater computational cost."*
   - Multiplicity correction applied across all `12` comparisons in `paper/TABLES/table03_qml_paired_comparisons.csv`: raw `p = 0.100–0.950`, Holm-Bonferroni `pr_p_holm = 1.000` (all 12 PR-AUC comparisons), BH-FDR `pr_p_bh_fdr = 0.573–0.950`.
2. **Unit of Analysis:** Plot-cluster bootstrap (`1,000` resamples grouped by `plot_UID`) accounts for repeated observations per leaf/plot (`18` plots / `41` leaves in `S0` `H7` test `n = 234`).
3. **Class Imbalance & `H7` `PR-AUC = 0.9191`:** Explained alongside cumulative positive prevalence (`H3 = 0.3739`, `H5 = 0.6186`, `H7 = 0.7821`), noting `ROC-AUC` remains stable (`0.73–0.76`) while `PR-AUC` baseline rises with prevalence.
4. **Mask Semantics & Interpretability:** `class 85` = visible lesion threshold (not molecular qPCR infection); Grad-CAM (`N = 71`: `0.2448` bg vs. `0.2001` leaf, `hot20_in_leaf_frac = 0.3034`) and near-uniform attention (`1.382–1.385`) explicitly reported as non-causal.
