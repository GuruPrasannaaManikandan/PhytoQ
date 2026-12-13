# 06 — Quantum Component: Audit and Controlled Evaluation (recovery_v2, Part 7)

Date: 2026-12-12. Branch `recovery/full-scientific-remediation`. Nothing is committed.

**Status:** Stage 7 is complete and verified.
- `run_stage7_quantum.py`: exit 0, 977 s, 3,780 head fits, 0 non-finite.
- `run_stage7b_analysis.py`: exit 0.
- Tests: `tests/recovery_v2`, 17 passed.

**Scope:** classical CPU simulation of an ideal, noise-free 4-qubit state vector. There is no quantum hardware, no noise model and no claim about hardware behaviour.

**Target:** future segmenter-detected visible lesion onset (doc 05 §8).

## 1. Summary

- **The simulated VQC adds nothing measurable to the frozen classical survival reference.** In every pre-specified matched setting it is either worse than, or not distinguishable from, a classical control with the same inputs and fewer parameters (the linear head).
  - This holds across 2 survival models, 2 regularisation strengths and 2 integration modes.
  - It holds within season and in both cross-season directions.
- **In no protocol does it beat the simplest control (a linear head).**
- **The circuit is trained.** Gradients reach it, its parameters move and the optimisation converges. It fits the training data *better* than every classical head, but does worse on held-out data.
  - It is also the most sensitive to initialisation and the worst calibrated.
  - Its function class is exactly a finite trigonometric series (§2.3), which classical models can represent.
- **Conclusion:** the quantum component may be reported only as a controlled negative result. No quantum advantage, and no equivalence, can be claimed.

## 2. Circuit audit (mathematical facts, verified numerically)

Code: `src/recovery_v2/quantum_surv.py`; tests in `tests/recovery_v2/test_quantum_surv.py`.

| Property | Verification | Result |
|---|---|---|
| Independent torch state-vector simulator equals the historical PennyLane circuit (`src/models/quantum_layers.py`, `default.qubit`) | 64 random inputs, final_rz True and False | max \|Δ\| = 5.6e-16 (machine precision) |
| Last-layer RZ angles cannot affect ⟨Z⟩ (diagonal phase → CNOT permutation → diagonal readout) | Randomising them, or removing the gates | output change 5.6e-16 |
| Earlier-layer RZ angles do matter | Shift layer-1 RZ by 1 rad | output change 0.82 |
| Function class | Regress the circuit output on the 5⁴ = 625-term tensor-product basis {1, cos a, sin a, cos 2a, sin 2a} per qubit (3,000 random angle vectors) | R² = 1.000000, max residual 3e-15 |

### 2.1 Gates
Per layer, each qubit gets an RX re-upload of the angle, then RY(θ) and RZ(θ). The last layer has no RZ. A CNOT ring follows, and the readout is ⟨Z_q⟩.

### 2.2 Parameters
16 circuit angles are created, of which **12 are effective**.

### 2.3 Function class
The circuit is **exactly** a trigonometric polynomial with per-qubit frequencies ≤ 2. This is the data-re-uploading Fourier-series property (Schuld, Sweke & Meyer, *Phys. Rev. A* 103, 032430, 2021).

**Control built from this:** the `trig` head below gives a classical model direct access to the same per-qubit frequencies, without cross-qubit products. A linear model on the full 625-term basis would reproduce any such circuit exactly.

## 3. Experimental design (identical to the frozen reference, doc 05 §7)

- **Data:**
  - 2,023 origins and 2,018 intervals (asserted equal to `reference_eligible_origins.csv`).
  - Fold map re-derived and asserted equal to `reference_grouped_cv_fold_map.csv`.
  - Same targets, metrics, subsets and seeds.
