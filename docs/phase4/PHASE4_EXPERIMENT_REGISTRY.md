# PHYTOQ — PHASE 4 EXPERIMENT REGISTRY

All machine-readable CSV/JSON artifacts live in [`data/processed/phase4/results/`](../../data/processed/phase4/results/) and exact run statuses are tabulated in [`PHASE4_EXPERIMENT_COMPLETION_MATRIX.csv`](PHASE4_EXPERIMENT_COMPLETION_MATRIX.csv).

| Exp ID | Track | Modality / Config | Models & Exact Params | Verified Test Metrics Summary | Output File | Status |
|---|---|---|---|---|---|---|
| **E0** | Track A | Prevalence prior | Constant training positive rate | `H3 PR=0.374`, `H5 PR=0.619`, `H7 PR=0.782` (`ROC=0.500`) | `tabular_baselines_summary.csv` | **VERIFIED COMPLETE** |
| **E1-Tab** | Track A | Causal meteorology (`14d` summaries) | LogReg, RF (`200`), LightGBM (`200`) | `H3 RF PR=0.562, ROC=0.747`; `LGBM sym0 H3=0.810` | `tabular_baselines_summary.csv` | **VERIFIED COMPLETE** |
| **E1-DL** | Track A | Causal meteorology (`7d` vs `14d` seq) | `WeatherOnlyNet` (`26,978` p, `s42`) | `14d` beats `7d` (`H3 PR=0.495 vs 0.407`); `2023->2024`: `H3=0.718, H5=0.902, H7=0.948` | `deep_and_quantum_summary.csv` | **VERIFIED COMPLETE (1 seed)** |
| **E2-Tab** | Track A | Leaf RGB handcrafted (`t0`+delta, `supp`/`unsupp`) | LogReg, RF, LightGBM | `LogReg supp H3 ROC=0.791, PR=0.640` (`unsupp PR=0.638`) | `tabular_baselines_summary.csv` | **VERIFIED COMPLETE** |
| **E2-DL** | Track A | Leaf RGB (`96x384`, `t0` vs `Seq4` + `LightLeafCNN`) | `ResNet18Seq` (`39,122` p), `LightLeafCNN` (`52,417` p) | `Seq4 H7 PR=0.919, ROC=0.759` (`+0.053 PR` vs `t0`) | `deep_and_quantum_summary.csv` | **VERIFIED COMPLETE (1 seed)** |
| **E3** | Track A | Safe metadata (`trt`, cultivar, DOY/Hour, `obs_idx`) | LogReg, RF, LightGBM | `LogReg H3 S0=0.649` (`obs_idx + DOY` driven); drops to `0.391` on `sym0` | `tabular_baselines_summary.csv` | **VERIFIED COMPLETE** |
| **E4** | Track A | Multimodal fusion (`Weather + RGB + Meta`) | Tabular + `MultimodalConcatNet` (`71,971` p) | `Concat H3 PR=0.600/ROC=0.742`, `H5 PR=0.818/ECE=0.071`, `H7 PR=0.909` | `deep_and_quantum_summary.csv` | **VERIFIED COMPLETE** |
| **E5** | Track A | Matched Classical Attention (`d=4` 3-seed; `d=6` s42) | `ClassicalAttn4D` (`68,507`/`68,411` p), `6D` (`69,275` p) | Primary `H3=0.588, H5=0.812, H7=0.897`; Year-Gen `H3=0.682, H5=0.843, H7=0.902` | `deep_and_quantum_summary.csv` | **VERIFIED COMPLETE (3 seeds)** |
| **E6** | Track A | Quantum Variational Attention (`4q` 3-seed; `6q`/noreup s42) | `QuantumAttn4Q` (`68,475`/`68,379` p), `6Q` (`69,179` p) | Primary parity vs `E5` (`p=0.79–0.85`); Year-Gen `H3=0.687, H5=0.858 (p=0.128), H7=0.883`; `6Q H5 s42=0.847` | `deep_and_quantum_summary.csv` | **VERIFIED COMPLETE (3 seeds `4q`; 1-seed `6q` ablation)** |
| **TB-1** | Track B | `AgriDataValue` real-only env `14d` (`2020-24`) | LogReg, RF, LGBM (`1s`); `E5` (`4,409` p) vs `E6` (`4,377` p, `3s`) | `E6` > `E5` at `H=1d` (`down_mildew +0.182 PR, p<0.001`; `powdery_mildew +0.141 PR, p=0.005`); `LogReg H=1d=0.619` | `track_b_agridatavalue_results.csv` | **VERIFIED COMPLETE** |
| **TB-2** | Track B | `Lecce` 5-sector real soil IoT (`24h` -> `+24h`) | Mean, Ridge, LGBM, `E5` (`4,565` p), `E6` (`4,533` p, `1s`) | `Ridge RMSE=4.02, R2=0.965`; `E5 RMSE=11.27, R2=0.721`; `E6 RMSE=12.06, R2=0.681` | `track_b_lecce_results.csv` | **VERIFIED COMPLETE (1 seed)** |
