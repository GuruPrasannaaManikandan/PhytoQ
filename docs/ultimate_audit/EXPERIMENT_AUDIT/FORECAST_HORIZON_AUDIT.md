# Forecast Horizon Audit (`docs/ultimate_audit/EXPERIMENT_AUDIT/FORECAST_HORIZON_AUDIT.md`)

- **Horizons:** `H3` (`+3 d`), `H5` (`+5 d`), `H7` (`+7 d`) strictly measured forward from origin `t0` (`src.pipeline --stage validate`: `horizon_censoring_exact.error_count = 0`).
- **Prevalence Effect:** In `S0` test, positive prevalence rises from `0.3739` (`H3`, `89/238`) -> `0.6186` (`H5`, `146/236`) -> `0.7821` (`H7`, `183/234`). Consequently, `PR-AUC` rises (`0.6185 -> 0.8193 -> 0.9191` for `E2_rgb_resnet_seq4`) while `ROC-AUC` remains stable (`0.7429 -> 0.74–0.76 -> 0.7587`).
