# Phase 17 Scientific Claim Audit

Every headline claim in `paper/PHYTOQ_MANUSCRIPT.md` was audited against locked Phase 15.5 and Phase 16 artifacts:

1. **Software-Only Scope:**
   - *Claim:* All experiments are software-only computational evaluations using PennyLane `default.qubit` statevector simulation and offline datasets.
   - *Audit Status:* PASS. No physical LoRaWAN, field sensor, or qPCR validation is claimed.

2. **Two-Track Separation:**
   - *Claim:* Track A (ETH SympAtique RGB + meteorology) and Track B (independent IoT benchmarks) are never merged.
   - *Audit Status:* PASS. Confirmed by `src/pipeline.py` and separate reporting in `table01`–`table05` vs `table06`.

3. **Leakage & Split Integrity:**
   - *Claim:* `1,628` samples (`260` leaves, `72` plots) have `0` primary plot overlap, `0` primary leaf overlap, `0` cross-year plot overlap, and `0` causal errors.
   - *Audit Status:* PASS. Directly observed in `.venv\Scripts\python.exe -m src.pipeline --stage validate`.

4. **No Statistically Significant Quantum Advantage:**
   - *Claim:* Variational quantum attention (`E6`) did not demonstrate a statistically significant predictive performance advantage over parameter-matched classical attention (`E5`) across all 12 paired comparisons (raw `p > 0.10`, Holm-Bonferroni `p = 1.000` for PR-AUC; e.g., `H3 4q vs 4d delta_pr_auc = -0.0029, 95% CI [-0.0480, 0.0541], p = 0.857`) while incurring higher CPU simulation cost (`36.9s` vs `21.9s` at `4q/4d`; `139.4s` vs `52.2s` at `6q/6d`).
   - *Audit Status:* PASS. Verified against `p5_qml_paired_comparisons.csv`, `table03_qml_paired_comparisons.csv`, and `docs/phase16/COMPUTATIONAL_COST_REPORT.md`.

5. **Interpretability Warning:**
   - *Claim:* ResNet Grad-CAM exhibits background reliance (`N=71`, `cam_mean_leaf = 0.2001` vs `cam_mean_bg = 0.2448`, `hot20_in_leaf_frac = 0.3034`), and temporal attention is near-uniform (`attn_entropy = 1.382–1.385`).
   - *Audit Status:* PASS. Verified against `p5_int01_gradcam_cohort_stats.csv` and `p5_int01_attention_diagnostics.csv`.
