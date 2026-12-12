# 07 — Pre-registered Re-selection of the Ridge Penalty λ (recovery_v2, follow-up to doc 06 §5)

Date: 2026-12-12. Branch `recovery/full-scientific-remediation`. Nothing is committed.

## Part A — Protocol

Approved by the project owner on 2026-12-12 ("Yes, re-select λ"). This part was written **before any nested-selection result existed** and is not edited afterwards. Any deviation is listed in Part B §B0.

### A1. Motivation

Doc 06 §5 found that λ=10 improved held-out log-likelihood over the frozen λ=1 for every Stage 7 head, in every protocol. That observation came from the test folds, so it **must not** be used to pick λ. Instead, λ is re-selected for every model by nested cross-validation that uses training leaves only.

### A2. What λ controls

In `TVModel`, one λ multiplies the sum of three penalties:
- squared design coefficients;
- squared image or covariate coefficients (on standardised covariates);
- squared second differences of the calendar log-hazard spline.

This coupling is kept as is; it is the model as specified in doc 14. λ is selected **per survival model × covariate set × outer fold**.

### A3. Grid and selection rule

- **Grid:** λ ∈ {0.1, 0.3, 1, 3, 10, 30, 100}. Fixed in advance and log-spaced.
- **Inner CV:**
  - Within the outer-training leaves, use `GroupKFold(5)` on plots.
  - Plots are permuted with `np.random.default_rng(20261211 + 1000)`.
  - For the LOYO protocols, the inner folds therefore lie within the single training season.
- **Criterion:** mean inner held-out interval log-likelihood per leaf, pooled over the 5 inner test folds.
- **Choice:** the λ with the highest criterion. If values are within 1e-9, the larger λ wins.
- **Refit:** fit on all outer-training leaves with the selected λ, then evaluate once on the outer test leaves.
- **ResNet PCA:** the 16-component PCA is refitted on each inner-training set, and on the outer-training set for the refit.
- **Nothing is selected on outer test data.** No other hyperparameter changes: spline knots, horizons, covariates and folds are all as frozen in `runs/recovery_v2/reference/`.

### A4. Models re-fitted

| Survival model | Covariate sets |
|---|---|
| B1_tv and A1_tv | cal, D, R, E, DR, DE, EXPL_W, EXPL_RW, EXPL_DRW (the 8 required configurations, plus calendar only) |
| B1_tv | DP, DQ, DRQ, DS, DRS (segmenter sensitivity, doc 05 §4.2) |

The image-predicted-calendar set (C) and the feature-group ablations are not re-fitted. They are diagnostic and need a nested image→calendar model; λ=1 results stand for them, labelled as such.

### A5. Pre-specified analyses

1. Distribution of selected λ per model × covariate set × protocol.
2. **Tuned vs λ=1, per covariate set:**
   - Δ held-out log-likelihood per leaf, with a plot-cluster bootstrap (B=2000) on the grouped-CV repeat r0 pooled and on each LOYO direction.
   - Fold shares across the 25 CV folds.
3. **The doc 05 comparisons, repeated on the tuned models:** DR−D, R−cal, DE−D, E−R, DR−DE, EXPL_DRW−DR, EXPL_W−cal, DQ−D, DRQ−DQ, DS−D, DRS−DS.
   - Held-out log-likelihood with the same bootstrap and Holm correction within protocol × model.
   - PR-AUC H3/H5/H7 on the all, certain and PLACL=0 subsets.
   - Brier skill score; calibration intercept and slope.
   - Within-day stratified AUC (H3, H7; plot bootstrap B=1000).
   - Net benefit.
4. Within season, 2023→2024 and 2024→2023 are always reported separately.

### A6. Decision rules, fixed in advance

- **The tuned models become the primary classical results** for docs 05 and 06 *only if* selection is fully nested as above. The λ=1 results remain reported and are labelled "λ fixed a priori (historical)".
- **Doc 05 §6 modality decision:**
  - Revisited *only if* a tuned comparison reverses sign with a CI excluding 0, relative to the λ=1 conclusion.
  - Or if weather stops being harmful across seasons.
  - Otherwise it stands.
- **The frozen classical reference for any later comparison** becomes the tuned B1_tv DR, with its per-fold λ recorded. The Stage 7 quantum conclusion is unaffected, because every quantum comparison was made at matched λ. If the tuned reference differs materially, Stage 7 vqc-vs-reference contrasts at the tuned λ may be added later, as a separately approved step.

### A7. Outputs

- **Script:** `scripts/recovery_v2/run_stage8_lambda_nested.py`.
- **Analysis:** `scripts/recovery_v2/run_stage8b_analysis.py`.
- **Results:** `runs/recovery_v2/stage8/`.

