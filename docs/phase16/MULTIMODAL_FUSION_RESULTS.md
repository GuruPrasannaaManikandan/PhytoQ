# Phase 16 — Multimodal Fusion & Modality-Drop Results

**Sources:** `runs/final_phase16/deep_learning/deep_quantum_primary_s0_test.csv`, `runs/final_phase16/multimodal_fusion/modality_drop_ablations.csv`

- **Fusion Architectures (`primary_plot_grouped`, `S0`, `test`):**
  - `E4_multimodal_concat`: `H3` PR-AUC `0.5999` (ROC `0.7421`), `H5` `0.8176` (`0.7541`), `H7` `0.9089` (`0.7447`).
  - `E5_matched_cattn_4d`: `H3` `0.5877` (`0.7270`), `H5` `0.8120` (`0.7462`), `H7` `0.8974` (`0.7315`).
  - `E5_matched_cattn_6d`: `H3` `0.6472` (`0.7521`), `H5` `0.8159` (`0.7577`).
- **Modality-Drop Ablation (`E4_concat`, `p5_int01_modality_drop.csv`, `H3`):**
  - `Cohort_A`: `Full_Multimodal` PR-AUC `0.5999` -> `Drop_Weather` `0.6148`, `Drop_RGB` `0.5825`, `Drop_Metadata` `0.5830`.
  - `Cohort_B` (`strict_mask85_zero`, `n=68`): `Full_Multimodal` PR-AUC **`0.5406`** (ROC `0.7736`) -> `Drop_Weather` `0.4976`, `Drop_RGB` **`0.4162`**! On strict pre-lesion origins (`Cohort_B`), dropping RGB causes a `-0.1244` PR-AUC drop, confirming visual leaf appearance carries genuine pre-lesion signal alongside weather.
