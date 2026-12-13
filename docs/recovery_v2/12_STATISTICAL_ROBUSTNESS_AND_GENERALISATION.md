# 12 — Statistical Robustness and Generalisation (Stage D)

**Authorisation.** On 2026-12-13 the user said: *"complete all the stages that are to be completed, dont ask for each stages permission one by one."* This covers Stages D, E and F. It does not cover commits or pushes, which still need explicit instruction, or the final paper title, which stays proposed until the user approves it.

Part A was written and frozen before any Stage D computation. Parts B and C were written after the run.

Scope: wheat only, software only. The target is the first segmenter-detected visible lesion. Every earlier result stays untouched; Stage D writes only to `runs/recovery_v2/stageD/`.

---

## Part A — Pre-registration (2026-12-13)

### A0. What exists already, and what is new here

| Brief item | Existing evidence | New in Stage D |
|---|---|---|
| D1 event and censoring | Specification check, 16/16 (doc 11 B.1); docs 02, 14 | One consolidated case table, plus the D6 sensitivities (onset placement, persistence, thinning) |
| D2 leakage | Doc 14 §4.2 (n_pre_lesion banned; weather; days since entry) | Every predictor used in Stages B–C classified, including heading date (future information for 40% of origins, doc 11 D-C6) and segmenter outputs |
| D3 generalisation | Grouped CV, LOYO (docs 05, 07, 11); binary forward chaining (doc 14 §4.3), never with the survival model | **Survival-model forward chaining** (temporal evaluation) |
| D4 statistical reliability | Plot-cluster bootstrap throughout | Bootstrap unit compared: plot cluster vs leaf vs fold-level corrected resampled t |
| D5 calibration | Calibration intercept, slope, BSS, ECE (doc 11 C.4) | Reliability tables and curves by horizon and season; ranking-vs-probability decomposition |
| D6 sensitivity | λ (docs 07, 11), feature groups, heading (doc 11) | 11 pre-defined sensitivity analyses on the primary claim |
| D7 claims | — | Claims table |

### A1. Event and censoring audit (D1)

Descriptive. For each case, the count and how the model treats it:
- leaves lesion-positive at their first image (excluded from the at-risk cohort);
- leaves with a single image;
- right-censored leaves;
- lesion-free leaves;
- the distribution of onset windows (R − L);
- irregular image gaps;
- ambiguous horizon labels.

Treatment is checked against code (`leaf_intervals`, `interval_rows`, `TVModel`) and the unit tests. Onset intervals are never converted to exact times, except in the explicitly labelled sensitivities S2 and S3.

### A2. Leakage audit (D2)

Each predictor gets one class (available at the prediction origin / future information / potentially leaked / unclear), with evidence:
- calendar time, year, treatment, genotype, block, leaf tag, plot;
- the 29 RGB features (t0 and change-since-previous);
- ResNet embedding;
- PLACL and the segmenter outputs;
- weather;
- heading date;
- origin index, days since entry, total images per leaf, images before onset, sequence length.

A code scan of the Stage B and C runners confirms that no banned field enters a covariate matrix. Any feature that depends on information unavailable at the origin is banned from deployable claims.

### A3. Generalisation and temporal evaluation (D3)

Labels used: grouped CV = **internal validation**; LOYO = **cross-season stress test**; no external validation exists (one site, two seasons).

**New: survival-model forward chaining.**
- Within each year, cutoffs at doy 154, 157 and 160.
- Plots are split 50/50 into train and test plots with `GroupShuffleSplit(seed 20261211)`, one split per year.
- **Training:** train-plot intervals with t_b ≤ cutoff. Intervals after the cutoff are unobserved (administrative censoring at the last image ≤ cutoff).
- **Test:** test-plot intervals with t_a ≥ cutoff (delayed entry at the first image at or after the cutoff), and test-plot origins with t0 ≥ cutoff.
- **Sets:** cal, D, R, DR; B1_tv.
- **Penalty:** fixed at the Stage C grouped-CV median selected pair for each set. Nothing is tuned on test data. Inner selection inside a truncated window would be unstable.
- **Metrics:** held-out log-likelihood per leaf; Δ(R − cal) and Δ(DR − D) with a plot bootstrap (B = 2,000, CI only); PR-AUC and BSS at H3 on certain origins, against the base rate.
- Small test sets are reported as such.

