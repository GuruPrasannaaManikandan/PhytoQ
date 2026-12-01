# Phase 16 — Statistical Analysis Report

- **Plot-Cluster Inference:** All Track A confidence intervals and paired tests (`p5_qml_paired_comparisons.csv`, `deep_and_quantum_comparisons.csv`) resample by `plot_UID` (`1,000` bootstrap replicates), preventing leaf/frame pseudoreplication.
- **Quantum vs. Classical Equivalence:** Across `12` paired comparisons (`H3/H5/H7`, `4q vs 4d`, `6q vs 6d`, `4q vs 16d/32d`, `reup vs noreup/noent`), no quantum variant achieves statistically significant superiority (`p >= 0.1067` for all ROC-AUC and `p >= 0.2167` for all PR-AUC comparisons).
- **Calibration & Threshold Sensitivity:** Cross-year (`2023 -> 2024`) evaluation exposes severe threshold miscalibration under base-rate shift (`WeatherGRU` `H3` `F1=0.000` at fixed `2023` threshold despite `ROC-AUC=0.8130`), highlighting the necessity of target-year recalibration.
