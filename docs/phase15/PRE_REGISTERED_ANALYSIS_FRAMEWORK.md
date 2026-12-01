# PhytoQ Phase 15 — Pre-Registered Statistical Analysis Framework

**Module:** [analysis_framework.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/statistics/analysis_framework.py)

- **Experimental Unit:** `plot_id` (`aggregate_to_experimental_unit` collapses leaf/frame subsamples to plot means, preventing pseudoreplication).
- **Confirmatory Model (`run_confirmatory_factorial_anova`):** Effect-coded Type-III partial F-tests for `Cultivar` (`5 df`), `Treatment` (`2 df`), and `Cultivar × Treatment` (`10 df`) adjusted for `season × block`.
- **Exploratory Boundary:** IoT, weather, and RGB covariates (`PreRegisteredAnalysisPlan.exploratory_covariates`) are explicitly separated from confirmatory factorial hypotheses.
