# Stage A — Scientific-Evidence and Reproducibility Audit (Stages 5–8)

Date: 2026-12-12. Branch `recovery/full-scientific-remediation`. Audited commit: `cc73955`. Nothing is committed.

## Scope and method

**No model was refitted and no experiment was run.** The audit worked as follows:

1. **Recomputation.** Key reported numbers were recomputed from the preserved raw artifacts with **independent code** (`scripts/recovery_v2/audit_recompute.py`). Average precision, rank AUC, stratified AUC, Brier skill and the plot-cluster bootstrap were re-implemented, and the Stage 5–8 analysis scripts were not imported.
2. **Full tables.** The complete numerical tables were rendered directly from the saved outputs (`scripts/recovery_v2/audit_tables.py` → `docs/recovery_v2/audit/APPENDIX_A/B/C_*.md`).
3. **Leakage check.** The nested λ selection was re-derived split by split to check for leakage.
4. **Clean checkout.** A clean checkout of `cc73955` was created in a scratch worktree to test what can be rebuilt from Git alone.

**Two deterministic data-preparation regenerations were performed.** They wrote only to scratch locations, never over the originals, and are disclosed in §D4.

**Artifacts produced by this audit** (all uncommitted):

| Artifact | Contents |
|---|---|
| `docs/recovery_v2/audit/recompute_vs_reported.csv` | 132 recomputed values against the reported ones |
| `docs/recovery_v2/audit/APPENDIX_A_STAGE6.md` | Complete 6b/6c/6d/6e/6f tables |
| `docs/recovery_v2/audit/APPENDIX_B_STAGE7.md` | All 99 Stage 7b comparisons |
| `docs/recovery_v2/audit/APPENDIX_C_STAGE8.md` + `stage8_lambda_per_fold_with_inner_objective.csv` | Selected λ per fold and the inner objective at every grid value |
| `docs/recovery_v2/audit/ARTIFACT_MANIFEST_runs_recovery_v2.csv` | 109 artifacts, SHA-256, size, timestamp, producer |
| `docs/recovery_v2/audit/CODE_PROVENANCE.csv` | Git blob of every recovery_v2 source file at `cc73955` vs the working tree |
| `scripts/recovery_v2/make_reference.py` | New script; regenerates the reference fold map and origin list (§D3) |

**Headline**

| | Result |
|---|---|
| Recomputed values | 132 |
| Matching the reports | 131 |
| Real discrepancies | 1 (the pycnidia share, §A0) |
| Tolerance used | ≤ 0.0015 for point estimates; ≤ 0.02 for independently bootstrapped CI bounds |

---

## Part A — Stage 6 evidence

### A0. Correction: the pycnidia share at onset

Docs 01 (L23), 02 (L120), 05 §8 (L342) and 14 (L110) state that "only 34% of first-lesion images show pycnidia" and use it as evidence that the *modelled event* is not Septoria-specific.

- **Where 34% comes from:** it is correct (0.340, n=1,024) for the first lesion image of **every leaf that ever shows a lesion**. That population includes the 568 leaves that were already lesioned at their first image. For those leaves the first lesion image is not an onset.
- **The modelled event:** for the onset images of the 461-leaf at-risk cohort (456 events), the share with `n_pycn > 0` is **0.763**. It is the same in both years.
- **Consequences:**
  - The statement is wrong for the modelled event.
  - The conclusion that the target is *segmenter-detected lesion or damage, not confirmed infection* still stands: pycnidia are also automated segmenter outputs, and the label is defined by `n_lesion`, not by pycnidia.
  - The specificity argument must be restated with 76%.
- **Action taken:** correction notes are appended to docs 01, 02, 05 and 14. The original text is unchanged.

### A1. How the eligible observations were selected (all counts recomputed)

