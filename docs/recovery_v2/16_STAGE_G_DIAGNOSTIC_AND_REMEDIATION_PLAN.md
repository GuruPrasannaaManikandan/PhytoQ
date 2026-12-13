# 16 — Stage G Phase 1: Diagnostic and Remediation Plan

**Status: Phase 1 (read-only diagnosis) complete, 2026-12-13. Phase 2 and later need explicit approval.**

No model was fitted. Nothing was committed, pushed, merged, deleted or overwritten.

The diagnosis added two new outputs:
- `scripts/recovery_v2/stageG_diag_masks.py` counts mask-class pixels at each of the 2,023 origins. It only reads the existing masks and the observation table, and writes to `runs/recovery_v2/stageG/diag/origin_mask_classes.csv`.
- A read-only recomputation of forward-chaining Brier scores from the saved Stage D predictions (§G3). It was run inline and not saved; it should become a script in Phase 3.

---

## 0. Headline diagnosis

The central scientific problem is **what the event and the "lesion-free" origins actually are**, not the model.

1. **What the event is.** The event `n_lesion > 0` is the ETH SymptomTracker count of class-85 ("lesion / leaf damage") connected components that survive a size gate (≥ 1,000 px after watershed and morphology) and lie inside the white-ink marker polygon. This was established from source code in the 2026-11 Phase 3 audit (`docs/PHYTOQ_Phase_3_Final_Data_Integrity_Audit.md`, §1–2). **The recovery_v2 documents did not carry this forward.**

2. **What a "lesion-free" origin contains.** In the current 2,023-origin cohort, "lesion-free" means no counted lesion object. It does not mean no visible damage:

| At the origin image | Origins | Share | 3-day onset prevalence (certain labels) |
|---|---|---|---|
| Class-85 lesion pixels present | 1,229 | 60.8% | 0.626 |
| No class-85 pixels | 794 | 39.2% | 0.297 |
| Class-85 component(s) ≥ 1,000 px in total | 269 | 13.3% | 0.849 |
| Rust pixels (class 255) | 1,171 | 57.9% | 0.664 |
| Pycnidia counted (`n_pycn > 0`) | 319 | 15.8% | 0.786 |
| No damage class at all (85/127/212/255) | 403 | 19.9% | 0.130 |

3. **What the task really measures.** For most origins, the forecasting task is **"when will existing sub-threshold damage be counted as a lesion object?"** It is not "when will a healthy leaf first show symptoms?". The Phase 3 audit reached the same conclusion for the v1 cohort (58.8%). The recovery docs called the cohort "lesion-free" without this qualification.

4. **Pixel contamination of the RGB features is numerically small.** The RGB features include class-85 pixels, but those pixels are a tiny share of each leaf: median 0.011%, 90th percentile 0.04%, maximum 0.27% of leaf pixels at origins with any. Their direct effect on mean colours is therefore small. The larger issue is that the colour features, rust and the sub-threshold lesion area all describe the **same progressing damage state**, together with season and calendar progression.

5. **The Stage D forward-chaining conclusion is wrong as stated.** "No model beats the base rate" used the **test-set prevalence as the reference**, which is future information (an oracle reference). Against a training-only base rate, some fits show positive skill. However, the mean predicted risks are degenerate (≈ 1.00 or ≈ 0.01) because the calendar spline is extrapolated beyond the cutoff. **Neither statement is valid evidence.** The forward-chaining design itself must be repaired (§G3).

---

## 1. Evidence inventory

| # | Finding | Original source | Existing evidence | Scientific problem | Proposed resolution | New experiment? |
|---|---|---|---|---|---|---|
| F1 | The event is a size- and polygon-gated lesion-object count | Phase 3 audit §1–2 (source code of leaf-toolkit and SymptomTracker) | 60.8% of origins have class-85 pixels; 13.3% have ≥ 1,000 px | The target is a threshold crossing of an already-present damage process. "Lesion-free" is misleading. | Redefine and rename the target in every document. Stratified evaluation. Alternative event definitions (G4). | Partly: evaluation-only plus one alternative-event fit family |
| F2 | RGB features are extracted with mask > 0, which includes classes 85/127/212/255 | `src/recovery_v2/images.py` L32; Phase 4 DEC-03 kept this deliberately | Damage pixels are ≤ 0.27% of the leaf | Small pixel contamination, but the features may encode damage state | Recompute the features with damage classes excluded. Compare on identical folds. | **Yes (G1-E1)** |
| F3 | PLACL equals the class-85 fraction (correlation 1.000); 62.7% of origins have PLACL > 0 | `origin_mask_classes.csv` | Reproduced: 1,268 / 2,023 origins. Denominator = origins; numerator = origins with `placl > 0` in the ETH table. 39 origins have PLACL > 0 at resolution level with 0 class-85 mask pixels. | The "63%" in doc 13 E6 is correct but must carry its definition | Use the exact definition everywhere (G1.1) | No |
| F4 | Rust is present at 57.9% of origins, pycnidia at 15.8% | `origin_mask_classes.csv` | Prevalence is 0.664 and 0.786 in these strata | Leaves are already diseased: rust, plus Septoria fruiting bodies at some origins | Add an existing-damage covariate set (Dmg) and strict-cohort evaluation (G1) | **Yes (G1-E2)** |
| F5 | The forward-chaining BSS reference was the test prevalence | `run_stageD.py` `analyse()` D3 block | Against a training base rate, BSS ranges from −0.87 to +0.69. Mean predictions are degenerate (0.01 to 1.00). | The reference was an oracle, and the predictions are spline-extrapolation artefacts | Redesign forward chaining (G3) | **Yes (G3-E1)** |
| F6 | Forward chaining used λ selected on full-season data | Doc 12 Part D | — | Temporal leakage of hyperparameters | Select λ inside the training window | Included in G3-E1 |
| F7 | The heading-time gain is confounded with λ_spl | E6 #1; `stageC_fits.csv` | Calendar fits chose λ_spl 0.01; heading fits chose 1 or 1000 | Phenology and smoothing are not separable | Fixed common-λ_spl comparison | **Yes (G6-E1)**; about 48 single fits |
| F8 | The calendar baseline's λ_spl sits at the 0.01 floor in 20 of 25 grouped-CV folds, and the inner surface is flat (median range 0.024 nats per leaf across λ_spl) | `stageC_fits.csv` inner columns | R: 14/25 folds chose (1, 1); DR selections are spread | Penalties are weakly identified. The flexible shared calendar spline absorbs a mixture of two seasons. | Report as non-identifiable. No grid widening without a proposal (G6). | No (analysis of saved inner surfaces) |
| F9 | The calendar baseline is shared across years; year enters only through D/X | `survival.py` L56, L187; E6 #8 | — | R − cal partly measures season identification | Make DR − D (or R vs cal + year) the headline image contrast | Evaluation of existing fits; one new set (cal + year), 27 tasks |
| F10 | Significance depends on the inference method | Doc 12 C.4 | Under the corrected fold-level t with Holm, no contrast reaches p < 0.05 | Dependence: plots, shared imaging dates (29 / 24 dates; median 41 origins per date), overlapping training sets | Pre-specify the inference hierarchy (G5) | Evaluation only |
| F11 | Imaging dates are a crossed cluster (all leaves imaged on the same day share lighting and conditions) | This diagnostic | 53 imaging dates | The plot bootstrap ignores date dependence | Two-way (plot × date) sensitivity analysis where defensible (G5) | Evaluation only |
| F12 | Onset intervals: 71 are > 3 days, 64 > 5 days; 13 event intervals < 0.5 days; 15 same-minute duplicate timestamps | This diagnostic; Phase 3 audit (60-second flip) | Stage D S2/S3 | Event-time uncertainty is heterogeneous | Wide-interval exclusion sensitivity; duplicate-timestamp audit (G4) | Small |
| F13 | Heading imputation uses genotype means that include test plots | E6 #17 | — | Leak inside the sensitivity analysis only | Within-fold imputation if heading is retained retrospectively | Small |
| F14 | In LOYO, unseen genotypes are coded as the reference level | E6 #18 | 22 / 7 test leaves | Silent mis-coding | Use explicit "unseen" handling, or drop genotype from LOYO design sets | Small |
| F15 | Stage B lin head has an unpenalised scale; the trig control is separable | E6 #13, #23 | — | Controls are imperfectly matched | Interpretation only. Any new quantum experiment needs a separate proposal (G7). | No |
| F16 | Doc 11 and doc 10 text items remain open (+0.09 pooled PR-AUC, λ-floor statement, heading delay "6–9 days", "worse" labels without Holm significance) | Doc 13 §E6 | — | Approved stage records contain inaccuracies | Append dated correction sections. Never rewrite. | No |
| F17 | Runs after `cc73955` used uncommitted code | Doc 13 E4 | Script SHA-256 values in the meta files | Pre-registration is not verifiable in git | Commit requires the user's approval (G11) | No |
| F18 | `requirements.txt` is missing torch, scikit-learn, scipy and joblib | Doc 13 E1 | — | Not reproducible from the manifest | Add a recovery requirements file (G11) | No |
| F19 | The Phase 3 / 4 audits (2026-11) already documented the class-85 issue and rejected zeroing class-85 pixels for CNN inputs (hole artefacts) | `docs/phase4/PHASE4_DECISION_LOG.md` DEC-03 | — | **Discrepancy:** the recovery_v2 docs 05 and 11 call R "non-circular" and ignore this history | Reconcile in doc 17. For **hand-crafted** features, *excluding* pixels from statistics does not create shape holes, unlike zeroing pixels for a CNN. | — |

