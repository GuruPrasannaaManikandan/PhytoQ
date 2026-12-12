# recovery_v2 — Master Recovery Tracker

Branch: `recovery/full-scientific-remediation`, from `11f303e`. Nothing is committed or pushed in v2 yet.

| # | Stage | Status | Evidence | Files changed | Experiments | Tests |
|---|---|---|---|---|---|---|
| 1 | Repository and experiment baseline | DONE | 00 | docs only | — | 98 pass, 7 fail (all missing gitignored data or bundles) |
| 2 | Scientific problem formulation | DONE (approved) | 01; `runs/recovery_v2/data_quality/` | `scripts/recovery_v2/cohort_survival_structure.py` (new) | cohort survival structure (descriptive) | — |
| 3 | Data and label remediation | DONE (extra images: 790/790, 0.69 GB) | 02; data_quality/ | src/recovery_v2/cohort.py, scripts/recovery_v2/run_stage3_labels.py, download_extra_leaves.py | full-cohort label rebuild: 0 v1 mismatches | tests/recovery_v2: 3 pass |
| 4 | Leakage and generalisation | DONE | 03, 14; runs/recovery_v2/stage4/ | run_stage4_leakage.py, run_stage4_forward_chaining.py, src/recovery_v2/weather.py | 13 feature sets × grouped CV/LOYO/forward chaining | — |
| 5 | Baseline revalidation | DONE | 04; runs/recovery_v2/stage5/ | survival.py (TVModel), run_stage5_baselines.py, run_stage5_binary.py; frac_doy seconds fix | B1/A1 × 6 covariate sets × 27 fits (25 CV + 2 LOYO); binary logistic × 7 sets | tests/recovery_v2: 6 pass |
| 6 | Multimodal validation | DONE (verified) | 05; runs/recovery_v2/stage6/; runs/recovery_v2/reference/ | run_resnet_features.py, run_stage6_fusion.py, run_stage6b_models.py, run_stage6c_image_interpretation.py, run_stage6d_matched_and_calibration.py, run_stage6e_confounding.py, run_stage6f_confounding_analysis.py | 8 required comparisons (B1 + A1), image→calendar diagnostics, feature-group, PLACL and segmenter ablations, image-predicted-calendar control, within-day matched AUC, calibration, decision curves; classical reference frozen | tests/recovery_v2: 6 pass |
| 7 | Quantum audit | DONE (verified) | 06; runs/recovery_v2/stage7/ | src/recovery_v2/quantum_surv.py, run_stage7_quantum.py, run_stage7b_analysis.py | Torch simulator = PennyLane (6e-16); dead last-layer RZ proven; circuit = 625-term trig series; VQC head inside frozen B1/A1 reference vs lin/tanh/mlp/trig/frozen-circuit controls, 2 modes, lambda 1/10, 5 init seeds; references reproduce 6b (7.5e-8). Verdict: no benefit; worse than linear head in 17/30 matched comparisons, never better | tests/recovery_v2: 17 pass |
| 7a | Regularisation re-selection (nested CV) | DONE (verified) | 07; runs/recovery_v2/stage8/; reference JSON updated | run_stage8_lambda_nested.py, run_stage8b_analysis.py | Pre-registered lambda grid {0.1..100}, inner plot-grouped CV on training leaves only; lambda=1 refits reproduce Stage 6 (<=2.2e-4); 23 model x set combinations; doc 05 conclusions re-tested; modality decision stands | tests/recovery_v2: 17 pass |
| 8 | Statistical revalidation | PENDING | | | | |
| 9 | Infection evidence | PENDING (v1 doc 02 exists) | | | | |
| 10 | Novelty audit | PENDING (v1 doc 03 exists) | | | | |
| 11 | Final framework | PENDING | | | | |
| 12 | Implementation and experiments | PENDING | | | | |
| 13 | Reproducibility and tests | PENDING | | | | |
| 14 | Manuscript | PENDING | | | | |
| 15 | Independent review | PENDING | | | | |
| 16 | Learning and defence guide | PENDING | | | | |

| 4a | Survival design and cohort validation | DONE, decisions awaiting review | 14; runs/recovery_v2/survival_design/ | src/recovery_v2/survival.py, run_survival_design_validation.py, reconcile_images.py | 4 designs × 3 protocols | tests/recovery_v2 + recovery: 9 pass |

| 5-prep | Full-cohort image preprocessing and RGB features | DONE | runs/recovery_v2/data_quality/rgb_feature_verification.json | src/recovery_v2/images.py, run_image_features.py | 2,023 images preprocessed to data/processed/recovery_v2/rgb; 29 features, 0 NaN; identical to v1 on 1,628 overlapping origins (max diff 0.0) | — |

## Outstanding decisions

- Stage 6 (doc 05 §6): proposed modality decision: B1 survival with calendar + hand-crafted RGB (design reported alongside); weather excluded; ResNet and segmenter covariates reported as ablation and sensitivity analyses only. **Approved 2026-12-12.**
- Stage 7 (quantum): done; negative controlled result (doc 06). Awaiting review.
- Doc 06 §5: resolved by Stage 7a (doc 07; approved 2026-12-12). Tuned B1 DR is the new classical reference; the modality decision stands; lambda=1 results kept as historical. Open: grid-boundary selections and the coupled penalty (doc 07 §B6), which would need a new pre-registration.


0. RESOLVED 2026-12-12: doc 14 decisions D2, D4 and D5 approved. Items 1–2 below are resolved (approved 2026-12-12).
1. Approve the discrete-time hazard as the primary formulation, with the binary k-day readout kept (01 §7.1).
2. Approve downloading the RGB images and masks for the 201 additional at-risk leaves (about 2.6 GB, ETH 739194 public share, CC BY 4.0) (01 §7.2).
