# 05 — Multimodal Validation, Image Interpretation and Confounding (recovery_v2, Part 6)

Date: 2026-12-12. Branch `recovery/full-scientific-remediation`. Nothing is committed.

**Status:** Stage 6 complete and verified. Every Stage 6 script exited 0 with a final "ok". The only exception was a first Stage 6e attempt, which failed on a single-year training set in LOYO; it was fixed and re-run.

**Target throughout:** future *segmenter-detected visible lesion onset*, i.e. the first image with `n_lesion > 0`. Nothing below is evidence of pathogen-specific disease detection or of pre-symptomatic infection detection (§8).

## 1. Configuration

### Cohort
- 461 at-risk leaves, 2,023 lesion-free origins, 81 plots.
- The survival models use 2,018 image intervals from 460 leaves. One censored leaf has a single image and contributes nothing.

### Models
- **Primary: B1_tv** (doc 14 D2). An interval likelihood with exact integration of a smooth calendar baseline, delayed entry, and covariates taken at the start of each interval.
- **Robustness: A1_tv.** The hazard is constant within each interval.
- Both use ridge λ=1. Every model includes the calendar baseline.

### Covariate codes
| Code | Covariates |
|---|---|
| cal | Calendar baseline only |
| D | + treatment, genotype (year within-period only) |
| R | 29 hand-crafted RGB features: 14 at t0, 14 deltas to the previous origin, has-history flag |
| E | Frozen ImageNet ResNet-18 512-d embedding → 16 principal components, with PCA fitted on training origins only (77–79% of variance) |
| W | 76 weather summaries (exploratory, D4) |
| P | PLACL at t0 |
| Q | PLACL + `la_damaged_f` at t0 |
| N | Segmenter outputs other than lesion area: log insect area, pycnidia present, log leaf area |
| S | P + Q + N, i.e. all 5 segmenter covariates |
| X | Extra design: block and leaf number |
| C | Image-predicted calendar: within-year day-of-year and P(2024) predicted from RGB. Nested within each fold, with out-of-fold values on the training rows. |

### Folds
- **Grouped CV:** identical across Stages 5, 6, 6b and 6e (verified identical in 6b and 6e). Five repeats × `GroupKFold(5)` on plots, with plots permuted using `np.random.default_rng(20261211 + repeat)`.
- **LOYO:** 2023→2024 and 2024→2023, reported separately.
- The fold map is frozen in `runs/recovery_v2/reference/reference_grouped_cv_fold_map.csv`.

### Evaluation subsets
Every subset is evaluated on the same predictions from the same fitted models:
- **all:** every origin.
- **certain:** the onset interval does not straddle the horizon.
- **placl0:** no lesion-class pixels at t0. 755 origins in total; about 150 per CV test fold, 352 in 2024 and 398 in 2023.

### Statistics
- **Grouped CV:** fold-wise distributions only. Folds are not independent, so no p-values are given.
- **LOYO:** plot-cluster bootstrap with B=2000 for log-likelihood and PR-AUC.
- **Within-day stratified AUC:** plot bootstrap with B=1000.
- **Holm correction** within each protocol × family.

### Code and outputs
- **Scripts in `scripts/recovery_v2/`:** `run_stage6_fusion.py`, `run_resnet_features.py`, `run_stage6b_models.py`, `run_stage6c_image_interpretation.py`, `run_stage6d_matched_and_calibration.py`, `run_stage6e_confounding.py`, `run_stage6f_confounding_analysis.py`.
- **Outputs:** `runs/recovery_v2/stage6/`.
- **ResNet embeddings:** identical to v1 on the 1,628 overlapping origins (maximum difference 0.0).

## 2. The eight required comparisons (identical folds and origins)

### Primary model B1_tv: PR-AUC H3 / H5 / H7 and held-out mean log-likelihood per leaf

