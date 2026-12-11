# Deliverable C/D: Quantum implementation, mathematics and defect audit

Source: `src/models/quantum_layers.py` (178 lines). It is the only quantum code in the project. It is used by E6 (Track A), the Zenodo benchmark and Track B through `QuantumEnhancedAttentionBlock`.
Backend: PennyLane `default.qubit`, an **exact state-vector simulation on a CPU**. No quantum hardware was used. There is no shot noise.

## 1. Mathematical formulation (our own notation)

Input: one token x ∈ ℝ⁴ (after LayerNorm). There are 4 qubits, so n = 4, and L = 2 layers.

**Encoding.** a = π · tanh(s ⊙ x + b), where s, b ∈ ℝ⁴ are trainable and a ∈ (−π, π)⁴.

U_enc(a) = ⊗ᵢ RX(aᵢ), where RX(α) = exp(−i α X / 2).

**Variational layer l.**
V_l(θ) = C_ring · ⊗ᵢ [ RZ(θ_{l,i,1}) · RY(θ_{l,i,0}) ]
where C_ring = CNOT(3→0)·CNOT(2→3)·CNOT(1→2)·CNOT(0→1).

**State with data re-uploading.**
|ψ(x)⟩ = V_2 U_enc(a) V_1 U_enc(a) |0000⟩
(without re-uploading, the second U_enc is omitted).

**Readout.** zᵢ(x) = ⟨ψ(x)| Zᵢ |ψ(x)⟩ ∈ [−1, 1], i = 1..4. The output z ∈ [−1, 1]⁴ replaces the classical tanh-MLP output.

**Function class.** Each aᵢ enters through RX twice, so every zᵢ is a trigonometric polynomial in each aᵢ with frequencies at most 2. Pérez-Salinas et al. (2020) and Schuld et al. (2021) show that re-uploading increases the accessible frequencies. With 2 uploads the map is a smooth, low-frequency function of 4 inputs.

**Gradients.** `diff_method="backprop"` means PyTorch autograd differentiates through the simulator's complex matrix products. Gradients are exact and cheap here. On hardware this is impossible; you would need the parameter-shift rule, which needs 2 extra circuit runs per parameter.

**Parameters per VQC:** s (4) + b (4) + θ (2·4·2 = 16) = 24. E6 has two VQCs (Q/K and V), so 48.

## 2. Forward pass for a single sample (E6, Track A)
1. Weather (336 × 11), the RGB 4-frame ResNet embeddings and metadata (22) are encoded classically into four 48-d vectors.
2. Four linear maps produce 4 tokens of 4 numbers each: T ∈ ℝ^{4×4}.
3. LayerNorm normalizes each token to mean 0 and variance 1.
4. **Each token is passed through VQC_qk and VQC_v separately.** That is 8 circuit evaluations per sample (4 tokens × 2 circuits). PennyLane broadcasts the batch in one call.
5. Q = W_q·VQC_qk(X), K = W_k·VQC_qk(X), and A = softmax(QKᵀ/2), a 4 × 4 matrix of token-to-token weights.
6. H = T + W_o (A · VQC_v(X)). The residual and FFN follow.
7. Flatten the 16 numbers, apply a 2-layer MLP, then a sigmoid to get P(lesion within k days).

## 3. Defect audit

