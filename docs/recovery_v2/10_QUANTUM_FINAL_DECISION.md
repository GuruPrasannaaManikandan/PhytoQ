# 10 — Quantum Architecture Classification (Stage B6): ACCEPTED

> **Decision record (2026-12-12):** the user accepted the decision proposed in §4 without amendment ("Accept decision"), after reviewing the registered results and the post-hoc B = 20,000 sensitivity analysis (§1a, deviation D5). The decision is final for Stage B: the simulated circuits are **not beneficial for this task**; **no quantum-advantage claim**; Quantum Model V1 and the Stage 7 outputs are kept unchanged. The decoupled-penalty family (§6 item 3) remains unapproved: it is neither proposed nor started.

Date: 2026-12-12. Source: doc 09 Parts A–C. Everything here is **noise-free classical simulation** of small (4-qubit) circuits, not quantum hardware.

The results passed the verification gate: 1,014 of 1,014 tasks, complete coverage, and all 291 comparisons recomputed independently (doc 09 §C.1).

## 1. Classification under the pre-registered rule

**All quantum variants: "inconclusive"** (grouped CV, both modes; also in LOYO). Because of the test-resolution defect D3 (doc 09 §B.5), "better" or "worse" could not be declared at all, so this formal result does not discriminate between the variants. It is reported as registered and is not repaired here.

### 1a. Post-hoc sensitivity analysis, B = 20,000 (deviation D5; approved 2026-12-12; not the registered result)

Same test, rule and seed; only the bootstrap resolution changes (Holm floor 0.006). Registered values are reproduced exactly from the first 2,000 resamples. Details: doc 09 §C.6.

- **Grouped CV (primary protocol):** 5 of 7 four-PC circuits in add mode are **worse** than the linear head (−0.032 to −0.045, Holm 0.020–0.048). The other cells are inconclusive. **None is better or equivalent.**
- **LOYO 2023→2024:** 2 worse, 18 inconclusive.
- **LOYO 2024→2023:** 3 **better** (q1, q2_L1, q3_noreup in add mode) and 8 worse. The "better" cells are reported as found. The evidence that they come from the coupled-λ confound rather than from the circuit: the classical mlp beats DR8 in the same direction, the classical trig8 is the best model there, and the gains track the selected λ.

## 2. What the verified effect sizes show (descriptive, labelled as such)

| Architecture | Against its input-matched linear control | Against the frequency-matched classical control (trig) | Overall reading |
|---|---|---|---|
| Q1 Stage 7 circuit | Worse in add mode (−0.045 nats, CI excludes 0); n.s. in replace mode | Equivalent (±0.03) in both modes | No benefit |
| Q2 1 layer | Worse (add) | Not shown equivalent (add); equivalent (replace) | No benefit |
| Q3a no re-uploading | Worse (add) | Equivalent | No benefit |
| Q3b dense, 8 PCs | Worse (both modes) | Equivalent (add); worse (replace) | No benefit; worst circuit |
| Q4a no entanglement | Worse (add) | Equivalent | Same as Q1 with zero entanglement |
| Q4b chain | Worse (add) | Equivalent (add) | No benefit |
| Q4c ZZ readout | Worse (add, and borderline replace) | Equivalent | No benefit |
| Q5a frozen random θ | Worse (add) | Equivalent (add) | Training θ adds nothing detectable |
| Q5b fixed IQP map | vs RFF: equivalent (add) | vs quadratic: better (add) | Equals a random-feature classical map |
| Q5c fixed wide random circuit | vs RFF: equivalent (add) | vs quadratic: better (add) | Equals a random-feature classical map |
| Q6 hybrid structure | Not a separate model; every variant above is Q6 | — | — |

**No architecture shows a within-season advantage over the matched classical controls.** The best within-season heads are linear. All circuits are equal to classical trigonometric or random-Fourier features, or worse than them. The cross-season (2024→2023) gains of some circuits are a **penalty-selection artefact** (ρ = 0.95 between selected λ and performance), and a classical control (trig8) was best there.

## 3. Why the circuits do not help (diagnostic evidence; mechanism, not proof)

1. **Function class:** these circuits are low-order trigonometric polynomials (doc 08). Classical trigonometric features with the same frequencies match them.
2. **Signal:** the image signal for this target is weak and mostly linear (Stages 6 and 8). Extra nonlinear capacity is spent on noise: the circuits have a larger generalisation gap than the linear head.
3. **Entanglement and training are inert:** removing all entanglement (Meyer-Wallach 0) or freezing θ changes nothing detectable.
4. **The input bottleneck is not the cause:** 8 PCs (90% of variance) did not help.

## 4. Decision (proposed; accepted 2026-12-12)

- Classify the PhytoQ simulated variational circuits as **not beneficial for this task**. They are equivalent to or worse than matched classical models within season. Cross-season differences are confounded by penalty selection.
- **No quantum-advantage claim**, in simulation or otherwise.
- Keep Quantum Model V1 and the Stage 7 outputs as historical evidence (unchanged).
- **Manuscript framing:** a careful negative result with an explanation of the mechanism, scoped to small, shallow, angle-encoded circuits on this dataset.

## 5. Scope and limits

- 4–8 qubits, ≤ 2 layers, angle encoding only. Simulation only, noise-free.
- One dataset of two seasons. One shared penalty (λ) controls both covariate shrinkage and calendar smoothness.
- Larger or differently structured circuits, quantum kernels with other feature maps, and hardware effects were not tested.
- The statement "classical representability" applies only to the tested family (doc 08).

## 6. Decisions needed

1. ~~D3 remedy~~ **Done (D5, approved 2026-12-12):** B = 20,000 post-hoc sensitivity analysis, reported in §1a alongside the registered result. It does not change the proposed decision. It firms up "worse than linear within season" and makes the LOYO 2024→2023 confound explicit in formal terms.
2. ~~Accept, amend or reject the proposed decision (§4).~~ **Accepted without amendment, 2026-12-12.**
3. Whether a decoupled-penalty specification (λ_cov, λ_spline) should be pre-registered later to resolve the cross-season confound. It would be a new experimental family, needing a separate proposal and approval.


---

**Stage G errata pointer (appended 2026-12-13).** Corrections to this document are listed in `22_CLAIM_TO_EVIDENCE_MATRIX.md` §3. Stage G re-assessments are in docs 17–21. The text above is unchanged.