| # | Model | Grouped CV (within season) | log-lik CV | 2023→2024 | log-lik | 2024→2023 | log-lik |
|---|---|---|---|---|---|---|---|
| 1 | Calendar + design (D) | 0.606 / 0.814 / 0.907 | −2.348 | 0.725 / 0.898 / 0.928 | −2.506 | 0.485 / 0.707 / 0.850 | −3.446 |
| 2 | Calendar + RGB (R) | 0.654 / 0.823 / 0.914 | **−2.208** | 0.690 / 0.850 / 0.924 | **−2.129** | 0.484 / 0.684 / 0.827 | −3.333 |
| 3 | Calendar + ResNet (E) | 0.640 / 0.824 / 0.910 | −2.308 | 0.506 / 0.641 / 0.698 | −3.106 | 0.496 / 0.702 / 0.850 | −3.359 |
| 4 | RGB + metadata (DR) | 0.648 / 0.826 / 0.916 | −2.232 | 0.687 / 0.849 / 0.907 | −2.513 | 0.504 / 0.710 / 0.851 | **−3.261** |
| 5 | ResNet + metadata (DE) | 0.638 / 0.831 / 0.919 | −2.288 | 0.626 / 0.764 / 0.795 | −3.207 | 0.502 / 0.714 / 0.857 | −3.233 |
| 6 | RGB + weather (EXPL RW) | 0.649 / 0.820 / 0.914 | −2.173 | 0.681 / 0.892 / 0.961 | −13.68 | 0.309 / 0.582 / 0.794 | −16.36 |
| 7 | RGB + weather + metadata (EXPL DRW) | 0.647 / 0.823 / 0.915 | −2.222 | 0.691 / 0.899 / 0.964 | −13.60 | 0.305 / 0.581 / 0.783 | −12.33 |
| 8 | Weather only, with calendar (EXPL W) | 0.601 / 0.807 / 0.911 | −2.210 | 0.663 / 0.886 / 0.955 | −10.57 | 0.333 / 0.613 / 0.807 | −12.49 |
| — | Calendar only | 0.592 / 0.794 / 0.887 | −2.380 | 0.649 / 0.880 / 0.953 | −2.404 | 0.445 / 0.670 / 0.821 | −3.411 |

- Base rates (all origins): H3 0.41, H5 0.62, H7 0.76.
- **A1_tv robustness** gives the same pattern for discrimination (e.g. CV H3: D 0.607, R 0.654, DR 0.644, E 0.641).
- **Where A1 does not replicate B1:** the cross-season log-likelihood gains of images.
  - DR − D in 2024→2023 is +0.185 under B1 (Holm p=0.03) and −0.071 under A1.
  - R − cal in 2024→2023 is +0.079 under B1 and −0.120 under A1.

### Within season (grouped CV)
- **Both image representations add discrimination over calendar + design.**
  - DR − D: Δ PR-AUC +0.042 at H3 (better in 88% of folds), +0.012 at H5, +0.008 at H7. Δ log-lik +0.117 (84% of folds).
  - DE − D: +0.032 / +0.017 / +0.012; Δ log-lik +0.061 (72%).
- **Hand-crafted RGB is at least as good as ResNet.** E − R: Δ log-lik −0.100, with R better in 92% of folds.
- **Weather adds nothing** beyond calendar and images (EXPL DRW − DR: Δ PR-AUC ≈ 0).

### Across seasons (LOYO, reported separately)
- **2023→2024:**
  - RGB does not improve on D: Δ PR-AUC −0.038 / −0.049 / −0.020; Δ log-lik −0.007, CI [−0.24, 0.23].
  - ResNet is significantly worse: DE − D log-lik −0.70.
- **2024→2023:**
  - DR − D: Δ log-lik +0.185 [0.07, 0.29] (B1 only; not replicated by A1). Δ PR-AUC +0.019 / +0.003 / +0.001.
- **Weather is catastrophic in both directions:** log-lik falls by 8–13 nats per leaf.

**Conclusion:** within-season image gains are real but small, and they are not evidence of cross-season generalisation.

## 3. What the image features encode (Task 2 / item 7)

### 3.1 Image features predict season and calendar day

Image-only diagnostics (`stage6c_image_predicts_calendar.csv`), plot-grouped 5-fold CV:

| Features | Within-year day-of-year R² | MAE (days; SD of day = 6.3) | Year (2024 vs 2023) AUC |
|---|---|---|---|
| 29 RGB features | 0.35 | 3.8 | **0.94** |
| 14 RGB features at t0 only | 0.21 | 4.1 | 0.90 |
| ResNet-18, 16 PCs | 0.25 | 4.0 | **0.95** |

