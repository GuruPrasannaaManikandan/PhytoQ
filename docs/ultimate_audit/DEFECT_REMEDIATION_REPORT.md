# Defect Remediation Report (`docs/ultimate_audit/DEFECT_REMEDIATION_REPORT.md`)

- **Fixed (`5`):**
  1. `MDR-01` (High): Removed all "statistical equivalence" claims; added Holm-Bonferroni & BH-FDR multiplicity adjustments (`table03_qml_paired_comparisons.csv`); regenerated `fig03_quantum_vs_classical_comparison.png`.
  2. `MDR-02` (High): Rebuilt `paper/PHYTOQ_MANUSCRIPT.docx` (`475,673` bytes) with `2` OOXML tables and `5` embedded PNGs, and expanded `paper/SUPPLEMENTARY_MATERIAL.md`.
  3. `MDR-03` (Medium): Fixed `fig04_cross_year_and_modality_drop.png` Cohort B grouped bar alignment.
  4. `MDR-04` (Medium): Fixed Zenodo OOF `n = 240` / `base_rate = 0.7583`, `H5` `E2_rgb_handcrafted_supp` (`0.8177`), and `H3` mean inference time (`0.79` vs. `0.47 ms/sample`).
  5. `MDR-05` (Low): Fixed `tests/integration/test_phase7_acceptance.py:44` with `q_out.detach()` to eliminate the PyTorch `UserWarning` without weakening assertions.
- **Preserved / Manual (`2`):** `MDR-06` (manual author metadata) and `MDR-07` (historical Phase 9 CSV preserved untouched).
