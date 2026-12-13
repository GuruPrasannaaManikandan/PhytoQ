# 14 — Survival Design and Expanded-Cohort Validation (decision report)

Date: 2026-12-12. Branch: `recovery/full-scientific-remediation`. Nothing is committed.

Labels used in this report:
- **[FACT]** verified from data or code.
- **[ASSUMPTION]** a statistical assumption.
- **[PROPOSAL]** proposed methodology.
- **[UNRESOLVED]** an open uncertainty.
- **[DECISION]** an implementation decision taken or requested.

**Code:**
- `src/recovery_v2/{cohort,survival,weather}.py`
- `scripts/recovery_v2/{run_stage3_labels,reconcile_images,run_survival_design_validation,run_stage4_leakage,run_stage4_forward_chaining}.py`

**Tests:** `tests/recovery_v2/` (5 tests) plus `tests/recovery/` (4): 9 passed.
- `test_survival.py` uses **synthetic** data generated inside the test, to check parameter recovery.

**Outputs:**
- `runs/recovery_v2/data_quality/`
- `runs/recovery_v2/survival_design/`
- `runs/recovery_v2/stage4/`

---

## Task 2 — Expanded cohort accounting

### 2.1 Leaf flow [FACT]

```
1,029 leaves (95 plots, 2023: 385, 2024: 644)       eth_739194_leaf_observations_normalized.csv
 ├─ 568 lesion-positive at first image   → not at risk for first onset (excluded from every onset analysis)
 └─ 461 lesion-free at first image (81 plots)        = at-risk cohort
     ├─ 456 later show a detected lesion (98.9%)
     └─   5 no detected lesion during follow-up (right-censored)
 The historical/v1 selection (sequence_metadata.csv: pool_status_reason / selection_status):
     ├─ 260 selected
     ├─ 140 excluded: "fewer_than_3_pre_lesion_observations"   (1 or 2 lesion-free images)
     └─  61 eligible but excluded: "not_selected_beyond_target_cap" (the 260 cap plus ranking)
```

- The 14-day weather requirement excluded no leaf: every leaf has 14-day weather.
- 4 of the 5 censored leaves are among the 260. The fifth (ESWW0090129_8) has a single image, so it contributes only its entry.

### 2.2 Observations and intervals [FACT]

| Item | Value |
|---|---|
| Prediction origins (lesion-free images) | 2,023: 1,628 from v1 leaves + 395 from the extra leaves |
| Origins per leaf, all 461 leaves | median 4 (IQR 2–6, range 1–15) |
| Origins per leaf, extra 201 leaves | 1 origin: 88 leaves; 2: 52; 3: 41; 4: 20 |
| Gap between consecutive images (all leaves) | median 1.0 d; 90th percentile 2.08 d; 99th 7.0 d; 11.1% > 2 d; minimum ≈ 1 min (repeat images) |
| Onset interval width (L→R) | median 1.0 d; 90th percentile 6.9 d; 26% > 1.5 d |
| Entry → first lesion image | median 7.05 d (IQR 3.9–9.9) |
| Leaves per plot (at-risk) | median 6 (range 1–13); 2023: 31 plots, 2024: 50 plots |
| Treatment (leaves / plots) | 0F0I 13 / 4; 0FI1 376 / 48; F0I 22 / 8; FI2 50 / 21 |
| Genotypes | 14, each with 1–10 plots and 3–350 samples |

### 2.3 Eligibility differs by analysis [FACT → DECISION]

| Analysis | Eligible leaves | Eligible origins | Reason |
|---|---|---|---|
| Survival (interval-censored, delayed entry) | 461 | — | Needs only (E, L, R]; works even with 1 origin |
| Binary k-day readout | 461 | 2,008 / 2,001 / 1,996 (H3 / H5 / H7) | 15 / 22 / 27 origins censored |
| Binary readout, "certain" subset | — | 1,636 / 1,761 / 1,836 | Excludes origins whose onset interval straddles t0+k |
| Single-image models (image at t0) | 461 | 2,023 | Every origin has an image and a mask (Task 3) |
| Image-history models (needs ≥h earlier lesion-free images) | **fewer** | | 88 extra leaves have no earlier image at their only origin, so history models cannot use them without padding. Eligibility must be reported per history length h. |
| Weather models | 461 | 2,023 | 14-day causal window available for all |
| Historical preprocessing (crop and resize) | 260 so far | 1,628 | The 395 new images are not yet run through `preprocess_images.py`. Pending, and it must write to a separate recovery_v2 location. |

---

## Task 3 — Image download reconciliation [FACT, PASSED]

