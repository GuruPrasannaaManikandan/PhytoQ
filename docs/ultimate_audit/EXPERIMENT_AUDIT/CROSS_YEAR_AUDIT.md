# Cross-Year Audit (`docs/ultimate_audit/EXPERIMENT_AUDIT/CROSS_YEAR_AUDIT.md`)

- **Protocol:** `year_generalization` trains strictly on `2023` (`n = 936` origins, zero `2024` plot overlap) and evaluates on `2024` (`H3`: `n = 685, n_pos = 296`; `H5`: `n = 683, n_pos = 445`; `H7`: `n = 681, n_pos = 502`).
- **Calibration Shift:** Using the fixed `2023` threshold, `E1_weather_gru_14d` achieves `PR-AUC = 0.7180` (`ROC-AUC = 0.8130`) at `H3` but `F1 = 0.0000` (`ECE = 0.2420`), demonstrating severe threshold miscalibration under inter-annual weather shift, whereas `E4_multimodal_concat` retains `F1 = 0.7301` (`ECE = 0.1272`).
