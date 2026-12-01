# 11 — Experiments Explained

1. **Primary Plot-Grouped (`S0`, `H3/H5/H7`):** Tests pre-threshold emergence on unseen plots (`n = 238/236/234`). *Finding:* Regularized `logreg` (`H3 PR-AUC = 0.6402`) rivals deep models (`0.60–0.65`).
2. **Strict `Cohort_B` (`mask85_px == 0`, `n = 663` OOF):** Tests forecasting when zero lesion pixels are visible at `t0`. *Finding:* Above-baseline signal (`PR-AUC = 0.4078` vs. `0.2112` base rate).
3. **Modality-Drop (`Cohort_B`, `n = 68`):** Tests `PR-AUC` sensitivity when zeroing RGB/weather/meta. *Finding:* Dropping RGB drops `E4` `PR-AUC` `0.5406 -> 0.4162`.
4. **QML vs. Classical (`12` paired comparisons):** *Finding:* Negative/null result — no significant advantage (`p > 0.10`, Holm `p = 1.000`), `1.7–2.7×` slower on CPU.
5. **Cross-Year (`2023 -> 2024`, `n = 685`):** *Finding:* Weather-only `GRU` suffers threshold miscalibration (`F1 = 0.0000` at fixed `2023` threshold), while multimodal `E4` retains `F1 = 0.7301`.
6. **External Zenodo (`n = 240`, `base_rate = 0.7583`) & Track B:** Confirm generalizability and strict Track A/B isolation.