- **Reference reproduction:** the D and DR references were refitted inside the Stage 7 run. They match Stage 6b per leaf to within 7.5e-8 nats (L-BFGS numerical tolerance).
- **Head inputs:** the first 4 principal components of the standardised 29 RGB features, fitted on training rows in each fold. They explain 68% of variance.
  - The first design let each head learn its own 29→4 projection (116 parameters). Every nonlinear head overfitted badly with it (pilot on one fold: held-out log-lik −3.0 to −5.4 vs linear −2.93).
  - It was replaced *before* the main run, for all heads equally.
- **Heads.** All have learnable per-input scale and shift (as in v1's `in_scale` / `in_shift`), followed by a readout into the log-hazard:

| Head | Definition | Effective trainable parameters (incl. readout) |
|---|---|---|
| lin | u = s⊙x + c | 12 |
| tanh | tanh(u) (v1 "noVQC" analogue) | 12 |
| mlp | tanh(A·tanh(u) + tanh(u)), A 4×4 (parameter-matched classical) | 28 |
| trig | [sin a, cos a, sin 2a, cos 2a], a = π·tanh(u) (classical Fourier features) | 24 |
| **vqc** | ⟨Z⟩(a; θ), θ trained | **24** (8 + 12 θ + 4) |
| vqc_frozen | ⟨Z⟩(a; θ₀), θ fixed at random init | 12 |

- **Modes:**
  - *replace*: calendar + design + head. Tests whether the head can stand in for the RGB representation.
  - *add*: calendar + design + full linear RGB + head. Tests whether the head adds anything to the reference DR.
- **Pre-specified grid**, with no tuning on test folds:
  - B1 λ=1: all heads × modes.
  - A1 λ=1: lin / mlp / trig / vqc.
  - B1 λ=10: lin / mlp / trig / vqc, as a regularisation sensitivity check.
  - λ penalises the readout, design, linear-RGB and baseline-smoothness terms identically for every head. Circuit angles and scale/shift are unpenalised.
- **Initialisation:**
  - 5 seeds per head (20261211 + s).
  - The seed with the lowest penalised *training* objective is selected, so no test information is used.
  - Every seed's held-out log-likelihood is kept.
- **Statistics:**
  - Held-out log-likelihood per leaf. Grouped CV uses repeat r0 pooled, so each leaf is predicted exactly once (460 leaves); 2023→2024 has 285 leaves and 2024→2023 has 175.
  - Plot-cluster bootstrap with B=2000. Holm correction within protocol × model × mode × λ.
  - Fold shares over all 25 CV folds.
  - Pre-specified equivalence margin: |Δ| < 0.05 nats per leaf, judged with a 90% CI.
  - Within-day stratified AUC (doc 05 §4.1) with plot bootstrap B=1000.

## 4. Results

### 4.1 Held-out log-likelihood, VQC minus control (Δ > 0 means VQC is better)

95% plot-bootstrap CI; Holm-adjusted p in brackets where < 0.05.

| Model | Comparison | Within season (grouped CV) | 2023→2024 | 2024→2023 |
|---|---|---|---|---|
| B1 λ=1 replace | vqc − lin | −0.089 [−0.17, +0.02] | −0.014 [−0.11, +0.08] | **−0.520 [−0.67, −0.36]** (p<0.001) |
| | vqc − tanh | −0.037 [−0.11, +0.04] | +0.154 [−0.03, +0.37] | **−0.419** (p<0.001) |
| | vqc − mlp | +0.048 [−0.05, +0.16] | −0.015 | **−0.334** (p<0.001) |
| | vqc − trig | +0.028 [−0.04, +0.11] | +0.094 | **−0.383** (p<0.001) |
| | vqc − vqc_frozen | −0.002 [−0.06, +0.06] | +0.043 | **−0.156** (p=0.011) |
| | vqc − D (no image) | −0.042 [−0.10, +0.02] | +0.005 | **−0.220** (p<0.001) |
| | vqc − DR (reference) | **−0.121 [−0.21, −0.03]** (p=0.042) | +0.011 | **−0.405** (p<0.001) |
| B1 λ=1 add | vqc − lin | **−0.068 [−0.11, −0.03]** (p=0.005) | +0.096 | **−0.172** (p<0.001) |
| | vqc − mlp | +0.051 | +0.415 [+0.04, +0.88] (Holm 0.13) | +0.017 |
| | vqc − trig | +0.015 | +0.284 [+0.05, +0.53] (Holm 0.09) | +0.031 |
| | vqc − DR | **−0.075 [−0.12, −0.04]** (p<0.001) | −0.034 | **−0.170** (p<0.001) |
| B1 λ=10 replace | vqc − lin | −0.036 [−0.08, +0.01] | +0.082 | **−0.140** (p<0.001) |
| | vqc − trig | −0.004 | −0.013 | **−0.076** (p=0.022) |
| B1 λ=10 add | vqc − lin | **−0.031 [−0.05, −0.01]** (p=0.032) | −0.009 | **−0.058** (p<0.001) |
| | vqc − mlp / trig | −0.005 / +0.007 | −0.023 / −0.003 | **−0.034 / +0.057** (p=0.04 each) |
| A1 λ=1 replace | vqc − lin | **−0.155** (p<0.001) | −0.004 | **−0.164** (p<0.001) |
| A1 λ=1 add | vqc − lin (= DR) | **−0.074** (p=0.004) | −0.060 | **−0.159** (p<0.001) |

Full table: `runs/recovery_v2/stage7/stage7b_pairwise.csv`.

**Main pattern** (counts over all pre-specified comparisons in `stage7b_pairwise.csv`):
- **Against the linear head or DR at matched λ** (30 comparisons): the VQC is significantly worse in **17** after Holm, and **never better**.
- **Against all classical heads** (lin, tanh, mlp, trig, vqc_frozen; 66 comparisons): significantly worse in 17, significantly better in **1**.
  - The one case: vs trig in 2024→2023, B1 λ=10 add mode, +0.057 nats per leaf (Holm p=0.042).
  - In that same setting the VQC is significantly *worse* than lin (−0.058) and mlp (−0.034).
- **Nominally positive but not significant after Holm:** VQC vs mlp/trig in 2023→2024, add mode, λ=1. Those classical heads failed badly in that direction, and the VQC there is still no better than lin.

**Equivalence:** with the pre-specified ±0.05 margin, the VQC is equivalent to a classical head in only 6 of 66 comparisons: 5 at λ=10 (4 of them within season), plus vs vqc_frozen at λ=1. Equivalence is therefore not established in general.

### 4.2 Discrimination and calibration (B1, mean over folds)

| Model | PR-AUC H3 / H5 / H7, within season | 2023→2024 | 2024→2023 | BSS H3, within season | Calibration slope H3, within season |
|---|---|---|---|---|---|
| D (no image) | 0.606 / 0.814 / 0.907 | 0.725 / 0.898 / 0.928 | 0.485 / 0.707 / 0.850 | 0.098 | 0.71 |
| **DR (reference)** | **0.648** / 0.826 / 0.916 | 0.687 / 0.849 / 0.907 | 0.504 / 0.710 / 0.851 | 0.138 | 0.63 |
| lin replace | 0.617 / 0.815 / 0.910 | 0.717 / 0.890 / 0.923 | 0.485 / 0.706 / 0.851 | 0.104 | 0.68 |
| trig replace | 0.600 / 0.806 / 0.905 | 0.687 / 0.855 / 0.890 | 0.474 / 0.691 / 0.848 | 0.079 | 0.59 |
| mlp replace | 0.606 / 0.809 / 0.908 | 0.683 / 0.849 / 0.898 | 0.483 / 0.702 / 0.848 | 0.086 | 0.61 |
| **vqc replace** | 0.592 / 0.802 / 0.900 | 0.678 / 0.835 / 0.882 | 0.479 / 0.703 / 0.843 | 0.063 | 0.55 |
| **vqc add** | 0.621 / 0.810 / 0.901 | 0.676 / 0.834 / 0.899 | 0.488 / 0.707 / 0.843 | 0.085 | **0.47** |

**What the table shows:**
- **Within season, the VQC as a replacement scores below the no-image model D** at every horizon.
- **The VQC add mode has the most over-dispersed predictions of any model** (calibration slope 0.47).
- **On the PLACL=0 subset** (`stage7b_pairwise.csv`), vqc − lin in replace mode is −0.012 PR-AUC at H3 within season and −0.090 in 2023→2024.

### 4.3 Within-day matched discrimination (B1 λ=1, stratified AUC at H3; 1,767 origins in 24 day-strata within season)

| Comparison | Within season | 2023→2024 | 2024→2023 |
|---|---|---|---|
| vqc replace vs lin | 0.489 vs 0.527 (Δ −0.037 [−0.08, +0.02]) | 0.525 vs 0.565 | 0.505 vs 0.524 |
| vqc replace vs trig / mlp | −0.013 / −0.011 | −0.027 / −0.012 | −0.012 / −0.025 |
| vqc replace vs DR | −0.074 [−0.14, −0.004] (Holm 0.42) | −0.076 | −0.028 |
| vqc add vs DR | −0.025 [−0.054, −0.004] (Holm 0.18) | −0.066 | +0.001 |

Within a calendar day, the VQC replacement ranks onset **at chance level** (stratified AUC 0.489).

### 4.4 Optimisation and initialisation diagnostics (`stage7_fit_diagnostics.csv`)

| Quantity (B1 λ=1, median over folds and seeds) | Value |
|---|---|
| ‖∇θ‖ at initialisation | 1.68 (readout 14.6, scale/shift 4.3); ratio ≈ 1/9, not the ≈ 1/1000 seen for the v1 attention block |
| ‖∇θ‖ at convergence | 1e-4 (converged) |
| Displacement of the 12 effective circuit angles ‖θ − θ₀‖ | 2.6 rad |
| Training objective, vqc minus control (replace mode; lower = fits training data better) | −10.2 vs lin, −8.6 vs mlp, −6.8 vs trig, −15.7 vs vqc_frozen |
| Seed SD of per-fold held-out log-lik, within season | vqc 0.047 (replace) / 0.037 (add); classical heads 0.005–0.017; vqc_frozen 0.034 |
| Seed SD in 2024→2023 | vqc replace 0.134; lin 0.000 |
| Fit time per fold (5 seeds) | vqc ≈ 7–13 s vs classical 1–3 s |

**Interpretation:**
- The circuit is not inert. It trains and fits the training data best.
- The extra fit does not generalise: held-out performance is worse and initialisation sensitivity is 3–10× larger. This is an overfitting / variance pattern, not a signal the classical heads miss.
- Training the circuit angles gives no held-out benefit over a *random fixed* circuit within season (Δ −0.002), and is worse in 2024→2023.

### 4.5 Attention

The v1 quantum attention block is retired from the framework. The v1 R2.3 ablation (doc `docs/recovery/04_QUANTUM_CONTRIBUTION_AUDIT.md` §6) showed uniform attention matching learned attention and an identity replacement matching the VQC. The survival framework also has a single origin vector, with no token set to attend over. No attention claim is made.

## 5. Side finding (not used to select any model): the frozen reference is under-regularised

- At λ=10, every head improves over its λ=1 version, and so would the reference.
  - `lin|add|l10` is the reference DR with a stronger penalty plus a 4-PC head.
  - Its held-out log-lik is −2.213 within season, −2.127 in 2023→2024 and −2.920 in 2024→2023, against DR at λ=1: −2.232, −2.513 and −3.261.
- Consequently, comparisons of "VQC at λ=10" with "DR at λ=1" look positive (e.g. +0.38 in 2023→2024). **That gain comes from regularisation, not from the circuit.** At matched λ the VQC is again ≤ lin.
- λ=1 was frozen in doc 14 / 05 without tuning. **Recommendation for review:**
  1. In a separate, pre-registered step, re-select λ by nested CV on training folds only.
  2. Then re-report the Stage 5/6 classical results with the selected λ.
  3. Keep the λ=1 results as historical.
- This does not change any quantum conclusion, because every quantum comparison above is at matched λ. **Resolved 2026-12-12:** a pre-registered nested-CV λ selection was run (doc 07). The tuned reference DR is −2.208 within season, better than every VQC configuration (best: −2.251). The verdict in §6 is unchanged.

## 6. Verdict

| Question | Answer |
|---|---|
| Does the VQC improve the frozen classical reference? | **No.** Worse within season (add: −0.075 nats per leaf, Holm p<0.001) and in 2024→2023; no difference in 2023→2024 |
| Does it beat classical controls with the same inputs and ≤ the same number of parameters? | **No.** Never better than the linear head (worse in 17 of 30 matched comparisons with lin/DR). One isolated significant gain vs trig (2024→2023, λ=10 add), where it is worse than lin and mlp |
| Is it equivalent (±0.05 nats per leaf)? | Only in 6 of 66 comparisons with classical heads. **Not established in general** |
| Does training the circuit matter? | No held-out benefit over a random fixed circuit |
| Is the function class beyond classical reach? | **No.** It is exactly a 625-term trigonometric series in 4 inputs (§2) |
| Can a quantum advantage be claimed? | **No.** Report as a controlled negative result: a simulated 4-qubit VQC head inside a survival model gives no measurable benefit and adds variance |

## 7. Limitations

1. Ideal simulation only. Noise would further degrade a hardware implementation, and nothing here speaks to hardware.
2. One circuit family: 4 qubits, 2 layers, ring entanglement, Z readout, 4-PC inputs. Other encodings, depths or observables were not searched. That is deliberate, to avoid blind tuning, but it means the result does not cover all VQC designs.
3. The 4-PC input bottleneck (68% of variance) limits every head equally. The linear full-RGB reference DR is not bottlenecked.
4. Five initialisation seeds, with selection by training loss. A larger seed budget would further reduce selection noise but not the mean differences.
5. Within-day strata and LOYO single-split CIs are wide (doc 05 §9).

## 8. Files

- **Code:**
  - `src/recovery_v2/quantum_surv.py`
  - `scripts/recovery_v2/run_stage7_quantum.py`
  - `scripts/recovery_v2/run_stage7b_analysis.py`
  - `tests/recovery_v2/test_quantum_surv.py` (10 tests)
- **Outputs (`runs/recovery_v2/stage7/`):**
  - `stage7_predictions.csv.gz` (selected seed)
  - `stage7_leaf_loglik.csv.gz` (all seeds)
  - `stage7_fit_diagnostics.csv`
  - `stage7_meta.json`
  - `stage7b_*.csv`
- **Logs:** `runs/recovery_v2/stage7.log`, `runs/recovery_v2/stage7b.log`.


> **Correction appended 2026-12-12 (Stage A audit §B1).** The count "significantly worse in 17 of 30 comparisons with lin/DR at matched λ" double-counts.
> In add mode, the 4-PC linear head is nearly collinear with the full linear RGB term, so VQC-vs-lin|add and VQC-vs-DR are near-duplicates (identical to 3 decimals for A1_tv).
> The 30-set also shares its 18 linear-head rows with the 66-set.
> Under a single Holm correction across all 93 VQC comparisons, the VQC is significantly worse than a classical head in 11 and better in 0; worse than lin/DR at matched λ in 12, better in 0.
> Two further qualifications:
> - In replace mode, the VQC sees 4 PCs while DR sees all 29 features, so VQC-replace vs DR is not input-matched. The input-matched contrast is VQC vs lin replace.
> - The ±0.05 equivalence margin was fixed in code before the Stage 7 outputs existed (timestamp evidence only), not in a pre-registration document.
> The verdict in §6 is unchanged. The original text above is unchanged.
