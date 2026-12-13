# 09 — Quantum Architecture Experiments (Stage B2–B5)

## Part A — Pre-registration (written 2026-12-12, before any Stage B model was fitted on the cohort)

Code fixed at the time of writing: `src/recovery_v2/quantum_surv_b.py` and `scripts/recovery_v2/run_stageB_architectures.py`.

Preliminary use of cohort data before registration:
- **Timing only.** A single-fold run (grouped CV r0 f0; one λ = 3; one seed) was used to time each head. Held-out values were printed, but they informed no design choice except compute budgeting.
- **Disclosure.** For full transparency, that run showed no head clearly ahead. It is not part of the results.

### A1. Fixed elements (unchanged from Stages 6–8)

| Element | Specification |
|---|---|
| Cohort and intervals | 461 at-risk leaves; 2,018 image intervals (460 leaves); event = first segmenter `n_lesion > 0` |
| Survival model | **B1_tv** (interval likelihood, spline calendar baseline, exact cumulative hazard). A1_tv is not run in Stage B; this is a compute-saving choice declared here. |
| Fixed covariates | Design factors (year, treatment, genotype for grouped CV; treatment and genotype for LOYO) |
| Image representation | 29 hand-crafted RGB features. Heads receive *k* fold-fitted principal components (k = 4, or 8 where stated), standardised on the training rows. |
| Modes | `add` (linear RGB term + head output) and `replace` (head output only) |
| Outer protocols | Frozen grouped-CV fold map (5 repeats × 5 plot-grouped folds = 25), LOYO 2023→2024, LOYO 2024→2023 |
| Penalty | One ridge λ on design, linear RGB, readout weights, MLP matrix and spline second differences (the coupled form of Stages 6–8; the limitation is in Stage A §C5). Circuit angles, input scale and shift are unpenalised, as in Stage 7. |

### A2. Hyperparameter selection: identical for every head

- **λ grid:** {1, 3, 10, 30}. This covers the Stage 7 values and the Stage 8 median (10).
- **Selection:** nested inner GroupKFold(5) on the plots of the outer-training leaves, plots permuted with `rng(SEED+1000)` (as in Stage 8). Criterion: mean inner held-out interval log-likelihood per leaf. Ties go to the larger λ.
- **Inner fits:** one initialisation (seed SEED).
- **Outer refit:** at the selected λ, 3 initialisations (seeds SEED, SEED+1, SEED+2) for trainable heads; the fit with the lowest training objective is kept. Fixed-feature heads are deterministic (1 fit).
- **No outer-test information** enters λ, seed or PCA choices.

### A3. Architectures (all simulated, noise-free, 4 qubits unless stated)

| ID | Name | Specification |
|---|---|---|
| Q1 | `q1` | Stage 7 circuit: RX re-uploading, 2 layers, RY RZ (no last RZ), CNOT ring, ⟨Z⟩ |
| Q2 | `q2_L1` | 1 layer (re-uploading irrelevant) |
| Q3a | `q3_noreup` | 2 layers, encoding only once |
| Q3b | `q3_dense8` | 8 PCs, dense encoding RY(a₂q) RZ(a₂q₊₁), 2 layers, re-uploading, ring |
| Q4a | `q4_none` | Q1 without CNOTs (product circuit) |
| Q4b | `q4_chain` | Q1 with a CNOT chain (no 3→0) |
| Q4c | `q_zz` | Q1 with readout ⟨Z_q⟩ plus all 6 ⟨Z_i Z_j⟩ |
| Q5a | `q_frozen` | Q1 with random fixed θ (small angles); input scale and shift plus readout trained |
| Q5b | `fx_iqp` | Fixed IQP/ZZ feature map (2 repetitions, ring pairs) → 10 Z/ZZ features → convex readout |
| Q5c | `fx_frozen_wide` | Q1 with fixed θ ~ U(−π, π) → 10 Z/ZZ features → convex readout |
| Q6 | (all of the above) | Hybrid design: the circuit sees only image PCs; calendar baseline and design stay classical. Q6 is the structure of every head here, not a separate run. |

