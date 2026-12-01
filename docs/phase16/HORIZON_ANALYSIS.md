# Phase 16 — Forecast Horizon Analysis (`H3`, `H5`, `H7`)

- **Base-Rate Shift Across Horizons (`S0` Test, `n = 238`):** Positive class prevalence rises sharply with horizon (`H3`: `0.3739`, `H5`: `0.6186`, `H7`: `0.7821`) because cumulative lesion emergence increases over time.
- **PR-AUC vs. ROC-AUC:** Raw PR-AUC increases from `H3` (`~0.60–0.65`) to `H5` (`~0.81–0.85`) to `H7` (`~0.89–0.92`) primarily due to higher positive base rate (`0.37 -> 0.78`). **ROC-AUC**, which is prevalence-invariant, stays nearly flat (`~0.73–0.76` across `H3–H7`), demonstrating that discrimination difficulty does not vanish at longer horizons.
- **Strict Cohort `B` (`p5_str02_03_strict_retrained_cv.csv`):** At `H3`, `Cohort_B` (`n=663`, `base_rate=0.2112`) achieves `E4_multimodal_concat` PR-AUC `0.4078` (ROC `0.7363`), `E1_weather_logreg` `0.4074` (`0.7559`), and `E6_quantum_attn_4q` `0.3505` (`0.6852`).
