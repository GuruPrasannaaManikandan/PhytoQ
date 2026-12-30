# 35 — Stage H: robustness of the quantum benchmark (post hoc, pre-submission review)

Written 2026-12-30, after launching the Stage H runs and **before any Stage H outcome was inspected** (the only numbers seen
were the smoke checks below). Everything in Stage H is post hoc relative to the Stage B plan (doc 09) and must be
labelled as such in the manuscript.

## Why
A pre-submission review of the TQE manuscript asked for: (1) the Experiment II three-test rule on the quantum contrasts;
(2) justification of / sensitivity to the ±0.03-nat equivalence margin; (3) the effect of the penalty asymmetry that
favours the linear head; (4) shot-noise and gate-noise robustness; (5) more circuit capacity than four qubits and two layers;
(6) an explanation of why removing entanglement changes nothing.

## What is run (scripts/recovery_v2/run_stageH_quantum_rigour.py, run_stageH_fourier.py)
Within-season protocol only: grouped CV, the Stage B fold map (5 repeats x 5 plot-grouped folds), both modes.

| Part | Heads | Penalty | Seeds |
|---|---|---|---|
| refit | q1, q2_L1, q3_noreup, q4_none, q4_chain, q_zz, q_frozen, lin, trig, tanh, mlp | stored Stage B value | stored best seed |
| shots | q1 refit, readout from S ∈ {100, 1000, 10000} shots, 10 draws | — | — |
| noise | q1 with local depolarizing noise (p1, p2) ∈ {(0.001, 0.01), (0.005, 0.05)} after every 1q gate / CNOT | stored q1 value (not reselected) | 3, lowest training objective |
| full | q1_L4 (4 layers), q1_n6 (6 qubits, 6 PCs), lin6, trig6, lin_fs1 (linear head, input scale fixed at 1) | nested selection, Stage B grid | 3, lowest training objective |
| fourier | q1, q2_L1, q3_noreup, q4_none, q4_chain, q_zz, q_frozen | stored | stored |

Smoke checks before launch: refits reproduce the stored test log-likelihood exactly (|diff| = 0 for lin and q1, fold r0f0);
the density-matrix simulator with p = 0 matches the state-vector simulator to 1e-15 for all five circuit variants; p = 1
gives <Z> = 0; finite-shot means converge to exact values; gradients flow through the noisy simulator.

## Analysis rules (fixed now; scripts/recovery_v2/run_stageH_analysis.py)
* Every contrast gets the three requirements of Experiment II: plot-cluster bootstrap (per leaf), two-way plot × date
  bootstrap (per interval), corrected resampled t (25 folds); B = 20,000, seed SEED; Holm per requirement within family.
  Supported = all three reject with the same sign; inconclusive = some but not all; not supported = none.
* F1: the 28 within-season Experiment IV contrasts (7 four-input circuits × {lin, trig} × 2 modes). Their plot-bootstrap
  deltas must equal the published Stage B B=20,000 deltas (assert).
* F2: noise (vs exact q1, lin, trig), depth (q1_L4 vs q1, lin, trig), width (q1_n6 vs q1, lin6, trig6; lin6 vs lin),
  asymmetry (lin_fs1 vs lin; q1 and trig vs lin_fs1), both modes.
* Shots: descriptive only (draws of one fitted model are not independent fits): mean change in held-out log-likelihood vs
  exact readout, plot-bootstrap CI, draw-to-draw SD.
* Margin: report the equivalence bound max|90% CI limit| per contrast and the number of equivalent circuits at
  ±0.01 … ±0.05, for the stored Stage B contrasts.
* Fourier: interaction share of the spectral variance on the angle torus, additive-trig R² on held-out inputs.

## Known limits (to state in the paper)
Noise fits reuse the noiseless penalty; noise is simulated (no hardware); the noise model is local depolarizing only
(no readout error, no coherent error, no crosstalk); 8 qubits with full penalty selection was not run (cost);
cross-season protocols are not repeated.
