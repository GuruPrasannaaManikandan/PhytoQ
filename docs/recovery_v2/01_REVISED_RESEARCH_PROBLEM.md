# 01 — Revised Research Problem (recovery_v2, Part 2)

Status: **DRAFT FOR APPROVAL.** This document fixes the formulation. The experiments in Parts 3–8 implement it.

Evidence used in this document:
- `scripts/recovery_v2/cohort_survival_structure.py`
- Outputs in `runs/recovery_v2/data_quality/`:
  - `leaf_event_table.csv`
  - `empirical_daily_hazard_by_doy.csv`
  - `cohort_survival_summary.json`
- Code read for this document:
  - `scripts/select_sequences.py`
  - `scripts/generate_labels.py`
  - `scripts/construct_samples.py`
- recovery_v1 R1 label rebuild: 0 mismatches out of 1,628.

## 1. What `n_lesion > 0` means (verified)

- **Where the field comes from.** `n_lesion` is a field of ETH 739194's per-image automated segmentation output. One `.txt` file per image is aggregated into `eth_739194_leaf_observations_normalized.csv`.
- **What the masks show.** In the masks, the lesion class is pixel value 85, documented in the repository as `LESION_OR_LEAF_DAMAGE`. Pycnidia (`n_pycn`) and rust (`n_rust`) are separate outputs.
- **How the label is built.** The label code uses only `n_lesion > 0`. It applies no area or severity threshold (`scripts/select_sequences.py` L44–45).
- **Not pathogen-specific.**
  - Only 34% of first-lesion images (348 of 1,024 leaves) also show pycnidia.
  - 320 observations have pycnidia counted while `n_lesion == 0`, so the segmentation outputs are not internally consistent.
- **Labels are mostly monotone.** Only 2 of the 1,029 leaves show a lesion that later "disappears".
- **Size at first detection.** Median lesion count at first detection is 1, with a median PLACL of 0.17% of leaf area. The first detection is a single small necrotic region.

**Conclusion.** The event is the *first image in which the automated segmenter detects ≥1 necrotic lesion or leaf-damage region*. It is a visible-symptom event. It is not a Septoria-specific event and not an infection event.

## 2. Cohort facts that change the formulation

| Fact | Value | Source |
|---|---|---|
| Leaves in ETH 739194 (normalised table) | 1,029 leaves in 95 plots, years 2023 and 2024 | cohort_survival_summary.json |
| Leaves already lesioned at their first image | 568 | same |
| Leaves lesion-free at entry (the at-risk cohort) | 461 | same |
| At-risk leaves that later show a lesion | 456 (98.9%) | same |
| Right-censored at-risk leaves (no lesion before follow-up ends) | 5 | same |
| Leaves used by the v1/historical models | 260, all from the at-risk cohort | samples_labeled.csv |
| Median time from entry to onset | 7.05 days (IQR 3.9–9.9) | same |
| Width of the onset interval (last lesion-free image → first lesion image) | median 1.0 d, 90th percentile 6.9 d; 26% wider than 1.5 d | same |
| Onset calendar window | 2023: day-of-year 146–177; 2024: day-of-year 150–175 | same |
| Event share by treatment, including non-inoculated and fungicide-treated plots | 98.7–100% | same |

### Consequences

1. **The binary "lesion within k days" target is a timing problem.**
   - Almost every at-risk leaf has the event, so a negative label nearly always means "the event comes later than k days".
   - It does not mean "healthy", and certainly not "pathogen-free".
2. **Onset is interval-censored, and the interval is often wide compared with the forecast horizon.**
   - A quarter of onsets are known only to within more than 1.5 days, and 10% to within roughly a week.
   - The H3 label is therefore ambiguous for a meaningful share of samples. v1 dated the event at the right end of the interval, which is the first lesion image.
3. **The v1 cohort is a non-random subset.**
   - `select_sequences.py` requires at least 3 pre-lesion observations and at least 14 days of weather history.
   - It then ranks leaves by the number of pre-lesion observations and hard-codes 10 "already_local" leaves.
   - This over-represents late-onset leaves and excludes early-onset leaves.
   - Results from the 260 leaves are therefore not estimates for the full at-risk population. This bias must be reported, and it is removed in Part 3 by using all eligible at-risk leaves.
