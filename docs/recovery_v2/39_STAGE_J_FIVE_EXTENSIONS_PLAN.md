# 39 — Stage J: five research extensions (post hoc; pre-registered before any Stage J result)

Written 2026-12-30 23:30, before any Stage J code was run. Everything here is post hoc relative to Stages B, H and I and
must be labelled so. Existing stages are not modified: Stage J writes only to `runs/recovery_v2/stageJ/`; new heads and
options are additive (defaults reproduce Stages B/H/I bit for bit on the CPU).

## 0. Baseline inventory (2026-12-30 23:19)
* Compute: 20 CPU cores, 30 GB RAM, RTX 3070 8 GB (float64 via torch 2.13.0+cu126 in `.venv-gpu`).
* Saved experiments: Stage B 1,014 tasks; Stage H 900 (refit 550, full 250, noise 100); Stage I 1,316 (full 750 incl.
  alternative fold map, refit 200, sweep 50, gradvar 16, seed 200) + Fourier and resource outputs.
* Model code: `src/recovery_v2/quantum_surv_b.py` (HeadB, HeadSurv, circuit, circuit_fast, controls incl. trig_full),
  `quantum_noise_h.py` (density matrix, shots, damping, readout), `survival.py` (designs, L-BFGS fit).
* Runners: `run_stageH_quantum_rigour.py` (refit / noise / full protocol), `run_stageI.py` (+ sweep, seed, alt, gradvar),
  `run_stageI_fourier.py`, `run_stageI_resources.py`; analyses `run_stageH_analysis.py`, `run_stageI_analysis.py`.
* Not present: any synthetic survival generator; any circuit compiler (qiskit / PennyLane); any second dataset with a
  compatible outcome (the legacy Phase 4/5 data sets are not survival data and were found unusable in doc 33 §8).

## J1. Controlled synthetic survival experiments (Extension 1) and synthetic generalisation (Extension 5)
**Generator** (`src/recovery_v2/synth_j.py`). p = 4 covariates x ~ N(0, Σ), Σ = (1 − ρ) I + ρ 11ᵀ, fixed per leaf.
Calendar time u ∈ [140, 190] (the scale of the real model). Proportional hazards h(u | x) = h0(u) exp{f(x)} with Weibull
baseline H0(u) = ((u − 135)/20)^3. Delayed entry e ~ U(140, 165); given survival to e, T solves
H0(T) = H0(e) + E e^{−f(x)}, E ~ Exp(1) (left truncation as in the real cohort). Daily inspections from e for at most 20
days (≤ 190): the event is interval-censored between the last inspection before T and the first after it. Dropout
C − e ~ Exp(rate), random or covariate-dependent (rate × exp(0.8 x1)); the dropout rate is calibrated by bisection to a
target censoring fraction on a 20,000-leaf pilot draw. f is rescaled to a population SD = SNR (estimated on 100,000 draws).
Output rows have exactly the real pipeline's interval format (ta, tb, y, leaf, features), so HeadSurv is reused unchanged
(new option: `pca=False`, standardised inputs without rotation, so that axis-aligned mechanisms stay axis-aligned).

