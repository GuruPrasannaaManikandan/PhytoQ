# 04 — Baseline Experiments and the RGB Contribution (recovery_v2, Part 5)

Date: 2026-12-12.

**Cohort:** 461 at-risk leaves, 2,023 origins, 81 plots. The survival models use 460 leaves and 2,018 image intervals: the one censored leaf with a single image contributes no interval.

**Approved design:** doc 14.
- D2: B1 primary, A1 robustness.
- D4: weather exploratory.
- D5: cross-year is a stress test.

**Code:**
- `src/recovery_v2/survival.py` (`TVModel`, time-varying covariates)
- `scripts/recovery_v2/run_stage5_baselines.py` (survival)
- `scripts/recovery_v2/run_stage5_binary.py` (logistic binary readout)

**Tests:** `tests/recovery_v2` (6 passed). The new synthetic test checks that both TV models recover a known time-varying effect.

**Outputs:** `runs/recovery_v2/stage5/`.

**Run verification:**
- Both scripts exited with 0. The logs end with "ok".
- Seeds: 20261211 (+0…4 for the CV repeats). Bootstrap B=2000, resampling plots.
- `stage5_meta.json` records the counts.

**Small correction made before this run:**
- `frac_doy` dropped seconds, which merged 7 pairs of repeat images taken seconds apart.
- Fixed. The survival-design validation (doc 14) was re-run: the maximum change in mean held-out log-likelihood was 0.0017, and no conclusion changed.

## 1. Comparison design

Each model is fitted and tested on the same leaves and origins in every protocol.

| Element | Specification |
|---|---|
| Survival models | B1_tv: interval likelihood with exact integration of a smooth calendar baseline. A1_tv: hazard constant within each interval. Ridge penalty (λ=1) on covariates and on the second difference of the baseline. |
| Covariate sets | cal (calendar baseline only = historical event rate by date); cal_D (+ treatment, genotype; year only within-period); cal_R (+ 29 RGB features of the image at the interval start); cal_D_R; exploratory weather sets cal_D_W, cal_D_R_W |
| RGB features | 14 colour/texture descriptors of the masked leaf at t0, 14 deltas to the leaf's previous lesion-free image, and a has-history flag. Identical to v1 on the overlapping origins. |
| Binary readout models | Logistic, fixed C=1: base rate; DT (date spline + hour + year + treatment + genotype); R + date; R only; DT_R; exploratory DT_W, DT_R_W |
| Protocols | Plot-grouped 5-fold CV × 5 repeats (within-season interpolation); LOYO 2023→2024 and 2024→2023 (stress test) |
| Metrics | Held-out mean log-likelihood per leaf (proper score); k-day risk → PR-AUC, ROC-AUC, Brier, calibration gap; every metric also on the "certain" subset |
| Inference | CV: distribution of fold-wise deltas (not a p-value; folds are not independent). LOYO: paired plot-cluster bootstrap, Holm-corrected within protocol × model × subset × metric. |

## 2. Results: survival models (B1_tv primary)

### 2.1 Held-out mean log-likelihood per leaf (higher is better)

| Covariates | Grouped CV (mean ± sd over 25 folds) | 2023→2024 | 2024→2023 |
|---|---|---|---|
| cal | −2.380 ± 0.206 | −2.404 | −3.411 |
| cal_D | −2.348 ± 0.250 | −2.506 | −3.446 |
| cal_R | **−2.208 ± 0.186** | **−2.129** | −3.333 |
| cal_D_R | −2.232 ± 0.252 | −2.513 | **−3.261** |
| EXPL cal_D_W | −2.250 | −10.960 | −9.128 |
| EXPL cal_D_R_W | −2.222 | −13.598 | −12.331 |

### 2.2 Incremental value (B1_tv)

