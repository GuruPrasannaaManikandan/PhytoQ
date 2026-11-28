# PHYTOQ — PHASE 4 IMPLEMENTATION LOG

## Executed Engineering & Experimental Timeline (2026-11-27)

1. **Part 1 — Repository Audit & Environment Setup (`requirements-phase4.txt`):**
   - Verified clean branch `main` at `e45cc70`, Windows Intel `20`-CPU host with `167.39 GB` free disk and `Python 3.13.14`.
   - Provisioned isolated `.venv/` (`numpy 2.5.5`, `pandas 3.1.1`, `scipy 1.18.1`, `scikit-learn 1.9.1`, `lightgbm 4.7.0`, `pyyaml 6.0.4`, `torch 2.15.0+cpu`, `torchvision 0.29.2+cpu`, `pennylane 0.45.1`, `pennylane-lightning 0.45.0`).
   - Documented findings in [`PHASE4_INITIAL_REPOSITORY_AUDIT.md`](PHASE4_INITIAL_REPOSITORY_AUDIT.md).
2. **Part 2–4 — Data Pipeline, Manifests & Anti-Leakage Verification:**
   - Implemented [`src/data/config.py`](../../src/data/config.py), [`src/data/audit_strata.py`](../../src/data/audit_strata.py), [`src/data/weather_loader.py`](../../src/data/weather_loader.py), [`src/data/image_loader.py`](../../src/data/image_loader.py), [`src/data/sequence_builder.py`](../../src/data/sequence_builder.py), [`src/data/metadata_features.py`](../../src/data/metadata_features.py), [`src/data/resnet_cache.py`](../../src/data/resnet_cache.py), and [`src/data/track_b_iot.py`](../../src/data/track_b_iot.py).
   - Generated [`data/processed/phase4/phase4_sample_manifest.csv`](../../data/processed/phase4/phase4_sample_manifest.csv) (`1,628` rows), [`phase4_split_manifest.json`](../../data/processed/phase4/phase4_split_manifest.json), and [`phase4_data_validation_report.json`](../../data/processed/phase4/phase4_data_validation_report.json) (`overall_passed: true`, all `3,256` weather CSVs verified causal).
   - Authored [`PHASE4_DATA_INTEGRITY_AND_READINESS.md`](PHASE4_DATA_INTEGRITY_AND_READINESS.md) and [`PHASE4_SPLIT_AND_LEAKAGE_PROTOCOL.md`](PHASE4_SPLIT_AND_LEAKAGE_PROTOCOL.md).
3. **Part 5, 7, 8 — Track A Classical Tabular Baselines (`E0`–`E4`):**
   - Implemented [`src/models/classical_tabular.py`](../../src/models/classical_tabular.py) and [`src/training/run_tabular_baselines.py`](../../src/training/run_tabular_baselines.py).
   - Executed `LogReg`, `RF`, `LightGBM` across `H3`, `H5`, `H7` on `primary_plot_grouped` and `year_generalization` (`996` result rows in `tabular_baselines_summary.csv` + `tabular_feature_importances.json`).
   - **Critical Confounding Discovery Recorded:** `E3_metadata` LogReg (`S0 H3 PR-AUC = 0.649`) drops to `0.391` on `sym0` and relies heavily on `meta_obs_index_in_seq` (`0.403`) + `meta_doy_cos/sin`, whereas `E1_weather` LightGBM achieves `PR-AUC = 0.810` on `sym0` (`H3`).
4. **Part 6, 8, 9, 10 — Track A Deep Neural & Matched Quantum Attention (`E1`–`E6`):**
   - Implemented [`src/models/quantum_layers.py`](../../src/models/quantum_layers.py) (`VariationalQuantumTransform`, `MatchedClassicalTransform`, `QuantumEnhancedAttentionBlock`), [`src/models/deep_models.py`](../../src/models/deep_models.py), and [`src/training/run_deep_and_quantum.py`](../../src/training/run_deep_and_quantum.py).
   - Executed `WeatherGRU` (`7d` vs `14d`), `ResNet-18` (`t0` vs `Seq4` vs `unsupp`), end-to-end `LightLeafCNN`, `MultimodalConcatNet`, and multi-seed parameter-matched `E5_matched_cattn_4d` (`68,507` params) vs `E6_quantum_attn_4q` (`68,475` params) + `6d`/`6q` + `noreupload` ablations (`567` result rows in `deep_and_quantum_summary.csv` and `18` paired cluster bootstrap tests in `deep_and_quantum_comparisons.csv`).
5. **Part 11 — Track B Isolated Real-Only IoT Forecasting:**
   - Executed [`src/training/run_track_b_iot.py`](../../src/training/run_track_b_iot.py) across `AgriDataValue` real-only (`down_mildew` & `powdery_mildew` `1d/3d/7d`, `66` rows) and `Lecce` sectors `1, 2, 4, 5` (`24h` soil moisture forecasting, `6,607` test rows, `5` rows).
6. **Part 10 & 12 — Error Analysis, Grad-CAM, Visual Figures & Automated Testing:**
   - Generated [`src/evaluation/error_and_interpretability.py`](../../src/evaluation/error_and_interpretability.py) (`phase4_gradcam_audit.png`, `gradcam_audit_summary.json`), [`src/evaluation/subgroup_and_error_analysis.py`](../../src/evaluation/subgroup_and_error_analysis.py) (`subgroup_breakdown.csv`, `error_analysis_fp_fn.json`), and 4 publication plots via [`src/evaluation/plotting_and_audit.py`](../../src/evaluation/plotting_and_audit.py).
   - Ran full `pytest tests -v`: **`21 passed in 35.76s`** (`0` failed, `0` skipped).
