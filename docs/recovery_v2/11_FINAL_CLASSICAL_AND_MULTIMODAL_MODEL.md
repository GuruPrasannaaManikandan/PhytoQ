# 11 — Final Classical and Multimodal Model (Stage C)

Status: **Part A approved by the user without amendment on 2026-12-12 ("Approve as drafted"); both optional add-ons (A9 items 3 and 4) are off.** Part A was frozen at approval, before any Stage C fit.
Parts B (deviations and run log) and C (results, architecture diagrams, mathematical description of the selected model) are written after the run.

> **Decision record (2026-12-13):** the user approved the completed Stage C report ("Approve Stage C"). Final classical model: **R = calendar + hand-crafted RGB, B1_tv** (doc 05 §6 decision confirmed by the mechanical rule). DR is reported alongside; segmenter sets are sensitivity analyses; the heading-anchored analysis is oracle-only (D-C6). Unresolved items C.10 pass to Stage D.

Scope: wheat only, software only. The target is the **first visible lesion detected by the segmenter**: not infection, not pathogen-specific disease. Quantum Model V1, the Stage 7 outputs and every earlier result stay untouched. Stage C writes only new files.

---

## Part A — Pre-registration

### A0. What already exists, and what Stage C adds

Most of the brief's C1–C4 was already examined in Stages 4a–8 (docs 04, 05, 07, 14) under a coupled penalty or a fixed λ = 1. Stage C does **not** repeat those analyses. It consolidates them and closes the gaps below, which the earlier stages left open or which Stage B exposed.

| Brief item | Already established (doc) | Gap Stage C closes |
|---|---|---|
| C1 specification | Event, risk set, delayed entry, interval and right censoring, folds (14, 01, 02) | One consolidated, code-referenced specification check (A1.1). **The single shared ridge λ** (07 §B6; doc 09 §C.4) confounds every LOYO comparison and caps calendar-only fits at the grid's lower bound (07 §B1). |
| C1 alternative formulations | B1_tv vs A1_tv and two other designs (14 §1.3) | B1 vs A1 re-compared under the decoupled penalty |
| C1 calendar representation | Day-of-year spline only. A heading-date time scale was approved only "if pre-registered" (14, decision D5). | Heading-anchored time scale, pre-registered here (A3) |
| C2 ablations | cal, D, R, E, DR, DE, DP, DQ, DS, DRS, X, weather, mostly at λ = 1, some nested-tuned (05, 07) | One run of the full list under identical tuning and statistics: X, P, RP, RX, DXR and the full set had never been tuned |
| C2 row 10 (quantum) | Stage B, 1,014 tasks, accepted decision (doc 10) | **Not refitted.** Cited from Stage B (A2.3) |
| C3 image contribution | Calendar/season prediction, partial correlations, group ablations, PLACL and segmenter analyses (05 §3–4) | Phenology (days from heading) and a follow-up-time proxy for leaf ageing; group ablations re-tuned. No texture descriptor exists yet (A4.4). |
| C4 horizons | H3/H5/H7; "certain" subset (02, 05) | The pooled binary metrics so far score **ambiguous labels as negatives** (the v1 convention). Stage C replaces that with a justified method (A5). |
| Statistics | Grouped CV: fold-wise only (05). Stage B: plot-cluster bootstrap on repeat-averaged leaf values. | Stage B method adopted, with the bootstrap resolution fixed in advance (avoids Stage B defect D3) |

### A1. Baseline finalisation (C1)

#### A1.1 Specification check (read-only; no fitting)