| Comparison | Grouped CV: Δ PR-AUC H3 / H5 / H7 (share of folds better) | Grouped CV: Δ log-lik | 2023→2024: Δ PR-AUC H3 / H5 / H7; Δ log-lik [95% CI] | 2024→2023: Δ PR-AUC H3 / H5 / H7; Δ log-lik [95% CI] |
|---|---|---|---|---|
| cal_D vs cal (design) | +0.013 (56%) / +0.019 (68%) / +0.020 (72%) | +0.032 (76%) | +0.076 / +0.017 / −0.026; −0.102 [−0.29, 0.06] | +0.040 / +0.037 / +0.030; −0.035 [−0.15, 0.11] |
| **cal_R vs cal (RGB)** | **+0.061 (96%)** / +0.029 (80%) / +0.027 (84%) | **+0.172 (96%)** | +0.041 / −0.031 / −0.029; **+0.275 [0.12, 0.42], Holm p=0.006** | +0.040 / +0.014 / +0.006; +0.079 [−0.02, 0.17] |
| **cal_D_R vs cal_D (RGB beyond design)** | **+0.042 (88%)** / +0.012 (68%) / +0.008 (84%) | +0.117 (84%) | −0.038 / −0.049 / −0.020; −0.007 [−0.24, 0.23] | +0.019 / +0.003 / +0.001; **+0.185 [0.07, 0.29], Holm p=0.009** |
| EXPL weather vs cal_D | +0.000 / −0.005 / +0.003 | +0.098 | log-lik −8.45, Holm p<0.001 | PR-AUC −0.167 / −0.112 / −0.069; log-lik −5.68, Holm p<0.001 |

- **No LOYO PR-AUC difference for RGB is Holm-significant** (minimum Holm p = 0.21).
- **Robustness model (A1_tv, cal_D_R vs cal_D):**
  - Grouped CV: Δ PR-AUC +0.036 / +0.008 / +0.006; Δ log-lik +0.131 (96% of folds).
  - LOYO: all deltas non-significant, and the log-likelihood difference is negative in both directions (−0.026 and −0.071).
  - So **the cross-year log-likelihood gain for RGB beyond design seen with B1 does not replicate with A1.**

### 2.3 Absolute discrimination and calibration (B1_tv, all origins)

| | Grouped CV PR-AUC H3 / H5 / H7 | Calibration gap (CV) | 2023→2024 PR-AUC | 2024→2023 PR-AUC |
|---|---|---|---|---|
| cal | 0.592 / 0.794 / 0.887 | +0.00 / −0.03 / −0.03 | 0.649 / 0.880 / 0.953 | 0.445 / 0.670 / 0.821 |
| cal_D | 0.606 / 0.814 / 0.907 | +0.04 / +0.02 / +0.03 | 0.725 / 0.898 / 0.928 | 0.485 / 0.707 / 0.850 |
| cal_R | 0.654 / 0.823 / 0.914 | +0.03 / −0.03 / −0.06 | 0.690 / 0.850 / 0.924 | 0.484 / 0.684 / 0.827 |
| cal_D_R | 0.648 / 0.826 / 0.916 | +0.05 / −0.00 / −0.02 | 0.687 / 0.849 / 0.907 | 0.504 / 0.710 / 0.851 |

- Base rates (all origins): H3 0.41, H5 0.62, H7 0.76.
- **Cross-year calibration** stays poor for every set: +0.07 to +0.19 (2023→2024) and −0.17 to −0.41 (2024→2023), as found in doc 14.
- **Certain-interval subset:** the pattern is the same at a higher level. Grouped CV PR-AUC at H3 is cal_D 0.745 vs cal_D_R 0.783.

## 3. Results: binary logistic readout (continuity with v1)

| Comparison | Grouped CV Δ PR-AUC H3 / H5 / H7 (share of folds better) | LOYO Δ PR-AUC (Holm p) |
|---|---|---|
| DT_R vs DT | +0.046 (88%) / +0.025 (88%) / +0.013 (72%) | 2023→2024: +0.067 / +0.018 / +0.000; 2024→2023: −0.007 / +0.010 / +0.013. **None significant** (min Holm p = 0.16, certain subset H3) |
| R + date vs DT | +0.036 / +0.015 / +0.013 | 2023→2024 H5/H7: −0.092 / −0.072 (Holm p=0.014 / 0.004); others n.s. |
| R only vs base rate | +0.230 / +0.191 / +0.151 (100%) | 2023→2024: +0.23 / +0.11 / +0.12 (p<0.01); 2024→2023: +0.07 (p<0.001) / +0.03 / +0.03 (n.s.) |
| EXPL DT_W vs DT | +0.030 / +0.042 / +0.026 | 2024→2023 H3 −0.139 (p<0.001); 2023→2024 H5/H7 +0.18 / +0.10 (p<0.001). Unstable, as in doc 03. |