**Mechanisms f(x)**: linear; additive nonlinear (sin 1.5x1 + tanh 2x2 − 0.5x3² + 0.5 cos 2x4); sparse pairwise
(x1x2 − x3x4); dense pairwise (all six products, fixed random weights); sparse higher order (x1x2x3); dense higher order
(all triple and the quadruple product, fixed random weights); circuit teacher (output of a random baseline circuit q1 with
θ* ~ U(−π, π), readout w* ~ N(0, 1), angles π tanh(x): a mechanism inside the circuit's own function class).

**Design matrix** (one factor at a time around a base; not a full factorial). Base: N = 460 training leaves, SNR = 0.75,
moderate random censoring (target 30%), ρ = 0. Cells: the 7 mechanisms at base (all heads); for linear, sparse pairwise and
teacher, vary one factor: N ∈ {150, 1000}; SNR ∈ {0.3, 1.5}; censoring {low 5%, heavy 60%}; covariate-dependent
censoring; ρ = 0.6 → 7 × 3 = 21 further cells (core heads). 28 cells × 6 independent replicates (seeds fixed per
cell × replicate). Test set: 2,000 independently generated leaves per replicate.

**Heads**: all cells: lin, trig, trig_full, trig_rp24, q1. Base cells also: trig_pair, fx_rff200, mlp16, q4_none, q_tf.
Replacement mode (the head carries all covariate information). Tuning, uniform for every head: λ from {1, 3, 10, 30, 100,
300, 1000, 3000} by inner 3-fold leaf-grouped CV (one seed), then 3 outer seeds, lowest training objective kept (27 fits
per head and replicate). Reduced from the real-data protocol (6 λ × 5 folds) for compute and applied to all heads equally.

**Outcomes**: primary = held-out log-likelihood per leaf on the independent test set; reported as regret vs the oracle
(true f and true H0), lower is better. Secondary: Harrell's C of exp(η) against interval midpoints (events) / censoring
times. **Shift tests (J5)**, same fitted models, no refit: covariate mean shift (+0.75 SD), covariate scale shift (SD 1.5),
heavy censoring at test (60%), doubled signal (SNR × 2), correlation shift (ρ = 0.6). Each test set 2,000 leaves.

**Statistics**: contrasts per cell, paired over replicates (independent data sets): q1 − lin, q1 − trig, q1 − trig_full,
q1 − trig_rp24 (base cells also q1 − q4_none, q1 − q_tf, q1 − mlp16). Test: paired t over the 6 replicates, Holm over all
contrasts of the family (J1); 95% CI from the t distribution. Equivalence: 90% CI within ±0.03 nats per leaf (the
Experiment IV margin, kept unchanged; 0.03 is about 20% of the largest real effect, and the synthetic regrets put it in
context). Hypotheses (directional, stated now): H1 the circuit beats trig_full only where f lies in its class (teacher),
and most at small N; H2 the linear head is best for the linear mechanism; H3 trig_full overtakes the circuit as N grows;
H4 heavy censoring and low SNR shrink all differences. Supported only if Holm-adjusted p < 0.05 and the sign matches.

## J2. Classical approximability and inductive bias (Extension 2)
* New parameter-matched control `trig_rp24`: the 624 trig_full features projected to 24 dimensions by a fixed Gaussian
  matrix (seed SEED, scale 1/√624), i.e. the circuit's function class with the circuit's parameter count. Real data: full
  protocol, 25 folds × 2 modes; added to the Stage I analysis as family J2 (three-test rule): q1 vs trig_rp24, trig_rp24 vs
  trig_full, trig_rp24 vs lin.
* Function-level analysis on real data (`run_stageJ_approx.py`): q1, trig_full, trig, lin refitted at their selected λ and
  seed (25 folds × 2 modes): (a) correlation of the head contributions w·g on held-out inputs between q1 and each control;
  (b) distillation: least-squares fit of the trained q1 contribution by trig_full / trig_pair / trig features from n ∈
  {25, 50, 100, 200, all} training inputs, R² on held-out inputs (classical sample cost of reproducing the circuit);
  (c) Fourier sparsity: number of coefficients carrying 90% and 99% of the spectral variance; (d) train–held-out gap and
  L-BFGS iterations per fit.
* Implicit regularisation: tested only through J1 (teacher vs non-teacher mechanisms across N) and the parameter-matched
  control; claimed only if H1/H3 hold.

## J3. Trainability, expressivity and architecture (Extension 3)
* New ansatz family `q_tf` (trainable-frequency re-uploading: each layer l has its own scale and shift,
  a_l = π tanh(s_l z + c_l)). It leaves the integer-frequency class, so trig_full no longer spans it. Real data: full
  protocol 25 × 2; contrasts q_tf vs q1, trig, trig_full, lin (family J3, three-test rule). Synthetic: base cells.
* Gradient study v2: θ ~ U(−π, π), 200 draws, n ∈ {2, 4, 6, 8, 10}, L ∈ {1, 2, 4, 6, 8}, plus q_tf (n = 4): variance,
  median |∂|, fraction |∂| < 1e-3 and < 1e-2, quantiles.
* Expressivity: theoretical frequency count ((2L+1)^n); numerical functional dimension = rank of the matrix of output
  functions over 400 random (θ, w) on a 2,048-point input sample (tolerance 1e-8 relative); local effective dimension =
  Jacobian rank at the trained optimum (from J2 refits). Integrated table per architecture: parameters, frequency count,
  functional dimension, gradient variance, θ displacement, train–test gap, held-out Δ vs trig. Spearman correlations across
  architectures, descriptive only.

## J4. Software-only hardware feasibility and resources (Extension 4)
* Install qiskit (version recorded). Build every circuit (q1, q2_L1, q3_noreup, q4_none, q4_chain, q_all, q_L3, q1_L4,
  q_L6, q_n2, q1_n6, q_n8, q_zz) as a qiskit circuit with symbolic parameters; transpile (optimization_level 3, seed fixed)
  to basis {rz, sx, x, cx} on (a) all-to-all, (b) linear chain, (c) heavy-hex coupling maps; report depth, 1q / 2q counts,
  SWAP overhead. Measurement and shot budget: shots for |Δ loss| < 0.001 nats from the Stage I sweep; circuit executions per
  training run = evaluations × inputs × shots × (2 × parameters + 1) for parameter-shift gradients. No physical run-time is
  claimed; a conversion to wall time is given only as a labelled assumption.
* Resource comparison: training time per fit, inference time, memory, parameters for every head (from saved fits and the
  Stage I benchmark).

## J5. Independent validation (Extension 5)
* Search for genuinely compatible external data (tracked leaves, repeated imaging, an automated-detection event time):
  documented feasibility report, no download of incompatible data.
* Synthetic generalisation: the shift tests of J1.

## Known limits (to state)
Synthetic data are not external validation; the synthetic protocol uses a reduced tuning grid (uniform across heads);
p = 4 inputs only; no hardware; compiler counts are estimates, not executions.

## Addendum A1 (2026-12-30 23:55, after a 3-task timing pilot, before any contrast)
The pilot (linear base cell, replicate 0: lin, q1, trig_full) took 14 s, 51 s and 102 s per task, far below the estimate.
Replicates per cell raised from 6 to 10 (cost only; more power). Nothing else changed. Seen before this addendum: the three
pilot tasks' held-out log-likelihoods (linear mechanism, one replicate).