- **Season.** Images identify the season almost perfectly. Possible causes:
  - genuine phenology;
  - imaging-setup differences between years (for example, `preprocess_images.py` documents a blue acrylic background plate in 2024);
  - leaf-population differences.
  These cannot be separated. They explain why image models do not transfer between seasons: the image signal is partly a season signal.
- **Calendar day.** Images also encode the day within a season moderately well (R² 0.35).

### 3.2 Does calendar encoding explain the image contribution?

Covariate set C replaces the images with their *image-predicted calendar* (predicted day and P(2024)).

| | Grouped CV Δ log-lik | Grouped CV Δ PR-AUC H3 | Within-day Δ AUC H3 [95% CI] |
|---|---|---|---|
| DC − D (image-predicted calendar adds) | +0.045 (64% of folds) | +0.020 | +0.020 [−0.012, 0.067] |
| DR − DC (RGB beyond its calendar component) | +0.072 (84%) | +0.023 | +0.021 [−0.010, 0.054] |
| DR − D (total) | +0.117 | +0.042 | +0.041 [0.007, 0.092] |

**About half the within-season RGB gain is reproduced by the image-predicted calendar alone.** The rest is not explained by calendar encoding, but it is also not significant within day after Holm correction (see §4). Across seasons, C is unstable: −0.151 log-lik in 2023→2024, +0.365 in 2024→2023.

### 3.3 Per-feature associations after removing calendar and design

Partial Spearman ρ with log(time to first lesion image), residualised on year × calendar spline + treatment + genotype. 1,987 origins with an event; plot bootstrap 95% CI. Negative ρ means a higher feature value goes with earlier onset.

| Feature (interpretation) | ρ with within-year day | Partial ρ with time to onset [95% CI] |
|---|---|---|
| yellow_p90 (yellowing / chlorosis / senescence) | +0.20 | **−0.120 [−0.196, −0.048]** |
| yellow_mean | +0.17 | −0.086 [−0.154, −0.019] |
| exg_std (greenness heterogeneity) | −0.02 | −0.109 [−0.189, −0.035] |
| ngrdi_mean / vari_mean (greenness) | −0.34 / −0.31 | +0.060 / +0.065 (CIs exclude 0) |
| r_mean / r_std | +0.17 / +0.28 | −0.065 / −0.057 |
| fg_canvas_frac (leaf geometry) | 0.01 | −0.010 [−0.089, 0.071] |
| **Segmenter: PLACL at t0** | +0.37 | **−0.344 [−0.396, −0.283]** |
| Segmenter: `la_damaged_f` at t0 | +0.40 | −0.178 [−0.246, −0.108] |
| Segmenter: pycnidia present at t0 | +0.19 | −0.136 [−0.184, −0.089] |
| Segmenter: log insect area | +0.23 | −0.048 [−0.102, 0.009] |

**What the table shows:**
- The RGB features most related to earlier onset are *yellowing, loss of greenness and colour heterogeneity*. These are visible changes shared by early disease symptoms, natural senescence, nutrient effects and generic damage.
- They also rise with calendar day, consistent with ageing.
- After removing calendar and design the associations are small (|ρ| ≤ 0.12), and they are associations, not causes.
- The segmenter's own sub-threshold damage measures associate more strongly than any RGB feature.

### 3.4 Feature-group ablations

B1, D + one group vs D. Grouped CV Δ log-lik / Δ PR-AUC H3:

| Group | Within season | 2023→2024 log-lik | 2024→2023 log-lik |
|---|---|---|---|
| Yellowing | **+0.100 (88%) / +0.029** | +0.094 | +0.118 |
| Deltas (change since the previous image) | +0.079 (84%) / +0.032 | +0.127 | +0.329 |
| Texture | +0.041 / +0.028 | −0.239 | +0.085 |
| Greenness | +0.008 / +0.010 | +0.064 | +0.033 |
| Colour means | −0.001 / +0.002 | +0.077 | +0.088 |
| Geometry | −0.004 / −0.001 | +0.039 | −0.047 |

Most of the image value comes from **yellowing** and **change since the previous image**. These are the two groups that behave most consistently across seasons in log-likelihood.

## 4. Confounding and the PLACL question (Task 3; requested checks 1–3 and 8)

### 4.1 Controlling for calendar, season, plot and design