| Step | Count | Rule | Source |
|---|---|---|---|
| Normalised observations | 11,768 images, 1,029 leaves | ETH 739194 `data_leaf.rds`, normalised | `data/processed/metadata/eth_739194_leaf_observations_normalized.csv` (tracked) |
| At-risk leaves | 461 | `n_lesion == 0` at the leaf's first image | `src/recovery_v2/cohort.py::build_samples` |
| Events | 456 (5 right-censored) | First image with `n_lesion > 0`; onset interval (L, R] | same |
| Origins | 2,023 in 81 plots | Every image of an at-risk leaf strictly before its first lesion image (`n_lesion = 0` at all origins: verified) | `runs/recovery_v2/recovery_v2_samples_full_cohort.csv` |
| Survival intervals | 2,018 rows, 460 leaves | Consecutive image pairs up to R. Gaps < 1e-6 days dropped. One censored leaf has a single image. | `src/recovery_v2/survival.py::interval_rows` |
| Evaluable k-day labels | H3 2,008 (817 positive); H5 2,001 (1,245); H7 1,996 (1,507) | Y=1 if R ≤ t0+k; Y=0 if still lesion-free at an image ≥ t0+k; otherwise censored (excluded) | `cohort.py::binary_label` |
| "Certain" subset | H3: 817 certain-positive, 798 certain-negative, 372 ambiguous, 36 no event | Ambiguous = L < t0+k < R | `cohort.py::interval_status` |
| **PLACL = 0 subset** | **755 origins** (401 in 2023, 354 in 2024; evaluable at H3: 398 / 352) | `placl == 0` at the origin image | `run_stage6e_confounding.py`; recomputed |

The PLACL=0 subset is a *post-hoc evaluation subset*. The models are fitted on all origins, and each subset is scored from the same predictions.

### A2. Complete numerical results

All tables are in `audit/APPENDIX_A_STAGE6.md`, rendered from the CSVs:

| Section | Contents |
|---|---|
| A1 | Log-likelihood, every 6b set, both survival models |
| A2 | 84 pairwise fold summaries |
| A3 | All 126 within-day matched rows |
| A4 | Calibration |
| A5 | PR-AUC / ROC-AUC / BSS / calibration gap for every 6e set × protocol × subset × horizon |
| A6 | Subset counts |
| A7 | All 6f pairwise comparisons, including PLACL / DQ / DN / DS / DX / DC |
| A8 | LOYO bootstrap |
| A9 | Within-day results for the day, day-within-PLACL=0 and day-within-treatment-0FI1 strata |
| A10 | Decision curve |
| A11–A12 | 6c diagnostics |

Selected headline values, each recomputed independently. Every row in `recompute_vs_reported.csv` names its source artifact and the document that reported it.

| Claim (B1_tv) | Reported | Recomputed | Source artifact |
|---|---|---|---|
| DR − D, Δ PR-AUC H3, grouped CV (share of folds better) | +0.042 (0.88) | +0.042 (0.88) | `stage6/stage6b_predictions.csv.gz` |
| DR − D, Δ log-lik, grouped CV | +0.117 | +0.117 | `stage6/stage6b_leaf_loglik.csv` |
| DP / DRP / DQ / DRQ, PR-AUC H3, CV | 0.664 / 0.698 / 0.676 / 0.704 | identical | `stage6/stage6e_predictions.csv.gz` |
| DR − D, Δ PR-AUC H3 on PLACL=0: CV / 2023→2024 / 2024→2023 | +0.012 / −0.105 / +0.020 | identical | stage6e predictions |
| DP − D, Δ log-lik, 2023→2024 [95% CI] | +0.338 [0.213, 0.464] | +0.338 [0.214, 0.462] | `stage6e_leaf_loglik.csv` |
| Image-predicted calendar: DC − D / DR − DC, Δ log-lik, CV | +0.045 / +0.072 | identical | stage6e log-likelihood |
| DC / DCR, PR-AUC H3, CV | 0.625 / 0.648 | identical | stage6e predictions |
| Within-day stratified AUC, CV r0, H3 (1,767 origins in strata) | DR−D +0.041 [0.007, 0.092]; DP−D +0.076; DS−D +0.090; DRP−DP +0.008; DRS−DS +0.009; DC−D +0.020 | identical point estimates; independent-bootstrap CIs within 0.02 | stage6e predictions |
| BSS of DR: CV 2024 H3 / CV 2023 H3 / 2023→2024 H3 / 2024→2023 H7 | 0.286 / −0.051 / 0.103 / −1.218 | identical | stage6b predictions |
| Images predict the season (year AUC) / within-year day (R²) | 0.94 / 0.35 | 0.942 / 0.350 (output table) | `stage6c_image_predicts_calendar.csv` (diagnostic model not refitted) |

