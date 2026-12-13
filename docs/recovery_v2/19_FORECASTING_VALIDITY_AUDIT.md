# 19 — Forecasting Validity Audit (Stage G, G3 and G6)

**Status:** written 2026-12-13.

**Sources:**
- doc 16 (P5, P6, P9.1, P11, P12);
- `runs/recovery_v2/stageG/analysis/g3_*`, `g6_*`;
- `verify_stageG.json`.

## 1. Why the Stage D forward chaining was replaced

Stage D (doc 12 C.3) reported "all 24 BSS < 0". That analysis had three defects (doc 16 §G3; doc 18 L6):
1. the BSS reference was the **test-set prevalence**, which is future information;
2. λ was fixed from full-season fits containing the test plots and the post-cutoff period;
3. the calendar spline was **extrapolated** past the training data, giving degenerate forecasts (mean 3-day risk about 0.01 or about 1.00).

The Stage D outputs are preserved. Their conclusion is withdrawn as evidence.

## 2. G3 design (frozen before execution: doc 16 P6 and P9.1)

**Split and training window**
- Within each season: 50/50 plot split (`GroupShuffleSplit`, seed 20261211), identical to Stage D.
- Cutoffs at day of year 154, 157 and 160.
- Training data: intervals of training plots with tb ≤ cutoff.
- Penalties: (λ_cov, λ_spl) chosen by inner GroupKFold(5) over training plots on the same 9 × 6 grid, using training-window rows only.

**Model:** `TVModelG`, B1_tv with a **constant-hazard tail**. Beyond t_last (the end of the last training interval) the log-hazard is held at its value at t_last.

**Test set:** test-plot origins with t₀ ≥ cutoff and their intervals. All models are compared on identical test origins.

**Baselines (training data only)**
- (i) Base rate: the H_k prevalence among training-plot origins whose label is resolvable from images ≤ cutoff.
- (ii) The calendar model with the constant tail.
- (iii) For 2024 only, a previous-season calendar model fitted on all of 2023.

**Metric**
- BSS = 1 − BS_model / BS_base (positive = better than the training base rate).
- ΔBS = BS_cal − BS_model (positive = better than the calendar model).
- Both use 95% CIs from a test-plot bootstrap (B = 2,000).

**Rule (H3):** forecasting is "supported" only if, at ≥ 2 evaluable cutoffs in **each** season, all of the following hold:
- BSS > 0 with CI > 0;
- ΔBS > 0 with CI > 0;
- calibration slope in [0.5, 2].

A cutoff is evaluable only if the training window holds ≥ 10 events.

## 3. G3 results

**Run:** 26 fits completed. The 2024 cutoff-154 window (3 training events, 0.9 days, 5 plots) is **not estimable**: the optimiser diverged in one inner fold. That window was pre-declared not evaluable, and all 5 failures are recorded with tracebacks.

**Cutoff-level sample sizes and baselines (H3)**

| Window | Training events / leaves | Test leaves / plots | Certain test origins | Test prevalence | Training base rate (labels) | Evaluable |
|---|---|---|---|---|---|---|
| 2023 / 154 | 57 / 77 | 21 / 11 | 54 | 0.630 | 0.402 (356) | yes |
| 2023 / 157 | 61 / 77 | 18 / 11 | 48 | 0.667 | 0.372 (417) | yes |
| 2023 / 160 | 74 / 77 | 12 / 8 | 37 | 0.703 | 0.377 (469) | yes |
| 2024 / 154 | 3 / 43 | — | — | — | — | no; not estimable |
| 2024 / 157 | 28 / 94 | 100 / 25 | 240 | 0.846 | 0.029 (103) | yes |
| 2024 / 160 | 84 / 106 | 55 / 22 | 107 | 0.841 | 0.438 (185) | yes |

**Performance of R (H3)**