A table that cites the code line implementing each item and a check that verifies it on the cohort file:
- event definition (first image with a segmenter-counted lesion);
- risk set (images up to and including the first lesion image);
- time origin (calendar day-of-year; entry at the leaf's first image);
- delayed entry;
- interval censoring of onset in (L, R];
- right censoring (36 origins from 5 leaves with no event; leaf `ESWW0090129_8`, which has a single image, contributes no interval);
- treatment and genotype coding;
- calendar spline;
- plot grouping;
- the fold map, verified against `reference_grouped_cv_fold_map.csv` by SHA-256;
- horizon labels.

Any mismatch is reported and **stops Stage C** for a decision. It is not silently fixed.

#### A1.2 Decoupled penalty (the main methodological change)

The current model `TVModel` (`src/recovery_v2/survival.py`) minimises

  NLL(b, g, d) + λ · ( ‖g‖² + ‖d‖² + ‖Δ²b‖² )

where g holds the design coefficients, d the standardised covariate coefficients, and b the calendar log-hazard spline. Stage C fits

  NLL(b, g, d) + λ_cov · ( ‖g‖² + ‖d‖² ) + λ_spl · ‖Δ²b‖²

- **Grids, fixed now and not extended after seeing results:** λ_cov ∈ {0.1, 0.3, 1, 3, 10, 30, 100, 300, 1000} and λ_spl ∈ {0.01, 0.1, 1, 10, 100, 1000}, giving 54 pairs. The diagonal pairs (0.1, 1, 10, 100) reproduce the coupled model, so the coupled model is nested.
- **Selection:** identical to Stage 8 and Stage B.
  - Inner `GroupKFold(5)` on plots of the outer-training leaves, plots permuted with `rng(20261211 + 1000)`.
  - Criterion: mean inner held-out interval log-likelihood per leaf.
  - Ties within 1e-9 go to the larger λ_cov, then the larger λ_spl.
  - Refit on all outer-training leaves.
  - ResNet PCA is refitted inside every inner and outer training set.
  - **Nothing is selected on outer test data.**
- **Boundary selections** are counted and reported as a limitation, with **no post-hoc grid extension** (lesson from Stage B deviation D1).
- **Pre-run reproduction gate:** with λ_cov = λ_spl = 1 the new code must reproduce the Stage 6 λ = 1 DR fit on one grouped-CV fold and one LOYO fold to within 1e-5 per-leaf log-likelihood. If it does not, nothing is launched.
- **Implementation:** a new module, `src/recovery_v2/survival_c.py` (a subclass of `TVModel`). `survival.py` is not modified.

#### A1.3 Formulations

B1_tv (exact integral of a smooth calendar hazard) is primary. A1_tv (hazard constant within each interval) is fitted on every covariate set as the robustness formulation. B1 vs A1 is compared on the same intervals (they share the interval likelihood, so held-out log-likelihoods are comparable).

### A2. Modality ablations (C2)

#### A2.1 Covariate sets

Every set includes the calendar baseline.

| # (brief) | Code | Contents | Note |
|---|---|---|---|
| 1 | cal | calendar only | |
| 2 | X | + year, block, leaf tag number | "experimental design" in the layout sense. `leaf_nr` is a tag number 1–10 within a plot, **not leaf position or age**. |
| 3 | D | + year, treatment, genotype | as in docs 05/07 |
| 4 | RP | + 29 hand-crafted RGB features + PLACL | segmenter-derived (partly circular, doc 05 §4.4) |
| 5 | P | + PLACL at t0 | segmenter-derived |
| 6 | R | + 29 hand-crafted RGB features (these exclude PLACL) | the approved primary image model (doc 05 §6) |
| 7 | E | + ResNet-18, 16 PCs | |
| 8 | RX | R + X | |
| 9 | DXR | R + D + X | |
| — | DR | R + D | frozen classical reference (continuity with docs 07 and 09) |
| — | DRP | DR + PLACL | segmenter sensitivity |
| 11 | DXRE | D + X + R + E | "full" non-circular multimodal set |
| 11s | DXREP | DXRE + PLACL | full set with the segmenter covariate (sensitivity) |

13 sets × {B1_tv, A1_tv} × 27 outer fits (25 grouped CV + 2 LOYO) = **702 tasks**.

#### A2.2 Weather

Weather stays exploratory (doc 14 decision D4; doc 05 §6) and is **not refitted**. The Stage 8 tuned weather results stand.

#### A2.3 Quantum component (row 10)

Not refitted. Reported from Stage B (doc 09 §C.3–C.6, doc 10): the classical linear head inside the same survival model equals the Stage 8 DR reference, and no circuit improves on it within season. Refitting a circuit under the decoupled penalty would be a new quantum family. It is listed as an open decision (A9 item 4), off by default.

### A3. Calendar representation: heading-anchored time scale (C1, C3)

- **Data:** plot heading dates exist in `data/processed/metadata/eth_739194_plots_normalized.csv` (`hd_iso`, from ETH 739194 `heading_date.csv`).
  - Coverage: 2023 has 31/31 plots (175/175 leaves); 2024 has 38/50 plots (204/286 leaves).
  - Mean heading is doy 149.0 in 2023 and 156.7 in 2024. The 2024 − 2023 difference (7.7 days) is similar to the difference in median onset day (doy 151 vs 159).
- **Model:** B1_tv with time s = doy − heading_doy(plot) in place of doy. The spline, knots and penalty are unchanged. A fixed shift is chosen from the observed range of s alone (not from outcomes), to place s inside the existing spline grid.
- **Primary analysis:** complete-case. 379 leaves on 69 plots; the frozen fold map is restricted to those leaves, so plots keep their folds. Sets cal, D, R and DR, each under both time scales. Decoupled tuning as in A1.2. 4 × 2 × 27 = **216 tasks**.
- **Sensitivity:** the full cohort, with the 12 missing 2024 plots given the mean 2024 heading of their genotype. Every missing genotype except OCTET (5 leaves) has a 2024 heading elsewhere; OCTET gets the 2024 cohort mean. Sets cal and DR, both time scales, 2 × 2 × 27 = **108 tasks**.
- **Question answered:** does anchoring on crop phenology rather than the calendar explain part of the season shift? The main readout is the LOYO directions, which are a two-season stress test only (doc 14 decision D5).

### A4. Image contribution (C3)

#### A4.1 Feature groups

Groups are defined from the existing feature names, before any analysis:

| Group | Features |
|---|---|
| Yellowing | `yellow_mean`, `yellow_p90` |
| Greenness | `exg_mean`, `exg_p10`, `vari_mean`, `ngrdi_mean` |
| Colour distribution | `r_mean`, `g_mean`, `b_mean` |
| Heterogeneity | `r_std`, `g_std`, `b_std`, `exg_std` |
| Geometry / segmentation-quality proxy | `fg_canvas_frac` |
| Change since the previous image | the 14 `rgbd_*` deltas + `has_hist` |
| PLACL | PLACL at t0 |
| Other segmenter outputs | `la_damaged_f`, pycnidia present, log insect area, log leaf area |
| ResNet-18 | 16 PCs |

- **Survival ablation:** D + group vs D, B1_tv, decoupled tuning. 9 groups × 27 = **243 tasks**.

#### A4.2 Diagnostics (no survival fitting)

For each group, using plot-grouped 5-fold CV ridge models or partial Spearman ρ with a plot bootstrap:

| Candidate explanation | Measured by |
|---|---|
| Calendar progression | R² for within-year day-of-year; AUC for year |
| Phenological progression | R² for days from heading (complete-case) |
| Leaf ageing | R² for days since the leaf's first image. A follow-up-time proxy only: leaf emergence dates do not exist, so ageing **cannot be separated** from time in study. This is stated, not resolved. |
| General stress / treatment | association with treatment (fungicide / inoculation) at fixed calendar |
| Segmentation artefact | correlation with `fg_canvas_frac`, leaf area and year (the 2024 blue background plate, doc 05 §3.1) |
| Information about future onset | partial ρ with log time to onset after year × calendar spline + heading + treatment + genotype, and the within-day matched AUC (A5.3) |

#### A4.3 Interpretation rule (fixed now)

A group is described as "*consistent with* X" only when its measure for X has a CI excluding zero **and** is the largest of the candidate measures for that group. Otherwise it is "not attributable". No biological mechanism is asserted from these associations.

#### A4.4 Texture

The current features contain no texture descriptor; within-leaf standard deviations measure heterogeneity, not texture. Computing texture descriptors would be new feature engineering. **Off by default** (A9 item 3).

### A5. Horizons and interval uncertainty (C4)

- **A5.1 Primary metric: held-out interval log-likelihood per leaf.** It uses the interval (L, R] directly and needs no k-day label.
- **A5.2 Binary readouts at H3, H5 and H7.** Each is the model's k-day risk from the origin, with covariates held at t0. Labels are scored as follows; no uncertain label is forced to positive or negative:
  - **Primary: the "certain" subset**, with labels certain_pos or certain_neg. Ambiguous origins (L < t0 + k < R) and censored origins without a determinable label are excluded. Their counts are reported next to every metric (H3: 372 ambiguous; H5: 240; H7: 160).
  - **Bounds:** the same metric with every ambiguous label set to 0 and then to 1. The pooled "all" metric in docs 05/07, which scored ambiguous labels as 0, is the lower-bound variant. It is reported as such, not as the primary.
- **A5.3 Metrics:**
  - PR-AUC and ROC-AUC, averaged over the folds of grouped-CV repeat r0 and over each LOYO test;
  - within-day stratified AUC (strata of at least 15 origins with both outcomes);
  - Brier skill score;
  - calibration intercept and slope;
  - expected calibration error with 10 equal-count bins;
  - net benefit at thresholds 0.2–0.6;
  - the PLACL = 0 subset.
- **Reporting:** within season, 2023→2024 and 2024→2023 always separately.

### A6. Statistics

- **Primary protocol:** grouped CV (within season, internal validation). LOYO in both directions is a cross-season stress test, not external validation (doc 14 decision D5).
- **Unit:** the per-leaf held-out log-likelihood (grouped CV: averaged over the 5 repeats). Plot-cluster bootstrap, **B = 20,000**, seed 20261211, percentile 95% and 90% CIs, two-sided bootstrap p. Stage D re-examines whether the plot is the right bootstrap unit.

**Primary family, grouped CV, B1_tv** (one Holm family of 13 tests; minimum attainable Holm p = 13/20,000 ≈ 0.0007):

| # | Contrast | Question |
|---|---|---|
| 1 | D − cal | Do treatment and genotype add? |
| 2 | X − cal | Does layout design add? |
| 3 | R − cal | Do images add over calendar? |
| 4 | DR − D | Do images add over design? |
| 5 | E − R | ResNet vs hand-crafted RGB |
| 6 | P − cal | PLACL over calendar (segmenter) |
| 7 | RP − P | RGB beyond PLACL |
| 8 | DXR − DR | Layout design beyond DR |
| 9 | DXRE − DXR | ResNet beyond the rest |
| 10 | DR decoupled − DR coupled-tuned (Stage 8) | Does decoupling matter? |
| 11 | cal decoupled − cal coupled-tuned (Stage 8) | Same, calendar only |
| 12 | DR: B1 − A1 | Formulation |
| 13 | cal: B1 − A1 | Formulation |

- **Equivalence margin:** ±0.03 nats/leaf (90% CI), with ±0.05 as a sensitivity (the same margins as Stage B).
- **Secondary families** (Holm within each family; labelled exploratory):
  - **S1:** the 13 contrasts in each LOYO direction (one family per direction).
  - **S2:** the 13 contrasts under A1_tv.
  - **S3:** the 9 group ablations (A4.1), within season and in each LOYO direction.
  - **S4:** heading-anchored vs calendar time, for each of the 4 sets in each protocol.
  - **S5:** binary-metric differences (A5) for contrasts 3, 4, 5 and 7, plot bootstrap with B = 2,000. These are CIs only, with no Holm-based claims.
- **Counts reported with every primary result:** leaves, events, non-events, intervals, plots and folds.

### A7. Final model selection (C5)

The rule is fixed now and applied mechanically. Candidates are the non-circular sets: cal, X, D, R, E, RX, DR, DXR, DXRE. Segmenter sets (P, RP, DRP, DXREP) and weather are reported, never selected.

1. Let M* be the candidate with the highest grouped-CV mean per-leaf log-likelihood (B1_tv, decoupled).
2. **Select the candidate with the fewest covariates** whose difference from M* has a 90% CI inside ±0.03. Ties are broken by fewer modalities, then by the higher log-likelihood.
3. **Report for the selected model:**
   - what each modality adds and fails to add;
   - stability (share of the 25 folds in which it beats the next-simpler model);
   - generalisation (both LOYO directions);
   - calibration (A5.3);
   - practical value (net benefit; within-day AUC).
4. If the selected model differs from the approved doc 05 §6 decision (R primary, DR alongside), the change is **proposed for approval**, not adopted.

### A8. Execution, integrity and compute

- **Total:** 702 (A2) + 243 (A4) + 216 + 108 (A3) = **1,269 tasks**. There are about 271 fits per task (54 pairs × 5 inner folds + 1 refit), roughly 344,000 small fits.
- **Runtime estimate:**
  - Stage 8 averaged 0.62 s per fit, on 20 of 22 logical CPUs.
  - Estimate: about 3 hours on 20 workers (A2 ≈ 1.6 h, A4 ≈ 0.6 h, A3 ≈ 0.7 h).
  - Peak memory is similar to Stage B, within the 6.3 GB currently free.
  - No GPU is assumed.
  - Disk: about 1 GB of task pickles.
- **Order:**
  1. A1.1 specification check;
  2. the reproduction gate (A1.2);
  3. a smoke test of 2 tasks, kept apart and not used;
  4. the full run as one background job, which writes one pickle per task and resumes by skipping completed tasks;
  5. verification;
  6. analysis.
  No competing expensive runs.
- **Verification gate before any interpretation** (as for Stage B, doc 15 §C5):
  - exact task count; no missing, duplicate, failed or non-finite results;
  - every λ pair evaluated and the argmax selected;
  - all 460 leaves covered per grouped-CV repeat;
  - reconciliation of the assembled tables against the task files;
  - independent recomputation of every primary contrast from the task files.
- **Recorded:** failures, interruptions and resumptions; code SHA-256 at launch; seeds; per-task selected λ pairs; runtime.
- **Outputs:**
  - `runs/recovery_v2/stageC/` only;
  - scripts `run_stageC_spec_check.py`, `run_stageC_models.py`, `run_stageC_analysis.py`, `run_stageC_image_diagnostics.py` and `verify_stageC.py`;
  - tests in `tests/recovery_v2/test_survival_c.py`.
- **Deviations** go to Part B before interpretation.

### A9. Decisions needed before launch

1. Approve Part A as written: the decoupled penalty and grids, covariate sets, heading-anchored analysis, statistics and selection rule.
2. Approve the compute: about 3 hours on 20 workers, 1,269 tasks.
3. **Texture descriptors (A4.4):** add GLCM and LBP descriptors computed on the existing preprocessed leaf images, defined before analysis, as a diagnostic-only group (not a selection candidate)? Default: **no**.
4. **Quantum under the decoupled penalty (A2.3):** refit Stage B circuits q1 and q_frozen under the decoupled penalty? Default: **no**. The Stage B decision is accepted, and this would be a new quantum family.

Until these are answered, nothing in Stage C is run.

---

## Part B — Deviations, execution record and verification (written after the run, before interpretation)

### B.1 Execution record

| Step | Result |
|---|---|
| A1.1 specification check | **16/16 passed** (`runs/recovery_v2/stageC/spec_check.json`). Cohort = frozen reference; a rebuild from raw observations reproduces every label and interval; all interval endpoints lie inside the spline grid (doy 145.7–177.5 within 140–190); fold map regenerated = frozen map (SHA-256 `c8d426a5…`). |
| A1.2 reproduction gate | **Passed**: TVModelC(1, 1) vs Stage 8 λ = 1 and Stage 6b DR fits, max per-leaf difference 3e-9 (`gate.json`) |
| Unit tests | `tests/recovery_v2`: **42 pass** (8 new in `test_survival_c.py`) |
| Smoke test | 2 tasks in `stageC/smoke/`, kept apart, not used |
| Full run | Launched 2026-12-12 21:30; **1,269/1,269 tasks**, 134.8 min wall time on 20 workers (44.6 task-hours), exit 0; no task failed, was interrupted, retried or resumed. Code SHA-256 at launch: runner `e8ecb63b…`, `survival_c.py` `5e161297…`, `survival.py` `b0c7c9b9…` (unchanged). Heading shift = 155. |
| Resources | 22 logical CPUs, 15.6 GB RAM. 20 workers used about 8.4 GB. Free memory bottomed out at 0.6 GB; swap peaked at 0.86 GB; CPU about 90%. No thrashing-related failure. Worker count was never changed. |
| Shutdown warning | joblib `resource_tracker` could not delete one temporary memmap file (`PermissionError 13`) after all results were assembled. Cleanup only; no effect on outputs. |
| Monitoring note | One watcher report showed "workers = 0". This was my watcher's fault: Windows paged worker memory down to about 140 MB, below its 200 MB cutoff. The workers were alive; the cutoff was corrected. |

### B.2 Verification gate (before any result was opened): passed

- **Task phase** (`verification/verify_tasks.json`, `task_check.csv`, `coverage_check.csv`):
  - 1,269 expected, 1,269 present; 0 missing, 0 unexpected, 0 partial.
  - Every task: 54 finite inner scores; the selected pair equals the argmax under the tie rule; finite per-leaf log-likelihoods; all scored leaves inside the test set; one prediction per test origin, finite, in [0, 1] and non-decreasing H3 ≤ H5 ≤ H7.
  - Grouped-CV coverage: 235 of 235 (family × model × set × time scale × repeat) cells cover every expected leaf exactly once: 460 for the full cohort, 378 for complete-case heading.
  - Reconciliation: fits 1,269 rows; per-leaf log-likelihoods 125,784 = 125,784; predictions 555,174; no duplicates; per-task means equal.
- **Analysis phase** (`verification/verify_analysis.json`, `independent_recompute.csv`): all 117 log-likelihood contrasts recomputed from the task pickles by separate code. Maximum deviation: Δ 2e-16, CI 4e-16, p 0, Holm p 6e-17; identical leaf counts.
- **Internal reproducibility:** the `hd_imp` calendar-time fits repeat the `main` B1 cal and DR specifications. Their per-leaf log-likelihoods are identical (max difference 0.0).

### B.3 Deviations

| ID | Deviation | Effect |
|---|---|---|
| D-C1 | **Operational details of the A4.2 diagnostics, fixed in the script before it was run:** a common association scale (Spearman ρ between out-of-fold prediction and target; Somers' D = 2·AUC − 1 for categorical targets); treatment as a 4-level macro one-vs-rest; the "artefact" measure excludes a feature's correlation with itself. | Part A did not specify these. They are documented in the script header. |
| D-C2 | **Defect in my first diagnostics run, corrected.** Out-of-fold predictions were pooled across the 5 plot folds. The folds have very different year and treatment mixes (2024 share 23–78%), so the per-fold intercepts aligned against the outcome. This gave spurious *negative* pooled associations (e.g. PLACL → year D = −0.38, while the within-fold AUCs were 0.46–0.61). Corrected to within-fold measures averaged over folds. The A4.3 "largest measure" is read on the **signed** scale (a negative out-of-fold association is prediction failure, not association). | The defective outputs are kept, renamed `stageC_image_*_POOLED_DEFECTIVE.*`. Only diagnostics changed; no survival result is affected. |
| D-C3 | Diagnostics script bug: subset rows were indexed by position. It crashed before writing anything; fixed. | None |
| D-C4 | Secondary family S2 (A1_tv) has **11** contrasts, not 13. Contrasts 12–13 are B1 − A1 and have no A1-only analogue. | Wording in A6 only |
| D-C5 | Added `stageC_eligible_counts.csv` (leaves, events, censored leaves, plots, folds, certain and ambiguous origins per horizon) for every family × model × set × time scale × protocol, at the user's request during the run. | Reporting only |
| D-C6 | **Leakage limitation of the heading-anchored time scale, identified after the run and before interpretation.** A plot's heading date becomes known only once heading has occurred. In the complete-case cohort, **688 of 1,704 origins (40.4%; 36% in 2023, 46% in 2024) were imaged before their plot headed**, and 217 of 379 leaves entered before heading. For those origins the heading-anchored model uses future information. | The A3 results are an **oracle phenology-alignment analysis**, not a deployable predictor. They are excluded from the A7 selection (as planned: heading sets were never candidates). Stage D (leakage audit D2) must classify heading date as "future information" for pre-heading origins. |

---

## Part C — Results (verified)

Unit throughout: held-out interval log-likelihood per leaf (nats; higher is better). Grouped CV values are averaged over 5 repeats per leaf. CIs come from a plot-cluster bootstrap with B = 20,000. Holm correction is within the pre-registered family. Grouped CV is internal validation; LOYO is a two-season stress test and **not** external validation.

### C.1 Primary family (13 tests, grouped CV, B1_tv; 460 leaves, 456 events, 4 censored, 81 plots, 25 outer folds)

| # | Contrast | Δ | 95% CI | Holm p | Equivalent ±0.03 |
|---|---|---|---|---|---|
| 1 | D − cal (treatment + genotype) | +0.035 | [−0.016, 0.076] | 1.0 | no (inconclusive) |
| 2 | X − cal (layout design) | +0.003 | [−0.020, 0.020] | 1.0 | **yes** |
| 3 | **R − cal (RGB over calendar)** | **+0.147** | [0.074, 0.217] | **0.003** | — |
| 4 | **DR − D (RGB over design)** | **+0.108** | [0.039, 0.177] | **0.030** | — |
| 5 | **E − R (ResNet vs hand-crafted)** | **−0.090** | [−0.144, −0.032] | **0.025** | — |
| 6 | P − cal (PLACL; segmenter) | +0.150 | [0.010, 0.241] | 0.31 | no |
| 7 | **RP − P (RGB beyond PLACL)** | **+0.112** | [0.043, 0.181] | **0.025** | — |
| 8 | DXR − DR (layout beyond DR) | −0.004 | [−0.021, 0.013] | 1.0 | **yes** |
| 9 | DXRE − DXR (ResNet beyond the rest) | −0.008 | [−0.053, 0.033] | 1.0 | no (inconclusive) |
| 10 | DR decoupled − coupled-tuned (Stage 8) | −0.010 | [−0.021, −0.001] | 0.23 | **yes** |
| 11 | cal decoupled − coupled-tuned | +0.002 | [−0.013, 0.017] | 1.0 | **yes** |
| 12 | DR: B1 − A1 | +0.012 | [−0.008, 0.031] | 1.0 | **yes** |
| 13 | cal: B1 − A1 | +0.026 | [−0.013, 0.064] | 1.0 | no (inconclusive) |

**Reading (within season):**
- Hand-crafted RGB adds information over calendar alone and over calendar + design.
- RGB still adds after PLACL is in the model (in log-likelihood; within-day ranking in C.4 is weaker).
- ResNet-18 is worse than hand-crafted RGB, and adds nothing on top of the other modalities.
- Layout design (block, leaf tag) is equivalent to nothing. Treatment + genotype is inconclusive.
- **Decoupling the penalty changes nothing within season** (equivalent for DR and cal), and B1 and A1 are equivalent for DR.

### C.2 Cross-season stress test (S1; Holm within each direction)

| Contrast | 2023→2024 (285 leaves, 50 plots) | 2024→2023 (175 leaves, 31 plots) |
|---|---|---|
| R − cal | **+0.273** [0.18, 0.36] | +0.025 [−0.08, 0.13] |
| DR − D | **+0.272** [0.18, 0.36] | **+0.252** [0.12, 0.39] |
| E − R | **−0.509** [−0.73, −0.28] | **+0.109** [0.03, 0.19] |
| RP − P | **+0.316** | −0.014 [−0.30, 0.19] |
| DR decoupled − coupled | **−0.290** [−0.37, −0.20] | **−0.412** [−0.50, −0.31] |
| cal decoupled − coupled | **−0.117** | +0.017 (n.s.) |
| DR: B1 − A1 | +0.020 (equivalent) | **−0.660** [−0.81, −0.51] |
| cal: B1 − A1 | +0.012 (equivalent) | **−0.979** [−1.23, −0.72] |

**Reading:**
- RGB's gain transfers 2023→2024 but not 2024→2023 (R − cal n.s.). ResNet is again worst 2023→2024.
- **The decoupled penalty is worse across seasons** (DR −0.29 / −0.41). Inside one source season, inner CV picks a very rough calendar curve (λ_spl at the grid floor 0.01 in both LOYO directions for most sets; §C.6), and that curve does not transfer. The coupled model was protected from this only because one λ also held the spline smooth.
- A1 beats B1 by a wide margin 2024→2023. So the formulation choice matters across seasons, as doc 05 found.

### C.3 Modality ablations, all sets (B1_tv, grouped CV log-likelihood; selection candidates marked ✓)

| Set | cal ✓ | X ✓ | D ✓ | R ✓ | E ✓ | RX ✓ | DR ✓ | DXR ✓ | DXRE ✓ | P | RP | DRP | DXREP |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Log-likelihood | −2.362 | −2.359 | −2.327 | **−2.215** | −2.304 | −2.221 | −2.219 | −2.223 | −2.231 | −2.212 | −2.100 | −2.113 | −2.086 |

The segmenter-derived sets (P, RP, DRP, DXREP) score highest, but they share the instrument that defines the label (doc 05 §4.4). They are reported and never selected.

### C.4 Binary readouts (A5; certain-label subset primary; ambiguous labels never scored as definite)

B1_tv. Grouped CV uses repeat r0. Certain subset n = 1,636 / 1,761 / 1,836 at H3 / H5 / H7 (372 / 240 / 160 ambiguous excluded). Bounds in brackets are [ambiguous = 0, ambiguous = 1].

| Set | PR-AUC H3 | ROC-AUC H3 | Within-day AUC H3 | BSS H3 / H5 / H7 | Calibration slope H3 | ECE H3 | PR-AUC H3 on PLACL = 0 |
|---|---|---|---|---|---|---|---|
| cal | 0.724 [0.573, 0.761] | 0.728 | 0.467 | 0.13 / 0.06 / −0.05 | 0.93 | 0.118 | 0.439 |
| D | 0.761 [0.607, 0.791] | 0.791 | 0.531 | 0.17 / 0.16 / 0.15 | 1.04 | 0.101 | 0.520 |
| **R** | 0.781 [0.649, 0.800] | 0.787 | 0.553 | 0.21 / 0.13 / 0.06 | 1.04 | 0.072 | 0.533 |
| DR | 0.786 [0.646, 0.805] | 0.791 | 0.541 | 0.22 / 0.17 / 0.13 | 0.99 | 0.058 | 0.532 |
| E | 0.784 [0.638, 0.806] | 0.781 | 0.527 | 0.18 / 0.11 / 0.02 | 1.07 | 0.078 | 0.546 |
| DXRE | 0.788 [0.647, 0.808] | 0.798 | 0.554 | 0.22 / 0.17 / 0.08 | 0.95 | 0.068 | 0.543 |
| P (segmenter) | 0.787 [0.655, 0.806] | 0.792 | **0.633** | 0.17 / 0.06 / −0.05 | 0.98 | 0.106 | 0.477 |

- **Plot-bootstrap ΔPR-AUC on certain origins** (S5; CIs only): R − cal +0.093 [0.036, 0.140] at H3, +0.046 at H5, +0.033 at H7. DR − D +0.043 [−0.014, 0.092] (n.s.). E − R ≈ 0. RP − P +0.036 [−0.003, 0.071].
- **Ambiguity matters.** The previous convention (ambiguous = negative) is the lower bound. It understates PR-AUC by about 0.13–0.15 at H3 for every model, because 18% of H3 labels are ambiguous.
- **Within a calendar day ranking is weak for every non-segmenter model** (within-day AUC 0.47–0.55). Most pooled discrimination comes from *when* the image was taken.
- **Calibration within season is good** (slopes 0.93–1.07). Across seasons it fails:
  - 2023→2024: R slope 3.3, under-dispersed.
  - 2024→2023: R calibration intercept +2.7 and BSS −0.45 / −1.37 / −2.97; predicted risk is far too low for 2023.
- Decision value: net benefit at threshold 0.4 is about +0.08 over act-on-all/none at H3 within season, and about 0 at H5/H7.

### C.5 What the image feature groups track (A4; diagnostics, within-fold measures, plot bootstrap)

Signed measures (ρ or Somers' D); for each group, the classification follows rule A4.3.

| Group | Calendar (doy ρ / year D) | Phenology | Ageing proxy | Treatment | Artefact | Future onset ρ [95% CI] | Classification | Survival gain D + group − D, grouped CV (Holm) |
|---|---|---|---|---|---|---|---|---|
| Yellowing | 0.19 / 0.29 | −0.05 | 0.20 | −0.04 | 0.17 | 0.137 [0.066, 0.227] | consistent with season/calendar | **+0.085 (0.010)** |
| Greenness | 0.33 / 0.48 | 0.26 | 0.24 | −0.08 | 0.19 | 0.116 [0.062, 0.181] | consistent with season/calendar | +0.003 (1.0) |
| Colour distribution | 0.33 / 0.39 | 0.23 | 0.29 | −0.10 | 0.24 | 0.078 [0.021, 0.146] | consistent with season/calendar | +0.004 (1.0) |
| Heterogeneity | 0.37 / 0.17 | 0.35 | 0.31 | −0.02 | 0.22 | 0.122 [0.054, 0.196] | consistent with calendar progression | +0.040 (0.58) |
| Geometry (`fg_canvas_frac`) | −0.00 / 0.21 | −0.10 | 0.33 | −0.07 | 0.29 | −0.039 [−0.131, 0.048] | consistent with ageing proxy | −0.002 (equivalent) |
| Change since previous image | 0.47 / 0.44 | 0.34 | **0.75** | −0.00 | 0.22 | 0.080 [0.036, 0.119] | consistent with ageing proxy* | **+0.067 (0.032)** |
| PLACL | 0.37 / 0.02 | 0.37 | 0.22 | 0.18 | 0.03 | **0.334 [0.256, 0.392]** | consistent with calendar progression (near-tie with phenology) | +0.123 (0.40) |
| Other segmenter outputs | 0.35 / 0.52 | 0.32 | 0.31 | 0.21 | 0.29 | 0.167 [0.078, 0.244] | consistent with season/calendar | +0.036 (0.72) |
| ResNet-18 | 0.47 / **0.94** | 0.41 | 0.63 | 0.04 | **0.90** | 0.077 [0.003, 0.153] | consistent with season/calendar | +0.062 (0.67) |

\* The "change" group contains `has_hist`, which is 0 exactly at a leaf's first image (days in study = 0). Part of its ageing-proxy association is therefore mechanical.

**Reading:**
- Every RGB group mostly tracks **season and calendar**. After year × calendar, heading, treatment and genotype are removed, each still carries a small residual association with time to onset (ρ 0.08–0.14; geometry none).
- PLACL carries the largest residual association (ρ 0.33). It is segmenter-derived and partly circular.
- **ResNet-18 encodes the season almost perfectly (D 0.94) and leaf framing / segmentation geometry (0.90)**, with little onset information. This explains its poor transfer.
- Only yellowing and change-since-previous-image give Holm-significant survival gains within season.
- *Biological meaning is not asserted.* These are associations, consistent with ageing, senescence, imaging differences or early damage. The data cannot separate those.

### C.6 Penalty selection (decoupled)

| | |
|---|---|
| λ_spl at a grid boundary | 412 of 1,269 fits: 0.01 in 314, 1000 in 98 |
| λ_cov at a grid boundary | 184 fits: 1000 in 176, mostly calendar-only sets, where λ_cov multiplies nothing and the tie rule picks the largest |
| Per protocol | Within season most image sets choose an interior pair (R: λ_cov 1, λ_spl 1). In both LOYO directions λ_spl falls to 0.01 for almost every calendar-time set; heading-time sets choose λ_spl 1–1000. |

The pre-registered grid was **not** extended (A1.2). The lower λ_spl boundary is a limitation, and it is also the mechanism behind C.2's cross-season loss for the decoupled model.

### C.7 Heading-anchored time scale (A3; an oracle analysis: see deviation D-C6)

| Set | Grouped CV: complete-case (378 leaves) | 2023→2024 (203) | 2024→2023 (175) | Imputed, full cohort: CV / 2023→2024 / 2024→2023 |
|---|---|---|---|---|
| cal | +0.045 [−0.000, 0.089] | **+0.414** | **+1.455** | +0.030 / **+0.473** / **+1.216** |
| D | +0.016 | **+0.415** | **+1.382** | — |
| R | +0.020 | **+0.257** | **+1.314** | — |
| DR | +0.022 | **+0.258** | **+1.283** | +0.027 / **+0.321** / **+0.978** |

(Δ = heading − calendar time; bold = Holm p < 0.05 within the family. The complete-case and imputed analyses are separate families, not pooled.)

**Reading:**
- Within season, aligning on heading changes little (CIs include 0).
- Across seasons it removes most of the season shift: 2024→2023 cal log-likelihood goes from −4.26 to −2.80, and H3 BSS from −0.42 to −0.04.
- Same-genotype heading came 6–9 days later in 2024, matching the onset shift. **The cross-season failure of every calendar-time model is consistent with a phenological offset between seasons rather than with missing image information.**
- **This is not deployable as specified.** 40% of origins precede their plot's heading. A deployable version would need heading forecast from information available at the origin (e.g. thermal time). That would be new, separately pre-registered work. It is not proposed here.

### C.8 Final model selection (A7, applied mechanically)

| Candidate | Parameters (excluding spline) | Log-likelihood | Δ vs best | 90% CI | Within ±0.03 |
|---|---|---|---|---|---|
| cal | 0 | −2.362 | −0.147 | [−0.206, −0.085] | no |
| X | 20 | −2.359 | −0.144 | | no |
| D | 17 | −2.327 | −0.112 | | no |
| **R** | **29** | **−2.215** | **best** | — | **yes** |
| E | 16 | −2.305 | −0.090 | | no |
| RX | 49 | −2.221 | −0.006 | [−0.027, 0.016] | yes |
| DR | 46 | −2.219 | −0.004 | [−0.031, 0.022] | no (lower bound just outside) |
| DXR | 64 | −2.223 | −0.008 | [−0.039, 0.021] | no |
| DXRE | 80 | −2.231 | −0.016 | [−0.057, 0.021] | no |

**Selected: R, calendar + hand-crafted RGB (B1_tv, decoupled penalty).** It is both the best candidate and the smallest within the margin. Fold stability: R beats calendar-only in 92% of the 25 folds. **This matches the approved doc 05 §6 decision, so no change is proposed.**

**Selected model:**

  h(t | z) = h₀(t) · exp(dᵀ z̃(t_a)),  log h₀(t) = Σₖ bₖ Bₖ(t)  (cubic B-spline, 6 knots, calendar doy 140–190)

  Interval contribution: P(event in (t_a, t_b]) = 1 − exp(−Λ), Λ = exp(dᵀ z̃) · ∫_{t_a}^{t_b} h₀(u) du (exact on a 0.05-day grid); leaves enter at their first image (delayed entry).

  Fitted by minimising −Σ log-lik + λ_cov ‖d‖² + λ_spl ‖Δ²b‖², with (λ_cov, λ_spl) chosen by inner plot-grouped CV.

  z̃ = standardised 29 hand-crafted RGB features at the interval start (14 at t₀, 14 changes since the previous image, has-history flag).

  k-day risk from origin t₀: 1 − exp(−exp(dᵀ z̃(t₀)) · ∫_{t₀}^{t₀+k} h₀).

```mermaid
flowchart LR
  I[Leaf RGB image at t0] --> S[Segmenter mask<br/>leaf area only]
  S --> F[29 hand-crafted features<br/>colour, greenness, yellowing,<br/>heterogeneity, change since previous image]
  F --> Z[Standardise<br/>training-fold mean/SD]
  C[Calendar day t] --> H0[Spline log-baseline hazard<br/>penalty lambda_spl]
  Z --> L[Linear predictor d'z<br/>penalty lambda_cov]
  L --> HZ[Hazard h0 t x exp d'z]
  H0 --> HZ
  HZ --> O1[Interval likelihood for onset in L,R]
  HZ --> O2[k-day risk, k = 3,5,7]
```

### C.9 What each modality contributes (C5 questions)

| Modality | Contributes | Fails to contribute | Stable? | Generalises? | Calibrated? | Practical value |
|---|---|---|---|---|---|---|
| Calendar | Most of the pooled discrimination | Any within-day ranking (within-day AUC 0.47) | — | **No**: phenological offset between seasons (C.7) | Within season yes | Baseline only |
| Hand-crafted RGB | +0.147 log-likelihood; +0.09 PR-AUC H3 over calendar; adds beyond PLACL in log-likelihood | Little within-day ranking (0.553); mostly season/calendar-correlated (C.5) | 92% of folds | 2023→2024 yes; 2024→2023 no | Within season yes; across seasons no | Relative triage within a season |
| Treatment + genotype | Inconclusive (+0.035) | Nothing once RGB is in (DR ≈ R) | — | Effect flips between years (doc 14) | — | None shown |
| Layout design (block, leaf tag) | Nothing (equivalent to calendar) | — | — | — | — | None |
| ResNet-18 | Less than hand-crafted RGB (−0.090) | Nothing beyond the rest; encodes season (D 0.94) and framing | — | 2023→2024 badly worse | — | None |
| PLACL / segmenter | Largest signal, including within day (0.633) | Independence: same instrument as the label | — | Mixed | Within season yes | Sensitivity analysis only |
| Weather | Not refitted; Stage 8: harmful across seasons | — | — | No | No | Rejected (D4) |
| Quantum component | Not refitted; Stage B: no benefit over the linear head | — | — | — | — | None (doc 10) |
| Heading date | Explains the cross-season offset | **Not available at 40% of origins** | — | Oracle only | — | Motivates a pre-registered phenology forecast (future) |

### C.10 Unresolved issues (for Stage D)

1. **Heading date and leakage (D-C6):** Stage D's leakage audit must classify heading as future information for pre-heading origins. Any deployable phenology covariate needs its own pre-registration.
2. **Penalty boundary:** λ_spl hit the lower bound in 25% of fits. Within season, decoupling changed nothing; across seasons it hurt.
3. **Formulation across seasons:** A1 beats B1 by 0.66–0.98 nats 2024→2023, while they are equivalent within season and 2023→2024. B1 remains primary (pre-registered). Stage D should treat the formulation as a sensitivity axis.
4. **Bootstrap unit:** leaf values averaged over repeats share training data across folds. Stage D (D4) re-examines whether the plot cluster bootstrap is adequate.
5. Within-day ranking is weak for every non-segmenter model. Pooled metrics overstate image skill; within-day and certain-subset metrics must accompany any claim.
6. Texture descriptors and quantum-under-decoupling were not run (A9 items 3–4, off).


---

**Stage G errata pointer (appended 2026-12-13).** Corrections to this document are listed in `22_CLAIM_TO_EVIDENCE_MATRIX.md` §3. Stage G re-assessments are in docs 17–21. The text above is unchanged.