**Corrected p-values:** Holm, given in each appendix table.
- 6d within-day: 21 tests per protocol × stratum.
- 6f within-day: 14 tests (7 pairs × H3, H7).
- 6f LOYO log-likelihood: 16 tests per protocol.

### A3. Does RGB contribute independently after matching or controlling for calendar and design?

**Answer: not established.**

| Evidence | Within season | Across seasons |
|---|---|---|
| Pooled, calendar + design in the model (DR − D log-lik) | +0.117 (λ=1, n.s.); +0.112 tuned, Holm-significant | 2023→2024: −0.007 (λ=1) / +0.170 tuned, but Δ PR-AUC −0.005 |
| Image-predicted calendar substituted for the images | About half of the RGB gain is reproduced by DC. DR − DC = +0.072 nats, within-day +0.021 [−0.010, 0.054] | Unstable |
| Same-day matched (calendar constant) | DR − D +0.041 [0.007, 0.092], Holm 0.20 (λ=1); +0.029 [−0.018, 0.089] tuned | 2023→2024 −0.007; 2024→2023 +0.032; both n.s. |
| After PLACL / segmenter adjustment, same day | DRP − DP +0.008; DRS − DS +0.009 (CIs span 0) | n.s. |
| PLACL = 0 origins | +0.012 PR-AUC | 2023→2024 −0.105 |

RGB improves pooled within-season fit beyond calendar and design. Same-day matched evidence for an independent RGB contribution is nominal at best (not significant after Holm), and it disappears once the segmenter's sub-threshold lesion pixels are accounted for. **This is an association; it is not causal evidence.**

### A4. Evidence by representation

| Representation | Within season | Across seasons | Same-day matched | Caveat |
|---|---|---|---|---|
| **PLACL / segmenter outputs** (P, Q, S) | Strongest single signal (DP − D +0.059 PR-AUC; DQ − D +0.163 nats, Holm*) | 2023→2024 DP − D +0.338*; 2024→2023 n.s. | DP − D +0.076*, DS − D +0.090* (CV); +0.151* / +0.159* in 2024→2023 | Produced by the **same segmenter that defines the label**, so it is a threshold-continuity measurement and partly circular. 62.7% of origins already have PLACL > 0. Sensitivity analysis only. |
| **Hand-crafted RGB (29)** | +0.042 PR-AUC, +0.117 nats (λ=1); mostly yellowing and change since the previous image | No discrimination gain | Nominal (above) | Encodes season (AUC 0.94) and day (R² 0.35) |
| **ResNet-18 (16 PCs)** | No better than RGB (E − R −0.100 nats, Holm*) | 2023→2024 collapse (DE − D −0.70*; tuned −0.09) | DE − D +0.034 (n.s.) | Season-identifying (AUC 0.945) |

---

## Part B — Stage 7 statistical audit

### B1. Why "66" and "30" differ (both verified)

`stage7b_pairwise.csv` has 99 rows, broken down as:

| Group | Rows |
|---|---|
| VQC vs the five classical heads (lin 18, mlp 18, trig 18, tanh 6, vqc_frozen 6) | **66** |
| VQC vs DR | 18 |
| VQC vs D | 9 |
| DR vs D | 6 |

- **"66"** is VQC vs classical heads: 17 significantly worse after Holm, 1 better, 6 equivalent.
- **"30"** is VQC vs the linear head (18) plus VQC vs DR at *matched* λ (12; the 6 rows comparing VQC λ=10 with DR λ=1 are excluded): 17 worse, 0 better, 2 equivalent.
- **The two sets overlap in the 18 linear-head rows.** Of the 17 "worse" results in the 30-set, 10 are linear-head rows also counted in the 66. The identical count of 17 is a coincidence.

