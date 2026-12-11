# Deliverables E, F, G, K: Reproducibility, verified results, novelty, threats to validity

**Tags used in this document:**
- **[RECOMPUTED]**: I recomputed it from raw prediction CSVs in this session.
- **[CSV]**: read directly from a curated result CSV.
- **[CLAIM]**: not yet independently checked.

## 1. Traceability chain

| Link | Artifact | Status |
|---|---|---|
| Dataset | ETH SympAtique (doi 10.3929/ethz-b-000739194) + MeteoSwiss KLO/ETH | Public. Raw files are **not present locally**. |
| Preprocessing | scripts/construct_samples → generate_labels → align_weather → preprocess_images → create_splits | Code present. Output `data/processed/phase4/phase4_sample_manifest.csv` (1,628 × 64) present. |
| Model / config | src/models/*, hyperparameters hard-coded in src/training/* and configs/phase4_base.yaml | Present |
| Training | run_tabular_baselines, run_deep_and_quantum, run_year_gen_multiseed, phase5/* | Present. Cannot re-run without data/raw and `lightgbm`. |
| Checkpoints | runs/phase4/*.pt | **Absent** (git-ignored, not on this machine) |
| Predictions | data/processed/phase4/predictions/*.csv | Present. **All headline metrics recompute exactly.** |
| Metrics | runs/final_phase16/*.csv, paper/TABLES | Present. Consistent with the predictions. |
| Manuscript | paper/PHYTOQ_MANUSCRIPT.md | Mostly numerically correct. Framing problems listed below. |

**Reproducibility verdict:** *numerically reproducible from predictions; not re-executable from this checkout*. To reproduce training, someone must re-download the public datasets (scripts/download_*.py), `pip install -r requirements-phase4.txt`, and run `python -m src.pipeline --stage all`. Expect small numerical drift because determinism flags are not set (Q8).

## 2. Leakage and validity checks

| Check | Result |
|---|---|
| Plot/leaf overlap between train, val and test | **0 / 0** [RECOMPUTED] |
| Future information in inputs | Weather windows end at t0 − 1 h (enforced by assertion). Image sequences use frames ≤ t0 only (assertion in sequence_builder). |
| Target-derived features | Mask statistics, labels, IDs and timestamps are blocked by `FORBIDDEN_FEATURE_COLS`. |
| Scalers and encoders fit on train only | Yes, per protocol and per CV fold. |
| Threshold and checkpoint selection on test | No: validation only. The latent CV fallback (F14) never triggered (0/30 folds). |
| Class imbalance | Handled with pos_weight or class_weight. PR-AUC is reported alongside prevalence. |
| Cherry-picking | The headline mixes the best single-seed variant per horizon (F11). The tables below report fixed models. |
| Metric correctness | PR-AUC = sklearn average_precision. ROC-AUC is the standard. Both recomputed. |
| Statistical tests | Plot-cluster bootstrap (test-sampling variance only; F12). Holm over 12 tests. TOST ±0.05. Zenodo and Track B tests are unclustered or unblocked (F15, F19). |

## 3. Verified results tables

### Table R1: Primary plot-grouped test (S0) [RECOMPUTED], PR-AUC / ROC-AUC
Prevalence: H3 0.374 (n = 238), H5 0.619 (n = 236), H7 0.782 (n = 234).

| Model | H3 | H5 | H7 |
|---|---|---|---|
| E3 metadata LR | **0.649 / 0.732** | 0.825 / 0.729 | **0.922** / 0.756 |
| obs_index_in_seq alone (diagnostic, no training) | 0.608 / 0.749 | 0.795 / 0.736 | 0.902 / 0.750 |
| E2 handcrafted RGB LR | 0.640 / **0.791** | 0.818 / 0.752 | 0.905 / 0.732 |
| E1 weather LR | 0.433 / 0.612 | 0.674 / 0.594 | 0.808 / 0.557 |
| E1 weather GRU | 0.495 / 0.650 | 0.684 / 0.569 | 0.859 / 0.624 |
| E2 ResNet t0 | 0.626 / 0.732 | 0.826 / 0.737 | 0.866 / 0.679 |
| E2 ResNet seq4 | 0.619 / 0.743 | 0.819 / 0.739 | 0.919 / 0.759 |
| E2 LightLeafCNN | 0.565 / 0.695 | 0.765 / 0.659 | 0.869 / 0.663 |
| E4 multimodal concat | 0.600 / 0.742 | 0.818 / 0.754 | 0.909 / 0.745 |
| E5 classical attention (3 seeds) | 0.566–0.612 / 0.715–0.748 | 0.784–0.852 / 0.722–0.784 | 0.850–0.925 / 0.658–0.779 |
| E6 quantum attention (3 seeds) | 0.575–0.627 / 0.716–0.749 | 0.761–0.844 / 0.693–0.781 | 0.855–0.919 / 0.664–0.765 |

### Table R2: Cohort_B (no necrotic pixels at t0), 5-fold plot-grouped CV, n = 663/660/658 [CSV]

| Model | H3 PR / ROC | H5 PR / ROC | H7 PR / ROC |
|---|---|---|---|
| Prevalence | 0.211 | 0.488 | 0.664 |
| E3 metadata LR | 0.287 / 0.645 | 0.577 / 0.589 | 0.745 / 0.633 |
| E2 handcrafted RGB LR | 0.333 / 0.696 | 0.652 / 0.676 | 0.825 / 0.729 |
| E2 ResNet seq4 | 0.358 / 0.704 | 0.653 / 0.688 | 0.784 / 0.708 |
| **E1 weather LR** | 0.407 / **0.756** | 0.666 / **0.723** | 0.839 / 0.762 |
| E1 weather GRU | 0.380 / 0.736 | 0.662 / 0.713 | 0.844 / 0.770 |
| E4 tabular weather + RGB LR | 0.384 / 0.736 | 0.650 / 0.715 | **0.867 / 0.783** |
| E4 multimodal concat | **0.408** / 0.736 | 0.616 / 0.669 | 0.810 / 0.734 |
| E5 (seed 42) | 0.339 / 0.674 | 0.596 / 0.663 | 0.797 / 0.723 |
| E6 (seed 42) | 0.351 / 0.685 | 0.648 / 0.690 | 0.821 / 0.746 |

### Table R3: Quantum vs classical, primary S0 (phase 5, 3-seed ensembles, 600 cluster-bootstrap resamples) [CSV]

| Comparison | H3 ΔPR [95 % CI], p | H5 ΔPR [95 % CI], p |
|---|---|---|
| E6 4q − E5 4d | −0.003 [−0.048, +0.054], 0.857 | −0.005 [−0.042, +0.033], 0.760 |
| E6 6q − E5 6d | −0.010 [−0.058, +0.043], 0.920 | +0.037 [−0.005, +0.079], 0.137 |
| E6 4q − E6 no-reupload | +0.014, 0.377 | +0.025, 0.143 |
| E6 4q − E6 no-entanglement | +0.016, 0.740 | +0.061, 0.100 |
| E6 4q − E5 wide 16d | −0.017, 0.217 | +0.047, 0.363 |
| E6 4q − E5 wide 32d | −0.002, 0.950 | −0.009, 0.827 |

- Holm-adjusted p = 1.000 for all 12 tests.
- TOST at ±0.05: equivalence holds for 4q vs 4d at H3 and H5. It is **not** established for 6q vs 6d.
- Mean training time, 4q vs 4d at H3: 36.9 s vs 21.9 s. 6q vs 6d at H5: 139.4 s vs 52.2 s.

### Table R4: Cross-year (train 2023 → test 2024), S0 test, n ≈ 685 [CSV/RECOMPUTED]

| Model | H3 PR / ROC | H5 PR / ROC | H7 PR / ROC |
|---|---|---|---|
| E3 metadata LR | 0.687 / 0.755 | 0.858 / 0.741 | 0.924 / 0.785 |
| E1 weather LR | 0.435 / 0.515 | 0.841 / 0.725 | 0.735 / **0.319** |
| E1 weather GRU | **0.718 / 0.813** | **0.902 / 0.865** | **0.948 / 0.928** |
| E5 (3-seed mean) | 0.682 / 0.783 | 0.843 / 0.785 | 0.902 / 0.800 |
| E6 (3-seed mean) | 0.687 / 0.788 | 0.858 / 0.802 | 0.883 / 0.774 |

The weather GRU ranks well across years, but its 2023-tuned threshold fails (F1 = 0 at H3). The tabular weather model inverts at H7 (ROC 0.32). Weather summaries do not transfer across years in a stable way.

### Table R5: Secondary benchmarks (isolated) [CSV]
- **Zenodo** stripe rust (UAV spectral indices, 240 tiles, 5-fold spatial CV): LR 0.988 / 0.959 is best. E5 ensemble 0.972 / 0.916; E6 ensemble 0.983 / 0.944. ΔPR(E6 − E5) = +0.010, p = 0.01 (unclustered). E6 seed 2026 collapsed (pooled ROC 0.789).
- **AgriDataValue** (one vineyard, daily IoT/weather, chronological split): LR best at 1 day (downy PR 0.619). E6 − E5 ΔPR is +0.18 and +0.14 at 1 day (p ≤ 0.005, unblocked), and −0.03 to −0.01 at 3 and 7 days.
- **Lecce** soil moisture 24 h (regression), R²: ridge 0.965, E5 0.721, E6 0.681, LightGBM −1.90.

## 4. Why the models behave this way
1. **Sequence position and season dominate the full cohort.** Origins stop at the first counted lesion. Positives are therefore the last frames of diseased leaves, which come later in their series and later in the season. `obs_index_in_seq` and day-of-year encode this directly, so the metadata model wins.
2. **Images partly detect disease that is already visible.** 59 % of origins already contain necrotic pixels, and 987 have PLACL > 0. Removing them (Cohort_B) removes most of the image advantage.
3. **Weather matters most where nothing is visible yet.** In Cohort_B, the 14-day humidity, dew-point, rain and temperature history gives the best ranking. This is consistent with the epidemiology of humidity-driven foliar pathogens. Caution: the weather vector is shared by all leaves at a given time, so it also encodes the date.
4. **Deep models do not beat linear ones** with ≈ 1,100 training samples from 44 plots. Fusion overfits (E4 < single modalities on S0).
5. **E5 ≈ E6** because the attention is uniform, the quantum block is 0.07 % of parameters with ~10⁻³ relative gradient, and seed variance (±0.03–0.07 PR-AUC) exceeds any architectural effect.

## 5. Novelty assessment

| Candidate claim | Supported? | Evidence |
|---|---|---|
| "Quantum model improves disease prediction" | **No** | R3 (equivalence at ±0.05), R4, Lecce. Secondary positives are not robust. |
| "Pre-symptomatic (pre-infection) detection" | **No** | No infection or qPCR labels. 59 % of origins have visible necrosis. |
| "Multimodal fusion improves forecasting" | **No** on S0; **weakly** in Cohort_B at H7 (tabular weather + RGB 0.783 vs weather 0.762) | R1, R2 |
| 1. A leakage-controlled, plot-grouped, causal **lesion-emergence forecasting benchmark** on SympAtique (H3/H5/H7, cohorts, cross-year) | **Yes** | Splits, assertions, recomputed metrics |
| 2. **A negative-control finding:** trivial metadata and sequence-position baselines match all image, weather, deep and quantum models on the full cohort. Longitudinal phenotyping benchmarks must report such controls. | **Yes, and the strongest contribution** | R1 |
| 3. **Stratifying by visible-necrosis status** changes the conclusion: with no visible necrosis, causal weather dynamics carry the early-warning signal | **Yes (moderate)** | R2 (5-fold CV, 56 plots) |
| 4. **A controlled, near-parameter-matched, multi-seed, equivalence-tested evaluation of simulated VQC attention**, with a mechanistic explanation of the null (uniform attention, dead parameters, gradient share) and cost | **Yes** | R3, Q1–Q5 |
| 5. Transparent reporting of mixed secondary QML signals and seed instability | **Yes** | R5 |

The honest paper is a **rigorous benchmark plus negative and controlled findings**. That is publishable in applied ML for agriculture venues (e.g., *Computers and Electronics in Agriculture*, *Plant Phenomics*, *Smart Agricultural Technology*). It is not a "quantum advantage" paper.

## 6. Threats to validity
- **Internal:** label definition (ETH lesion counter, not first pixel); 3 seeds; small validation splits drive early stopping; bootstrap excludes training variance; no deterministic seeding; dead VQC parameters.
- **Construct:** "pre-lesion-threshold" ≠ "pre-symptomatic". Weather is station-level, shared by all leaves, and confounded with date. Inference-time modality zeroing is not a retraining ablation.
- **External:** one site (ETH Lindau-Eschikon area), 2 seasons, winter wheat, mixed foliar pathogens (the dataset was originally collected to monitor Septoria tritici blotch, *Zymoseptoria tritici*, and also contains brown and yellow rust; the class-85 label does not separate pathogens). Track B and Zenodo are different crops, tasks and sensors.
- **Statistical:** 18 test plots; 12+ comparisons; unclustered tests on Zenodo and AgriDataValue; cross-year results are single-seed for non-attention models.
- **Simulation:** results come from exact noiseless simulation. Real hardware would add shot noise and gate errors and cost far more time.
