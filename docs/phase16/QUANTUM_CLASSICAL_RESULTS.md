# Phase 16 — Quantum-Classical Results (PennyLane `default.qubit`)

**Sources:** `runs/final_phase16/quantum_classical/qml_ablations.csv`, `qml_paired_comparisons.csv`, `deep_quantum_primary_s0_test.csv`

- **Primary Comparison (`primary_plot_grouped`, `S0`, `test`):**
  - `H3`: `E6_quantum_attn_4q` PR-AUC `0.6033` (ROC `0.7340`) vs `E5_matched_cattn_4d` `0.5877` (`0.7270`); `E6_quantum_attn_6q` `0.6200` (`0.7619`) vs `E5_matched_cattn_6d` `0.6472` (`0.7521`).
  - `H5`: `E6_quantum_attn_4q` `0.7946` (`0.7248`) vs `E5_matched_cattn_4d` `0.8120` (`0.7462`); `E6_quantum_attn_6q` `0.8471` (`0.7762`) vs `E5_matched_cattn_6d` `0.8159` (`0.7577`).
  - `H7`: `E6_quantum_attn_4q` `0.8907` (`0.7289`) vs `E5_matched_cattn_4d` `0.8974` (`0.7315`).
- **Paired Statistical Significance (`p5_qml_paired_comparisons.csv`):** All paired plot-cluster comparisons yield `p > 0.10` (`H3 4q vs 4d`: `delta_pr_auc = -0.0029`, `95% CI [-0.0480, +0.0541]`, `p = 0.857`).
- **Conclusion:** Simulated VQC attention (`default.qubit`) performs **statistically equivalently** to parameter-matched classical attention while incurring `~1.7–2.7×` higher training time (`36.9 s` vs `21.9 s` at `H3 4q`; `139.4 s` vs `52.2 s` at `H5 6q`). No quantum advantage is claimed.
