# 05 — Classical Machine Learning in PhytoQ

Implemented in `src/models/classical_tabular.py` and evaluated in `runs/final_phase16/baselines/tabular_primary_s0_test.csv`:

1. **Baselines (`E0–E4`):**
   - `DummyClassifier` (`E0`): Predicts training prevalence (no-skill reference).
   - `LogisticRegression`: L2-regularized linear model on standardized handcrafted RGB (`E2`), weather (`E1`), metadata (`E3`), or combined (`E4`) features.
   - `RandomForestClassifier` & `LGBMClassifier`: Nonlinear tree ensembles.
2. **Key Result:** On `1,628` samples, regularized `LogisticRegression` on `E2_rgb_handcrafted_supp` achieves `H3 PR-AUC = 0.6402`, `ROC-AUC = 0.7914` (`S0` test, `n = 238`, `prev = 0.3739`), outperforming deeper neural models at `H3`! This illustrates why strong tabular baselines are mandatory before claiming deep-learning superiority.