### A4. Statistical reliability (D4)

For the 13 Stage C primary contrasts, recomputed from the Stage C task outputs (no new fits):

| Method | What it is |
|---|---|
| (i) Plot-cluster bootstrap | as registered |
| (ii) Leaf bootstrap | naive; treats leaves as independent |
| (iii) Corrected resampled t | Nadeau–Bengio corrected t on the 25 fold-level Δ: variance multiplied by (1/25 + n_test/n_train), df = 24 |

A conclusion is "unit-robust" if the CI excludes 0 (or lies within ±0.03) under (i) and (iii) alike. Every primary result also reports its counts: leaves, events, non-events, intervals, plots, folds.

### A5. Calibration (D5)

For R, DR and cal at H3, H5 and H7, within season (grouped CV r0) and in each LOYO direction, on certain origins:
- 10 equal-count reliability bins;
- calibration intercept and slope;
- Brier score and BSS;
- ECE;
- per-leaf log-likelihood.

The **ranking vs probability** question: for R vs cal, ΔROC-AUC (ranking) and Δcalibration-intercept/slope/BSS (probability) are reported side by side. The doc states explicitly where a model improves probability estimates without improving ranking.

Figures: reliability curves, and a forest plot of the primary contrasts.

### A6. Sensitivity analyses (D6), defined before execution

**Target claim:** the primary effect *R − cal* (and, for context, absolute ll and PR-AUC H3 on certain origins for R and cal).

**Common settings:** B1_tv; the frozen grouped-CV fold map (25 folds) plus both LOYO directions; penalty pair fixed at each set's Stage C grouped-CV median (R: λ_cov 1, λ_spl 1; cal: λ_cov 1000, λ_spl 0.01). These sensitivities test assumptions, not tuning. Using the median of inner-CV selections pools hyperparameter information across folds; this is stated, not hidden.

**Baseline:** **S0**, refit with the fixed pairs. Every sensitivity is compared against S0. Plot bootstrap, B = 2,000, CIs only; no Holm (these are sensitivity analyses, not tests).

