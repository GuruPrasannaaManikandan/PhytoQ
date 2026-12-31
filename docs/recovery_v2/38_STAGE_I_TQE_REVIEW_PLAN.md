# 38 — Stage I: function-class-matched controls, architecture scaling, noise sweeps, optimisation and resources (post hoc)

Written 2026-12-30, on the lab machine, **before any Stage I code was run and before any Stage I or Stage H noise/full
result was inspected**. The only Stage H outcomes seen at this point are the refit reproduction check (doc 37, deviation H-D1)
and the refit-based F1 deltas (shift vs published Stage B ≤ 0.0016 nats). Everything here is post hoc relative to the Stage B
plan (doc 09) and to doc 35, and must be labelled as such in the manuscript. Trigger: a second pre-submission review
(TQE-style, pasted by the first author on 2026-12-30), summarised in doc 37 §6.

## Questions and experiments
Within-season protocol unless stated: grouped CV, the Stage B fold map (5 repeats × 5 plot-grouped folds), both modes
(additive, replacement), the Stage B penalty grid {1, 3, 10, 30, 100, 300} chosen by inner plot-grouped 5-fold CV on the
training plots, 3 outer seeds with the lowest training objective kept (the Stage B / Stage H "full" protocol).

| Block | Question | Heads (new unless noted) |
|---|---|---|
| I1 Function-class control | Is the circuit's whole function class, fitted classically, any better? | `trig_full`: all 624 non-constant products ∏_q φ(a_q), φ ∈ {1, cos a, sin a, cos 2a, sin 2a} (with two RX uploads and Z readout every ⟨Z_q⟩ lies exactly in this span); `trig_pair`: products of at most two inputs (112 features); `fx_rff200`: 200 random Fourier features of a unit-bandwidth Gaussian kernel (fixed map, convex: kernel-ridge-like nonlinear control); `mlp16`: one hidden layer of 16 tanh units (penalised); refits at stored penalty/seed of Stage B `fx_poly2` and `fx_rff` (for the two-way bootstrap) |
| I2 Architecture scaling | Do width, depth, entanglement topology change generalisation? | width at L = 2: `q_n2` (2 qubits, 2 PCs), `q_n8` (8 qubits, 8 PCs), matched `lin2/trig2`, `lin8/trig8` (Stage B lin8/trig8 refitted for L2); depth at n = 4: `q_L3`, `q_L6` (with Stage H `q1_L4`, Stage B q1 = L2, q2_L1 = L1); topology: `q_all` (CNOT on all 6 pairs) |
| I3 Noise and measurement sweep | How fast does held-out performance degrade with noise and shots? | evaluation-only on the exact refitted q1 (stored penalty and seed): local depolarizing p2 ∈ {0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1} with p1 = p2/10; amplitude damping γ ∈ {0.001, 0.01, 0.05} after every gate on the acted-on qubits; symmetric readout bit-flip e ∈ {0.01, 0.02, 0.05}; shots S ∈ {128, 512, 1024, 4096, 10000}, 10 draws. Training under noise is Stage H (two depolarizing levels). |
| I4 Optimisation | Are results seed-stable; do circuit parameters train; do gradients vanish? | (a) seed stability: q1, trig, lin, trig_full at the stored / selected penalty, 10 seeds, all 25 folds, both modes; (b) trained-circuit diagnostics on the I4a fits: ‖θ* − θ₀‖, gradient norm of the training objective w.r.t. θ at θ₀ and at θ*; (c) gradient variance at random initialisation (θ ~ U(−π, π), 200 draws) of the training objective w.r.t. each θ, for n ∈ {2, 4, 6, 8}, L ∈ {1, 2, 4, 6}, fold r0f0, additive mode |
| I5 Resources | What does each model cost? | forward + backward wall time and peak memory, batch of 1,600 inputs, state-vector n = 2…12 and density matrix n = 2…8, CPU (1 thread) and GPU (float64); per-fit wall time from all fits; analytic gate counts, depth, two-qubit gates, circuit executions needed for a given shot precision |
| I6 Alternative partition | Do the main conclusions survive a different split? | a second 5 × 5 plot-grouped fold map (permutation seeds SEED + 100 + r): q1, lin, trig, trig_full, both modes, full protocol |
| Fourier (Stage H, extended) | What do the trained circuits represent? | interaction share and additive-trig R² for every trained circuit incl. the new widths and depths (grid (2L+1)^n; additive features use harmonics up to L) |