**Correction (appended to doc 06): "17 of 30" double-counts.**
- In add mode, the linear head on 4 PCs is nearly collinear with the full linear RGB term. So "VQC vs lin|add" and "VQC vs DR" are near-duplicates: identical to 3 decimals for A1_tv (−0.074 / −0.074, −0.060 / −0.060, −0.160 / −0.159).
- **Holm sensitivity:** applying a single Holm correction across all 93 VQC comparisons gives:
  - classical heads: 11 worse, 0 better;
  - lin/DR at matched λ: 12 worse, 0 better.
- The qualitative verdict is unchanged; the reported counts were inflated.

### B2. Comparison definitions

- **Effect size:** mean per-leaf held-out log-likelihood difference A − B. Grouped CV uses repeat r0 pooled (460 leaves, each predicted once); 2023→2024 has 285 test leaves and 2024→2023 has 175.
- **Confidence intervals:** 95% and 90% plot-cluster percentile bootstrap, B=2000, seed 20261211.
- **p-values:** two-sided bootstrap sign test.
- **Holm families:** protocol × (survival model | mode | λ of A). Family sizes range from 1 to 7.
- Every row with all its columns is in Appendix B.
- Key values were recomputed independently and match, e.g. VQC add − DR, CV −0.075; VQC replace − lin, 2024→2023 −0.520; VQC add λ10 − trig, 2024→2023 +0.057.

### B3. Independence of the comparisons

**The comparisons are not independent.** Within a protocol:
- all comparisons use the same test leaves and the same training data;
- many share the same VQC fit;
- add-mode lin and DR are near-duplicates (B1);
- every grouped-CV leaf also appears in one LOYO test set.

Holm controls the familywise error under arbitrary dependence, so it is valid but conservative. The families were defined per protocol × configuration, not globally; the global sensitivity check is in B1. Fold-share statistics are descriptive.

### B4. The equivalence analysis

- **Rule as implemented:** "equivalent" if the 90% bootstrap CI lies inside (−0.05, +0.05) nats per leaf, i.e. a TOST-style test at α=0.05 per side. The flag was re-checked against the CI bounds: consistent in all 99 rows.
- **Was the margin pre-specified?** It is hard-coded in `run_stage7b_analysis.py`, last modified 14:23:17. That is before the Stage 7 outputs were written (14:39:00) and the file was not changed afterwards.
  - This is **timestamp evidence only**; the margin was not in a separate pre-registration document.
  - The ±0.05 value was not justified substantively at the time. In hindsight, it is about half the within-season RGB effect (0.10–0.12 nats).
- **Result:** equivalence holds in 6 of 66 head comparisons and 2 of 30 lin/DR comparisons. **Equivalence is not established in general.**

### B5. What the Fourier finding does and does not imply

**What it shows** (verified by tests: R² = 1, residual ≈ 1e-15): *this* circuit is exactly a 625-term trigonometric polynomial in its 4 angle inputs, with per-qubit frequencies ≤ 2.

**Implications:**
1. A classical model with that basis can represent *any function this circuit family can express*.
2. Any advantage of this circuit could therefore come only from inductive bias or optimisation behaviour, not from inaccessible expressivity.
3. The empirical comparisons test exactly that, and find none.

**What it does not show:** it does **not** prove that every quantum model is useless. Representability says nothing about:
- sample efficiency;
- training dynamics;
- circuits whose basis size grows exponentially with qubits or depth (where classical enumeration becomes infeasible);
- kernels or observables that are hard to estimate classically;
- data with quantum structure.

These conclusions apply to the tested 4-qubit, 2-layer, re-uploading, ring-CNOT circuit with Z readout.

### B6. Are the conditions equivalent across models?