- **Calendar and season.** Calendar is in every model. Year is in every within-period model, and LOYO holds season out entirely.
- **Plot.** Plots are always held out (grouped CV) or year-disjoint (LOYO).
- **Additional design variables.** Block and leaf number (X) add nothing (DX − D: −0.012 log-lik in CV). The RGB gain persists over them: DXR − DX gives +0.116 log-lik and +0.035 PR-AUC at H3 within season.
- **Within-day matched analysis.** Calendar is constant inside each stratum. Strata need ≥15 origins with both outcomes, giving 24 days and 1,767 origins in CV. Stratified AUC at H3:

| Comparison | Grouped CV | 2023→2024 (12 days, 870 origins) | 2024→2023 (12 days, 897 origins) |
|---|---|---|---|
| D vs cal | 0.523 vs 0.507 | 0.608 vs 0.518 | 0.500 vs 0.526 |
| **DR − D** | **+0.041 [0.007, 0.092], Holm p=0.20** | −0.007 [−0.10, 0.15] | +0.032 [−0.005, 0.079] |
| DP − D (PLACL) | **+0.076 [0.036, 0.142], Holm p<0.001** | +0.035 [−0.02, 0.13] | **+0.151 [0.074, 0.223], Holm p=0.03** |
| DS − D (all segmenter outputs) | **+0.090 [0.054, 0.146], Holm p<0.001** | +0.015 | **+0.159 [0.076, 0.235], Holm p=0.03** |
| DRP − DP (RGB beyond PLACL) | +0.008 [−0.025, 0.039] | −0.022 | −0.022 |
| DRS − DS (RGB beyond segmenter outputs) | +0.009 [−0.019, 0.042] | +0.009 | −0.015 |
| Same, restricted to treatment 0FI1 (16 days, 1,508 origins, CV) | DR − D +0.034 [−0.004, 0.087]; DP − D +0.075 (Holm p=0.03) | — | — |

**Key confounding results:**
- **Within a calendar day, discrimination is low for every model** (stratified AUC 0.50–0.67). Most of the apparent skill in the pooled metrics comes from *when* an observation is made.
- **Within day, RGB's added discrimination (+0.041) is nominal**, with a CI excluding 0 but not Holm-significant.
- **Once PLACL or the segmenter outputs are in the model, RGB adds nothing within day** (+0.008 / +0.009, with CIs spanning 0).

### 4.2 PLACL ablation (requested check 2)

Same folds and origins, B1. Grouped CV mean; LOYO single test:

| Model | CV PR-AUC H3 (all / certain / PLACL=0) | CV log-lik | 2023→2024 PR-AUC H3; log-lik | 2024→2023 PR-AUC H3; log-lik |
|---|---|---|---|---|
| D (no image, no PLACL) | 0.606 / 0.745 / 0.414 | −2.348 | 0.725; −2.506 | 0.485; −3.446 |
| DP (PLACL alone added) | 0.664 / 0.785 / 0.423 | −2.270 | 0.735; −2.168 | 0.531; −3.650 |
| DR (full RGB, excluding PLACL) | 0.648 / 0.783 / 0.426 | −2.232 | 0.687; −2.513 | 0.504; −3.261 |
| DRP (RGB + PLACL) | **0.698** / 0.811 / 0.416 | −2.122 | 0.686; −2.200 | 0.559; −3.436 |
| DQ (PLACL + `la_damaged_f`) | 0.676 / 0.796 / 0.432 | −2.215 | 0.751; −2.118 | 0.551; −3.352 |
| DRQ | 0.704 / 0.815 / 0.415 | −2.117 | 0.687; −2.212 | 0.572; −3.503 |

**PLACL vs RGB:**
- **Within season**, PLACL alone (+0.059 PR-AUC over D) matches or beats the full RGB feature set (+0.042).
- **2023→2024:** PLACL is the only addition with a significant cross-season log-likelihood gain. DP − D is +0.338 [0.213, 0.464] (Holm p<0.001), and DQ − D is +0.388.
- **2024→2023:** the PLACL log-likelihood gain is not significant and highly variable (DP − D −0.204, CI [−1.61, 0.52]).
- RGB adds on top of PLACL within season (DRP − DP +0.148 log-lik), but **not across seasons**: −0.032 in 2023→2024, and +0.214 (n.s.) in 2024→2023.