## Part B — Results

**Status:** complete and verified.
- `run_stage8_lambda_nested.py`: exit 0, 695 s, 621 tasks, 7 λ × 5 inner folds each.
- `run_stage8b_analysis.py`: exit 0.
- The λ=1 refits reproduce Stage 6b/6e per leaf: max |Δ| 2.2e-4 in the 76-covariate weather sets, ≤ 1.5e-6 elsewhere.

### B0. Deviations from Part A

None. The grid was not changed, although the smoke test (inner data only) already showed weather sets selecting the upper bound. Boundary selections are reported in §B1 as a limitation.

### B1. Selected λ (`stage8b_lambda_distribution.csv`)

Median λ selected (range across the 25 CV folds), for B1_tv:

| Set | Grouped CV | 2023→2024 (inner CV within 2023) | 2024→2023 (inner CV within 2024) |
|---|---|---|---|
| cal | 0.1 (all folds) | 0.1 | 0.1 |
| D | 10 (1–30) | 30 | 0.1 |
| R | 1 (1–3) | 100 | 0.3 |
| DR | 10 (3–10) | 100 | 1 |
| E / DE | 30 / 10 | 30 / 100 | 0.1 / 0.3 |
| DQ / DRQ / DS / DRS | 30 / 30 / 30 / 30 | 10 / 30 / 30 / 30 | 0.1 / 10 / 10 / 10 |
| weather sets | 10–30 (12–16% of folds at 100) | 100 | 10–100 |

**Boundary hits:**
- Many sets in 2023→2024 and every weather set select the **upper bound**, 100.
- Calendar-only selects the **lower bound**, 0.1. For that set λ only controls spline roughness.
- The optimum may lie outside the grid. **[LIMITATION]**

The one coupled λ (§A2) cannot shrink covariates and smooth the baseline independently.

### B2. Tuned vs λ = 1 (same covariate set; held-out log-likelihood per leaf; 95% plot-bootstrap CI)

| B1_tv set | Within season | 2023→2024 | 2024→2023 |
|---|---|---|---|
| cal | +0.014 [−0.00, 0.03] | **−0.182** [−0.22, −0.14] | **−0.581** [−0.71, −0.45] |
| D | **+0.067** [0.01, 0.13] | **+0.196** [0.05, 0.38] | **−0.446** [−0.54, −0.34] |
| R | −0.004 [−0.01, −0.00] | −0.013 [−0.07, 0.05] | **−0.400** [−0.47, −0.33] |
| **DR** | **+0.100** [0.00, 0.22] | **+0.372** [0.12, 0.66] | 0.000 (λ=1 selected) |
| DE | +0.074 [−0.01, 0.18] | **+0.808** [0.44, 1.23] | **−0.152** |
| E | −0.012 | **+0.536** | **−0.416** |
| DRS | **+0.117** [0.01, 0.25] | **+0.487** | +0.288 [−0.14, 0.67] |
| weather (W / RW / DRW) | +0.02 / +0.01 / **+0.14** | **+6.6 / +9.8 / +9.8** | **+7.6 / +7.7 / +4.3** |

A1_tv shows the same direction in every protocol except 2024→2023, where its losses are smaller. See `stage8b_tuned_vs_lambda1.csv`.

**Interpretation:**
- **Within season:** nested tuning helps the sets with design covariates (D, DR, DRS: +0.07 to +0.12 nats per leaf). It is neutral for R and calendar-only. Discrimination barely moves: DR PR-AUC H3 0.648 → 0.652.
- **Across seasons, tuning inside the source season can help or hurt:**
  - It helps when the selected penalty is strong (2023→2024: DR +0.37, the weather sets +6 to +10).
  - It hurts when inner CV within 2024 selects a weak penalty (2024→2023: cal, D, R, E lose 0.15–0.58).
  - Nested CV inside one season cannot anticipate a shift to another season. This is consistent with D5: cross-season results are a stress test, not evidence of transfer.

### B3. Doc 05 comparisons, repeated on the tuned models (B1_tv; * = Holm p < 0.05 within protocol × model)

