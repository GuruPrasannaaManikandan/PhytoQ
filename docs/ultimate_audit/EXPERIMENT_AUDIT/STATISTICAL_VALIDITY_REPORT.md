# Statistical Validity Report (`docs/ultimate_audit/EXPERIMENT_AUDIT/STATISTICAL_VALIDITY_REPORT.md`)

- **Unit of Analysis:** Plot-cluster bootstrap (`1,000` resamples grouped by `plot_UID`) prevents treating repeated leaf/plot images as independent replicates.
- **Prevalence Context:** Every `PR-AUC` is paired with `n`, `n_pos`, and positive prevalence (`0.3739`, `0.6186`, `0.7821` in `S0`; `0.2112` in `Cohort_B` OOF; `0.7583` in Zenodo).
- **Negative Findings Preserved:** Null QML advantage, higher QML runtime, Grad-CAM background reliance (`0.2448` vs. `0.2001`, `N = 71`), near-uniform attention (`1.382–1.385`), and `2023 -> 2024` threshold miscalibration.
