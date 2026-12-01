# Phase 15.5 — Interpretability Audit

**Source Data:** [p5_int01_gradcam_cohort_stats.csv](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/processed/phase5/results/p5_int01_gradcam_cohort_stats.csv) (`N = 71`), [p5_int01_attention_diagnostics.csv](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/processed/phase5/results/p5_int01_attention_diagnostics.csv) (`N = 6`)

## Critical Honest Findings
1. **Grad-CAM Background/Padding Sensitivity:** Across `71` audited pre-lesion samples, mean Grad-CAM intensity on the leaf (`cam_mean_leaf = 0.2001`, median `0.1891`) is **lower** than on background/padding (`cam_mean_bg = 0.2448`, median `0.2476`), and only `30.34%` (`hot20_in_leaf_frac = 0.3034`) of the top-20% activation falls inside the leaf mask.
2. **Near-Uniform Attention Weights:** Across `H3`, `H5`, and `H7` for both `E5_matched_cattn_4d` and `E6_quantum_attn_4q`, attention entropy is `1.382–1.385` (near $\ln 4 = 1.3863$ uniform maximum), with weights `~0.24–0.27` across all 4 streams (`weather`, `rgb_seq`, `rgb_t0`, `meta`).
3. **Scientific Boundary:** Grad-CAM and attention maps are **not** causal biological evidence and exhibit background/padding sensitivity; they are reported transparently as a limitation.