| Comparison | Within season: λ=1 → tuned | 2023→2024: λ=1 → tuned | 2024→2023: λ=1 → tuned |
|---|---|---|---|
| R − cal (images over calendar) | +0.191* → **+0.172*** | +0.275* → **+0.445*** | +0.079 → **+0.260*** |
| DR − D (images over calendar + design) | +0.079 → **+0.112*** (92% of folds) | −0.007 → **+0.170*** | +0.185* → +0.631* ⚠ |
| DE − D (ResNet) | +0.075 → +0.082 | −0.701* → −0.089 | +0.213 → +0.507* ⚠ |
| E − R (ResNet vs hand-crafted RGB) | −0.095* → **−0.104*** | −0.977* → **−0.427*** | −0.026 → −0.043 |
| DQ − D (PLACL + damaged area) | +0.163* → +0.173* | +0.388* → +0.250* | +0.094 → +0.227 |
| DRQ − DQ (RGB beyond segmenter) | +0.075 → +0.095* | −0.094 → +0.095 | −0.151 → +0.426 |
| EXPL_DRW − DR (weather) | +0.018 → +0.058 | −11.09* → **−1.70*** | −9.07* → **−4.74*** |
| EXPL_W − cal | +0.195* → +0.200* | −8.17* → **−1.44*** | −9.08* → **−0.87*** |

⚠ **The 2024→2023 contrasts against D are inflated by poor λ selection for D.** Inner CV within 2024 picked λ=0.1, so D loses 0.45 nats (§B2), while DR kept λ=1. A1_tv does **not** replicate them: DR − D in 2024→2023 is −0.137 [−0.26, −0.02], not Holm-significant. These contrasts are not interpreted.

**Discrimination does not follow the log-likelihood gains across seasons:**
- Tuned DR − D, Δ PR-AUC H3: +0.045 within season, **−0.005** in 2023→2024, +0.020 in 2024→2023.
- On PLACL=0 leaves: +0.007, −0.029 and +0.018.
- The tuned 2023→2024 log-likelihood gain of RGB is therefore a calibration / shrinkage effect, not better ranking.

**Within-day matched stratified AUC** (tuned, H3; `stage8b_within_day_matched.csv`):

| Comparison | Within season | 2023→2024 | 2024→2023 |
|---|---|---|---|
| DR − D | +0.029 [−0.018, 0.089], n.s. | −0.058 | +0.012 |
| R − cal | +0.067 [0.013, 0.149], Holm 0.18 | +0.033 | +0.036 |
| DQ − D | **+0.116 [0.068, 0.173], Holm <0.001** | +0.088 | **+0.139, Holm <0.001** |
| DRQ − DQ | −0.037 | −0.093 | +0.003 |

### B4. Calibration (B1 DR, tuned vs λ=1; H3 / H5 / H7)

| Protocol | Brier skill score | Calibration slope |
|---|---|---|
| Within season | 0.156 / 0.181 / 0.180 (λ=1: 0.138 / 0.160 / 0.151) | 0.76 / 0.80 / 0.92 (λ=1: 0.63 / 0.67 / 0.76) |
| 2023→2024 | 0.194 / 0.297 / 0.297 (λ=1: 0.103 / 0.184 / 0.138) | 1.51 / 1.92 / 2.12, now *under*-dispersed (λ=1: 0.47 / 0.60 / 0.61) |
| 2024→2023 | unchanged (λ=1 selected): −0.16 / −0.60 / −1.22 | 0.32 / 0.19 / 0.15 |

### B5. Decisions under the pre-specified rules (§A6)

1. **The tuned models are the primary classical results from now on.** The λ=1 results stay, labelled "λ fixed a priori (historical)". The tuned B1_tv DR, with its per-fold λ, is recorded in `runs/recovery_v2/reference/classical_reference.json` (`tuned_reference_2026_12_12`). The original λ=1 entries are kept.
2. **The doc 05 §6 modality decision stands.**
   - No λ=1 conclusion reverses sign with a CI excluding 0.
   - Weather remains harmful across seasons (−0.9 to −4.7 nats per leaf), though much less catastrophic than at λ=1.
   - ResNet remains worse than hand-crafted RGB.
   - The segmenter covariates remain the strongest within-day signal, and RGB adds nothing on top of them within day.
   - **What changes:** within season, the RGB gain over calendar + design is now Holm-significant in log-likelihood (+0.112, B1; A1 +0.099). In 2023→2024 there is a significant log-likelihood gain (+0.170, replicated by A1 at +0.169), but no gain in discrimination.
3. **Stage 7 conclusion is unaffected.** Every quantum contrast was made at matched λ. With the tuned reference the gap would widen. Within season, tuned DR is −2.208, against the best VQC configuration at −2.251 (λ=10 add). VQC-vs-tuned-reference contrasts were not run, because §A6 requires separate approval.

### B6. Limitations and open items

1. Boundary selections (§B1). A wider grid, or decoupled penalties (covariates vs baseline smoothness), may matter. That is a model-specification change and would need a new pre-registration. **[OPEN]**
2. Selection within a single source season is fragile for cross-season prediction (§B2). With only two seasons this cannot be fixed. **[UNRESOLVED]**
3. Feature-group ablations and the image-predicted-calendar sets were not re-tuned (§A4). Their λ=1 results stand as diagnostic.