| ID | Assumption varied | Implementation |
|---|---|---|
| S1 | Event threshold: persistence | Exclude leaves whose first lesion is contradicted by a lesion-free next image. Expected 1 leaf (434 confirmed, 21 onset at the last image). A count-threshold definition (≥ 2 lesions) is **not feasible**: it would move onsets onto images that have no extracted features. Reported as a blocker. |
| S2 | Onset placement: right end | Event dated at R, as an exact-time approximation: the event interval is replaced by (L, R − 0.05] with no event, then (R − 0.05, R] with the event |
| S3 | Onset placement: midpoint | Same, at M = (L + R)/2 |
| S4 | Treatment inclusion | Only treatment 0FI1 leaves (the main treatment) |
| S5 | Genotype inclusion | R + genotype vs R (folds as Stage C; fixed penalty) |
| S6 | Calendar representation | Spline with 4 knots |
| S7 | Calendar representation | Spline with 10 knots |
| S8 | Feature subset | The 14 t0-only RGB features (no change-since-previous, no history flag) |
| S9 | Missing observations | Thinning: drop every second interior image of each leaf, always keeping the first image and the first lesion image. Intervals widen accordingly. |
| S10 | Random seeds | Three alternative grouped-CV fold maps (5 × 5 each; S10a/b/c). *As implemented* (`folds_for`): repeat r of S10x uses seed 20261211 + 10·offset + r, i.e. +1000–1004, +1010–1014, +1020–1024. +1000 coincides with the Stage C inner-CV seed. The description is corrected here (E6 #15). |
| S11 | Prediction origin selection | Evaluation only, on Stage C predictions: (a) the first origin of each leaf; (b) origins with image history. PR-AUC and BSS at H3 for R vs cal. |

Regularisation sensitivity is already covered (λ = 1 in doc 05, coupled in doc 07, decoupled in doc 11) and is summarised, not refitted. Heading-anchored time is covered by doc 11 C.7 (oracle).

**Reporting rule:** every sensitivity is reported, whatever the result. The claim is "robust" if Δ(R − cal) keeps its sign with a CI excluding 0 in all of S0–S10 within season.

### A7. Claims table (D7)

| Claim | Supporting experiment | Result | Limitation | Confidence |
|---|---|---|---|---|

Each claim is classified as Supported, Partially supported, Not supported or Inconclusive.

### A8. Execution

- **Scripts:** `scripts/recovery_v2/run_stageD.py` (audits, S0–S10 fits, forward chaining, D4 recomputation, calibration tables, figures) and `verify_stageD.py`. Outputs go to `runs/recovery_v2/stageD/`.
- **Compute:** about 900 single fits (S0–S10 × 2 sets × 27 outer fits, plus S10 × 3 × 25, plus 24 forward-chaining fits). Under 30 minutes on 20 workers. One pickle per fit; resumable.
- **Verification before interpretation:**
  - completeness: every expected fit present, finite, with full leaf coverage per grouped-CV repeat;
  - S0 reproduces the Stage C fits whose selected pair equals the fixed pair;
  - independent recomputation of the D4 numbers.
---

## Part B — Execution, deviations, verification

| Item | Record |
|---|---|
| Fits | **714/714** (690 sensitivity + 24 forward-chaining), 27 s on 20 workers, exit 0 (`stageD_fit.log`). One fit (S0 R r0f0) was first produced by the pre-run function test. It is deterministic and was kept, not refitted. |
| Completeness | 714 expected = 714 present, 0 missing, 0 unexpected. All log-likelihoods and predictions finite. Grouped-CV coverage complete for every sensitivity and repeat (`stageD_summary.json`). |
| Reproduction | S0 equals the Stage C fits whose selected pair equals the fixed pair: 36 fold matches, max difference 3.6e-15 |
| Independent recompute | `verify_stageD.py`: D6 deltas (33 rows) and D4 corrected-t limits (13 rows) recomputed from raw pickles by separate code. Max deviation 5e-5 and 5e-6 (rounding of the saved tables). **Passed.** |
| Tests | `tests/recovery_v2`: 42 pass |

| ID | Deviation | Effect |
|---|---|---|
| D-D1 | S5 (genotype). The calendar + genotype fit uses the design-set penalty pair (λ_cov 10, λ_spl 0.1). The calendar pair (λ_cov 1000) would shrink genotype to nothing. The direct contrast R + genotype − R is reported in addition (`D6_S5_genotype.csv`). | Specification detail |
| D-D2 | **Bug, corrected:** in forward chaining my covariate builder gave the D (design-only) model the RGB features, making D identical to DR. The 6 defective fits are kept in `stageD/fits_DEFECTIVE_fc_D_included_RGB/`; refitted after the fix. Sensitivity fits use only cal and R and were unaffected. | Forward-chaining D column only |
| D-D3 | S1 (event threshold) could only be run as a persistence check. A count threshold (≥ 2 lesions) would move onsets onto images without extracted features. **Blocked; reported, not run.** | Scope |

---

## Part C — Results

### C.1 Event and censoring audit (D1) — `D1_event_censoring_audit.json`

| Case | Count | How the model handles it |
|---|---|---|
| Leaves lesion-positive at first image | 568 (of 1,029 raw leaves) | Excluded: not at risk for first onset |
| At-risk leaves | 461 | Cohort |
| Leaves with one image | 1 (`ESWW0090129_8`, censored) | No interval; contributes no likelihood; its origin is predicted but not scored in log-likelihood |
| Right-censored leaves | 5 (36 origins) | Only y = 0 intervals up to the last image (R = ∞) |
| Event leaves | 456 | Onset known only in (L, R]; interval likelihood, never an exact time in the primary analysis |
| Onset window R − L | median 1.02 d (IQR 0.89–1.81; max 9.91) | Integrated exactly (B1) |
| Image gaps | median 0.97 d; p90 5.99; max 9.91 | Interval-specific Λ; irregular gaps handled by construction |
| Onset persistence | 434 confirmed by the next image, 1 contradicted, 21 onset at the last image | S1 |
| Ambiguous horizon labels | H3 372, H5 240, H7 160 origins | Excluded from primary binary metrics; bounds reported (doc 11 A5) |

The specification check (doc 11 B.1, 16/16) verifies these against the code.

### C.2 Leakage audit (D2)

| Predictor | Class | Evidence / handling |
|---|---|---|
| Calendar time (doy, fractional) | Available | Time scale. **One baseline spline shared by both seasons** (corrected; year enters only via D/X). Does not transfer (doc 11 C.7). |
| Year | Available | Within-period design only; held out in LOYO |
| Treatment, genotype | Available (fixed at sowing) | Effects flip between years (doc 14); R + genotype − R = −0.017 [−0.071, 0.033] within season |
| Block, leaf tag | Available | Adds nothing (doc 11 C.1 #2, #8) |
| Plot | Available (identity) | Never a covariate; the grouping unit for folds and bootstrap |
| 29 hand-crafted RGB features (t0 + change since previous image) | Available | Computed from images up to t0 only (`rgbd_*` uses the previous image, `has_hist` the existence of one) |
| ResNet-18 embedding | Available | PCA fitted on training origins only |
| PLACL, segmenter outputs at t0 | **Potentially leaked (circular)** | Same instrument that defines the label; sensitivity analysis only (doc 05 §4.4) |
| Weather (14-day causal windows) | Available | 181 unique vectors in 2,023 origins (pseudo-replication); exploratory, excluded |
| **Heading date** | **Future information for 688 of 1,704 complete-case origins (40%)** | Known only after heading; oracle analysis only (doc 11 D-C6); banned from deployable claims |
| Origin index | Available | Proxy for time since entry; not used |
| Days since entry | Available (if the tagging date is known) | Encodes the study protocol; handled through delayed entry, not as a feature |
| Total images per leaf, images before onset, sequence length | **Future information (leak)** | Banned (doc 14 D3; leak probe gained +0.18 PR-AUC) |
| dt_L, dt_R, dt_end, labels, interval status | **Target** | Never covariates |

**Code scan** (`D2_code_scan.json`): none of the banned fields occurs in the covariate builders (`zfun`, `cats_for`) of the Stage 8, B or C runners.

### C.3 Generalisation (D3)

| Validation type | Protocol | Status |
|---|---|---|
| Internal validation | Plot-grouped 5 × 5 CV within the pooled seasons | Primary (doc 11) |
| Cross-season stress test | LOYO 2023→2024 and 2024→2023 | Reported separately; not external validation |
| Temporal evaluation | Survival forward chaining within season (new) | Below |
| External validation | — | **Not available**: one site, two seasons |

**Survival-model forward chaining** (`D3_forward_chaining.csv`; train plots before the cutoff, test plots after; fixed penalties):

| Year, cutoff | Training events | Test events | Certain H3 origins (prevalence) | PR-AUC H3: cal / D / R / DR | BSS H3: cal / D / R / DR |
|---|---|---|---|---|---|
| 2023, 154 | 57 | 22 | 54 (0.63) | 0.75 / 0.73 / 0.67 / 0.67 | −0.57 / −0.58 / −0.59 / −0.58 |
| 2023, 157 | 61 | 19 | 48 (0.67) | 0.64 / 0.81 / 0.84 / 0.83 | −1.70 / −0.14 / −0.48 / −0.41 |
| 2023, 160 | 74 | 12 | 37 (0.70) | 0.82 / 0.84 / 0.88 / 0.87 | −0.32 / −0.24 / −0.20 / −0.19 |
| 2024, 154 | **3** | 112 | 302 (0.77) | constant predictions (= prevalence) | −0.30 (all) |
| 2024, 157 | 28 | 99 | 240 (0.85) | 0.80 / 0.83 / 0.88 / 0.87 | −5.36 / −5.34 / −4.68 / −4.95 |
| 2024, 160 | 84 | 54 | 107 (0.84) | 0.82 / 0.82 / 0.86 / 0.84 | −0.19 / −0.19 / −0.17 / −0.18 |

- **No model beats the base rate in any of the 24 forward-chaining fits** (all BSS < 0). This reproduces the binary result in doc 14 §4.3.
- RGB often ranks better (PR-AUC), but the risks are badly calibrated.
- **Log-likelihoods are not interpretable here.** The calendar spline is fitted only up to the cutoff and is extrapolated into the unseen part of the season. With weak smoothing that extrapolation diverges: per-leaf log-likelihoods reach −10¹⁵⁹ in the 2024 cutoff-154 window, which has 3 training events.
- **Finding:** the calendar-baseline survival model cannot forecast forward within a season from early-season data. Its within-season skill depends on having seen the whole season's calendar hazard from other plots.

### C.4 Statistical reliability: bootstrap unit (D4) — `D4_bootstrap_unit.csv`

| Contrast | Δ | Plot cluster CI (registered) | Leaf CI (naive) | Fold-level corrected t CI | Corrected t p (Holm) |
|---|---|---|---|---|---|
| R − cal | +0.147 | [0.074, 0.217] | [0.086, 0.204] | [0.039, 0.255] | 0.010 (0.12) |
| DR − D | +0.108 | [0.039, 0.177] | [0.056, 0.160] | [0.009, 0.208] | 0.034 (0.30) |
| E − R | −0.089 | [−0.144, −0.032] | [−0.139, −0.037] | [−0.164, −0.015] | 0.021 (0.23) |
| RP − P | +0.112 | [0.043, 0.181] | [0.055, 0.169] | [0.019, 0.205] | 0.021 (0.23) |
| P − cal | +0.150 | [0.010, 0.241] | [0.019, 0.237] | [0.039, 0.261] | 0.010 (0.12) |
| DR decoupled − coupled | −0.010 | [−0.021, −0.001] | [−0.018, −0.003] | [−0.025, 0.005] | 0.17 (1.0) |
| The other 7 contrasts | | CIs include 0 under the plot bootstrap and the corrected t. The leaf bootstrap excludes 0 for D − cal [0.006, 0.063] and cal B1 − A1 [0.006, 0.047]. | | | |

- **Directions and CI-excludes-zero status agree between the plot bootstrap and the corrected fold-level t for 12 of 13 contrasts.** The exception is decoupled vs coupled DR (−0.010), which is equivalent within ±0.03 under both.
- The leaf bootstrap is narrower than the plot bootstrap, as expected when leaves within a plot are correlated. **The plot is the more defensible unit.**
- **But the multiplicity-corrected significance is method-dependent.** The fold-level corrected t accounts for overlapping training sets across repeated CV. Under it with Holm over 13 tests, no contrast reaches 0.05 (smallest Holm p 0.12). The plot bootstrap on repeat-averaged leaf values ignores the training-set overlap and is likely somewhat anti-conservative.
- **Conclusion:** the effect directions and magnitudes are robust; the claim of multiplicity-corrected statistical significance is **not robust to the choice of inference method**.

### C.5 Calibration (D5) — `D5_reliability_bins.csv`, `D5_ranking_vs_probability.csv`, `fig_D5_reliability_H3.png`

| Setting | Ranking (ΔROC-AUC R − cal) | Probability (ΔBSS R − cal; slope cal → R; ECE cal → R) |
|---|---|---|
| Within season, H3 / H5 / H7 | +0.058 / +0.051 / +0.062 | +0.079 / +0.071 / +0.108; slope 0.93 → 1.04 (H3); ECE 0.118 → 0.072 |
| 2023→2024 | +0.35 / +0.64 / +0.57 | +0.17 / +0.23 / +0.19. **R is under-dispersed (slope 3.3).** Calendar-only is *anti*-ranked (ROC-AUC 0.15–0.43): the 2023 calendar shape applied to 2024. |
| 2024→2023 | ≈ 0 | −0.02 / −0.14 / −0.52. **Neither ranks nor calibrates.** Intercept +2.5 to +3.6: predicted risks far too low. |

**Ranking vs probability:**
- Within season R improves both, and improves probability calibration more than within-day ranking (Δ within-day AUC +0.03 to +0.09).
- In 2023→2024, much of R's log-likelihood gain is a correction of the miscalibrated calendar baseline, not better image-based ranking: within-day ΔAUC −0.08 to +0.12.
- PR-AUC gains (doc 11) must not be read as calibration gains, or vice versa.

### C.6 Sensitivity analyses (D6) — `D6_sensitivity.csv`, `D6_S5_genotype.csv`, `D6_S11_origin_selection.csv`

Δ(R − cal) per leaf, plot bootstrap 95% CI:

| Sensitivity | Within season | 2023→2024 | 2024→2023 |
|---|---|---|---|
| S0 baseline (fixed penalty) | **+0.151** [0.078, 0.221] | +0.574 | +0.643 |
| S1 persistence (−1 leaf) | +0.152 [0.080, 0.222] | +0.592 | +0.647 |
| S2 onset at R (v1-style exact time) | **+0.067 [−0.007, 0.139]** | +0.520 | +1.213 |
| S3 onset at midpoint | +0.129 [0.064, 0.192] | +0.467 | +0.272 |
| S4 treatment 0FI1 only (375 leaves) | +0.166 [0.085, 0.242] | +0.644 | +0.451 |
| S5 + genotype in both | +0.130 [0.039, 0.213] | +0.332 | +0.762 |
| S6 spline 4 knots | +0.174 [0.092, 0.254] | +0.485 | +1.283 |
| S7 spline 10 knots | +0.137 [0.067, 0.204] | +0.304 | **−0.319** [−0.693, −0.001] |
| S8 t0-only RGB (14 features) | +0.093 [0.039, 0.147] | +0.465 | +0.348 |
| S9 thinning (half the images) | +0.133 [0.044, 0.214] | +0.562 | +0.616 |
| S10 fold seeds +100 / +101 / +102 | +0.156 / +0.146 / +0.151 (all CIs > 0) | — | — |
| S11 origin selection, PR-AUC H3 cal → R (grouped CV) | all 0.724 → 0.782; first origin 0.627 → 0.693; with history 0.750 → 0.793 | | |

- **Within season the RGB gain is positive in every sensitivity.** Its CI excludes 0 in 12 of 13; the exception is S2, onset dated at R (+0.067 [−0.007, 0.139]). So the pre-registered "robust" criterion is **not fully met**: dating onsets at the first lesion image, the historical v1 convention, roughly halves the effect.
- The fixed-penalty S0 here reproduces the Stage C estimate (+0.151 vs +0.147).
- Across seasons the sign is unstable under calendar flexibility (S7: −0.32 in 2024→2023). That direction is a stress test, not a claim.
- Genotype adds nothing within season (−0.017) and has opposite effects across directions (−0.128 / +0.134).
- The change-since-previous-image features carry about a third of the gain (S8: +0.093 without them).

### C.7 Robustness conclusions (D7)

| # | Claim | Supporting experiment | Result | Limitation | Classification |
|---|---|---|---|---|---|
| 1 | Hand-crafted RGB improves within-season prediction of first segmenter-detected lesion onset over a calendar baseline | Doc 11 C.1 #3; D4; D6 | +0.147 nats/leaf (DR − D +0.108 controls for season); positive in all sensitivities; CI > 0 in 12/13; ΔPR-AUC H3 +0.057 (fold-averaged; +0.093 pooled) | Not Holm-significant under the fold-level corrected test; weaker with right-end onset dating; within-day ranking gain small | **Partially supported** |
| 2 | RGB adds beyond treatment + genotype | Doc 11 #4; D4 | +0.108, CI > 0 (plot and corrected t) | Holm-dependent as claim 1 | Partially supported |
| 3 | Hand-crafted RGB is better than ResNet-18 | Doc 11 #5; D4 | −0.089 for ResNet; CI excludes 0 under all units; ResNet encodes season (D 0.94) | One frozen ImageNet backbone only; corrected-t Holm p 0.23 | Partially supported (same rule as claims 1–2; reclassified after E6 #12) |
| 4 | RGB adds beyond PLACL | Doc 11 #7 | +0.112 in log-likelihood | Within-day ranking adds little; PLACL is circular | Partially supported |
| 5 | Treatment/genotype and layout design add predictive value | Doc 11 #1, #2, #8; S5 | Inconclusive / equivalent to none | Effects flip between years | Not supported |
| 6 | Models generalise across seasons | LOYO (doc 11 C.2, C.4; D5) | 2023→2024 partly; 2024→2023 fails (BSS −0.45 to −2.97) | Two seasons, one site; phenological offset | **Not supported** |
| 7 | The cross-season failure reflects a phenological offset | Doc 11 C.7 | Heading-anchored time +0.4 to +1.5 nats | Heading is future information for 40% of origins; **confounded with λ_spl selection** (heading fits λ_spl 1–1000 vs 0.01; E6 #1) | Inconclusive (oracle, confounded) |
| 8 | Within-season forward forecasting from early-season data is useful | D3 forward chaining | All 24 BSS < 0 | Small test sets; spline extrapolation | **Not supported** |
| 9 | Predicted probabilities are calibrated | D5 | Within season slope ≈ 1 at H3 but intercepts +0.34 to +0.83 (under-prediction); across seasons no | Recalibration on target-season data not tested | Partially supported (within season only) |
| 10 | Decoupling the penalty improves the model | Doc 11 #10–11, C.2 | Equivalent within season; worse across seasons | Lower-bound selections | Not supported |
| 11 | Simulated quantum circuits improve on classical heads | Docs 09–10 | Worse than the linear head within season (5/7 formally); no advantage | Small shallow circuits, simulation | **Not supported** |
| 12 | The model detects infection before symptoms / pathogen-specifically | — | No infection ground truth; on PLACL = 0 origins (598) PR-AUC H3 is 0.533 (R) vs 0.439 (cal) | Target is the segmenter's first visible lesion | **Not supported / not testable** |
| 13 | Weather adds transferable information | Docs 05, 07, 14 | Harmful across seasons; 181 unique vectors | Pseudo-replication | Not supported |

---

## Part D — Corrections after the independent audit (doc 13 §E6), 2026-12-13

The text above has been corrected in place where noted. The points below qualify Part C. No experiment was rerun.

1. **C.6 cross-season columns (S0–S9) are not interpretable as effect estimates.**
   - The fixed penalties are Stage C grouped-CV medians. They were selected on folds that include the target season, which is λ leakage for LOYO.
   - The two arms also get different smoothing: cal uses (1000, 0.01), R uses (1, 1).
   - This is why S0 gives +0.574 / +0.643 against the tuned Stage C +0.273 / +0.025.
   - **Only the within-season column supports the robustness conclusion.**
2. **C.3 forward chaining.**
   - λ was fixed from Stage C full-season fits that contain the test plots and the post-cutoff period.
   - The weakly smoothed calendar spline is extrapolated beyond the cutoff.
   - "Cannot forecast forward" is therefore partly a design artefact. It is reported as a negative result *of this design*.
3. **C.5 calibration.**
   - Within season, slopes are near 1 only at H3 (cal H7 0.77).
   - Calibration intercepts are positive throughout (R +0.34 / +0.65 / +0.83), meaning under-prediction.
   - The certain-label subset is selected by an outcome-dependent rule. No CIs are given.
4. **The image effect is partly season identification.** The calendar baseline is shared across years and year enters only through D/X, so R − cal can absorb season identity. DR − D (+0.108) is the cleaner image contrast.
5. **The RGB features are not independent of the label instrument.** The leaf mask used for the RGB and ResNet features includes lesion-class pixels (`src/recovery_v2/images.py`, `fg = msk > 0`). At lesion-free origins, 1,268 of 2,023 (63%) have PLACL > 0 and 319 (16%) have pycnidia > 0.
6. **Claims tally after reclassification:** Supported 0, Partially supported 5 (1, 2, 3, 4, 9), Inconclusive 1 (7), Not supported / not testable 7.
7. **Bookkeeping.**
   - `stageD_meta.json` was overwritten by the D-D2 rerun (it shows 11.8 s; the original full run took 27.2 s per `stageD_fit.log`).
   - S10 seed offsets are corrected in A6.


---

**Stage G errata pointer (appended 2026-12-13).** Corrections to this document are listed in `22_CLAIM_TO_EVIDENCE_MATRIX.md` §3. Stage G re-assessments are in docs 17–21. The text above is unchanged.