**Source of the discrepancy.**
- The 2,018 / 2.6 GB estimate counted **every observation** of the 201 extra leaves, including post-onset images.
- Prediction origins are lesion-free images only, which for these leaves number 395.
- The download fetched only those 395 images, plus their 395 masks.

The 2.6 GB figure was therefore a scoping error in the estimate, not missing data.

| Check | Expected | Actual |
|---|---|---|
| Extra-leaf observations, any status | 2,018 | not needed (post-onset images are never inputs) |
| Extra-leaf lesion-free origins → RGB images | 395 | **395** |
| Masks | 395 | **395** |
| Every image has its mask | yes | **yes** |
| Extra leaves covered | 201 | **201** |
| Manifest files / download failures | 790 / 0 | 790 / 0 |
| SHA-256 re-verified against the manifest | 0 mismatches | **0** |
| Duplicate SHA-256 / duplicate sample_id / duplicate file_id | 0 | **0 / 0 / 0** |
| Zero-byte files / undecodable files (PIL verify) | 0 | **0 / 0** |
| Image and mask dimensions match | yes | yes (201 distinct per-leaf sizes, each image equal to its mask) |
| Size | — | images 0.685 GB, masks 0.004 GB |
| v1 260 leaves: images / masks for 1,628 origins | 1,628 / 1,628 | 1,628 / 1,628 |
| **Full cohort: origins with image and mask** | **2,023** | **2,023** |

The image ID ↔ leaf ID ↔ date mapping is recorded per origin in `runs/recovery_v2/data_quality/image_mask_reconciliation.csv`, with columns sample_id, leaf_UID, t0, file_id, paths and bytes.

**Image dataset status: COMPLETE for every prediction origin of the 461-leaf cohort.**

---

## Task 1 — Survival design validation

### 1.1 Design questions answered

1. **Event [FACT].**
   - The event is the first image with segmenter `n_lesion > 0`: generic "lesion or leaf damage", not pathogen-specific.
   - Only 34% of first-lesion images show pycnidia, and the median first detection is 1 lesion covering 0.17% PLACL.
   - It is a visible-damage event, not an infection event.
2. **Entry [FACT].**
   - A leaf enters at its first image.
   - 2023: 385 leaves started on doy 145. 2024: 644 leaves, most starting on doy 149.
   - Late entrants appear up to doy 171.
   - Entry is set by the imaging campaign, not by leaf emergence.
3. **Left truncation is required [FACT → ASSUMPTION].**
   - Only leaves lesion-free at entry are at risk, so the analysis conditions on T > E.
   - Ignoring this would bias the hazard downward early in the season.
   - Assumption: truncation is independent of the event process given covariates.
4. **Interval censoring [FACT].**
   - Onset lies in (L, R]: 26% of intervals are > 1.5 d, and the 90th percentile is 6.9 d.
   - Represented as S(L) − S(R) in the likelihood, never as an exact time.
5. **Right censoring [FACT].**
   - 5 leaves had no lesion by their last image (C). Their contribution is S(C)/S(E).
   - Too few to test non-informative censoring [ASSUMPTION: administrative end of campaign].
6. **Discrete-time hazard appropriate? [Evidence §1.3].**
   - *Only if* it is built on observation intervals with exposure. The v1-style "one daily logistic step, event dated at R" design is miscalibrated.
7. **Intervals, not exact days [DECISION].** Every proposed model operates on the observed (L, R] interval, or on image intervals with exposure gap. No model assumes the event happened on the day of R.
8. **Unequal schedules [FACT/DESIGN].**
   - Gaps range from minutes to 9.9 d.
   - Interval-censored likelihoods handle this natively.
   - The discrete design handles it through a log(gap) offset (cloglog), so a 3-day gap carries three days of exposure.
   - Sparse imaging inflates ambiguity, not bias, under the non-informative-schedule assumption [ASSUMPTION; **UNRESOLVED**, because schedules differ by year and may relate to plot logistics].
9. **Calendar date, treatment and genotype.**
   - Calendar day-of-year is the time scale, giving a shared baseline hazard: a smooth spline or a Weibull curve from doy 140.
   - Treatment and genotype enter as proportional-hazards covariates, with a ridge penalty for stability.
   - Year enters as a covariate within-period only. It cannot be used when predicting an unseen year.
10. **No future information at prediction [DECISION].**
    - The risk at origin t0 is F(t0,k) = 1 − S(t0+k|x)/S(t0|x). It uses only covariates fixed at sowing and the calendar date.
    - Time-varying inputs (image at t0, weather up to t0) are added only as values known at t0.
    - Variables computed from the whole sequence are banned: n_obs_total, n_pre_lesion_obs, days_until_seq_end, first_lesion_*. Stage 4 shows they leak (see Task 4).