| # | File / function | Defect | Evidence | Consequence | Severity | Status | Proposed correction | Validation |
|---|---|---|---|---|---|---|---|---|
| Q1 | quantum_layers.py `_circuit` (l.61-63) | **The final-layer RZ rotations are dead parameters.** RZ is diagonal in the computational basis, CNOTs only permute basis states, and ⟨Z⟩ depends only on basis probabilities, so RZ before the last CNOT ring cannot change any output. | Gradient w.r.t. θ[1,:,1] = 3e-8. Shifting those angles by 1.3 rad changes the output by 1e-7 (float noise). Tested for both reupload settings. | 4 of 24 parameters per VQC (8 of 48) never learn. Reported quantum parameter counts are overstated. No effect on accuracy. | Low (correctness of reporting) | **CONFIRMED; documented by test** (tests/models/test_audit_fixes.py) | Keep the architecture (results are already published). Report "40 effective quantum parameters". Optionally, a v2 removes the last-layer RZ or measures ⟨X⟩/⟨Y⟩. | `theta.grad[1,:,1] == 0` unit test (add to tests/models). |
| Q2 | QuantumEnhancedAttentionBlock | **Attention is uniform**, so the Q/K circuit has no effective influence. | Attention per token 0.24–0.27, entropy 1.382–1.385 vs ln 4 = 1.386 (p5_int01_attention_diagnostics.csv). | E6 ≈ "mean of VQC_v(tokens)" + residual. The "quantum attention" label overstates what is learned. Explains E5 ≈ E6. | High (interpretation) | **CONFIRMED** | No code change. The paper must describe it accurately. A diagnostic run could freeze f_qk and show identical results. | Compare E6 with f_qk = identity (requires retraining). |
| Q3 | MatchedClassicalTransform | **Not exactly parameter-matched:** 40 vs 24 per transform (+32 total, or +40 if dead parameters are counted). | Instantiated counts: E5 68,507 vs E6 68,475. | Minor confound in "matched" comparisons. | Medium (claim wording) | CONFIRMED | Wording: "near-matched (Δ = 32 parameters, 0.05 %)". | — |
| Q4 | Whole E6 model | **The quantum layer receives a tiny gradient:** ‖∇f_qk‖ ≈ 2–4·10⁻⁴ vs ‖∇all‖ ≈ 0.3 at init. | Init diagnostic (seeds 42, 1337, 2026). | The circuit parameters move slowly. Most learning happens in the 68 k classical parameters. | Medium | CONFIRMED (at init only) | Report it. A v2 could use a separate, larger learning rate for quantum parameters (would be a new, labeled experiment). | Log per-epoch ‖Δθ‖ in a rerun. |
| Q5 | E6 on Zenodo, seed 2026 | **Seed-specific collapse** in 4 of 5 folds (ROC 0.71–0.84 vs 0.88–0.99). | p5_ext01_zenodo_wheat_folds.csv | High seed variance, so 3 seeds is too few to estimate E6 reliably. | Medium | CONFIRMED (symptom). Cause UNKNOWN. | Report it. Use ≥ 5 seeds and report the seed distribution. | Rerun with logging (needs data/raw). |
| Q6 | Saturation of π·tanh encoding | Hypothesis: gradients die when |s·x + b| is large. | 0 % of angles have |tanh| > 0.95 at init (LayerNorm bounds |x| ≤ √3). | — | — | **REJECTED at init** (could still occur after training if s grows) | — | Inspect the trained s from checkpoints (not available locally). |
| Q7 | Tensor shapes and broadcasting | Checked: `(…,4)` → reshape(−1, 4) → broadcast QNode → stack → reshape back. Output dtype is cast to the input dtype. | Ran on (1,4) and (32,4) without error. Gradients flow to s, b and θ. | — | — | No defect | — | tests/models/test_models_and_quantum.py |
| Q8 | Seeding | `set_seed` does not enable `torch.use_deterministic_algorithms`. DataLoader shuffling depends on the global RNG, which is consumed differently by E5 and E6 init (different parameter counts). | run_deep_and_quantum.py:42 | The data order differs between paired E5 and E6 runs with the same seed, which adds noise to the pairing. | Low | **FIXED 2026-12-11** (`make_seeded_loader`, `shuffle_seed`) | Pass a dedicated `torch.Generator(seed)` to the DataLoader. | Two runs produce identical batch orders (test added). |
| Q9 | Runtime claims | 1.7–2.7× CPU training time | phase4 CSV | Simulation overhead, not a quantum property. On hardware, overhead would be far larger (shots, queueing, parameter-shift). | Info | Verified | State it explicitly. | — |

**No crash, NaN, shape mismatch or wrong-gradient bug exists in the quantum code.** The "instability" is (a) high seed sensitivity (Q5, F4) combined with (b) small validation sets driving early stopping, and (c) a quantum layer that is structurally marginal (Q2, Q4).

## 4. What the quantum experiments can and cannot show
- **Can:** in this architecture and on these data, replacing a 4-d classical nonlinear pre-map with a simulated 4- or 6-qubit re-uploading VQC changes test PR-AUC by less than ±0.05 at 4 qubits (TOST). It does not improve accuracy across Track A and its ablations. It costs 1.7–2.7× CPU time in simulation.
- **Cannot:** say anything about quantum advantage in general, about hardware performance, or about "quantum attention" learning cross-modal structure, because the measured attention is uniform.
- **Mixed secondary signals that must be reported:** Zenodo 3-seed ensemble ΔPR = +0.010 (p = 0.01, unclustered); AgriDataValue 1-day horizon ΔPR = +0.14 to +0.18 (p ≤ 0.005, but on autocorrelated daily data from one site, with no blocking or multiplicity correction, and the sign reverses at 3 and 7 days). Lecce: E6 R² 0.68 < E5 0.72 ≪ ridge 0.96.
