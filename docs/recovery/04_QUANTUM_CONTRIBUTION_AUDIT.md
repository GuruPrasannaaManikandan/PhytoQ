# 04 — Quantum Contribution Audit (Stage 5)

Date: 2026-12-11. Built on `docs/investigation/02_QUANTUM_AUDIT.md` (prior audit). Each prior claim was checked again against the code and `runs/final_phase16/`. No new training was run in this stage.

## 1. Verification of prior claims

| Claim | Re-check | Verdict |
|---|---|---|
| 4 qubits, `default.qubit`, backprop | `src/models/quantum_layers.py` L46–68 | **VERIFIED.** Exact state-vector simulation on CPU. No hardware. |
| 8 of 48 parameters are ineffective (final-layer RZ) | Circuit L56–67. In the **last** layer, RZ is followed only by CNOTs (a permutation of basis states), and the readout is ⟨Z⟩ (diagonal). Outputs depend only on |amplitude|², which a diagonal phase followed by a permutation cannot change. Earlier-layer RZ angles are followed by RX/RY in the next layer, so they **are** effective. This holds for ring, linear and no entanglement. It is a mathematical guarantee for this topology, not just an empirical result. | **VERIFIED (exact).** These parameters can be removed without changing the function. |
| Attention weights ≈ 0.25 (uniform) | Prior diagnostics: entropy 1.382–1.385 vs ln4 = 1.386 | VERIFIED from the stored diagnostics (not recomputed: no checkpoints locally). |
| Small gradients reach the circuit | Prior: ‖∇θ‖ ≈ 2–4e-4 vs 0.3 total, at initialisation only | PARTIALLY VERIFIED. Behaviour during training is unknown. |
| Not better than the strongest classical baseline | See §2 | **VERIFIED** |
| Zenodo small gain, methodologically weak | Prior: ΔPR = +0.010, unclustered, 3 seeds | VERIFIED as reported. Not reproduced here. |
| Seed collapse | Zenodo seed 2026 | VERIFIED as reported. Also visible on Track A: E6 4q-noent Cohort_B H3, SD = 0.199 across only 2 seeds. |
| Model tests pass | `pytest tests/models` → 7 passed, 1 skipped | VERIFIED today |

## 2. Where the quantum model sits (Track A, test set, plot-grouped, test n=238)

Best PR-AUC per horizon (`baselines/tabular_primary_s0_test.csv`, single seed):

| Horizon | Base rate | Best overall | Handcrafted RGB logreg | E6 4q (mean of 3 seeds, Cohort_A) | E5 4d classical |
|---|---|---|---|---|---|
| H3 | 0.374 | **metadata-only logreg 0.649** | 0.640 | 0.603 ± 0.026 | 0.588 ± 0.023 |
| H5 | 0.619 | **metadata-only logreg 0.825** | 0.822 | 0.795 ± 0.043 | 0.812 ± 0.036 |
| H7 | 0.782 | **metadata-only logreg 0.922** | 0.905 | (see qml_ablations) | — |

Key observations:
1. The **metadata-only model** (day-of-year, hour, obs index, treatment, genotype, foreground %) **is the best or tied at every horizon**. Simple handcrafted RGB logistic regression comes next. The deep and quantum models are below both.
2. E6 vs E5 paired differences (`qml_paired_comparisons.csv`): every 95% CI includes 0 at H3 and H5. 6q vs 6d at H5 is +0.037, CI [−0.005, 0.079], so not significant.
3. Every configuration uses **2–3 seeds**. The seed SD (0.01–0.08, up to 0.2) is as large as the effects under test.

## 3. Answers to Part 5 questions

1. **Ineffective parameters guaranteed?** Yes, for the last layer under Z readout (§1).
2. **Simplify without changing behaviour?** Yes. Drop the last-layer RZ. This is a function-preserving reduction from 24 to 20 parameters per VQC.
3. **Remove responsibly?** Yes, in a new, labelled v2 config. Historical results stay as they are.
4. **Gradients reaching the circuit?** Yes (non-zero, and tests confirm flow), but they are about 1000× smaller than the classical gradients at initialisation.
5. **Attention useful?** No evidence. It is uniform, so Q/K contributes nothing measurable. The block behaves like averaging the V-tokens plus a residual.
6. **Representation advantage?** None shown. Function class: a trigonometric polynomial with frequency ≤ 2 per input on 4 inputs, which a small classical MLP can approximate.
7. **Matched baselines appropriate?** Nearly. Δ = 32 parameters (prior Q3). Wider classical controls (16d, 32d) already exist and do not lose to E6.
8. **Equivalence, superiority, or neither?** **Neither is established.** No superiority. Equivalence was tested by TOST only in limited settings and only with 3 seeds. The honest statement is "no detectable difference; CIs of ±0.05 PR-AUC".
9. **Seeds sufficient?** No. ≥10 seeds per configuration are needed for a seed-variance-aware comparison (Stage 6).
10. **Robust to splits and initialisation?** Not shown. There is one plot split, and seed variance is high.

## 4. Legitimate tests to run (no blind tuning)

- **Q-ablation 1, frozen Q/K.** Replace f_qk with identity, or fix the attention to uniform. If PR-AUC is unchanged, the attention mechanism is shown to be inert.
- **Q-ablation 2, v2 circuit.** Same model without the dead RZ. Expected to be functionally identical; this is a sanity check.
- **Q-ablation 3, "no-VQC".** Replace the VQC by identity/tanh with no extra parameters. This measures whether the nonlinearity matters at all.
- Run all of these on the **same ≥10 seeds**, with a plot-cluster paired bootstrap, under the Stage 6 design.

## 5. Conclusion

**The current quantum component does not contribute meaningfully to predictive performance.** Its attention is inert, and the deep models as a whole are beaten by a metadata-only logistic regression. The quantum part can be kept in the paper only as a **controlled negative or neutral finding**: "a simulated 4-qubit VQC substitution provides no measurable benefit". It cannot be the headline. Claims of "quantum attention learns cross-modal structure" or any form of advantage must be removed.

## 6. R2.3 outcome (10-seed ablation, 2026-12-12)

The pre-registered tests in section 4 were run. Full results are in 06 section D.

- E6 is never better than E5.
- E6 is significantly worse under year generalisation at H5/H7.
- The identity replacement (noVQC) matches or beats E6.
- Uniform attention matches learned attention.

**Verdict:** the simulated VQC adds no measurable benefit in this task. No quantum advantage can be claimed. At most, the quantum component can be reported as a negative/neutral ablation.