### 1.2 Approaches compared [PROPOSAL, implemented for validation only]

All four share one evaluation: held-out per-leaf interval log-likelihood (a proper score), plus the derived k-day risk scored against the binary labels.

| Design | Construction | Main assumptions | Practical limitations |
|---|---|---|---|
| A0 naive discrete (v1-style) | One row per image interval; logistic; event dated at R; log(gap) as a free covariate | Event at the right endpoint; logit link has no exposure meaning | Misrepresents interval censoring; gap enters as a fitted predictor, not as exposure |
| A1 discrete hazard on intervals | One row per image interval; P(event) = 1 − exp(−gap·e^η(t_j)); cloglog with log(gap) offset | Hazard constant within each interval, evaluated at the interval start; grouped proportional hazards | Long gaps smear the hazard; the baseline is evaluated at the gap start |
| B1 interval-censored, spline baseline | Likelihood [S(L)−S(R)]/S(E); log h(t) = spline(t) + x'γ, integrated on a 0.05-day grid | Proportional hazards in x; smooth calendar baseline; non-informative inspection times and truncation | Baseline is calendar-specific, so it is not transferable across seasons (see 1.3) |
| B2 interval-censored, Weibull baseline | Same likelihood; H0 = ((t−140)/λ)^k | Monotone parametric hazard from doy 140; proportional hazards | Shape forced to be monotone; the origin at doy 140 is a modelling choice |

A Turnbull NPMLE and the Cox model were not used:
- **Turnbull** is a non-parametric descriptor without covariates.
- **Cox** requires exact or right-censored times. Applying it to imputed R values reproduces the A0 problem.
- **Random survival forests** were not tested: with n=461 and 1–3 fixed covariates they offer no expected gain.

### 1.3 Results (`runs/recovery_v2/survival_design/`)

**Held-out mean log-likelihood per leaf (higher is better), covariates = calendar + design:**

| Protocol | A0 naive | A1 interval cll | B1 ic-spline | B2 ic-Weibull |
|---|---|---|---|---|
| Plot-grouped CV (5-fold, 461 leaves) | −2.588 | −2.387 | **−2.348** | −2.372 |
| Train 2023 → test 2024 (286 leaves) | −2.674 | −2.515 | **−2.485** | −2.518 |
| Train 2024 → test 2023 (175 leaves) | **−2.922** | −2.956 | −3.445 | −3.577 |

**Calibration gap of the k-day risk (mean predicted − observed rate, all origins):**

| Protocol | Horizon | A0 | A1 | B1 | B2 |
|---|---|---|---|---|---|
| Grouped CV | H3 / H5 / H7 | +0.16 / +0.13 / +0.11 | +0.09 / +0.07 / +0.07 | **+0.04 / +0.02 / +0.03** | +0.04 / +0.02 / +0.03 |
| 2023→2024 | H3 / H5 / H7 | +0.22 / +0.22 / +0.21 | +0.17 / +0.19 / +0.19 | +0.16 / +0.18 / +0.19 | +0.17 / +0.18 / +0.19 |
| 2024→2023 | H3 / H5 / H7 | −0.04 / −0.13 / −0.14 | −0.07 / −0.16 / −0.18 | −0.17 / −0.30 / −0.32 | −0.18 / −0.31 / −0.33 |

**Discrimination of the derived binary readout (PR-AUC, grouped CV, calendar + design), H3 / H5 / H7:**

| Model | All origins | Certain subset |
|---|---|---|
| A0 | 0.538 / 0.750 / 0.860 | 0.664 / 0.839 / 0.915 |
| A1 | 0.566 / 0.780 / 0.885 | 0.700 / 0.866 / 0.934 |
| B1 | 0.566 / 0.785 / 0.892 | 0.705 / 0.870 / 0.940 |
| B2 | 0.555 / 0.769 / 0.880 | 0.685 / 0.856 / 0.933 |

Brier scores in grouped CV are lowest for B1 (0.216 / 0.182 / 0.136).

**Interpretation:**
- **[FACT] Within period, the interval-aware designs (A1, B1, B2) beat the v1-style A0** on every proper score, on calibration and on discrimination. A0 overestimates the k-day risk by 11–16 points.
- **B1 is best within period.** A1 is close to B1, differing by about 0.04 log-lik per leaf.
- **[FACT] No design transfers across years.**
  - Trained on 2023, every design overpredicts 2024 by 16–22 points.
  - Trained on 2024, every design underpredicts 2023, by up to 33 points for B1 and B2.
  - The calendar baseline is season-specific: onset was earlier in calendar terms in 2023 (median doy 151 vs 159).