| Aspect | Status |
|---|---|
| Origins, intervals, targets, metrics | Identical. Asserted in `run_stage7_quantum.py` (origin list and fold map equal to the reference) |
| Folds | Identical (asserted); references reproduce Stage 6b to 7.5e-8 |
| Head inputs | All six heads use the same fold-fitted 4 PCs (68% of variance) |
| **Input information vs references** | **Not equal.** In *replace* mode the heads see 4 PCs, while DR sees all 29 features. So "VQC replace vs DR" mixes architecture with input information; "VQC replace vs lin replace" is the input-matched contrast. In *add* mode both see the full RGB. |
| Optimisation budget | **Not equal.** Heads get 5 initialisations with selection by training loss. References are single convex fits. This favours the heads, not the references. |
| Parameter counts | VQC 24 effective vs trig 24, mlp 28, lin/tanh/frozen 12. Reported. |

---

## Part C — Stage 8 regularisation audit

### C1–C2. Per-fold λ and the inner objective

`audit/APPENDIX_C_STAGE8.md` and `stage8_lambda_per_fold_with_inner_objective.csv` cover all 621 model × set × outer-fold selections. For each one they give the selected λ, the inner objective at all 7 grid values, the neighbours of the selected value, and the gap between the best and second-best value.

The inner objective is **flat**:
- the median gap between the best and second-best λ is 0.0041 nats per leaf;
- 55% of selections have a gap below 0.005.

### C3. Boundary selections

127 of 621 selections (20.5%) fall on a grid edge: 83 at the upper bound (100) and 44 at the lower bound (0.1).

| Covariate set | Selections at a boundary |
|---|---|
| cal | 31 of 54 at the lower bound |
| E | 27 of 54 (17 upper, 10 lower) |
| Weather sets | 11–18 of 54 each, at the upper bound |
| DP | 14 of 27 |
| D, R, DR | ≤ 2 of 54 each |

By protocol, 2023→2024 has 15 of 23 selections at a boundary.

At the boundary, the median objective gain over the neighbouring grid value is 0.006 (upper) and 0.008 (lower) nats per leaf, so the optimum may lie outside the grid. **No grid expansion was made** (Part C6). Any change needs a separate proposal.

### C4. No outer-test leakage (verified)

All 135 inner splits (27 outer folds × 5) were re-derived:
- inner training and inner test leaves are subsets of the outer-training leaves;
- inner folds are plot-disjoint;
- outer train/test sets are leaf- and plot-disjoint;
- for LOYO, the inner folds lie within the single training season.

Also confirmed:
- ResNet PCA, covariate standardisation and design factor levels are fitted on the respective training set only (`survival.py` L60–64, L185; `run_stage8_lambda_nested.py::zfun`).
- The λ=1 refits reproduce Stage 6 (≤ 2.2e-4).

### C5. Consequences of one λ for both shrinkage and smoothness

`TVModel` multiplies a single λ by (‖design coefficients‖² + ‖covariate coefficients‖² + ‖second differences of the spline‖²).

| Situation | What happens | Example |
|---|---|---|
| Sets with many or noisy covariates | λ is pushed up, which also oversmooths the calendar baseline | Weather sets, E |
| Calendar-only | λ only controls roughness and is pushed to the lower bound | cal |
| Inner CV within one season picks a weak penalty | Both effects reverse | 2024→2023 cal / D / R / E lose 0.15–0.58 nats |

- Tuned contrasts between sets therefore mix "more covariate shrinkage" with "a different baseline shape". The 2024→2023 tuned DR − D (+0.631) is an example: D's baseline was fitted at λ=0.1 and DR's at λ=1.
- Decoupled penalties (λ_cov, λ_spline) would separate these effects. That is a **model-specification change requiring a new pre-registration**, and it was not made.

---

## Part D — Reproducibility package

### D1–D2. Inventory: committed vs local only

