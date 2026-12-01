# Phase 16 — Ablation Analysis

**Sources:** `runs/final_phase16/quantum_classical/qml_ablations.csv` (`116` rows), `runs/final_phase16/ablations/image_geometry.csv` (`48` rows), `runs/final_phase16/multimodal_fusion/modality_drop_ablations.csv` (`72` rows)

1. **Quantum Circuit Ablations (`H3`, `Cohort_A` & `Cohort_B`):** Data reuploading (`E6_qattn_4q_L2_ring_reup`) vs. no-reupload (`noreupload`), no-entanglement (`noent`), `4q` vs `6q`, and `E5_cattn_4d`/`6d`/`16d`/`32d` all fall within overlapping `95%` plot-cluster bootstrap CIs (`p > 0.10` across all `12` paired comparisons).
2. **Image Geometry (`P5-GEN-03`):** `96x384_aspect_1to4` preserves elongated wheat leaf morphology (`H3` `ResNet_t0` `0.6263` / `seq4` `0.6185` PR-AUC on `Cohort_A`; `0.5549` / `0.5518` on `Cohort_B`).
3. **White-Mark Suppression (`supp` vs `unsupp`):** Suppressing synthetic alignment marks yields nearly identical `H3` performance (`logreg`: `0.6402` vs `0.6376`; `ResNet_seq4`: `0.6185` vs `0.6464`), confirming models do not rely solely on fiducial dots.