**Other discrepancies between reports, scripts and outputs:**
- Doc 12 A6 seed text was already corrected in Part D.
- `stageD_meta.json` was overwritten by the D-D2 rerun.
- Doc 12 C.3 states "BSS < 0 for all 24". That is correct arithmetic against the oracle reference, but the interpretation is invalid (F5).
- Doc 11 C.7 "6–9 days later" should be 2–8.75 days (E6 #17).

---

## 2. Diagnosis by workstream

### G1 — RGB contamination and biological validity

**G1.1, the exact "63%" statistic.** It is 1,268 / 2,023 = 62.7%:
- unit: prediction origins (lesion-free images of at-risk leaves);
- numerator: origins with ETH `placl > 0` (the class-85 fraction of the leaf, from `data_leaf.rds`);
- no segmentation threshold is involved; PLACL counts every class-85 pixel.

Alternative definitions:
- 1,229 / 2,023 = 60.8% if defined by class-85 mask pixels in the aligned mask (39 origins have PLACL > 0 but no class-85 mask pixel);
- 1,620 / 2,023 = 80.1% if defined by any damage class.

All three are reproducible from `origin_mask_classes.csv`.

**G1.2, the preprocessing pipeline (traced in code):**
1. Raw aligned RGB (`processed/reg/<leaf>/result/piecewise/*.JPG`).
2. Aligned class mask (`mask_aligned/piecewise/*.png`, classes 0/42/85/127/170/212/255).
3. `fg = mask > 0` (all non-background classes kept), background set to 0, saved as JPEG q95 (`images.py` L32–34).
4. `extract_rgb_handcrafted_features` at 96 × 384 with white-mark suppression.
5. 14 statistics at the origin, 14 changes since the leaf's previous origin, and a history flag (`images.py::rgb_features`).

Every leaf-blade pixel, including lesion, insect, pycnidia and rust pixels, contributes to every feature. The ResNet embedding uses the same masked image.

**G1.3, separable regions.** The masks support a defensible separation for **hand-crafted** statistics:
- (a) whole leaf (current);
- (b) healthy-class only (class 42);
- (c) damage-class pixels (85/127/212/255), as amounts (fractions per class) rather than colours.

Boundary or ring features (d) are **not** proposed: lesion boundaries in a resampled 96 × 384 image would be ill-defined, and class-85 also captures insect-scar collars (Phase 3: 41.5% proximity). A lesion-excluded ResNet embedding is **not** proposed: zeroing pixels creates shape cues (Phase 4 DEC-03). It stays a stated limitation.

The masks are automated segmenter output, not pathogen-specific ground truth; class 85 does not separate pathogens. This is stated as a limitation and never assumed away.

**G1.4, what R may be learning** (no new fit yet):
- the damage strata above have very different base rates (0.13 to 0.85);
- class-85 fraction rises with day of year (Spearman 0.33);
- Stage C diagnostics show the RGB groups track season and calendar.

**The current evidence cannot separate existing damage, yellowing, ageing and calendar progression. Classification so far: insufficiently identifiable / mixed.**

**G1.5, required comparisons.** Proposed as G1-E1 and G1-E2 below.

**G1.6, provisional decision:** **no independent early-warning claim** is permitted.

### G2 — Prediction-time information (feature availability matrix)

| Feature | Source | Available at origin? | Future information? | Deployable? |
|---|---|---|---|---|
| Calendar day (fractional doy) | Timestamp | Yes | No | Yes |
| Year / season | Design | Yes | No | Yes (within-season use). It is the identity of the environment, so it cannot transfer. |
| Genotype, treatment, block, leaf tag | Design | Yes | No | Yes. Unseen genotypes in LOYO are mis-coded (F14). |
| Plot identity | Design | Yes | No | Grouping unit only, never a covariate |
| Heading date | Plot phenology | **No** for 688 / 1,704 complete-case origins (40.4%) | **Yes** | **No.** Retrospective analysis only. Imputation also used test plots (F13). |
| RGB at the origin, change since previous origin, history flag | Images at or before t0 | Yes | No. The change uses the *previous origin* of the same leaf. | Yes, but the features encode existing damage (G1) |
| ResNet PCs | Image at t0; PCA fitted on training origins | Yes | No | Yes (same caveat) |
| PLACL, la_damaged, insect, pycnidia, rust at t0 | Segmenter at t0 | Yes | No | Available, but **circular** with the event instrument. Allowed only as an explicit "existing damage" covariate, never as independent evidence. |
| Weather, 14-day causal window | MeteoSwiss station | Yes | No | Available. Exploratory: 181 unique vectors, station about 10 km away. |
| Covariate standardisation | Training Z mean and SD (`survival_c.py` L26) | — | No | OK |
| Images per leaf, images before onset, sequence length | Full sequence | No | **Yes** | **Banned** (never used in Stage C/D covariates; code scan) |
| dt_L, dt_R, dt_end, interval status, labels | Event time | No | **Yes** (target) | Banned |
| Origin index, days since entry | Leaf history | Yes (if the tagging date is known) | No | Not used; encodes the study protocol |
| Certain-label subset for metrics | Event time | — | Yes, by construction | Evaluation only. Outcome-dependent selection biases calibration (doc 12 Part D). |

Three categories result:
1. **Prediction-time:** calendar, design, RGB, ResNet, segmenter damage at t0, weather.
2. **Retrospective explanatory:** heading-relative time.
3. **Future / leakage:** sequence-derived counts and event-time quantities. No Stage C/D model used them.

### G3 — Forecasting validity

**Protocol as run (Stage D):**
- within one season, plots split 50/50 (`GroupShuffleSplit`, seed 20261211);
- training on intervals of training plots ending at or before the cutoff;
- test on intervals of test plots starting at or after the cutoff, and test-plot origins with t0 ≥ cutoff;
- horizon 3 days, certain labels;
- penalties fixed from Stage C.

**Defects:**
1. **Oracle reference.** BSS was computed against the test prevalence.
2. **Spline extrapolation.** The calendar hazard after the cutoff is extrapolated with weak smoothing. Mean predicted 3-day risk is 0.997 / 0.060 / 0.971 (2023) and 1.000 / 0.010 / 1.000 (2024) for the calendar model. These are degenerate forecasts.
3. **λ leakage** from full-season fits.
4. **2024 cutoff 154 has 3 training events.**
5. **The cohort shifts with the cutoff.** Test leaves are those still at risk after the cutoff: a survivor-selected, later-onset subset.

Recomputed against a training-only base rate (3-day labels resolvable before the cutoff), BSS for R ranges from −0.11 to +0.69, and for cal from −0.87 to +0.69. The positive values arise where the test prevalence (0.77–0.84) far exceeds the early-season training rate (0.03–0.36) and the degenerate ≈ 1.0 forecasts happen to fit.

**This is not evidence of forecasting skill.** The correct framing is open until G3-E1 runs.

### G4 — Onset time and label validity

Verified (Stage C spec check 16/16, doc 12 C.1):
- interval construction (L, R];
- right-censoring (5 leaves);
- delayed entry;
- the single-image leaf (excluded from the likelihood);
- certain-label subsets for every binary metric, with bounds reported.

New issues:
- **(a) The event is a gated object count (F1).** Leaves can approach the threshold gradually, so the "first visible lesion" is partly an artefact of the size and polygon gates.
- **(b)** 71 event intervals are > 3 days wide.
- **(c)** 15 same-minute duplicate timestamps, and one 60-second label flip (Phase 3).
- **(d)** The survival formulation (interval-censored, delayed entry) is appropriate for an inspection process with irregular gaps. A competing-risk structure (rust) and the gated threshold are not modelled.

### G5 — Statistical inference

**Structure:**
- 461 leaves in 81 plots (1–13 leaves per plot, median 6);
- plots within 3 blocks (2023) and 4 blocks (2024);
- 14 genotypes over 1–10 plots;
- 53 imaging dates shared by all leaves;
- repeated 5 × 5 CV with overlapping training sets.

**Sampling unit.** The plot is the smallest defensible independent unit. It is the experimental unit for treatment and genotype, and leaves within plots are correlated. Blocks (7) and seasons (2) are too few to resample. Imaging dates are a crossed dependence that the plot bootstrap ignores.

**Inference classes today:**
- **Stage C primary (13 contrasts):** registered (confirmatory protocol), but significance is not robust to the corrected fold-level test.
- **Stage B registered B = 2,000:** confirmatory, all inconclusive. The B = 20,000 run is a **post-hoc sensitivity analysis** and stays labelled so.
- **Stage D:** sensitivity analyses.
- **LOYO:** descriptive.
- **Heading:** retrospective and exploratory.

### G6 — Regularisation and model selection

- The decoupled penalties work as specified (unit-tested; diagonal reproduces coupled).
- Outer-test isolation was verified in Stage A C4 and Stage C.
- Boundary selections: λ_spl at a boundary in 412 fits.
- **The calendar model is at the λ_spl floor in 20 of 25 grouped-CV folds.** The inner surface over λ_spl is flat: median range 0.024 nats per leaf for cal and 0.011 for R.
- Penalties are weakly identified, and cross-season rankings change with them (decoupled minus coupled: −0.29 / −0.41 in LOYO).
- Heading confound: heading-time fits select λ_spl of 1 to 1000. Re-anchoring removes the between-season timing mismatch that the floor-level spline was absorbing, so the time-scale effect and the smoothness effect move together.

### G7 — Quantum interpretation

No new experiment.

Interpretation items for doc 21:
- 4 qubits with angle encoding of 4 PCs (68% of variance), ≤ 2 layers;
- output is a trigonometric polynomial with frequencies {0, ±1, ±2} per input under re-uploading. The full function class has up to 5⁴ = 625 Fourier terms; the separable trig control spans 16;
- entanglement removal (Meyer–Wallach 0) and frozen θ changed nothing detectable;
- fixed IQP and wide random maps ≈ random Fourier features;
- mathematical representability concerns the function class. Empirical equivalence concerns this data and these training choices, and the two are not the same claim;
- within-season inferiority to the linear head is consistent with weak, mostly linear signal plus a larger generalisation gap (0.217 vs 0.128);
- asymmetric penalisation of the lin head (F15).

The Stage B decision stands.

### G8 — Modality decision (pending G1 and G3)

| Modality | Predictive (within season) | Independent information | Prediction-time | Cross-season |
|---|---|---|---|---|
| Calendar | Baseline | — | Yes | Fails (phenology) |
| Design | n.s. | — | Yes | Unstable |
| RGB | +0.147 (R − cal), +0.108 (DR − D) | **Unidentified** (G1) | Yes | Partial / fails |
| PLACL / damage | Large, circular | — | Yes | Unstable |
| ResNet | Worse than RGB | Season-encoding | Yes | Worse |
| Weather | Excluded | — | Yes | Harmful |

The approved R model **cannot be re-endorsed** until G1-E1 and G1-E2 report.

### G9 — Validation matrix

To be assembled in doc 21 from existing and new runs, with exact cohort counts per row (template in §4).

### G10 — Manuscript

Frozen until G1–G9 report. Known required changes:
- **(a)** The target becomes "first lesion object counted by the automated segmenter (size- and ROI-gated)". Most origins already carry sub-threshold damage or rust.
- **(b)** Delete or correct the forward-chaining sentence in the abstract (F5).
- **(c)** Make DR − D the headline image contrast and drop the "early-warning" implication.
- **(d)** Label inference classes.

### G11 — Reproducibility

Gaps:
- dependency file (F18);
- uncommitted code (F17);
- no clean-checkout end-to-end run (blocked by 2.9 GB of raw data, which is downloadable);
- artifact manifest exists (8,481 files) but per-experiment code-commit mapping is missing for post-`cc73955` runs;
- legacy test failures documented (3 fail, 7 blocked).

### G12 — Claims

The claim matrix will be rebuilt in doc 22 after the experiments. Provisional changes:
- "RGB improves prediction" → **Supported with qualification (within season, damage-state proxy, inference-method-dependent)**;
- "forward forecasting fails" → **Inconclusive (invalid design)**;
- "phenological offset" → **Exploratory / confounded**.

---

## 3. Ranked scientific problems

| Rank | Problem | Why it matters | Fixable with existing outputs? |
|---|---|---|---|
| 1 | Target and cohort definition (F1, F4): "lesion-free" origins mostly carry sub-threshold damage or rust; the event is a gated count | Changes what every result means | Partly: stratified evaluation of saved predictions; one alternative-event fit |
| 2 | RGB signal identity (F2, F9): damage state vs season vs ageing | The headline positive result | No: needs G1-E1 and G1-E2 fits |
| 3 | Forward-chaining design invalid (F5, F6) | The practical-forecasting claim | No: needs G3-E1 |
| 4 | Inference not robust to dependence (F10, F11) | Significance claims | Yes (evaluation only) |
| 5 | Penalty identifiability and heading confound (F7, F8) | Cross-season and phenology interpretation | Partly: G6-E1 needs 48 single fits |
| 6 | Event-time uncertainty heterogeneity (F12) | Robustness | Yes, plus a small refit |
| 7 | Text inaccuracies in approved docs (F16, F19) | Traceability | Yes (appended corrections) |
| 8 | Reproducibility gaps (F17, F18) | Verifiability | Yes, but commit needs approval |
| 9 | Quantum control matching (F15) | Interpretation only | Yes (text) |

---

## 4. Phase 2 remediation specification (proposed, frozen on approval)

All new runs:
- reuse the Stage C protocol (B1_tv, decoupled 9 × 6 inner grid, frozen 5 × 5 plot-grouped fold map, LOYO, plot bootstrap B = 2,000 for CIs);
- write to `runs/recovery_v2/stageG/` with one pickle per task;
- are verified for completeness before analysis;
- have their primary metrics recomputed by separate code;
- leave historical outputs untouched.

### G1-E1 — Damage-excluded hand-crafted RGB

- **Hypothesis:** if R's gain reflects colour of healthy tissue (e.g. chlorosis or senescence), R computed on class-42 pixels only (R₄₂) retains most of the gain. If it reflects damage pixels, the gain falls.
- **Code:** a new module `src/recovery_v2/images_g.py`, reusing `extract_rgb_handcrafted_features` on images where non-42 pixels are excluded from the statistics. These are pixel statistics, not zeroed images: the extractor must accept a pixel mask. **Needs a code change**; the historical function stays untouched.
- **Data:** existing masks and images.
- **Sets:** R₄₂, DR₄₂ and R₄₂ + P vs the existing cal, D, R, DR and P, on identical folds.
- **Success / failure criteria (pre-specified):**
  - R₄₂ − cal CI excludes 0 and Δ(R − R₄₂) lies within ±0.03 → colour of healthy tissue carries the signal;
  - R₄₂ − cal within ±0.03 → the signal is damage-pixel driven;
  - otherwise mixed.
- **Compute:** about 10 min feature extraction; 3 sets × 27 tasks ≈ 3 task-hours ≈ 10–15 min wall time on 20 workers.

### G1-E2 — Existing-damage covariate set (Dmg) and strict cohorts

- **Hypothesis:** if R adds information beyond the existing damage state, then (R + Dmg) − Dmg > 0 within season.
- **Dmg:** log1p pixel fractions of classes 85, 127, 212 and 255 at t0 (from the masks), plus `n_pycn > 0`. Prediction-time and circular by design; that is the point of the control.
- **Sets:** Dmg, D + Dmg, DR + Dmg, R₄₂ + Dmg.
- **Evaluation-only strata** (no fitting), on saved predictions plus the new ones: origins with no class-85 pixels (794); no damage class (403); first origin with no damage (212 leaves). Each reports counts, events and prevalence.
- **Criteria:** (DR + Dmg) − (D + Dmg) CI excludes 0 → R adds beyond damage; within ±0.03 → it does not.
- **Compute:** 4 sets × 27 ≈ 4 task-hours ≈ 15 min wall time.

### G1-E3 — Season control

- Set **cal + year** (year dummy only).
- The contrast R − (cal + year) separates image information from season identification.
- 27 tasks, about 5 min wall time.

### G3-E1 — Redesigned forward chaining

- **Design:** within each season; cutoffs at doy 154 / 157 / 160; plot split as before.
- **λ selection inside the training window** (inner grouped CV on training plots, intervals ≤ cutoff).
- **Constant-hazard tail.** The calendar hazard beyond the last training event time is held at its last fitted value. This is a new prediction-time option in a new class, `TVModelG`. The alternative is A1 with the same rule.
- **Baselines, all training-only:**
  - (i) the training base rate for horizon k;
  - (ii) the empirical training hazard extended by the constant tail;
  - (iii) the **previous-season calendar model** for 2024 cutoffs (uses 2023 only: a legitimate prediction-time baseline).
- **Models:** cal, D, R, DR (and R₄₂ if G1-E1 runs).
- **Metrics:** held-out log-likelihood, Brier, BSS against baseline (i), PR-AUC, ROC-AUC, calibration intercept and slope at H3/H5/H7. Cohort counts per cutoff.
- **Criteria:**
  - forecasting supported only if R's BSS against the training baseline is > 0 with a plot-bootstrap CI excluding 0 at ≥ 2 of 3 cutoffs in **both** seasons, with calibration slope in [0.5, 2];
  - otherwise "not established".
- **Compute:** 6 windows × 5 sets × 54 inner pairs × 5 inner folds ≈ 8,100 small fits ≈ 1–2 task-hours ≈ 10 min wall time.

### G4-E1 — Event-definition sensitivity analyses

- **(a)** Exclude event intervals > 3 days (71 leaves). Refit cal and R at fixed penalty (as Stage D S0): 54 fits.
- **(b)** Alternative event "first image with ≥ T class-85 pixels (T = 100)" on leaves whose first image has fewer than T. Computable from the existing origin masks plus the fact that every first-lesion image carries ≥ 1,000 px class 85. **Feasibility caveat:** onsets are interval-censored between existing origins, and post-origin masks are not needed. cal and R, grouped CV, fixed penalty.
- **Compute:** < 10 min.

### G5-A1 — Inference hierarchy (evaluation only)

**Pre-specify:**
- **confirmatory** = Stage C primary family. Report both the plot-cluster bootstrap (registered) and the corrected fold-level t. A claim is "statistically supported" only if both reject after Holm.
- **sensitivity:** two-way plot × imaging-date bootstrap on origin-level metrics.

Output: doc 20, a table per comparison with null, effect, unit, CI, raw p, correction and family size.

### G6-E1 — Heading vs calendar at common λ_spl (retrospective)

- LOYO and grouped CV; time scale ∈ {calendar, heading}; λ_spl ∈ {0.01, 1, 100}; λ_cov fixed at the Stage C median; sets cal and DR.
- About 2 × 3 × 2 × 27 = 324 single fits, < 5 min.
- **Criterion:** heading − calendar gain persists at every common λ_spl → the phenology interpretation is supported (still oracle). If it vanishes at common λ_spl → it was a smoothing artefact.

### G11 — Reproducibility (no experiments)

- `requirements-recovery_v2.txt` pinned to the recorded versions; runtime vs optional (pennylane is legacy only);
- a per-experiment code-hash table;
- a clean-checkout procedure listing the external data;
- regeneration checks for tables from preserved predictions (largely done in verify scripts).

**Commit and push only with your approval.**

### Phase 4 compute summary

| Experiment | Task-hours (approx.) | Wall time on 20 workers |
|---|---|---|
| G1-E1 | 3 (+ 10 min features) | ~15–25 min |
| G1-E2 | 4 | ~15 min |
| G1-E3 | 1 | ~5 min |
| G3-E1 | 1–2 | ~10 min |
| G4-E1 | < 0.5 | ~10 min |
| G6-E1 | < 0.5 | ~5 min |
| **Total** | **≈ 10** | **≈ 1–1.5 h** (memory as Stage C; one run family at a time) |

---

## 5. Approvals required before Phase 2 and Phase 3

1. **Approve the remediation plan in §4** (all items, or a subset), including the pre-specified success and failure criteria.
2. **Approve the code changes:**
   - a new `images_g.py` (masked pixel statistics);
   - a new `TVModelG` (constant-hazard tail and training-window λ selection);
   - new runner and verifier scripts.

   Historical modules stay unchanged.
3. **Approve the inference hierarchy (G5-A1).** A claim is "statistically supported" only if both the plot bootstrap and the corrected t reject after Holm.
4. **Decide whether the target should be renamed** throughout to "first segmenter-counted lesion object (size- and ROI-gated)", and whether the primary cohort should stay all at-risk leaves, with damage strata as pre-specified secondary analyses.
5. **Commit:** whether and when to commit the uncommitted Stage A–G work (F17).

Nothing in Phase 2 or later will start until you approve.

---

# Phase 2 — Approved decisions and frozen remediation plan (appended 2026-12-13)

**Decision record.** The user accepted the Phase 1 diagnosis and approved:
- experiments G1-E1, G1-E2, G1-E3, G3-E1 and G6-E1;
- G4-E1 in a revised form;
- the new code (a healthy-pixel feature module and a forward-chaining model class);
- a strengthened inference hierarchy;
- the outcome name and cohort decisions below.

No commit is authorised. The original §4 proposals remain above as the historical record. **Where they differ, this section supersedes them.**

## P0. Outcome name and estimand

**Outcome name:** *first segmenter-counted lesion object (size- and area-gated)*.

**Estimand:** the time from a prediction origin until the ETH SymptomTracker first counts a class-85 connected component that passes its size gate (≥ 1,000 px after watershed and morphology) and its area gate (inside the white-ink marker polygon).

It is **not** infection onset, pathogen detection or the first biological symptom. Every new document and the manuscript use this name.

## P1. Mask-class semantics, verified before G1-E1 (read-only; `origin_mask_classes.csv` joined to the ETH table)

| Value | Class (leaf-toolkit `PredictionIds`, rescaled by MaskAligner; Phase 3 audit) | Verification against the ETH published leaf table, 2,023 origins |
|---|---|---|
| 0 | Background | — |
| 42 | Healthy leaf (segmenter-classified) | `la_healthy` = class-42 pixel count: **2,023 / 2,023 exact** |
| 85 | Lesion / leaf damage (necrosis) | PLACL = (85 + 212) / (42 + 85 + 212), max abs. error 4e-7 |
| 127 | Insect damage | `la_insect` = class-127 count: **2,023 / 2,023 exact** |
| 170 | Powdery mildew | **0 pixels** in all origins |
| 212 | Pycnidia | Pixels present ⇔ `n_pycn > 0`: **100% agreement** |
| 255 | Rust | Pixels present ⇔ `n_rust > 0`: **100% agreement** |

Further checks:
- `la_tot` = 42 + 85 + 127 + 212 + 255 (**exact** for all origins).
- `la_damaged` = `la_tot` − class 42 (**exact**).
- No other pixel values occur.

The **documented damage classes** are therefore {85, 127, 170, 212, 255}. "Healthy pixels" means **class 42 only**, i.e. pixels the segmenter classified as healthy leaf. That is a segmentation label, not a biological or pathogen-free status.

**Correction to Phase 1 G1.1.** The 39 origins with PLACL > 0 but no class-85 pixel have pycnidia (class 212) only. PLACL includes pycnidia and excludes insect and rust pixels.

## P2. Frozen cohorts and subsets (defined before any new result; descriptive counts only)

| ID | Definition (at the origin image, from the aligned mask) | Origins | Leaves | Plots | Leaves with event | Censored leaves | Certain H3 origins (positives) | Ambiguous H3 |
|---|---|---|---|---|---|---|---|---|
| **C0 (primary)** | All eligible at-risk origins | 2,023 | 461 | 81 | 456 | 5 | 1,636 (817) | 372 |
| C1 (secondary) | No lesion-class pixels (85, 212) | 755 | 268 | 60 | 263 | 5 | 598 (170) | 152 |
| C2 (secondary, strict) | **No detected damage** (85, 127, 170, 212, 255 all 0) | 403 | 231 | 55 | 227 | 4 | 330 (43) | 69 |
| C3 (secondary) | All origins of leaves whose first image had no detected damage | 1,110 | 212 | 55 | 208 | 4 | 897 (384) | 201 |

- C2 is the "no-detected-damage-at-origin" subset. It is **not** pathogen-negative or infection-free: latent infection and segmenter false negatives are unmeasured.
- Subsets are **secondary** analyses. They are evaluated on held-out predictions from models fitted on the full C0 folds; nothing is refitted on subsets.
- **Subset survival metric:** the held-out interval log-likelihood averaged per interval, over intervals whose start origin is in the subset. This requires interval-level outputs, which Stage G fits save.

## P3. Inference hierarchy (frozen)

**Estimand.** The difference in mean held-out log-likelihood per leaf (nats) between two models on identical leaves and folds. Under grouped CV, each leaf's value is averaged over 5 repeats.

| Level | Method | Resampling unit / dependence handled | Notes |
|---|---|---|---|
| 1 | Plot-cluster bootstrap, B = 2,000, percentile 95% CI and two-sided p | Plots (81). Leaves within plots are correlated. | As registered in Stage C |
| 2 | **Two-way (plot × imaging-date) pigeonhole bootstrap** on interval-level Δ log-likelihood | Plots and imaging dates resampled independently. Each interval is weighted by (plot multiplicity) × (start-date multiplicity). B = 2,000. | Handles crossed dependence: plots × 53 shared imaging dates. Its estimand is the *mean per interval*, so it acts as a check on sign and CI, not as a different effect size. Method: Owen's pigeonhole bootstrap for crossed random effects. **The citation will be verified before any manuscript use.** |
| 3 | Nadeau–Bengio corrected resampled t | 25 fold-level Δ values; variance × (1/25 + n_test/n_train); df 24 | Accounts for overlapping training sets |
| 4 | Holm | Over the **complete pre-specified primary family** (P4), separately for each of levels 1–3 | — |

**Classification rule:**
- "**Statistically supported**": the Holm-adjusted p < 0.05 at levels 1, 2 **and** 3, with the same sign.
- "**Inconclusive**": the levels disagree.
- "**Not supported**": no level rejects.
- "**Equivalent**": the 90% plot-bootstrap CI lies within ±0.03 nats per leaf (descriptive).
- LOYO is descriptive only.
- Statistical support is reported separately from practical forecasting value (G3).

## P4. Stage G primary comparison family (9 contrasts; grouped CV; C0; B1_tv; decoupled inner 9 × 6 grid; frozen fold map)

New covariate sets:

| Set | Content |
|---|---|
| Y | Calendar + year dummy |
| R42 | The 29 hand-crafted RGB features recomputed on class-42 pixels only (same definitions, including change since the previous origin and the history flag) |
| Dmg | log1p fractions of classes 85, 127, 212 and 255 in the leaf, plus `n_pycn > 0`, at t0 |

Compound sets are concatenations. DDmg = D + Dmg.

| ID | Contrast | Question |
|---|---|---|
| GP1 | R − cal | The historical headline, re-estimated |
| GP2 | YR − Y | RGB beyond season identity (G1-E3) |
| GP3 | DR − D | RGB beyond design (historical #4) |
| GP4 | R42 − cal | Healthy-pixel RGB vs calendar |
| GP5 | YR42 − Y | Healthy-pixel RGB beyond season |
| GP6 | DR42 − D | Healthy-pixel RGB beyond design |
| GP7 | DDmgR − DDmg | Whole-leaf RGB beyond existing detected damage (G1-E2) |
| GP8 | DDmgR42 − DDmg | Healthy-pixel RGB beyond existing detected damage |
| GP9 | Dmg − cal | Existing detected damage vs calendar |

**Descriptive, not tested:**
- R − R42 and DR − DR42 (90% CI vs ±0.03);
- R − Y, Y − cal;
- every contrast in LOYO;
- subset metrics C1–C3.

## P5. Revised pass/fail criteria

**G1-E1 (healthy-pixel RGB).** Decision on GP5, GP6 and R − R42:
- "Signal from **segmenter-healthy tissue colour**": GP5 **and** GP6 statistically supported, **and** R − R42 equivalent (±0.03).
- "**Damage-pixel driven**": GP2 or GP3 statistically supported, **while** R42 − cal and YR42 − Y are equivalent to 0 or not supported.
- Otherwise "**mixed / inconclusive**".

**G1-E2 (beyond existing damage).**
- GP7 (or GP8) statistically supported → RGB adds information beyond detected damage.
- 90% CI of GP7 within ±0.03 → does not add.
- Otherwise inconclusive.
- Subsets C1–C3 are descriptive, reported with counts, positives, PR-AUC and BSS (with bounds) and the subset interval log-likelihood.

**G1-E3 (season).**
- The share of the image gain attributable to season = 1 − GP2/GP1 (descriptive, plot-bootstrap CI).
- GP2 statistically supported is required before the RGB effect can be described as beyond season identity.

**Overall RGB classification** (doc 17): one of independent predictive signal / existing-damage detection / calendar or phenology proxy / mixed / insufficiently identifiable. "Independent" requires GP5, GP6 and GP8 all statistically supported.

**G3-E1 (forward chaining).** Forecasting is "**supported**" only if, for model R (and separately R42 and DR):
- (a) BSS against the training-only base rate > 0 with a 95% plot-bootstrap CI excluding 0 at ≥ 2 evaluable cutoffs in **each** season;
- (b) Δ log-likelihood (R − cal) > 0 with CI excluding 0 at those cutoffs;
- (c) calibration slope in [0.5, 2].

A cutoff is **evaluable** only if the training window holds ≥ 10 events (2024/154 has 3, so it is pre-declared not evaluable but still reported). Otherwise: "**not established**".

**G6-E1 (heading vs calendar).**
- The heading − calendar gain > 0 with CI excluding 0 at **all three** common λ_spl, in both LOYO directions → "consistent with a phenological offset (retrospective)".
- The gain within ±0.03, or CI including 0, at the common λ_spl → "smoothing artefact".
- Otherwise inconclusive.

**G4-E1.**
- The primary outcome stays ≥ 1,000 px, interval-censored.
- Sensitivity only: (a) exclude leaves whose event interval is > 5 days and > 3 days, fitted separately; (b) the ≥ 100-pixel threshold.
- Report the change in R − cal and cal/R log-likelihood. No pass/fail; reported as robustness.

## P6. Experiment specifications

**Common to every run:**
- outputs under `runs/recovery_v2/stageG/<family>/`, one pickle per task, atomic writes, resumable;
- interval-level and leaf-level held-out log-likelihood and origin-level predictions (H3/H5/H7) saved;
- seeds as in Stage C (SEED = 20261211, inner `rng(SEED + 1000)`);
- frozen fold map;
- one family at a time;
- runtime, task counts, failures, retries and output SHA-256 recorded.

**Reproduction gate (before G1):** refitting cal, D, R and DR with the new runner must reproduce the Stage C fits (the same selected pair, and per-leaf log-likelihood within 1e-6).

### G1 family (G1-E1 + G1-E2 + G1-E3), 14 sets × 27 outer fits = **378 tasks**

**Sets:** cal, Y, D, R, YR, DR, P (reference refits with interval-level outputs), R42, YR42, DR42, Dmg, DDmg, DDmgR, DDmgR42.

**Features:**
- the new module `src/recovery_v2/images_g.py` computes R42 by calling the historical extractor's statistics on class-42 pixels only, as a pixel selection rather than zeroed pixels;
- Dmg comes from `origin_mask_classes.csv`;
- per-origin excluded-pixel counts and proportions are recorded;
- an origin with zero class-42 pixels gets NaN, and its handling is defined before the run (expected count reported; none are expected because leaf pixels are ≥ 99.7%).

**Compute:** about 13 task-hours, **≈ 40 min wall time** on 20 workers.

### G3 family (G3-E1)

**Model:** the new class `TVModelG(TVModelC)`, with a constant-hazard tail. For u > t_last (the end of the last training interval), s(u) = s(t_last).

**Training window per season and cutoff (154 / 157 / 160):**
- intervals of training plots with t_b ≤ cutoff;
- inner GroupKFold(5) over training plots for (λ_cov, λ_spl) on the same 9 × 6 grid;
- no recalibration step.

**Test:** test-plot origins with t0 ≥ cutoff and their intervals.

**Baselines, all training-only:**
- (i) base rate for horizon k = prevalence among training-plot certain origins with t0 + k ≤ cutoff;
- (ii) the cal model itself (calendar hazard with the constant tail);
- (iii) for 2024 only: the previous-season model (cal fitted on all of 2023 with its own inner CV, constant tail).

**Sets:** cal, D, R, DR, R42.

**Metrics** at H3/H5/H7 on certain origins, with ambiguous bounds:
- held-out log-likelihood;
- Brier, and BSS against (i);
- PR-AUC, ROC-AUC;
- calibration intercept and slope;
- test cohort counts.

**Size:** 2 seasons × 3 cutoffs × 5 sets = 30 tasks, plus 1 previous-season fit.

**Leakage checks:** a test asserts that the training data used for each fit contain no interval with t_b > cutoff and no test-plot leaf; the baseline is computed from training rows only.

**Compute:** ≈ 1 task-hour, **≈ 10 min wall time**.

### G6 family (G6-E1)

**Design:**
- time scale {calendar, heading};
- λ_spl ∈ {0.01, 1, 100} (common to both time scales);
- λ_cov fixed at the Stage C median (cal: none needed; DR: 10);
- sets cal and DR;
- protocols: grouped CV (25 folds) and LOYO (2).

**Complete-case heading cohort only** (378 leaves, 1,704 origins); no imputation, because the imputation leaked test-plot information (F13).

**Size:** 2 × 3 × 2 × 27 = **324 single fits**, < 5 min.

**Availability assessment:** for each season, the number and share of origins with t0 ≥ plot heading date, i.e. where heading is already known at the origin.

### G4 family (G4-E1), fixed penalties as Stage D S0 (cal 1000/0.01; R 1/1)

**(a) Narrower-interval restrictions:** exclude leaves whose event interval is > 5 d (64 leaves), and separately > 3 d (71 leaves).

**(b) ≥ 100-px threshold.** The event is the first image whose aligned mask has ≥ 100 class-85 pixels. The first counted-lesion image is assumed to qualify; that assumption is recorded. Leaves whose first image already has ≥ 100 px are excluded.

**Reported:** how many events, censored leaves, event intervals and origins change.

**Size:** 3 variants × 2 sets × 27 = 162 single fits, < 10 min.

## P7. Code and tests (approved; historical modules untouched)

| New file | Purpose |
|---|---|
| `src/recovery_v2/images_g.py` | Class-42 pixel-selection feature extraction; excluded-pixel accounting |
| `src/recovery_v2/survival_g.py` | `TVModelG`: constant-hazard tail; training-window helpers |
| `scripts/recovery_v2/run_stageG_models.py` | Runner for the G1, G3, G4 and G6 families, plus the reproduction gate |
| `scripts/recovery_v2/run_stageG_analysis.py` | Contrasts and the inference hierarchy (levels 1–4) |
| `scripts/recovery_v2/verify_stageG.py` | Independent completeness check and recomputation |
| `tests/recovery_v2/test_images_g.py`, `tests/recovery_v2/test_survival_g.py` | See below |

**Required tests:**
- **Mask classes:** every class value maps as documented; an unknown value raises an error.
- **Empty healthy region:** returns NaN and a flag, never raises silently or yields 0.
- **Invariance:** changing excluded-class pixel colours leaves R42 unchanged.
- **Equivalence:** R42 equals the historical features when the mask contains only class 42.
- **Excluded-pixel counts:** recorded correctly.
- **`TVModelG`:**
  - predictions finite and in [0, 1];
  - hazard identical to `TVModelC` before the cutoff, equal at the cutoff, and constant beyond it;
  - no-future-information assertions for the training window and the baseline.

**Synthetic data** in tests is labelled synthetic.

## P8. Execution order and safeguards

1. **Backup.** Before any run, archive the uncommitted working-tree files and `runs/recovery_v2/` (279 MB) to `A:\PhytoQ_backups\pre_stageG_<timestamp>.zip`, outside the repository, and record its SHA-256.
2. **Code and tests.** Implement the new modules and tests; run the recovery_v2 tests.
3. **Integrity baseline.** Hash all historical outputs, to compare against at the end.
4. **G1 family.** Reproduction gate → smoke test → full run → verification. Then G3, G6, G4 in turn, never two families at once. Monitor resources as in Stage C.
5. **Analysis and verification.** Analysis, then independent recomputation (`verify_stageG.py`, separate code).
6. **Documents.** Docs 17–23, appending corrections to docs 10–12 (never rewritten).
7. **Final report for checkpoint-commit approval:** changed-file list, untracked-file list, test results and historical-output integrity report.

**Manuscript revision (G10)** starts only after the new evidence has been independently reconciled.

## P9. Clarifications approved before execution (appended 2026-12-13; supersede P3, P5 and P8 where they differ)

**P9.1 G3 forecasting metric.** At each season × cutoff and horizon k ∈ {3, 5, 7}, on the **identical** set of certain test origins:
- Brier scores:
  - BS_M = mean (p̂_M − y)² for model M;
  - BS_base = mean (b − y)², where b is the training-only base rate (P6 G3 baseline (i));
  - BS_cal for the calendar model (constant tail).
- Skill:
  - BSS_M = 1 − BS_M / BS_base. **Positive = M is better than the training base rate.**
  - **ΔBS(cal − M) = BS_cal − BS_M. Positive = M is better than the calendar model.**
  - ΔBSS(M − cal) = BSS_M − BSS_cal = ΔBS / BS_base. It has the same sign and is also reported.
- **Primary G3 test, for R (and separately DR and R42):**
  - BSS_M > 0 **and** ΔBS(cal − M) > 0;
  - each with a 95% plot-cluster bootstrap CI (test plots, B = 2,000) excluding 0;
  - at H3, at ≥ 2 evaluable cutoffs in each season;
  - plus calibration slope in [0.5, 2].
- Δ held-out log-likelihood is reported as secondary (it replaces criterion (b) of P5).
- Reported for every cutoff: BS_M, BS_base, BS_cal, BSS, ΔBS, calibration intercept and slope, test prevalence, training base rate, and the numbers of test origins, test leaves, test plots and training events.

**P9.2 Two-way (pigeonhole) bootstrap implementation.**
- For each resample b:
  - draw plots with replacement from the 81 plots, giving multiplicities w_p;
  - draw imaging dates **independently**, with replacement, from the unique imaging dates of the analysed intervals, giving multiplicities w_d.
- Each interval i belongs to exactly one plot p(i) and one start date d(i) and gets weight w_{p(i)} · w_{d(i)}.
- The statistic is Σ_i w_i Δℓ_i / Σ_i w_i, the weighted mean interval-level Δ log-likelihood.
- Plot and date are never pooled into one cluster factor, and intervals are never resampled individually.
- Each resample records the number of unique plots and unique dates drawn. Their distribution (min, median, max) is reported. With about 53 dates, about 63% are expected to be unique per resample.
- **Validation tests on labelled synthetic data:**
  - weights equal the product of the marginal multiplicities;
  - a statistic that depends only on plot gives the same variance as the one-way plot bootstrap;
  - a statistic that depends only on date gives the same variance as the one-way date bootstrap;
  - the variance under a crossed random-effects simulation is larger than under either one-way scheme.

**P9.3 Backup.**
- Location: `A:\PhytoQ_backups\`. If it is unavailable, **stop and report**; no alternative location.
- Contents:
  - the complete git working tree, including untracked and modified files (excluding `.git` objects, which are covered by a `git bundle` of all refs);
  - `runs/recovery_v2/`;
  - a `git_state.txt` with branch, HEAD, `git status`, `git log -20` and the stash list;
  - a SHA-256 manifest.
- Verification: every backed-up file's SHA-256 is compared with the source before any implementation. The originals are not moved or deleted.
- Raw data (`data/raw`, 2.9 GB) is already checksum-verified against the download manifests. It is re-downloadable and is listed in the manifest by reference, not copied. Processed crops (2.8 GB) can be regenerated.

**P9.4 Cohorts are distinct populations.** C0–C3 are not versions of one clean subset:
- C0: all eligible at-risk starting points;
- C1: no class-85 or class-212 pixels at the origin;
- C2: no detected damage at **that** origin image;
- C3: all origins of leaves whose **first** image had no detected damage. This is leaf-level selection: later origins of C3 leaves may carry damage.

C2 asks about the current image; C3 asks about the leaf's history. Every results table names the cohort and its definition.

**P9.5 Runtime.** The compute estimates are not deadlines. Verification completeness takes priority.

---

## P10. G1 execution record (appended 2026-12-13; conclusions NOT yet accepted, awaiting review)

**Before the run**
- **Backup:** `A:\PhytoQ_backups\pre_stageG_20261213_114717`
  - working tree (16,567 files), all-refs git bundle (verified), `git_state.txt`;
  - every file's SHA-256 matched the source.
- **Integrity baseline:** `runs/recovery_v2/stageG/integrity/baseline_sha256_pre_stageG_20261213_114717.tsv`.
- **New code:**
  - `src/recovery_v2/images_g.py`, `survival_g.py`, `inference_g.py`;
  - scripts `run_stageG_features.py`, `run_stageG_models.py`, `run_stageG_analysis.py`, `verify_stageG.py`, `stageG_reproduction_check.py`, `stageG_diag_resize_boundary.py`.
  - 25 new tests; recovery_v2 suite: **67 passed**. Historical modules were not modified.
- **Features** (`stageG/features/`):
  - 0 origins with an empty healthy region;
  - all 403 undamaged origins reproduce the historical features exactly (max abs. difference 0);
  - share of foreground canvas excluded: median 0.34%, p90 3.0%, max 38.7%; 1,620 origins have some exclusion.

**Resize boundary audit** (`stageG/diag/resize_boundary_summary.json`)
- With a nearest-neighbour resized mask (identical geometry, all classes valid), IoU of the mask with the RGB foreground is median 0.978.
- Class-42 pixels whose bilinear RGB footprint contains damage pixels: median 0.18% of class-42 canvas pixels, p90 1.6%, max 22%; this occurs in 1,617 origins.
- The images_g rule excludes all of these, plus an 8-px JPEG margin.
- A naive "nearest-neighbour class-42" rule would shift the std-type features by 0.35–0.68 SD **even on undamaged leaves**, because the mask edge differs from the RGB foreground edge. It was therefore not used.
- The images_g rule changes features only by 0.004–0.05 SD relative to the historical features.
- R42 remains "features of pixels labelled class 42 away from damage footprints", not healthy tissue.

**Run**
- 378 / 378 tasks, 0 failures, 0 retries.
- 6 tasks came from the reproduction gate (same code path), 372 were run.
- Wall time 41.1 min on 20 workers; 13.3 task-hours (median 123 s, max 286 s per task).
- Log: `stageG/g1_run.log`. The only warning was a joblib resource-tracker PermissionError at shutdown (temp-file cleanup), with no effect on outputs.

**Reproduction against Stage C** (`stageG/g1/reproduction_check.json`)
- 135 / 135 fits (cal, D, R, DR, P × 27) identical to Stage C main B1_tv:
  - selected pair, design columns, number of covariates, train and test leaf sets;
  - test origin sets, event and interval counts;
  - training objective, per-leaf log-likelihood and per-origin risks (all differences exactly 0).
- Feature cache unchanged; P equals PLACL; intervals rebuilt from the raw table are identical.

**Verification** (`verify_stageG.json`)
- Completeness ok.
- Primary family recomputed by separate code: Δ, requirement-1 CI, requirement-3 p and Holm all agree (≤ 5e-16).
- Requirement-2 pigeonhole re-implemented separately: agrees ≤ 1e-16; 0 unusable replicates; identical replicates across all nine contrasts.
- 2,018 intervals, 81 plots, **45** distinct interval start dates. P3 expected about 53 imaging dates; only 45 dates carry an at-risk origin.
- Per resample: 29 unique dates (median; range 21–35) and 51 unique plots (median).
- Historical integrity: 16,567 baseline files re-hashed. 0 missing; 1 changed: `.pytest_cache/v/cache/nodeids`, pytest's own cache.

**Deviations and corrections, all before results were interpreted**
- **(D1)** `run_stageG_models.py` was edited while G1 was running, in the G4 functions only:
  - table-based first-lesion area, because first-lesion masks are absent from the local download;
  - exact-time matching, because `np.isclose` matched images about 1 minute apart and produced a false below-threshold flag.

  The G1 code path is unchanged; the code SHA in the run meta is the version at launch. The exact reproduction confirms it.
- **(D2)** Two analysis bugs were found and fixed before reporting:
  - a pandas `axis` call;
  - the corrected t had grouped LOYO "fixed" fits as a 26th fold. It is now restricted to the 25 grouped-CV folds, with an assertion.
- **(D3)** Subset binary skill is reported as BSS relative to the calendar model rather than "BSS" against an unspecified reference. This avoids an outcome-derived (oracle) reference.
- **(D4)** Dmg uses log1p of fractions, which is numerically about the identity; the frozen definition was kept.
- **(D5)** The ≥ 100-px sensitivity counts **whole-leaf class-85 pixels in the aligned origin masks**, without a component-size or marker-polygon gate. It is a different construct from the detector's component rule and cannot reproduce it exactly.
  - Every counted first-lesion image has px(85+212) ≥ 1,000 in the ETH table (minimum 1,000.0); none is below 100, and the earlier flag was the D1 artefact.
  - Cohort: 174 leaves excluded (≥ 100 px at entry); 286 leaves, 284 events, 2 censored, 825 intervals, 827 origins.
  - Event earlier for 200 leaves (median 2.19 d), unchanged for 82; 2 leaves censored in the primary analysis become events.

## P11. G1 acceptance notes and G3 execution record (appended 2026-12-13)

**G1 accepted** by the user as the completed experimental record. Decisions:
- G1 is not rerun or expanded.
- All nine primary contrasts remain **inconclusive** under the three-part rule. Positive effect estimates are not statistically supported findings.
- Whole-leaf vs healthy-pixel equivalence is a diagnostic result, not proof of independent early-warning capability.
- C1 and C2 are descriptive secondary analyses.

**Display corrections**
- GP9's requirement-3 Holm-adjusted p is 4.5 × 10⁻⁵ (raw 5.0 × 10⁻⁶); it is displayed as **p < 0.001**, not 0.000.
- The G1 output CSV is not rewritten.

**Code versions**
- G1 used `run_stageG_analysis.py` SHA-256 `984a5197694c54d6877c341226e9649241b1b14683ee936733b461f7f0a02176`, preserved at `runs/recovery_v2/stageG/analysis/code_snapshot_G1/` together with the G1 versions of `verify_stageG.py` and `stageG_reproduction_check.py`.
- The later G3 version (`code_snapshot_G3/`, `7e6a0b27…`) changes only the calibration helper and the `g3()` section; the G1 functions are byte-identical apart from line endings (LF → CRLF).

**G3 run**
- 31 tasks: 26 completed, **5 recorded as not estimable** (2024 cutoff 154, all five sets).
  - Cause: in one inner CV fold (3 training events, 0.9-day window, 5 plots) the L-BFGS fit diverged to NaN coefficients, so every inner score was undefined.
  - This window had been pre-declared not evaluable (< 10 training events), so the decision rule is unaffected.
- **First attempt:** aborted by this exception after 7 tasks; those 7 pickles were kept (`g3_run.log`).
- **Second attempt:** the runner was changed to record a per-task `.failed.json` (error and traceback) instead of aborting, and completed the rest in 3.2 min (`g3_run2.log`, `g3_run_meta_20261213_130137.json`).
- Total task time 0.64 h.
- **Analysis-code corrections, made before the decision was read:**
  - **(a)** The calibration fitter was replaced. Undamped Newton steps overshot on near-constant forecasts (intercept −1.3e7); now bounded L-BFGS-B.
  - **(b)** Constant forecasts (prediction SD < 1e-9: every calendar-only model, because beyond t_last its hazard is constant) get slope, ROC-AUC and PR-AUC = undefined instead of float-noise values.
  - **(c)** Documented failed tasks are accepted and listed, never dropped.
  - The pass/fail decision was identical before and after these corrections.
- **Verification:**
  - training windows re-derived independently (tb ≤ cutoff, training plots only, interval and event counts) for all 25 fits;
  - base rates recomputed (max deviation 1e-16);
  - Brier, base Brier and BSS recomputed (max deviation 1e-16).
- **Integrity:** baseline files unchanged except docs 16 and the tracker (appended by me) and pytest's cache.

**G3 result (H3, pre-specified rule):** forecasting is **not established** for R, DR and R42; 0 passing cutoffs in either season.

## P12. G6 execution record (appended 2026-12-13)

**Run**
- 324 / 324 fixed-penalty fits, 0 failures, 0 retries; 29 s wall time on 20 workers (158 task-seconds); smoke test kept apart.
- Complete-case heading cohort: 378 leaves, 1,704 origins; no imputation.
- Test leaves: grouped CV 53–92 per fold; LOYO 2023→2024: 203; LOYO 2024→2023: 175.
- Code snapshot: `runs/recovery_v2/stageG/analysis/code_snapshot_G6/`.
  - `run_stageG_analysis.py` is identical to the G3 version (`7e6a0b27…`): the `g6()` function was frozen before the run and not edited.
  - The verifier gained `g6_check()`.

**Verification**
- The heading − calendar table was recomputed by separate code (max deviation 6e-16).
- All 42 Stage C `hd_cc` fits whose inner selection chose a G6 pair are reproduced exactly (max leaf log-lik difference 0).
- Historical integrity unchanged (only docs 16, the tracker and pytest's cache differ from the baseline).

**Result (pre-specified rule, LOYO, both directions, all three common λ_spl): inconclusive for both cal and DR.**
- The heading − calendar gain shrinks as λ_spl increases.
  - cal: 2023→2024 +0.37 / +0.14 / +0.05; 2024→2023 +1.43 / +0.43 / +0.08 (CI −0.18 to 0.29) at λ_spl 0.01 / 1 / 100.
  - DR: 2023→2024 +0.38 / +0.07 (CI includes 0) / +0.005 (CI includes 0); 2024→2023 +1.32 / +0.36 / −0.02 (CI includes 0).
- Within season (grouped CV) no CI excludes 0 at any λ_spl (Δ +0.013 to +0.041).

**Availability:** heading had already occurred by the origin day for 1,016 / 1,704 origins (59.6%; 2023: 647 / 1,017 = 63.6%; 2024: 369 / 687 = 53.7%). For the other 688 (40.4%) it is future information. Heading-relative time is therefore retrospective (explanatory), not a prediction-time covariate.

## P13. G4 execution record (appended 2026-12-13)

**Run**
- 162 / 162 fixed-penalty fits (cal 1000 / 0.01; R 1 / 1, as Stage D S0), 0 failures, 0 retries; 34 s wall time (239 task-seconds).
- Code snapshot: `code_snapshot_G4/`. Analysis and runner are unchanged since G3. The verifier gained `g4_check()`.

**Verification**
- Cohorts rebuilt independently from the raw table and origin masks; counts match exactly.
- R − cal contrasts recomputed (max deviation 2e-16).
- **Correction during verification:** the first verifier version disagreed by one leaf (`ESWW0090158_3`, whose first image time 164.6846875 lies on a rounding half-way point). The verifier's rounded lookup key failed there, while the runner's direct time comparison was correct. The verifier now matches times within 1e-6 d.
- Test suite: 67 passed. Integrity unchanged (only docs 16, the tracker and pytest's cache differ from the baseline).

**Cohorts (the primary outcome is unchanged: ≥ 1,000-px segmenter object, interval-censored, all intervals)**

| Variant (sensitivity only) | Leaves | Events | Censored* | Intervals | Origins |
|---|---|---|---|---|---|
| Primary | 460 | 456 | 4 | 2,018 | 2,023 |
| Exclude event intervals > 5 d | 396 (−64) | 392 | 4 | 1,936 | 1,941 |
| Exclude event intervals > 3 d | 389 (−71) | 385 | 4 | 1,863 | 1,868 |
| ≥ 100 class-85 px (whole-leaf, origin masks) | 286 | 284 | 2 | 825 | 827 |

\*Among leaves with at least one interval; the single-image leaf is excluded from every likelihood.

For the ≥ 100-px variant:
- 174 leaves are excluded (≥ 100 px already at entry).
- The event moves earlier for 200 leaves (median 2.19 d) and is unchanged for 82.
- 2 leaves censored in the primary analysis become events.
- No counted first-lesion image is below 100 px in the ETH table (minimum px(85+212) = 1,000).
- **Construct caveat (D5):** this counts whole-leaf class-85 pixels without a component-size or marker-polygon gate. It is not a reconstruction of the detector's rule, and it changes the cohort (the more damaged leaves at entry are removed) as well as the event time.

**R − cal (held-out log-lik per leaf, 95% plot-bootstrap CI)**

| Variant | Grouped CV | LOYO 2023→2024 | LOYO 2024→2023 |
|---|---|---|---|
| Primary, Stage D S0 (reference) | +0.151 (0.078, 0.221) | +0.574 (0.379, 0.753) | +0.643 (0.496, 0.771) |
| Exclude > 5 d | +0.256 (0.170, 0.338) | +0.846 (0.603, 1.059) | +1.961 (1.623, 2.267) |
| Exclude > 3 d | +0.288 (0.206, 0.361) | +1.008 (0.772, 1.212) | +2.171 (1.750, 2.649) |
| ≥ 100 px | +0.008 (−0.066, 0.073) | −0.761 (−1.727, −0.015) | −0.138 (−0.602, 0.300) |

**Reading (robustness, no pass/fail):**
- The image gain is larger when wide onset windows are removed.
- It disappears, and becomes negative across seasons, when the event is moved to an earlier whole-leaf lesion-pixel threshold on the less-damaged-at-entry cohort.
- This is consistent with the colour features tracking progression of already-present damage towards the detector's object gate. Cohort change and event-definition change cannot be separated in this variant.

## P14. Correction to Phase 1 §G7 (appended 2026-12-13)

The Phase 1 text gives the generalisation gap as "0.217 vs 0.128". That pair could not be traced to any Stage B output and is withdrawn.

The verified values (`runs/recovery_v2/stageB/stageB_fit_summary.csv`; grouped CV, additive mode) are:
- circuits 0.161–0.190 (q1 0.165);
- linear head 0.134;
- trig 0.152, trig8 0.130.

The 4-PC explained variance is verified at 0.683. The conclusion of G7 is unchanged. Doc 20 §5 uses the verified values.