| Item | Location | In Git? | Notes |
|---|---|---|---|
| recovery_v2 source, scripts, tests, docs | `src/`, `scripts/`, `tests/`, `docs/recovery_v2/` | **Yes** (`cc73955`) | The 3 audit scripts and audit docs are new and uncommitted |
| Shared dependencies | `src/recovery/r1.py`, `src/data/{image_loader,weather_loader,resnet_cache}.py`, `src/evaluation/metrics.py`, `scripts/align_weather.py` | Yes | |
| Observation table (the label source) | `data/processed/metadata/eth_739194_leaf_observations_normalized.csv` | Yes | sha256 a73adbe1… |
| Raw images and masks | `data/raw/longitudinal/eth_739194/` (4,046 files, 2.7 GB) | **No** (gitignored) | Downloadable (ETH 739194, CC BY 4.0). Extra-leaf download manifest `data/raw/recovery_v2_download_manifest_extra_leaves.json` is untracked. |
| Weather sources | `data/raw/metadata/eth_739194/weather_covariates.csv`, `data/processed/weather/meteoswiss_klo_2022_2024.csv` | **No** | Needed for Stage 4 weather and every W set |
| Cohort table, feature caches, weather summaries | `runs/recovery_v2/{recovery_v2_samples_full_cohort.csv, feature_cache/*, stage4/*.npz}` | **No** | |
| All Stage 5–8 predictions, log-likelihoods, analyses, logs, reference | `runs/recovery_v2/**` (109 files, 146.6 MB) | **No** (`runs/` gitignored) | Single local copy. **Risk.** |
| Environment specification | `requirements.txt` | Yes, but **incomplete** | Missing torch, scikit-learn, pennylane, scipy, joblib, lightgbm, tabulate. Versions used (recorded here): Python 3.13.9, torch 2.13.0 (CPU), scikit-learn 1.7.2, pennylane 0.45.1, numpy 2.4.6, pandas 2.3.3, scipy 1.17.1, joblib 1.5.2, lightgbm 4.7.0 |

### D3. Checksums and code commit per run

- **Checksums:** SHA-256 for all 109 artifacts is in `audit/ARTIFACT_MANIFEST_runs_recovery_v2.csv`, with the producing script for each.
- **No run log records a commit hash.** Every run was executed from the uncommitted working tree before `cc73955` existed.
- **Evidence that `cc73955` is nonetheless the effective code for every run:**
  - The Git blob of every recovery_v2 source file at `cc73955` equals the working tree (`CODE_PROVENANCE.csv`).
  - Every producing script and module was last modified **before** its outputs were written (e.g. `quantum_surv.py` 14:21 < Stage 7 outputs 14:39; `run_stage8_lambda_nested.py` 15:09 < 15:22).
  - This is strong circumstantial evidence, not a recorded guarantee.
- **Exceptions:**
  1. `runs/recovery_v2/reference/*` and the tuned section of `classical_reference.json` were written by **inline session commands**, not by a committed script.
     - The fold map and origin list are now regenerable with `scripts/recovery_v2/make_reference.py` (uncommitted). Its scratch output is **byte-identical** to the originals (SHA-256).
     - The JSON remains hand-assembled.
  2. `runs/recovery_v2/data_quality/{cohort_survival_summary.json, leaf_event_table.csv, empirical_daily_hazard_by_doy.csv}` were produced at 10:54. That was **before** the seconds fix to `frac_doy` (12:05), so they may differ at the level of seconds-scale timing for the 7 duplicate image pairs. Not re-run.

### D4. Can a clean checkout regenerate the result tables?

| Step | Clean checkout of `cc73955` (scratch worktree) | Status |
|---|---|---|
| Compile all recovery_v2 modules and scripts | `py_compile`, all files | **Passed** |
| Unit tests | `tests/recovery_v2`: 17 passed | **Passed** (synthetic data; no local inputs needed) |
| Cohort and label table | `run_stage3_labels.py` from the tracked observation table | **Regenerated byte-identically** (SHA-256 8281dece… matches). Data preparation only, written inside the scratch worktree. |
| Reference fold map and origins | `make_reference.py` → scratch | **Byte-identical** |
| Image features, ResNet embeddings | Need the 2.7 GB raw images (not in Git) | **Blocked by missing data** in a clean checkout; downloadable |
| Weather summaries | Need two untracked weather CSVs | **Blocked by missing data** |
| Stage 5–8 model outputs | Need the feature caches above and re-running the experiments (≈ 16 min Stage 7, 12 min Stage 8, plus Stages 5–6) | **Not demonstrated.** Not re-run (no new experiments without approval) |
| Stage 6–8 result tables from preserved predictions | Independent recomputation: 131 of 132 values reproduced from `runs/recovery_v2` | **Verified from raw artifacts**, but only on this machine |

