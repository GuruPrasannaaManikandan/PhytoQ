# Ablation Audit (`docs/ultimate_audit/EXPERIMENT_AUDIT/ABLATION_AUDIT.md`)

- **Modality-Drop (`Cohort_B` `S0` `H3`, `n = 68`, `n_pos = 15`, `prev = 0.2206`):** Zeroing RGB lowers `E4_concat` `PR-AUC` from `0.5406` to `0.4162` (`ROC-AUC`: `0.7736` vs. `0.7824`) and `E6_quantum_attn_4q` from `0.6651` to `0.4603` (`ROC-AUC`: `0.8327` vs. `0.7925`).
- **Interpretation:** Demonstrates `PR-AUC` sensitivity to RGB inputs at inference under out-of-distribution zero masking; not causal proof of biological mechanism.