### 4.3 Origins with no lesion-class pixels (PLACL = 0)

These 755 origins are the only "visibly clean" origins. Their H3 base rate is 0.23.

| Comparison | Grouped CV Δ PR-AUC H3 (share of folds better) | 2023→2024 | 2024→2023 | Within-day CV (11 days, 609 origins) |
|---|---|---|---|---|
| DR − D | **+0.012 (56%)** | **−0.105** | +0.020 | +0.021 [−0.044, 0.113] |
| DP − D | +0.009 (60%) | −0.056 | −0.001 | −0.045 [−0.089, 0.023] |

**The image advantage essentially disappears on visibly clean leaves.** Absolute PR-AUC there is 0.41–0.45 against a base rate of 0.23. This reproduces the earlier investigation finding F9 (`docs/investigation/INVESTIGATION_LOG.md`) on the expanded cohort.

### 4.4 Is PLACL real early-damage information or measurement behaviour? (requested check 3)

**Verified facts:**
- 62.7% of "lesion-free" origins (1,268 of 2,023) already have PLACL > 0. The median PLACL at origins is 0.002% of leaf area. At the first lesion image it is 0.17%.
- PLACL correlates very strongly with `la_damaged_f` (Spearman 0.93) and moderately with pycnidia count (0.37).
- If PLACL > 0 at an origin:
  - the next image has PLACL > 0 in 89.8% of cases (44.6% if PLACL = 0);
  - the next image has a counted lesion in 30.5% of cases (9.1% if PLACL = 0);
  - the H3 positive rate is 0.51 vs 0.23, and the median time to onset is 2.9 vs 5.1 days.

**Interpretation:**
- PLACL > 0 with `n_lesion = 0` means the segmenter already classifies some pixels as lesion or damage but has not yet counted a lesion object.
- The label is therefore partly a **threshold crossing on a quantity that is already measured at t0**: "when does existing lesion-class area become a counted lesion". This is measurement continuity within one instrument.
- It is genuinely *visible* information. Some of those pixels are probably real early necrosis, and some may be false-positive pixels or non-disease damage.
- Without independent annotation, the two cannot be separated. **[UNRESOLVED]**
- Because PLACL comes from the same segmenter that defines the label, any skill it provides is partly circular. It must not be presented as independent early detection.

**Decision:**
- PLACL and the segmenter covariates (P, Q, S) are reported as a **segmenter-derived sensitivity analysis**. They are not part of the proposed framework.
- RGB is reported *with and without* PLACL adjustment, and on the PLACL = 0 subset.

### 4.5 Robustness to uncertain onset intervals

On the *certain* subset, every model scores higher (e.g. D 0.745 vs 0.606 at H3), and the RGB gain is similar in size:
- DR − D: +0.038 in CV.
- −0.029 in 2023→2024.
- +0.009 in 2024→2023.

Onset ambiguity limits absolute skill but does not create the RGB effect.

## 5. Calibration and practical usefulness (Task 4)

From `stage6d_calibration.csv` (B1; CV repeat r0 so each origin is predicted once, split by test year) and `stage6f_decision_curve.csv`.

### Brier skill score (BSS) vs test prevalence

The reference is the best constant in hindsight, so this is a conservative measure. 95% plot-bootstrap CIs.

| Model | CV, 2023 origins: H3 / H5 / H7 | CV, 2024 origins: H3 / H5 / H7 | 2023→2024 | 2024→2023 |
|---|---|---|---|---|
| cal | −0.06 / −0.21 / −0.35 | 0.22 / 0.38 / 0.34 | 0.09 / 0.11 / 0.03 | −0.26 / −0.66 / −1.14 |
| D | −0.10 / −0.15 / −0.19 | 0.26 / 0.43 / 0.36 | 0.09 / 0.09 / −0.02 | −0.24 / −0.65 / −1.14 |
| DR | −0.05 [−0.17, 0.04] / −0.15 / −0.26 | 0.29 [0.19, 0.37] / 0.44 / 0.42 | 0.10 [0.00, 0.20] / 0.18 / 0.14 | −0.16 / −0.60 / −1.22 |