- **The flexible designs transfer worst.** B1 and B2 fit the training season's calendar shape most closely. Under 2024→2023, A0 "wins" only because its inflated predictions happen to offset the shift.
- **[FACT] Treatment effects are unstable across years.** F0I vs 0F0I has a log-hazard ratio of about −0.95 when trained on 2023 and about +0.03 when trained on 2024. The design covariates do not represent a stable biological effect in this data.
- **[FACT] Interval ambiguity limits discrimination.** On the certain subset, PR-AUC rises by +0.13 to +0.14 at H3 for every design.

### 1.4 Survival design decision [DECISION, proposed for approval]

1. **Primary model: B1**, interval-censored with delayed entry and a smooth calendar baseline.
   - Proportional-hazards covariates, ridge-penalised.
   - Time-varying image and weather terms are added as values known at the start of each grid step, piecewise constant between images.
2. **Robustness model: A1**, the discrete hazard on observation intervals with an exposure offset. It is simpler, almost as good, and easier to extend with per-image covariates.
3. **A0 is retired.** It is kept only as the historical comparator, because it is miscalibrated.
4. **Cross-season use is declared unsupported for absolute risk.**
   - With 2 seasons, the calendar baseline cannot be estimated for an unseen season.
   - Cross-year results are reported as a *two-season transfer stress test*.
   - Ranking metrics (C/D-AUC) are reported separately from calibration.
   - Season-alignment ideas, e.g. a time scale anchored on heading date (`hd_iso` exists), are a **[PROPOSAL, not yet tested]**. They must be pre-specified before testing, not tuned on 2023/2024 results.

[UNRESOLVED]
- Whether imaging schedules are informative.
- The validity of segmenter onset (no independent ground truth).
- Proportional hazards for the design covariates, given that the effects flip across years.

---

## Task 4 — Stage 4 verification and leakage results

### 4.1 Run verification [FACT]

- **Process:** `scripts/recovery_v2/run_stage4_leakage.py` finished with exit code 0. The log ends with "ok" after all 6 horizon×subset blocks, with no errors (only sklearn warnings).
- **Outputs (all written, non-empty):**
  - `recovery_v2_stage4_grouped_cv_folds.csv`: 25 folds for each of 6 horizon×subset blocks.
  - `..._grouped_cv_summary.csv`: 78 rows.
  - `..._loyo_results.csv`: 144 rows.
  - `..._loyo_paired_vs_DT.csv`: 132 rows.
  - `stage4_meta.json`.
- **Seeds:** grouped CV uses StratifiedGroupKFold(5, shuffle) with seeds 20261211–20261215. The bootstrap uses seed 20261211 with B=2000. Forward chaining uses GroupShuffleSplit with seed 20261211.
- **Sample counts:** 2,023 origins; 76 weather features. LOYO test n is 998 / 996 / 994 for 2023→2024 and 1,010 / 1,005 / 1,002 for 2024→2023 (all origins); the certain subset has 785–932.
- **Splits:**
  - Grouped CV is plot-disjoint, which is enforced by the group k-fold.
  - LOYO is year-disjoint, which also makes it plot-disjoint, since plots are year-specific.
  - Forward chaining is plot-disjoint *and* uses only training labels observable before the cutoff (t0+k ≤ cutoff).
- **Feature sets (verified in the code):**
  - B0 base rate.
  - D date (spline of doy + hour).
  - DY = D + year.
  - Dflex: a dummy per year×day.
  - T: treatment + genotype.
  - DT = date + year + T (the reference).
  - DT + origin index (`obs_index_in_seq` equivalent).
  - DT + days since entry.
  - Two deliberate leak probes: DT + n_obs_total and DT + n_pre_lesion_obs. These are identical by construction in this cohort, because every origin is a pre-lesion image.
  - W: 76 weather summaries.
  - WD = W + date.
  - DTW = DT + W.

### 4.2 Leakage findings