| Window | BS R | BS base | BS cal | BSS (95% CI) | ΔBS vs cal (95% CI) | Calibration intercept / slope | Mean prediction |
|---|---|---|---|---|---|---|---|
| 2023 / 154 | 0.263 | 0.285 | 0.264 | 0.079 (−0.342, 0.697) | 0.002 (0.001, 0.004) | −0.91 / 11.1 | 0.808 |
| 2023 / 157 | 0.264 | 0.309 | 0.265 | 0.147 (0.070, 0.256) | 0.001 (−0.006, 0.005) | 0.87 / 7.0 | 0.457 |
| 2023 / 160 | 0.214 | 0.315 | 0.234 | 0.319 (−0.176, 0.844) | 0.019 (−0.018, 0.044) | −0.49 / 4.7 | 0.793 |
| 2024 / 157 | 0.776 | 0.797 | 0.781 | 0.027 (0.027, 0.028) | 0.006 (0.005, 0.006) | 4.81 / −8.7 | 0.043 |
| 2024 / 160 | 0.140 | 0.296 | 0.139 | 0.527 (0.224, 0.780) | −0.001 (−0.038, 0.035) | 0.34 / 0.26 | 0.798 |

DR and R42 give the same pattern; the full table is `g3_forward_chaining.csv`.

**Previous-season calendar baseline (2024):** BS 0.244 at cutoff 157 and 0.268 at cutoff 160.

**Decision:** **not established** for R, DR and R42. In every season, 0 evaluable cutoffs pass.

**Interpretation**
- **Skill over the base rate comes from calendar timing, not from images.** The calendar model has almost identical BSS. Image models improve on it by ≤ 0.02 in Brier score, because the selected λ_cov = 1000 shrinks the covariates in most windows.
- **Calibration fails everywhere.** Slopes range from −9 to 11 and intercepts from −0.96 to +4.9.
- **The calendar-only forecast is constant beyond t_last,** so its slope and AUC are undefined. They are reported as such, not as float-noise values.
- **2024 / 157 is a failure of temporal transfer within a season.** The training window saw a 3% event rate, while the test period had 85%; every model predicted about 4% (Brier ≈ 0.78). The previous-season baseline is far better there (0.244).
- **Test cohorts are small** (12–21 leaves in 2023), so CIs are wide.
- **Longer horizons:** BSS CI > 0 at 2 / 5 windows (H5) and 1 / 5 (H7); ΔBS CI > 0 at 1 / 5 for R.

**Practical forecasting value:** none demonstrated. This is separate from the statistical question in doc 20.

## 4. G6: heading date vs calendar time at a common smoothing penalty (retrospective)

**Design:** complete-case heading cohort (378 leaves, 1,704 origins), no imputation; λ_spl ∈ {0.01, 1, 100} shared by both time scales; λ_cov = 10.

**Heading − calendar Δ log-likelihood per leaf (95% plot-bootstrap CI)**

| Set | Protocol | λ_spl 0.01 | λ_spl 1 | λ_spl 100 |
|---|---|---|---|---|
| cal | 2023 → 2024 | +0.37 (0.22, 0.49) | +0.14 (0.06, 0.21) | +0.05 (0.00, 0.10) |
| cal | 2024 → 2023 | +1.43 (0.98, 1.93) | +0.43 (0.17, 0.67) | +0.08 (−0.18, 0.29) |
| DR | 2023 → 2024 | +0.38 (0.14, 0.61) | +0.07 (−0.06, 0.21) | +0.005 (−0.08, 0.10) |
| DR | 2024 → 2023 | +1.32 (0.90, 1.74) | +0.36 (0.10, 0.61) | −0.02 (−0.31, 0.23) |
| cal / DR | grouped CV | +0.035 / +0.041 (CI include 0) | +0.037 / +0.032 (CI include 0) | +0.018 / +0.013 (CI include 0) |

**Decision (pre-specified):** **inconclusive** for cal and DR. The gain is neither positive at all three λ_spl in both directions, nor equivalent to zero.

**Reading**
- The cross-season heading gain is large only with a very flexible calendar spline and largely disappears with heavy smoothing.
- Within season it is never measurable.
- The Stage C heading result (+0.4 to +1.5) depends on the selected smoothing and is **not** evidence of a phenological offset.

**Availability:** heading had not yet occurred at 688 of 1,704 origins (40.4%). Heading-relative time is therefore retrospective only.

## 5. Conclusions for the paper

- Do **not** claim practical or forward forecasting.
- Do **not** claim reliable cross-season generalisation. LOYO remains descriptive: R − cal is +0.27 for 2023 → 2024 and +0.03 (CI includes 0) for 2024 → 2023.
- Heading alignment can be presented only as a retrospective, smoothing-dependent analysis.