### Calibration slope (1 = ideal)
- **CV 2024 origins:** DR 0.66 / 1.05 / 1.11 at H3 / H5 / H7.
- **CV 2023 origins:** 0.25 / 0.14 / 0.13. The predictions are far too spread, with almost no usable ranking of absolute risk.
- **2023→2024:** DR 0.47 / 0.60 / 0.61.
- **2024→2023:** 0.32 / 0.19 / 0.15. Mean predicted risk is 0.19–0.44 against observed 0.37–0.80.

### Discrimination (ROC-AUC, DR)
- CV 2024: 0.82–0.90.
- CV 2023: 0.55–0.62.
- 2023→2024: 0.76–0.80.
- 2024→2023: 0.56–0.64.

### Decision usefulness

Net benefit over the better of act-on-all or act-on-none, at H3:

| Setting | DR | D |
|---|---|---|
| Within season, thresholds 0.4–0.6 | +0.04 to +0.13 | −0.00 to +0.13 |
| 2023→2024, threshold 0.3–0.5 | +0.04 to +0.12 | similar to DR |
| 2024→2023, threshold 0.2–0.3 | negative | negative |

### Interpretation

1. **Skill is season-dependent even within a season.** The models are useful for 2024 origins (BSS 0.29–0.44, AUC 0.82–0.90). They are no better than the base rate for 2023 origins, even when 2023 plots are in training (BSS −0.05 to −0.26). In 2023, onsets came earlier in the calendar (median doy 151 vs 159 in 2024; doc 14). A plausible but untested explanation is that within-day ranking is weak during an early, concentrated onset period.
2. **Training on 2024 and predicting 2023 fails** on every axis: calibration, BSS and net benefit.
3. **What a model that ranks moderately but is poorly calibrated can still be used for:**
   - **Relative triage within a season:** "inspect these leaves first", which uses only the ranking.
   - **As a research tool** for describing onset dynamics.
   It cannot supply *absolute* k-day risk for a new season, or for decisions that need calibrated probabilities, such as treatment thresholds. Recalibrating on early-season data from the target season would be required, and was not tested.

## 6. Modality decision (Task 5) — approved by the project owner 2026-12-12

| Option | Evidence | Verdict |
|---|---|---|
| A. RGB + calendar | Best or near-best within season (log-lik −2.208); RGB without design transfers 2023→2024 best in log-lik (−2.129); simplest | **Selected as the primary image model** |
| B. RGB + calendar + design | Design adds little once RGB is in (DR vs R within season: −0.024 log-lik); design effects flip sign between years (doc 14) | Kept as the comparison model (DR); not preferred |
| C. + weather (exploratory) | No within-season gain; catastrophic across seasons (−8 to −13 nats per leaf, BSS −0.8 to −4.0) | **Rejected from the framework**; reported as a negative exploratory result (D4) |
| ResNet-18 instead of hand-crafted RGB | Not better within season (E − R −0.100 log-lik); much worse 2023→2024 (−0.98) | Not selected; reported as an ablation |
| Segmenter covariates (PLACL etc.) | Strongest single signal, but from the label-defining instrument (partly circular) | Sensitivity analysis only |

**Recommendation (D):**
- **Primary framework:** the interval-censored B1 survival model with calendar baseline + hand-crafted RGB (option A), with design (DR) reported alongside.
- **Mandatory reporting:**
  - within-season and cross-season results separately;
  - the PLACL-adjusted and PLACL = 0 results, where the image gain vanishes;
  - the within-day matched results.
- **Weather** is not part of the framework.
- The data **do not support** claiming "multimodal synergy". Images add a small within-season increment over calendar, much of it explained by calendar encoding and by already-visible lesion-class pixels.

## 7. Classical reference for the quantum evaluation (Task 6)

Frozen in `runs/recovery_v2/reference/classical_reference.json`, together with `reference_grouped_cv_fold_map.csv`, `reference_eligible_origins.csv` and their SHA-256 hashes.

| Role | Model |
|---|---|
| **Strongest relevant classical image model (primary reference)** | B1_tv, calendar + design + RGB (DR). Calendar + RGB (R) is also reported, since it is the best on log-likelihood. |
| No-image reference | B1_tv, calendar + design (D) |
| Robustness | A1_tv with the same covariates |
| Segmenter sensitivity reference | B1_tv DRQ |