### A4. Classical controls (same inputs, same selection procedure)

| ID | Specification | Effective parameters |
|---|---|---|
| `lin` | Linear in the 4 standardised PCs | 12 |
| `tanh` | tanh(s⊙x + c) | 12 |
| `mlp` | Residual tanh layer, k² matrix | 28 |
| `trig` | sin and cos of a and 2a, a = π·tanh(s⊙x + c): the same frequency set as Q1, without products | 24 |
| `fx_rff` | 10 random Fourier features cos(Ωx + b), Ω ~ N(0, 1) (convex) | 10 |
| `fx_poly2` | Linear plus all quadratic terms of the 4 PCs (14 features, convex) | 14 |
| `lin8`, `trig8` | 8-PC versions (controls for Q3b) | 24 / 48 |

### A5. Diagnostic variants (B2: failure analysis, not part of the primary comparison family)

| Diagnostic | Specification |
|---|---|
| Input-scale sensitivity | `q1_s025`, `q1_s05`, `q1_s2`: Q1 with input scale fixed at 0.25 / 0.5 / 2 (shift trained). Grouped CV repeat r0 and both LOYO only. |
| Fit diagnostics for every outer fit | Training negative log-likelihood per leaf; held-out log-likelihood per leaf; generalisation gap; λ selected; seed spread; PCA explained variance (k = 4, 8) |
| Effective dimension | Rank and spectrum of the Jacobian of the head output with respect to head parameters, over the training inputs at the fitted point (grouped CV r0) |
| Entanglement | Mean Meyer-Wallach entanglement of the trained circuit's states on held-out inputs (grouped CV r0) |
| Trainability | Variance of ∂⟨Z₀⟩/∂θ over 200 random θ ~ U(−π, π) and random inputs, for n = 2, 4, 6, 8 qubits, L = 2 (data-free; context only at this scale) |

### A6. Primary analysis

- **Metric:** mean held-out interval log-likelihood per leaf. For grouped CV, each leaf's value is averaged over the 5 repeats (each repeat predicts it once). LOYO uses the single fit.
- **Primary comparisons (one Holm family across all three protocols, 120 tests):**
  1. Each 4-PC quantum variant (q1, q2_L1, q3_noreup, q4_none, q4_chain, q_zz, q_frozen) vs `lin` and vs `trig`, same mode → 7 × 2 × 2 modes = 28 per protocol.
  2. `q3_dense8` vs `lin8` and `trig8`, both modes → 4.
  3. `fx_iqp` and `fx_frozen_wide` vs `fx_rff` and `fx_poly2`, both modes → 8.
- **Effect size:** Δ = A − B per leaf. 95% and 90% plot-cluster percentile bootstrap (B = 2000, seed 20261211); two-sided bootstrap p-value.
- **Equivalence margin: ±0.03 nats per leaf.** Justification: about a quarter of the within-season image effect (tuned DR − D +0.112, Stage 8), i.e. the smallest difference that would change a modality conclusion. ±0.05 (Stage 7) is reported as a sensitivity analysis.
- **Classification of each quantum variant, per mode, on grouped CV:**
  - **better:** Holm-significant Δ > 0 against *both* of its primary controls;
  - **worse:** Holm-significant Δ < 0 against *at least one*;
  - **equivalent:** 90% CI inside ±0.03 against both;
  - otherwise **inconclusive**.
- LOYO results are reported as cross-season robustness and do not change the grouped-CV classification. Any discrepancy is reported.

### A7. Secondary analyses (Holm within each family, labelled exploratory)

- (a) Quantum variants vs `mlp` and `tanh`.
- (b) Add-mode variants vs the Stage 8 tuned DR reference. Note: different λ grid, so not procedure-matched.
- (c) Architectural ablations inside the quantum family: q1 vs q4_none (entanglement), q1 vs q2_L1 (depth), q1 vs q3_noreup (re-uploading), q1 vs q_frozen (training).
- (d) Discrimination: PR-AUC and ROC-AUC at H3/H7, and same-day stratified AUC, on grouped CV repeat r0.
- (e) Calibration: Brier skill per horizon.
- (f) Compute: wall time per fit, gate counts and depth, effective parameters.