- Absolute grouped-CV PR-AUC: DT 0.620 / 0.814 / 0.902; DT_R 0.666 / 0.839 / 0.915.
- These closely reproduce recovery_v1 R2, which measured +0.032 / +0.019 / +0.011 on the 260-leaf cohort. The cohort expansion did not change the conclusion.

## 4. Answers to Part 5 questions

1. **Does the RGB improvement survive strict temporal testing?**
   - **No, not robustly.** Within a season, adding RGB improves every metric in 68–96% of folds.
   - Across seasons, PR-AUC gains are never significant after Holm correction and change sign between directions.
   - The only significant cross-year gains are in log-likelihood (B1: cal_R vs cal in 2023→2024; cal_D_R vs cal_D in 2024→2023), and they do not replicate under A1.
2. **Does it survive multiple-comparison correction?**
   - Under LOYO, only the two B1 log-likelihood results above survive.
   - Grouped-CV folds do not give independent tests, so no p-value is claimed for them.
3. **Does it persist across independent plots?** Yes, within a season: the CV folds are plot-disjoint, and RGB wins in most folds.
4. **Is it consistent across horizons?** The gain is largest at H3 (+0.04 to +0.06) and shrinks at H5/H7 (+0.01 to +0.03), which is consistent with a short-range visual signal.
5. **Biological signal or progression stage? [UNRESOLVED]**
   - RGB alone carries substantial information (+0.15 to +0.23 PR-AUC over the base rate). Most of it overlaps with calendar time: compare R only (0.643) with DT (0.620) at H3.
   - The delta features measure change since the previous image. This could be early symptom development *or* general leaf ageing or senescence.
   - The current features and labels cannot tell these apart. A feature-attribution and phenology-matched analysis is proposed for Part 6, but it cannot supply pathogen ground truth.
6. **Are images informative beyond metadata?**
   - **Within a season: yes, modestly** — about +0.04 PR-AUC at H3 and +0.12 log-likelihood per leaf.
   - **Across seasons: not demonstrated.**

## 5. Weather (D4 re-confirmed)

- **Within a season**, weather adds no discrimination beyond calendar + design (Δ PR-AUC −0.005 to +0.003). It gives a small log-likelihood gain, consistent with acting as a flexible date term.
- **Across seasons, the survival models fail badly with weather.** Mean log-likelihood falls by 5.7–11 nats per leaf, and calibration is off by 32–79 percentage points: the weather coefficients extrapolate to a different season's weather.
- Weather stays an exploratory ablation and is excluded from the final model.

## 6. Strongest simple baseline

| Use | Strongest simple model | Evidence |
|---|---|---|
| Within-season, new plots | B1 survival, **calendar + RGB** (cal_R); cal_D_R is equivalent | Best held-out log-likelihood (−2.208) and among the best PR-AUC; adding design gives no further gain once RGB is in (cal_D_R −2.232) |
| Reference without images | B1, calendar + design (cal_D), or logistic DT | The model every image, deep or quantum method must beat |
| Next season | **None is adequate** | Calibration fails for all sets. Discrimination: plain cal and cal_D are as good as anything with images. |

All later deep, quantum and fusion models must be compared with **B1 cal_D_R** (within-season) and **B1 cal_D** (the no-image reference), on these same folds.

## 7. What these results do not show

- Any detection of infection or pathogens.
- Transfer of absolute risk to a new season.
- That the RGB signal is disease-specific.
- External validity beyond one site and two seasons.