Identical for every later comparison:
- the 2,023 origins and 2,018 intervals;
- the fold map;
- the targets;
- the metrics (log-likelihood, PR-AUC, ROC-AUC, BSS, calibration, within-day AUC, net benefit);
- the subsets (all, certain, PLACL = 0);
- the seeds (folds 20261211+r; bootstrap 20261211).

**A quantum component must be evaluated as a drop-in replacement for, or an addition to, the RGB representation inside this same survival model**, and compared with DR and R. The weak historical E5/E6 comparison must not be reused as the reference.

## 8. What these results do and do not show (item 9)

**They show:**
- Forecasting of the *first segmenter-detected visible lesion* within 3–7 days, within a season at one site.
- A modest gain from RGB over calendar + design.
- That this gain concentrates on leaves already carrying lesion-class pixels.

**They do not show:**
- **Pathogen-specific (Septoria) disease detection.** The lesion class is generic damage, and only 34% of first lesions show pycnidia.
- **Pre-symptomatic infection detection.** No infection ground truth exists, and the image signal largely vanishes on visibly clean leaves.
- That image features capture disease rather than ageing, senescence or imaging differences.
- **Cross-season or cross-site generalisation.**

## 9. Limitations and unresolved questions

1. One site and two seasons. Season effects cannot be separated from imaging-setup or population effects. **[UNRESOLVED]**
2. No independent annotation of lesions or PLACL pixels. The true- and false-positive nature of sub-threshold lesion pixels is unknown. **[UNRESOLVED]**
3. Within-day strata cover 24 days with ≥15 origins (1,767 origins). The PLACL = 0 strata are small: 11 days and 609 origins in CV, 5–6 days in LOYO. Their CIs are wide.
4. Grouped-CV folds overlap in time, so the fold-share statistics are descriptive.
5. The hand-crafted features are low-level. Image-feature attribution beyond the group ablations, such as Grad-CAM, was not repeated here.
6. The poor within-season skill on 2023 origins is unexplained. It is plausibly caused by the tight early onset burst; recalibration was not tested.
7. With 2 seasons, the absolute-risk calibration of any model for a new season cannot be estimated.

## 10. Addendum (2026-12-12): nested-CV λ re-selection (doc 07)

The results above use λ=1, fixed a priori, and are kept as historical. Under the pre-registered nested-CV λ (doc 07), the modality decision in §6 stands. Updated primary numbers (B1_tv, tuned):

**Within season**
- DR − D: +0.112 nats per leaf, Holm-significant, 92% of folds.
- Δ PR-AUC H3: +0.045.
- Within-day Δ AUC: +0.029, not significant.

**2023→2024**
- DR − D: +0.170 log-likelihood, significant and replicated by A1.
- Δ PR-AUC H3: −0.005, so no discrimination gain.

**2024→2023:** contrasts against D are inflated by poor λ selection for D and are not replicated by A1.

**Weather:** still harmful across seasons (−0.9 to −4.7 nats per leaf).

**Calibration:** within season, the DR calibration slope improves from 0.63–0.76 to 0.76–0.92.

The frozen classical reference for later comparisons is now the tuned B1_tv DR (doc 07 §B5).


> **Correction appended 2026-12-12 (Stage A audit, `STAGE_A_EVIDENCE_AND_REPRODUCIBILITY_AUDIT.md` §A0).** The 34% pycnidia share is the share at the first lesion image of all 1,024 leaves that ever show a lesion. Most of those leaves were already lesioned at their first image, so that image is not an onset. For the onset images of the 461-leaf at-risk cohort that is actually modelled (456 events), the share with `n_pycn > 0` is **76.3%**. The target remains *first segmenter-detected lesion or damage* (pycnidia are also segmenter outputs). Arguments that rely on '34% of onsets' must use 76.3%. The original text above is unchanged.


> **Note appended 2026-12-12 (execution audit, doc 15 §3 F3).** The fix applied after the failed first Stage 6e attempt sets the image-predicted *year* probability to 0 whenever the training set holds a single season (both LOYO directions).
> So in LOYO the DC/DCR covariate carries only the image-predicted day, while in grouped CV it carries day and year. Cross-season DC/DCR results must be read with this difference. All Stage 6e outputs come from the successful rerun; the failed attempt wrote none. Original text unchanged.