### A8. Deviations

Any deviation from this plan will be recorded in Part B, with reason, before the results are interpreted.

## Part B — Deviations from Part A (recorded before the main run)

| ID | Deviation | Reason | Recorded |
|---|---|---|---|
| D1 | λ grid extended from {1, 3, 10, 30} to **{1, 3, 10, 30, 100, 300}** for every head | A two-task smoke test (q1 add and fx_iqp replace, grouped CV r0 f0) selected λ = 30 in both, with the inner objective still rising at 30 (q1: −2.256 at 10 → −2.235 at 30). A grid with an active upper bound would repeat the Stage 8 boundary problem (Stage A §C3). The change applies identically to all heads and uses only inner-CV information. The two smoke outputs are kept in `runs/recovery_v2/stageB/smoke_grid1_3_10_30/` and are not used. | 2026-12-12, before the main run |
| D2 | Effective-dimension diagnostic for fixed-feature heads computed as the rank of the feature matrix (the Jacobian with respect to the readout) | functorch cannot trace the cached numpy feature map | 2026-12-12, before the main run |

### B.1 Protocol versions preserved

| Version | λ grid | Where it is preserved |
|---|---|---|
| **P0 (initial, pre-registered)** | {1, 3, 10, 30} | Part A (§A2) above, unchanged. The runner at P0 differed from the frozen runner only in the `LAMBDAS` line and in the fixed-feature diagnostic branch (D2). |
| **P1 (revised, used by the main run)** | {1, 3, 10, 30, 100, 300} | `scripts/recovery_v2/run_stageB_architectures.py` (`LAMBDAS`, annotated "deviation D1"); also written to `runs/recovery_v2/stageB/stageB_meta.json` at the end of the run |

**Why the smoke test justified D1.** In both smoke tasks the inner objective rose monotonically across the whole P0 grid and peaked at its upper edge, λ = 30:

| Smoke task | λ = 1 | λ = 3 | λ = 10 | λ = 30 |
|---|---|---|---|---|
| q1 / add | −2.508 | −2.344 | −2.256 | −2.235 |
| fx_iqp / replace | −2.466 | −2.392 | −2.335 | −2.325 |

A selection at the grid edge means the inner optimum was not bracketed. Stage A (§C3) showed such boundary hits make tuned contrasts depend on the grid. The extension uses only inner-CV information from one outer fold, never outer-test performance. It applies to every head identically and was fixed before any main-run task started.

**Frozen code for the main run.** Main run started 2026-12-12; SHA-256 prefixes at launch:
- `run_stageB_architectures.py` 7de7bb7e443204c7
- `quantum_surv_b.py` f7116f5535206440
- `survival.py` b0c7c9b98564b870

These files will not be edited until the run and its verification are complete. Every task record stores its inner objective at each grid value; the verification will confirm that all tasks used the 6-value grid.

### B.2 Tuning-budget parity

| Element | Quantum heads | Classical controls |
|---|---|---|
| λ grid and inner CV | 6 values × 5 plot-grouped inner folds | Identical |
| Inner fits | 1 initialisation (seed SEED) | Identical |
| Outer refit, trainable heads | 3 initialisations, kept by training objective | Identical (lin, tanh, mlp, trig, lin8, trig8) |
| Outer refit, fixed-feature heads | 1 deterministic fit (fx_iqp, fx_frozen_wide) | Identical (fx_rff, fx_poly2) |
| Optimiser | L-BFGS, 300 iterations, same stopping rule | Identical |
| Folds and PCA | Frozen fold map (asserted against `reference_grouped_cv_fold_map.csv` at start); PCA refitted on each training set | Identical |

Quantum and classical heads therefore receive the same selection procedure and the same number of fits per outer fold.

**Known asymmetry carried over from Stage 8.** The *secondary* comparison with the Stage 8 tuned DR reference is not procedure-matched: that reference was tuned on a different grid. It is labelled accordingly.

