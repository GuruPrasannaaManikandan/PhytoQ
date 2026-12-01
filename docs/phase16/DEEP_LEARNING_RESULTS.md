# Phase 16 — Deep-Learning Results

**Source:** `runs/final_phase16/deep_learning/deep_quantum_primary_s0_test.csv` (`primary_plot_grouped`, `S0`, `test`)

- **Weather-Only Temporal (`E1_weather_gru_14d`):** `H3` PR-AUC `0.4949` / ROC-AUC `0.6496`; `H5` `0.6840` / `0.5686`; `H7` `0.8586` / `0.6241` (outperforms `7d` GRU at `H3` & `H5`).
- **RGB Single-Frame vs. Sequence (`E2_rgb_resnet_t0` vs `E2_rgb_resnet_seq4`):**
  - `H3`: `t0` `0.6263` PR-AUC / `0.7318` ROC-AUC vs. `seq4` `0.6185` / `0.7429` (`seq4_unsupp`: `0.6464` / `0.7559`).
  - `H5`: `t0` `0.8256` / `0.7368` vs. `seq4` `0.8193` / `0.7393` (`seq4_unsupp`: `0.8420` / `0.7537`).
  - `H7`: `t0` `0.8660` / `0.6793` vs. `seq4` `0.9191` / `0.7587`.
- **End-to-End LightCNN (`E2_rgb_lightcnn_e2e`):** `H3` `0.5652`, `H5` `0.7646`, `H7` `0.8690` PR-AUC (`~66–68 s` training time vs. `~1.4–4.3 s` for cached ResNet-18 sequence models).
