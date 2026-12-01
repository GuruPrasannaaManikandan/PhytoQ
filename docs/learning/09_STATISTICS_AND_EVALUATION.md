# 09 — Statistics and Scientific Evaluation in PhytoQ

1. **PR-AUC vs. Positive Prevalence:** Unlike `ROC-AUC` (baseline `0.50`), the no-skill baseline for `PR-AUC` equals the **positive prevalence**. In `S0` test, prevalence grows from `0.3739` (`H3`) -> `0.6186` (`H5`) -> `0.7821` (`H7`), which is why `H7 E2_rgb_resnet_seq4 PR-AUC = 0.9191` (`+0.1370` over baseline) while `ROC-AUC = 0.7587`.
2. **Plot-Cluster Bootstrap & Pseudoreplication:** Multiple images from the same leaf/plot are correlated; `src/evaluation/metrics.py` resamples by `plot_UID` (`1,000` iterations) to avoid overconfident CIs.
3. **Multiple Comparisons:** Across `12` QML paired tests, raw `p`-values are adjusted with Holm-Bonferroni and BH-FDR (`table03_qml_paired_comparisons.csv`).
4. **Nonsignificance != Equivalence:** Wide CIs (e.g. `[-0.0480, +0.0541]`) mean we conclude *no significant difference found*, **not** formal statistical equivalence.
5. **Interpretability Caution:** Grad-CAM (`N = 71`) shows higher background activation (`0.2448`) than leaf (`0.2001`), and attention entropy (`1.382–1.385`) is near-uniform; neither proves biological localization.