### B.3 Task records, failures and resumption

- One pickle per task in `runs/recovery_v2/stageB/tasks/` (config, mode, protocol, fold, λ selected, inner objective at every λ, seed selected, seed spread, per-leaf log-likelihood, predictions, timing, diagnostics). These are never overwritten: an existing pickle is skipped.
- Console log: `runs/recovery_v2/stageB/stageB_run.log`.
- Each fold's leaf membership is given by the frozen reference fold map (grouped CV) or by season (LOYO).
- Failed, interrupted and resumed tasks are recorded in §B.4 after the run. Diagnostic errors are stored in the task record (`diag_error`) and never block the primary result.

**Primary vs diagnostic.**
- **Primary family (120 tests, one Holm correction):** defined in §A6 only.
- **Exploratory secondary families:** §A7.
- **Diagnostics (role = diagnostic, or diagnostic columns):** the input-scale variants q1_s025, q1_s05 and q1_s2, Jacobian rank, Meyer-Wallach entanglement, and the data-free gradient-variance study (`run_stageB2_trainability.py`).
- Diagnostics explain *how* models behave. They are **not evidence of predictive superiority or inferiority**, and they do not enter the classification.

### B.4 Run log (completed after the run)

| Item | Value |
|---|---|
| Launch / finish | 17:04 → 20:07 local (joblib: `1014 out of 1014`, 183.1 min; `assembled 1014`; exit code 0) |
| Failed, interrupted, resumed or retried tasks | **None.** Log has no traceback or error. The only earlier files were the 2 smoke tasks, moved to `smoke_grid1_3_10_30/` before launch and not used. |
| Duplicate executions | None (one file per key) |
| Frozen-code check | Runner, `quantum_surv_b.py` and `survival.py` unchanged during the run (SHA-256 prefixes as in §B.1) |

### B.5 Further deviations, recorded after the run and before interpretation

| ID | Deviation | Effect |
|---|---|---|
| D3 | **Defect in the pre-registered test (resolution floor).** With B = 2,000 bootstrap resamples the smallest attainable p is 1/2000 = 0.0005, so the smallest attainable Holm-adjusted p across the 120-test family is 120 × 0.0005 = **0.06 > 0.05**. The classes "better" and "worse" (§A6) were therefore **unreachable by construction**. This went unnoticed when the plan was written; it is my error. | Under the registered rule, every variant is "equivalent" or "inconclusive". 27 of the 120 primary comparisons have no bootstrap resample crossing zero (p at the floor) but cannot reach Holm significance. **Not repaired.** A remedy (a larger B, or an analytic bootstrap p-value) changes the test after seeing the data and needs approval; see doc 10 §6. |
| D4 | Analysis-script bug: λ grid column parsing (`split("_l")[1]` → `[-1]`) crashed the first analysis run before any output was written | Analysis code only; no results affected |
| D5 | **Post-hoc sensitivity analysis for D3, approved by the user on 2026-12-12 after seeing the registered results.** Same comparisons, same leaf sets, same plot-cluster bootstrap, same seed and RNG call sequence, same Holm families and same classification rule; only B changes, 2,000 → 20,000 (Holm floor 120/20,000 = 0.006). A normal-approximation p (2Φ(−\|mean\|/SD) of the bootstrap distribution) is reported alongside as a descriptive check only. Script `scripts/recovery_v2/run_stageB_sensitivity_B20000.py`; outputs only in `runs/recovery_v2/stageB/sensitivity_B20000/`; log `runs/recovery_v2/stageB_sensitivity_B20000_run.log`. No model was refitted. | **The registered B = 2,000 analysis stays the primary record.** D5 is post hoc and is labelled as such wherever it is cited. Results in §C.6. |


## Part C — Results (verified; read with D3)

### C.1 Verification gate (doc 15 §C5): passed before any interpretation