4. **Calendar time dominates.**
   - Onsets cluster in a window of about 4 weeks, and empirical daily hazards peak at 0.4–0.64 on specific days.
   - Any model will partly learn "what day is it". Date must therefore be part of the baseline, not left as an uncontrolled confounder. recovery_v1 has already shown that a date-only model reaches 0.46–0.85 PR-AUC.

## 3. Candidate formulations: which ones the data support

| Candidate | Supported? | Reason |
|---|---|---|
| A. Forecast the first detected visible lesion | **Yes** | The event is observed for 456 of 461 at-risk leaves. The labels reproduce exactly. |
| B. Forecast the first Septoria-specific visible sign (first pycnidia) | Partly, as a secondary analysis | `n_pycn` exists, but it is inconsistent with `n_lesion` (320 conflicting images) and has no independent validation. It can be reported only as "first segmenter-detected pycnidia". |
| C. Forecast lesion progression or severity | Exploratory only | Continuous PLACL and `la_damaged_f` exist after onset. Progression is a different scientific question, and the segmentation accuracy for area is not independently validated. Out of the main scope. |
| D. Time to first detected lesion (survival) | **Yes, and preferred** | Event times are present, censoring is administrative and minimal, and the daily repeated observations suit a discrete-time hazard with time-varying covariates. |
| E. Lesion within a specified future window | Yes, as a *derived* readout of D | P(T ≤ t0+k \| T > t0, history) is exactly what a hazard model produces. The binary k-day classifiers remain as comparators with v1. |

**Selected formulation: D as the primary analysis (discrete-time hazard), with E as its derived readout.** A is the event definition and B is a sensitivity analysis.

This choice follows the strength of the ground truth. It does not follow how impressive the formulation sounds:
- No infection, molecular or Septoria-confirmed ground truth exists in this dataset (see doc 08, to be written in Part 9).
- Formulation D uses the full timing information that the binary target throws away.

## 4. Survival-analysis assumptions, case by case

- **Time scale.**
  - Calendar day-of-year within the season is the primary time scale, because exposure, weather and phenology are calendar-driven.
  - Leaf-age (time since the leaf was first imaged) is not meaningful. Leaves were first imaged on the campaign start day (day 145/149), not when they emerged.
  - Time since entry is reported as a secondary scale.
- **Left truncation (delayed entry).** Leaves enter the risk set at their first image. Leaves already lesioned at entry (568) are excluded, so they are not at risk for *first* onset. Risk sets are built per day from leaves observed as lesion-free up to that day.
- **Interval censoring.**
  - The event is known only to lie in (last lesion-free image, first lesion image].
  - Primary handling is a discrete-time model on daily intervals in which an observation gap of several days spans several person-days. We will compare two options:
    1. Right-endpoint imputation, which is v1's implicit choice.
    2. An interval-aware likelihood: the probability of surviving the gap without the event is the product of daily (1−h) terms, and the event is assigned to the gap as a whole.
  - Sensitivity analysis: restrict to onsets whose interval is ≤1.5 days.
- **Right censoring.** Only 5 leaves are censored, all administratively (the campaign ended). Censoring is plausibly non-informative, and the censoring mechanism is too sparse to model.
- **Competing events.** None are documented. Leaf senescence is not recorded as an event, so no competing-risk model is justified. This is noted as a limitation.
- **Time-varying covariates.** Daily weather summaries and image features at each observation, plus fixed treatment and genotype.
- **Clustering.** Leaves within a plot, and all plots on a given day through shared weather. Inference uses the plot as the resampling unit. Year is the outer generalisation unit.
- **Proportional hazards.** Not assumed. A discrete-time logistic hazard with a flexible baseline over calendar day avoids the Cox proportional-hazards assumption. A Cox model with time-varying covariates may be fitted as a comparator, with Schoenfeld-residual checks. Random survival forests are optional and only kept if they add more than the logistic hazard. Neural survival models are not planned: n is too small and v1 showed that deep models do not beat tabular ones.
- **Kaplan–Meier.** Descriptive only: onset curves by year and treatment, with left truncation handled through a risk-set estimator.

## 5. Final problem statement

**Observation unit.** A tagged wheat leaf *i* in plot *p(i)* and year *y(i)*, imaged at times t_{i1} < t_{i2} < … < t_{iJ}.

