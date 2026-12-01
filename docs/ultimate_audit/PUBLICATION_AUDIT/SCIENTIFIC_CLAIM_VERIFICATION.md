# Scientific Claim Verification (`docs/ultimate_audit/PUBLICATION_AUDIT/SCIENTIFIC_CLAIM_VERIFICATION.md`)

All headline claims in `paper/PHYTOQ_MANUSCRIPT.md` were verified against recomputed raw outputs (`RESULTS_RECOMPUTATION_AUDIT.csv`):
- Software-only scope (no physical IoT, field trials, qPCR, or QPU).
- Track A / Track B strict separation.
- No equivalence claim (`E6` vs. `E5` non-significant across `12` tests, Holm `p = 1.000`).
- `H7` `PR-AUC = 0.9191` paired with `0.7821` prevalence (`n = 234`, `183` pos).
- Grad-CAM (`0.2448` bg vs. `0.2001` leaf, `N = 71`) and attention (`1.382–1.385`) caveats stated explicitly.