- **Task gate** (`scripts/recovery_v2/verify_stageB.py --phase tasks` → `runs/recovery_v2/stageB/verification/verify_tasks.json`, `task_check.csv`, `coverage_check.csv`):
  - exactly 1,014 of 1,014 expected tasks; 0 missing, 0 unexpected, 0 unreadable;
  - every task has 6 finite inner scores; λ_selected equals the inner argmax (ties → larger) in all 1,014; seed policy respected;
  - finite train and test values;
  - held-out leaves equal the expected outer-test leaves that have intervals;
  - H3/H7 predictions for every outer-test origin, with risk in [0, 1];
  - grouped CV: all 460 interval leaves predicted exactly once per repeat for every config × mode (5 repeats; r0 for the diagnostic variants);
  - 0 diagnostic errors.
- **Reconciliation:** the assembled tables match the task files exactly (fits 1,014 / 1,014; leaf log-likelihoods 104,880 / 104,880; predictions 922,488 / 922,488).
- **Independent recomputation** (`--phase analysis` → `verification/independent_recompute.csv`): all 291 comparisons (120 primary) were recomputed from the task pickles, not from the assembled CSVs or the analysis code. Results:
  - max |Δ| of the effect = 1.4e-16;
  - CIs and p-values identical;
  - Holm identical (2.8e-17);
  - every comparison uses exactly the expected matched leaf set.

### C.2 Primary family under the registered rule

**All 20 quantum variant × mode cells are "inconclusive" on grouped CV**, and the same holds in both LOYO directions (`stageB_classification.csv`). This follows from D3: no comparison could reach Holm < 0.05. The registered result is therefore uninformative about "better" or "worse". Equivalence, which D3 does not affect, was reached against *both* controls in no cell.

### C.3 Effect sizes (grouped CV; 95% CI; raw bootstrap p; descriptive, not Holm-adjusted)

| Variant (4 PCs) | add − lin | add − trig | replace − lin | replace − trig |
|---|---|---|---|---|
| q1 (Stage 7 circuit) | −0.045 [−0.069, −0.021] p≤.0005 | −0.001 [−0.019, 0.016] ≈ | −0.030 [−0.071, 0.014] | −0.002 [−0.027, 0.023] ≈ |
| q2_L1 (1 layer) | −0.027 [−0.048, −0.008] p=.005 | +0.018 [−0.006, 0.042] | −0.030 [−0.063, 0.009] | −0.002 [−0.019, 0.016] ≈ |
| q3_noreup | −0.035 [−0.054, −0.015] p=.001 | +0.009 ≈ | −0.026 [−0.061, 0.015] | +0.002 ≈ |
| q4_none (no CNOT) | −0.043 [−0.064, −0.022] p≤.0005 | +0.001 ≈ | −0.021 [−0.052, 0.015] | +0.007 ≈ |
| q4_chain | −0.041 [−0.061, −0.021] p≤.0005 | +0.004 ≈ | −0.038 [−0.082, 0.009] | −0.010 |
| q_zz (Z + ZZ readout) | −0.039 [−0.062, −0.016] p≤.0005 | +0.006 ≈ | −0.036 [−0.068, −0.000] p=.049 | −0.009 ≈ |
| q_frozen (random fixed θ) | −0.032 [−0.049, −0.015] p=.001 | +0.013 ≈ | −0.019 [−0.065, 0.029] | +0.008 |

≈ = 90% CI inside ±0.03 (equivalent to that control).

| Variant | vs | add | replace |
|---|---|---|---|
| q3_dense8 (8 PCs) | lin8 | −0.047 [−0.075, −0.016] p=.001 | −0.087 [−0.142, −0.033] p=.001 |
| | trig8 | +0.011 ≈ | −0.048 [−0.080, −0.018] p=.002 |
| fx_iqp (fixed IQP map) | fx_rff | +0.004 ≈ | −0.019 [−0.047, 0.010] |
| | fx_poly2 | +0.024 [0.005, 0.048] p=.007 | −0.009 |
| fx_frozen_wide | fx_rff | +0.011 ≈ | −0.008 |
| | fx_poly2 | +0.031 [0.010, 0.058] p=.001 | +0.002 |