**Conclusion:** the code is preserved and the tables are reproducible *from the local preserved outputs*. Full regeneration from a clean checkout has **not** been demonstrated. It depends on untracked raw images, weather files and caches, and on re-running the experiments.

### D5. Missing items and undocumented manual steps

1. **[Blocker]** The Stage 5–8 outputs exist only locally, are gitignored, and have no backup.
2. **[Blocker]** `requirements.txt` does not list the scientific stack used.
3. The weather CSVs and the extra-leaf download manifest are untracked, and their provenance and licence are not documented in recovery_v2.
4. The reference JSON was hand-assembled (inline session commands).
5. No run records its git commit, environment or start/end time in a machine-readable log.
6. The `data_quality` cohort summaries predate the `frac_doy` seconds fix.
7. The 6c image→calendar diagnostic models were not refitted. Their values are verified only against the saved output table.
8. A scratch git worktree of `cc73955` was left at `<user-home>\AppData\Local\Temp\claude\s\311077845071\scratchpad\wt_cc73955` (no deletions were made). Remove it with `git worktree remove` when convenient.

---

## Claim-to-evidence matrix

All runs share the same dataset, ETH 739194 → `eth_739194_leaf_observations_normalized.csv` (tracked) → `recovery_v2_samples_full_cohort.csv`. Experiments use the frozen fold map. "Raw output" is under `runs/recovery_v2/`.

| # | Claim | Experiment / code | Raw output | Statistical analysis | Documentation | Verification |
|---|---|---|---|---|---|---|
| 1 | At-risk cohort of 461 leaves, 456 events, 2,023 origins | `cohort.py`, `run_stage3_labels.py` | `recovery_v2_samples_full_cohort.csv` | counts | 02, 14, 05 §1 | Raw + clean-checkout regeneration |
| 2 | Target = first segmenter `n_lesion > 0`; 76.3% of onsets have pycnidia | `cohort.py` | observation table | proportion | **corrected** in 01/02/05/14 (34% was a different population) | Raw |
| 3 | Interval designs beat naive logistic within period | `run_survival_design_validation.py` | `survival_design/*` | fold log-likelihood | 14 | Verified only from existing output tables (not recomputed in this audit) |
| 4 | Images encode season and day | `run_stage6c_image_interpretation.py` | `stage6/stage6c_image_predicts_calendar.csv` | grouped-CV R² / AUC | 05 §3.1 | Partially verified |
| 5 | Pooled within-season RGB gain over calendar + design | 6b, 8 | `stage6b_*`, `stage8_*` | fold shares; plot bootstrap; Holm (Stage 8) | 05 §2, 07 §B3 | Raw (recomputed) |
| 6 | No established independent RGB effect after same-day matching / PLACL | 6e/6f, 8b | `stage6e_predictions`, `stage8_predictions` | stratified AUC, plot bootstrap B=1000, Holm | 05 §4.1, 07 §B3 | Raw (recomputed) |
| 7 | About half of the RGB gain is reproduced by the image-predicted calendar | 6e (DC, DCR) | `stage6e_leaf_loglik.csv` | fold Δ log-likelihood | 05 §3.2 | Raw (recomputed) |
| 8 | PLACL / segmenter is the strongest signal but circular | 6e/6f | `stage6e_*` | Δ log-likelihood, LOYO bootstrap, stratified AUC | 05 §4.2–4.4 | Raw (recomputed) |
| 9 | Image gain vanishes on PLACL=0 leaves | 6e/6f | `stage6e_predictions` (`placl0`) | fold Δ PR-AUC | 05 §4.3 | Raw (recomputed) |
| 10 | ResNet no better than RGB; collapses 2023→2024 | 6b, 8 | `stage6b_leaf_loglik`, `stage8_*` | fold Δ, bootstrap, Holm | 05 §2, 07 | Raw (recomputed) |
| 11 | Weather harmful across seasons | 6b, 8 | `stage6b_*`, `stage8_*` | LOYO bootstrap | 05 §2, 07 | Raw |
| 12 | Models useful for within-season ranking only; poorly calibrated across seasons | 6d, 8b | `stage6d_calibration.csv`, `stage8b_summary.csv` | BSS with bootstrap CI; calibration slope | 05 §5, 07 §B4 | Raw (recomputed BSS) |
| 13 | Simulated VQC gives no benefit over matched classical heads | 7, 7b | `stage7_leaf_loglik.csv.gz`, `stage7b_pairwise.csv` | plot bootstrap B=2000; Holm per family; global-Holm sensitivity | 06 §4, this audit §B | Raw (recomputed); counts corrected |
| 14 | VQC trains but overfits and is seed-sensitive | 7 | `stage7_fit_diagnostics.csv`, leaf log-likelihoods | medians / SDs | 06 §4.4 | Raw (recomputed) |
| 15 | Circuit = finite Fourier series; last-layer RZ inert; simulator = PennyLane | `quantum_surv.py`, tests | test results | exact numerical checks | 06 §2 | Reproduced in a clean checkout (tests pass) |
| 16 | Nested λ improves within-season fit; reference re-frozen | 8, 8b | `stage8_*`, `reference/classical_reference.json` | plot bootstrap, Holm | 07 | Raw (recomputed); boundary and coupling caveats |