**Event.** T_i is the first imaging time with automated-segmentation `n_lesion > 0`. It is known only within the interval (L_i, R_i]:
- R_i = T_i, the first lesion image.
- L_i is the last lesion-free image before it.
- For the censored leaves, the event time is > t_{iJ}.

**Eligibility.** A leaf is eligible if it is lesion-free at its first image (n_lesion(t_{i1}) = 0). This leaves 461 leaves.

The v1 restrictions are dropped from the primary analysis and kept as a sensitivity analysis matching the historical cohort:
- the 14-day weather history requirement;
- the requirement of ≥3 pre-lesion images;
- the priority ranking.

**Prediction origin.** Any imaging time t_0 = t_{ij} with n_lesion(t_{ij}) = 0. Only information observed at or before t_0 may be used:
- the image at t_0 and earlier images;
- weather up to t_0;
- treatment and genotype, which are fixed at sowing;
- day-of-year at t_0.

**Excluded inputs.** Any feature that depends on future observations or on sequence length:
- `n_obs_total_in_seq`, `days_until_seq_end`;
- `obs_index_in_seq` (see doc 03, to be written in Part 4).

**Primary target.** The discrete daily hazard

h_i(d) = P(T_i ∈ day d | T_i > d−1, X_i(≤ d−1)),

and the derived k-day onset risk

F_i(t_0, k) = 1 − ∏_{d=t_0+1}^{t_0+k} (1 − h_i(d)), for k ∈ {3, 5, 7}.

**Positive and negative outcomes (binary readout, kept for comparability with v1).**
- Y_i(t_0, k) = 1 if R_i ∈ (t_0, t_0+k].
- Y_i(t_0, k) = 0 if a lesion-free image exists at or after t_0+k.
- Otherwise the sample is censored or excluded.
- **Meaning of 0:** the segmenter has detected no lesion by t_0+k. It does not mean healthy, uninfected or pathogen-free.

**Missing observations.** Gaps between images are left as they are. No images are imputed. Gaps enter the interval-aware likelihood.

**Evaluation unit and metrics.**
- Leaves are scored per prediction origin. Inference resamples plots.
- Metrics:
  - Time-dependent discrimination: cumulative/dynamic AUC at k ∈ {3, 5, 7}.
  - Integrated Brier score with censoring weights.
  - Calibration of F(t_0, k).
  - PR-AUC of the binary readout, for continuity with v1.
- Generalisation protocols:
  - Plot-grouped cross-validation within years.
  - Leave-one-year-out (2023 → 2024 and 2024 → 2023). With only 2 years, this is reported as a two-season transfer test, not as general cross-year validity.

**Required baselines.**
- Calendar-day baseline hazard alone, which is the "historical event-rate" model.
- Calendar day plus treatment and genotype.

Every image, weather, deep or quantum component must show incremental value *over these baselines*.

## 6. What this formulation does not claim

- It does not detect infection, pre-symptomatic infection or pathogen presence.
- It does not forecast Septoria specifically. The only exception is the pycnidia sensitivity analysis, labelled as segmenter-derived.
- It does not forecast severity.
- It makes no field-deployment claim: one site, two seasons, a single weather station shared by all plots.

## 7. Decisions for the project owner

1. **Approve D (discrete-time hazard) as the primary formulation, with the binary k-day readout kept for v1 continuity.**
2. **Expand the cohort from 260 to all eligible at-risk leaves (461).**
   - The tabular, metadata and weather analyses can use all 461 immediately.
   - The image analyses need the RGB images and masks for the extra 201 leaves, downloaded from the same public ETH 739194 share and licence as the images already on disk. That is 2,018 observations. At the ~1.3 MB per image seen in the first download, this is about 2.6 GB including masks.


> **Correction appended 2026-12-12 (Stage A audit, `STAGE_A_EVIDENCE_AND_REPRODUCIBILITY_AUDIT.md` §A0).** The 34% pycnidia share is the share at the first lesion image of all 1,024 leaves that ever show a lesion. Most of those leaves were already lesioned at their first image, so that image is not an onset. For the onset images of the 461-leaf at-risk cohort that is actually modelled (456 events), the share with `n_pycn > 0` is **76.3%**. The target remains *first segmenter-detected lesion or damage* (pycnidia are also segmenter outputs). Arguments that rely on '34% of onsets' must use 76.3%. The original text above is unchanged.