**Reading:**
- On within-season grouped CV, **every trainable circuit in add mode is worse than the linear head**: all 7 CIs exclude 0, by 0.03–0.05 nats per leaf.
- Six of the seven are **equivalent to the trigonometric head** that has the same frequency set (the exception is the 1-layer variant, whose CI is wider).
- In replace mode, the circuits are equivalent to trig in most cells, and their CIs against lin mostly include 0.
- The 8-PC dense circuit is worse than lin8 in both modes and worse than trig8 in replace mode.
- The fixed quantum feature maps are equivalent to random Fourier features in add mode. They beat the quadratic-feature control in add mode only; that is the weakest control.

### C.4 Secondary analyses (exploratory)

- **(a) Against the Stage 8 tuned DR reference** (grouped CV; family of 13; Holm floor 0.0065): every circuit and the trig and MLP heads are worse (−0.028 to −0.051; Holm 0.006–0.012). The fixed maps are smaller but still worse (fx_iqp −0.019, Holm 0.006; fx_frozen_wide −0.012, Holm 0.032). The linear head equals DR (−0.002, p_Holm 0.48), as expected.
- **(c) Architecture ablations inside the quantum family** (q1 vs each variant): every CI includes 0 (|Δ| ≤ 0.019; all Holm ≥ 0.78).
  - Removing entanglement, a layer or re-uploading, freezing θ, changing to a chain, or adding ZZ readout made no detectable difference.
  - q4_none has Meyer-Wallach entanglement exactly 0 yet performs like q1. **Entanglement is not what drives these models' predictions.**
- **(d) Discrimination** (grouped CV r0, H3): PR-AUC lies in 0.622–0.654 for every head in add mode (lin8 0.654, lin 0.646, q1 0.630). Same-day stratified AUC: lin 0.555 is the highest and the circuits score 0.514–0.541. Images add little same-day discrimination for any head (Stage 6 result).
- **Cross-season (LOYO):**
  - 2023→2024: all heads within ≈0.1 nats.
  - 2024→2023: circuits and trig8 beat lin by up to +0.39 nats (raw p at the floor).
  - **This transfer difference follows the selected λ, not the architecture.** Spearman ρ between log λ and test log-likelihood across the 18 primary configs: **0.95** (2024→2023, add), 0.80 (replace), **−0.83** (2023→2024, add).
  - In 2024→2023 the best config is the **classical trig8** (λ = 100). Linear heads chose λ = 1 and transferred worst.
  - This is the coupled-penalty confound from Stage A §C5: one λ also sets calendar smoothness. **The LOYO contrasts cannot be attributed to quantum structure.**

### C.5 Failure-analysis diagnostics (B2; not evidence of predictive superiority or inferiority)

| Diagnostic | Finding |
|---|---|
| Overfitting | Generalisation gap (training NLL vs held-out per leaf): circuits 0.16–0.19 vs lin 0.13 (add); replace 0.08–0.13 vs lin 0.09. Circuits fit training data better, but it does not transfer to held-out leaves. |
| Effective dimension | Jacobian rank equals effective parameters for circuits (24 of 28 for q1). Participation ratio 12 vs lin 1.5. The circuits use their capacity; capacity is not the bottleneck. |
| Entanglement | Mean Meyer-Wallach on held-out inputs: q1 0.82, q_zz 0.87, chain 0.61, none 0.00. No relation to performance (C.4 c). |
| Input scaling | Fixing the input scale at 0.25 / 0.5 / 2 vs trained: grouped CV CIs all include 0; in 2024→2023, add mode is worse at 0.25 / 0.5 (−0.23). Again confounded with λ (different selected λ). |
| Trainability (data-free) | With the CNOT ring, ⟨Z₀⟩ does not depend on qubit 0's last-layer RY (exactly zero gradient), and gradient variance falls with qubit count (0.027 → 0.012 → 0.0026 for n = 4/6/8). Product circuits stay flat (≈0.18). Not a problem at 4 qubits; it would be one for larger circuits of this design. |
| PCA bottleneck | 4 PCs carry 68.5% of RGB variance (range 67–74% across training sets); 8 PCs carry 89.7%. Going to 8 PCs did not help the circuit (q3_dense8 is the worst circuit). The 4-PC compression is not the reason for the null result. |
| Seed sensitivity | Outer seed SD per fold 0.002–0.02 (circuits) vs ≤0.004 (lin) |
| Compute | Outer fit per fold: circuits 5–25 s vs classical 0.3–4 s (simulated, 1 CPU thread). Gates per evaluation: q1 28, q2_L1 14, q3_dense8 36, q4_none 20. |