## Verification classification and manuscript readiness

| Conclusion | Classification | Manuscript use |
|---|---|---|
| Cohort counts (1,029 / 461 / 456 / 2,023 / 81 plots / 755 PLACL=0) | Verified from raw artifacts; cohort table regenerable from a clean checkout | **Ready** |
| Pycnidia at onset | **Corrected:** 76.3% at at-risk onsets (34% applies to all leaves' first lesion image) | Ready with the corrected number |
| Images encode season and day (AUC 0.94, R² 0.35) | Partially verified (output table matches; diagnostic not refitted) | Ready, labelled diagnostic |
| Within-season RGB gain over calendar + design (pooled) | Verified from raw artifacts (λ=1 and tuned) | **Ready** |
| RGB contributes independently after same-day matching | Verified that it is **not established** | **Ready as a negative / uncertain finding** |
| PLACL / segmenter dominates same-day discrimination | Verified from raw artifacts | Ready, with the circularity caveat |
| Image gain vanishes on PLACL=0 leaves | Verified from raw artifacts | Ready |
| ResNet not better than hand-crafted RGB | Verified from raw artifacts | Ready |
| Weather harmful across seasons | Verified (λ=1 and tuned) | Ready (exploratory) |
| Cross-season RGB log-likelihood gain 2023→2024 (tuned +0.170) | Verified numerically; discrimination unchanged; driven by penalty choice | **Provisional:** a calibration/shrinkage effect, depends on λ |
| Tuned 2024→2023 contrasts | Verified numerically; confounded by the coupled λ (C5) | **Not usable** |
| Calibration findings | Verified from raw artifacts | Ready |
| VQC no better than matched classical heads | Verified; counts corrected (B1) | **Ready** with corrected counts and global-Holm sensitivity |
| VQC equivalence | Verified *not* established | Ready as stated |
| Circuit facts (simulator = PennyLane, dead RZ, Fourier form) | Verified by passing tests in a clean checkout | Ready (scoped as in B5) |
| Tuned classical reference and λ choices | Verified, but 20.5% at a boundary and the objective is flat | **Provisional** (grid and coupling open) |
| Full regeneration from a clean checkout | Not demonstrated (missing data, caches, reruns) | Must be disclosed |

## Approval needed

Each item below is a decision for you. None has been done.

1. Re-run any experiment, e.g. a full regeneration of Stages 5–8 in a clean environment. Estimated ≈ 1 h CPU plus image download.
2. Commit the audit artifacts, the corrected notes, and `make_reference.py`.
3. Extend `requirements.txt` / add a lock file.
4. Back up or track the `runs/recovery_v2` outputs (146.6 MB; licence check needed for derived image features).
