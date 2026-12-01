# Phase 16 — Cross-Year (`2023 -> 2024`) & External Generalization

**Sources:** `runs/final_phase16/cross_year_validation/year_gen_s0_test.csv`, `zenodo_external_oof.csv`

- **Cross-Year (`2023` Train -> `2024` Test, `S0`):**
  - `H3`: `E1_weather_gru_14d` PR-AUC `0.7180` / ROC `0.8130` (`F1=0.000` at fixed `2023` threshold — severe threshold miscalibration under `2024` base-rate shift!), `E6_quantum_attn_4q` `0.6874` / `0.7878` (`ECE=0.1091`), `E5_matched_cattn_4d` `0.6820` / `0.7826` (`ECE=0.1505`).
  - `H5`: `E1_weather_gru_14d` `0.9024` / `0.8645`, `E6_quantum_attn_4q` `0.8583` / `0.8018`, `E5_matched_cattn_4d` `0.8426` / `0.7850`.
  - `H7`: `E1_weather_gru_14d` `0.9480` / `0.9283` (`ECE=0.4327`), `E5_matched_cattn_4d` `0.9017` / `0.8004`, `E4_multimodal_concat` `0.8928` / `0.8185`.
- **External Zenodo Wheat (`5`-fold CV, `n=2,160` OOF, `base_rate=0.7355`):** `logreg` PR-AUC `0.9875` (ROC `0.9588`), `lgbm` `0.9826` (`0.9443`), `E6_QuantumAttn_4q_mean3s` `0.9826` (`0.9442`), `E5_ClassicalAttn_4d_mean3s` `0.9724` (`0.9163`). Notice `E6_QuantumAttn_4q_s2026` exhibited seed instability (`PR-AUC=0.9215`, `F1=0.4359`) vs. `s42` (`0.9751`).