## Analysis rules (fixed now; `scripts/recovery_v2/run_stageI_analysis.py`)
* Contrasts get the Experiment II three-test rule exactly as in doc 35 (plot-cluster bootstrap per leaf, two-way plot ×
  date bootstrap per interval, corrected resampled t over 25 folds; B = 20,000, seed SEED; Holm per requirement within a
  family; supported / inconclusive / not supported). Equivalence bound = max |90% plot-bootstrap CI limit|; margin ±0.03 is
  **not** changed; the margin-sensitivity table (±0.01…±0.05) is reported for every family.
* Family I1 (12 contrasts): q1 vs trig_full, trig_pair, fx_rff200, mlp16, fx_poly2, fx_rff; trig_full vs trig; trig_full vs
  lin; per mode → 2 × 8 = 16 contrasts. Family I2: q_n2 vs lin2, trig2; q_n8 vs lin8, trig8; q_L3, q_L6, q_all vs q1, lin,
  trig; per mode → 2 × 13 = 26. Family I6: q1 vs lin, trig, trig_full; trig_full vs lin, per mode → 8 (L3 over the 25 folds
  of the alternative map).
* Primary decision for "does any circuit beat a classical control": supported in the favourable direction. Reported for
  every contrast regardless.
* Noise / shot sweeps, seed stability, gradients and resources are **descriptive** (plot-bootstrap 95% CIs where a mean
  over leaves is reported; no hypothesis tests).
* Barren-plateau check: report Var[∂L/∂θ] against n and L on a log scale; no fitted decay law is claimed.

## Known limits (to state)
Simulation only, no hardware; noise models are local and Markovian (depolarizing, amplitude damping, symmetric readout
flip), no crosstalk or coherent error; noise in I3 is applied at evaluation to a model trained without noise (Stage H gives
training under noise at two levels); width up to 8 qubits, depth up to 6 layers; one data set, one site, two seasons; no
external validation is available; the second fold map is not an independent cohort.

## Addendum A1 (2026-12-30, after the first smoke task, before any contrast was computed)
The first `trig_full` task (additive, r0f0) selected λ = 300, the top of the Stage B grid. A 624-feature head may need
stronger shrinkage than the grid allows. The primary analysis keeps the pre-fixed Stage B grid. Added as **sensitivity
heads**: `trig_full_xg` and `trig_pair_xg`, identical but selecting λ from the Stage B grid plus {1,000, 3,000, 10,000}.
Analysis: the I1 contrasts q1 vs trig_full / trig_pair and trig_full vs trig / lin are repeated with the `_xg` heads as a
separate family I1x (same rules). Penalty-boundary hits are reported for every head. Seen before this addendum: that one
task's λ and its test log-likelihood (no contrast).

## Addendum A2 (2026-12-30, compute budget; before any q_n8 / q_L6 / q_L3 / q_all / q_n2 result)
* New Stage I circuits (q_n2, q_n8, q_L3, q_L6, q_all) use `circuit_fast` (fused single-qubit gates, entangling block as one
  basis permutation). Verified against the reference simulator over 256 specifications (n 2–8, L 1/2/3/6, four topologies,
  with and without re-uploading, Z and ZZ readout): max |difference| of values and gradients 4.3e-14.
* `q_n8`: penalty selected by the same inner plot-grouped CV but from the reduced grid {10, 30, 100}, where 74–95% of the
  Stage B circuit selections fell (q1 49/50; q3_dense8 48/50). Full nested selection on six values would cost about 24
  GPU-process hours. Reported as a deviation; q_n8 boundary hits are reported against this grid.
* Devices: density-matrix (noise) fits and q_n8 on the GPU (float64; GPU vs CPU agreement 2e-7 on q1, 6.5e-8 on noisy q1,
  the same order as CPU-to-CPU platform differences, doc 37 H-D1); everything else on the CPU. Every task records its device.