| Feature | Available at t0? | Encodes the target? | Evidence (Δ PR-AUC vs DT) | Verdict |
|---|---|---|---|---|
| n_obs_total / n_pre_lesion_obs | **No** (counts future images up to onset) | **Yes** (fewer pre-lesion images ⇒ earlier onset) | Grouped CV +0.181 / +0.101 / +0.052, positive in 96–100% of folds; 2024→2023 +0.13 / +0.16 / +0.10 (Holm p<0.001) | **Leak. Banned.** |
| origin index (`obs_index_in_seq`) | Yes (images taken so far) | Indirectly: a proxy for time since entry | CV +0.002 to +0.006; LOYO −0.006 to +0.026 | Not a future leak. Redundant with date; excluded for simplicity. |
| days since entry | Yes, if the tagging date is known | Proxy for the entry cohort and campaign protocol | CV +0.014; 2023→2024 +0.07 (Holm p<0.001); forward chaining mixed | Legitimate, but it encodes the study protocol (delayed entry). Handled inside the survival model through E, not as a free feature. |
| Date (doy) | Yes | Proxy for the seasonal hazard | Date alone loses to the base rate in 2023→2024 at H5/H7 (−0.23 / −0.18) | Season-specific. Must not be over-interpreted across years. |
| Weather (76 summaries) | Yes (causal 14-day window) | Within a year, a deterministic function of time: all plots share one record, and there are only **181 unique weather vectors** among 2,023 origins | Within year: W alone 0.644 / 0.852 / 0.934 ≈ Dflex 0.660 / 0.852 / 0.936. Across years, H3 is significantly worse than DT in both directions (−0.14 / −0.15). H5/H7 is better in 2023→2024 (+0.09 to +0.18) but null in 2024→2023. | Within a season, weather carries no information beyond a flexible date. Across seasons the effect is unstable and direction-dependent. Not a demonstrated transferable predictor. |
| Treatment and genotype | Yes (fixed at sowing) | Design effects | T alone beats the base rate; effect signs flip across years (§1.3) | Kept as design covariates; not interpreted causally. |

### 4.3 Realistic deployment test: within-season forward chaining [FACT]

**Setup.** Train on plots seen before the cutoff day, with outcomes already observed. Predict later origins in *other* plots. Cutoffs doy 154 / 157 / 160, both years.

**Results:**
- **No model reliably beats the base rate.**
  - Example, 2023 cutoff 157, H3: base 0.480; DT 0.426; DTW 0.383; W 0.486; DT + days since entry 0.493.
  - Gains appear only at the latest cutoff (doy 160), for DT + days since entry and the origin index (2023 H3 0.73 vs base 0.55). The test sets there are small: 33 origins in 2023.
  - One combination (2024, cutoff 154, H7) had no training labels and was skipped and recorded.
- **Test sets are small:** 33–60 origins in 2023, 106–328 in 2024. CIs are wide (see the CSV).

**Conclusion:** a deployment-like protocol does not show a robust forecasting benefit from date, design or weather over the base rate.

### 4.4 Validation status of these results

- Grouped CV and LOYO on one site and two seasons are **internal validation**.
- No external site exists in the current data.
- No result here is described as external validation.

---

## Task 5 — Summary of decisions

| # | Decision | Status |
|---|---|---|
| D1 | Primary cohort = 461 at-risk leaves; image set complete (2,023/2,023) | Done |
| D2 | Primary survival model = B1 (interval-censored, delayed entry, calendar spline, PH covariates); robustness model = A1; A0 retired | **Approved 2026-12-12** |
| D3 | Banned features: n_obs_total, n_pre_lesion_obs, days_until_seq_end, any first_lesion field; obs_index_in_seq dropped as redundant | Done (verified leak) |
| D4 | Weather: excluded from the primary model; kept as an exploratory ablation, reported with the 181-unique-vector pseudo-replication caveat | **Approved 2026-12-12** |
| D5 | Cross-year results reported as a two-season transfer stress test; absolute risk declared non-transferable; heading-date-anchored time scale only if pre-registered | **Approved 2026-12-12** |
| D6 | Every binary metric also reported on the certain-interval subset | Done in code |
| D7 | Image-history models must report eligibility per history length (88 extra leaves have no history) | Recorded |
| D8 | Preprocess the 395 new images with the historical crop and resize, writing to a recovery_v2 path | Pending; needed before any image experiment |

**Not started, as instructed:** the full survival-model implementation with image and weather covariates.


> **Correction appended 2026-12-12 (Stage A audit, `STAGE_A_EVIDENCE_AND_REPRODUCIBILITY_AUDIT.md` §A0).** The 34% pycnidia share is the share at the first lesion image of all 1,024 leaves that ever show a lesion. Most of those leaves were already lesioned at their first image, so that image is not an onset. For the onset images of the 461-leaf at-risk cohort that is actually modelled (456 events), the share with `n_pycn > 0` is **76.3%**. The target remains *first segmenter-detected lesion or damage* (pycnidia are also segmenter outputs). Arguments that rely on '34% of onsets' must use 76.3%. The original text above is unchanged.