### C.6 Post-hoc sensitivity analysis: bootstrap B = 20,000 (deviation D5; not the registered result)

**Reproduction check.** The first 2,000 resamples of each B = 20,000 stream are the registered resamples. From them the registered p-values are reproduced exactly (max difference 0) and the CI bounds to 2e-16, for all 291 comparisons. Deltas agree to 1e-16. Runtime 138 s.

**Primary family (120 tests).** 16 comparisons still have no resample crossing zero (p at the new floor of 1/20,000). Holm p < 0.05 in **29** (bootstrap p) and 27 (normal-approximation p). Equivalence at ±0.03: 27 (registered: 26; the one change is grouped CV q4_chain replace vs trig, whose 90% CI moved from just outside to −0.0295…+0.0099, a Monte Carlo change). Equivalence at ±0.05: 47 (unchanged).

**Classification under the registered rule with B = 20,000** (`stageB_classification_B20000.csv`). Bootstrap and normal-approximation p give the same class in 59 of 60 cells. The exception is LOYO 2024→2023 q3_dense8 add: "worse" with the bootstrap, "inconclusive" with the normal approximation.

| Protocol | better | worse | equivalent | inconclusive |
|---|---|---|---|---|
| Grouped CV (primary) | 0 | 5: q1, q3_noreup, q4_chain, q4_none, q_frozen (all add mode, all vs lin: −0.032 to −0.045, Holm 0.020–0.048) | 0 | 15 |
| LOYO 2023→2024 | 0 | 2: q3_noreup add (vs trig −0.069), q3_dense8 replace (vs trig8 −0.100) | 0 | 18 |
| LOYO 2024→2023 | 3: q1, q2_L1, q3_noreup (add mode; vs lin +0.20 to +0.39, vs trig +0.15 to +0.34) | 8: fx_frozen_wide add and replace, fx_iqp replace, q2_L1 replace, q3_dense8 add and replace, q4_chain replace, q_frozen replace | 0 | 9 |

**Reading.**
- *Within season (the primary protocol),* the sensitivity analysis turns the descriptive pattern of §C.3 into formal results: 5 of 7 four-PC circuits in add mode are worse than the linear head on the same PCs. The other two (q2_L1, q_zz), the 8-PC circuit and the fixed quantum maps stay inconclusive. No circuit is better, and no circuit is equivalent to both its controls.
- *LOYO 2024→2023* now formally contains three "better" cells. They are reported, not removed. The evidence that they reflect the coupled-λ confound (§C.4) rather than the circuit:
  - the same direction holds for classical heads (mlp add beats DR8 by +0.175, Holm 0.008);
  - the best model in this direction is the classical trig8 add (mean log-likelihood −2.849 vs −2.869 for q1 add);
  - in replace mode in the same direction, none of the three is better than trig (−0.050 to −0.283; q2_L1 replace is formally worse);
  - per-fit performance tracks the selected λ (ρ = 0.95 add mode);
  - the effect reverses in sign or vanishes in 2023→2024.
  These are one test fold per direction, each a single season, so the result is a statement about one held-out year.
- *Secondary families* (Holm within family): sec_b vs DR8: all 11 circuits and fixed maps worse within season (Holm 0.0006–0.037), lin equal to DR8 (Holm 0.48). sec_c within-quantum ablations: 0 significant within season, 2 in 2023→2024, 7 in 2024→2023 (consistent with λ-driven differences in LOYO). sec_a vs mlp/tanh: 0 within season, 6 and 19 in the two LOYO directions.
