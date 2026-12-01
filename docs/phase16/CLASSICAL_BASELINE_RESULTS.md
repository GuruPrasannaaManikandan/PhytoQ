# Phase 16 — Classical Baseline Results

**Source:** `runs/final_phase16/baselines/tabular_primary_s0_test.csv` (`primary_plot_grouped`, `stratum=S0`, `test`)

| Horizon | Experiment | Model | PR-AUC | ROC-AUC | F1 | ECE | Brier |
|---|---|---|---:|---:|---:|---:|---:|
| H3 | E0_prevalence_dummy | dummy_rate | 0.3739 | 0.5000 | 0.0000 | 0.0003 | 0.2341 |
| H3 | E1_weather | rf | 0.5622 | 0.7470 | 0.6612 | 0.1473 | 0.2186 |
| H3 | E2_rgb_handcrafted_supp | logreg | 0.6402 | 0.7914 | 0.6508 | 0.1136 | 0.1961 |
| H3 | E3_metadata | logreg | 0.6488 | 0.7322 | 0.6100 | 0.1850 | 0.2344 |
| H5 | E0_prevalence_dummy | dummy_rate | 0.6186 | 0.5000 | 0.7644 | 0.0034 | 0.2359 |
| H5 | E1_weather | lgbm | 0.7013 | 0.6455 | 0.7857 | 0.1699 | 0.2283 |
| H5 | E2_rgb_handcrafted_unsupp | logreg | 0.8219 | 0.7505 | 0.7657 | 0.1128 | 0.2066 |
| H7 | E0_prevalence_dummy | dummy_rate | 0.7821 | 0.5000 | 0.8777 | 0.0232 | 0.1710 |
| H7 | E1_weather | lgbm | 0.8789 | 0.6842 | 0.9104 | 0.1648 | 0.1612 |
| H7 | E2_rgb_handcrafted_supp | logreg | 0.9047 | 0.7320 | 0.7870 | 0.2522 | 0.2137 |

**Finding:** Simple regularized classical baselines (`logreg`, `rf`, `lgbm`) on handcrafted RGB and weather summary features are strong baselines, matching or exceeding deep/quantum models on `H3` (`logreg` `E2_rgb_handcrafted_supp` PR-AUC `0.6402`, ROC-AUC `0.7914`).
