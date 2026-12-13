# 08 — Quantum Architecture Audit (Stage B1)

Date: 2026-12-12. No data and no training were used. Numerical checks come from `scripts/recovery_v2/run_stageB1_circuit_audit.py` → `runs/recovery_v2/stageB1/stageB1_circuit_audit.json`.

Everything here concerns **noise-free classical state-vector simulation**. Nothing was run on quantum hardware, and nothing here bears on hardware performance.

## 1. The two circuits audited

| | v1 (E6, Quantum Model V1, kept unchanged) | v2 survival head (Stage 7) |
|---|---|---|
| Code | `src/models/quantum_layers.py::VariationalQuantumTransform` inside `QuantumEnhancedAttentionBlock`; `src/models/deep_models.py::MultimodalTokenAttentionNet` | `src/recovery_v2/quantum_surv.py::vqc_expz`, `Head("vqc")` |
| Simulator | PennyLane `default.qubit`, backprop | Own torch state-vector simulator (equal to PennyLane to 1e-12; tested) |
| Qubits × layers | 4 × 2 | 4 × 2 |
| Input | Each of 4 tokens (width 4) after `LayerNorm(4)` | 4 fold-fitted principal components of the 29 RGB features |
| Encoding | a = π·tanh(s⊙x + c); RX(a_q) on qubit q, re-uploaded before each layer | Same |
| Trainable block | RY(θ₁) RZ(θ₂) per qubit per layer | Same, last-layer RZ removed |
| Entanglement | CNOT chain 0→1→2→3 plus 3→0 (ring) | Same |
| Readout | ⟨Z_q⟩, q = 1..4 | ⟨Z_q⟩ → linear readout w into the log-hazard |
| Gates per evaluation | 8 RX, 8 RY, 8 RZ, 8 CNOT = 32; depth ≤ 14 | 8 RX, 8 RY, 4 RZ, 8 CNOT = 28; depth ≤ 13 |
| Where it sits | Two VQCs per block (query/key latent and value latent), each applied to all 4 tokens. Softmax attention over the 4 modality tokens, residual connection, FFN. | Single head; calendar baseline and design effects stay classical |
| Optimiser | AdamW, lr 1e-3, weight decay 5e-4, gradient clipping 2.0, BCE with positive-class weight, 28 epochs, early stopping (patience 7), θ ~ 0.1·N(0,1) | L-BFGS (`_fit`, 300 iterations) on the penalised interval likelihood; 5 initialisations, the best training objective kept; θ ~ 0.1·N(0,1) |

### Diagram (both circuits; one layer shown, repeated L = 2 times)

```
q0 ─RX(a0)─RY(θ00)─RZ(θ01)─●───────────X─
q1 ─RX(a1)─RY(θ10)─RZ(θ11)─X─●─────────┼─
q2 ─RX(a2)─RY(θ20)─RZ(θ21)───X─●───────┼─
q3 ─RX(a3)─RY(θ30)─RZ(θ31)─────X───────●─      (layer 2: RZ omitted in v2; measure ⟨Z⟩ on each qubit)
```

### Mathematical form

Write U_enc(a) = ⊗_q RX(a_q) and W_l(θ) = CNOT_ring · ⊗_q RZ(θ_lq2) RY(θ_lq1). Then

f_q(a) = ⟨0| U†(a,θ) Z_q U(a,θ) |0⟩, with U = W_2 U_enc(a) W_1 U_enc(a).

Each a_q enters through two RX gates, so f is a trigonometric polynomial with integer frequencies in {−2,…,2} per input. That gives at most 5⁴ = 625 Fourier terms. This was verified in Stage 7: a least-squares fit on this basis gives R² = 1 with residual ≈ 1e-15.

## 2. Parameter redundancy (numerical)

| Finding | Evidence | Consequence |
|---|---|---|
| **Last-layer RZ gates are inert** (both circuits) | Gradient of every last-layer RZ entry is exactly 0 for v1 and v2. RZ is diagonal; the CNOT ring permutes basis states; ⟨Z⟩ is diagonal. | v1: 4 of 16 θ per VQC are dead (8 per attention block). v2 removed them. Circuit θ Jacobian rank = 12 of 16. |
| v2 head identifiable directions | Jacobian of the scalar head output with respect to (s, c, θ, w): rank 24 of 28 created | "24 effective parameters" (Stage 7) confirmed |
| **v1 LayerNorm removes 2 of 4 input degrees of freedom** | LayerNorm output has row sum 1e-15 and row variance 1.000. Jacobian singular values (3.1, 3.1, 3e-4, 0): the third is an eps artefact. | Each token reaches the circuit on a 2-dimensional manifold (zero mean, unit norm), then an affine map. The 4-qubit circuit receives 2 effective inputs per token. |
| **Two consecutive element-wise affine maps** (v1) | `norm1` γ, β (8) followed by `in_scale`, `in_shift` (8 per VQC) | Not separately identifiable along a single path. Partly identifiable only because the q and v VQCs share `norm1`. |
| **E5 "parameter-matched" control is not matched** | Per transform: VQC 24 parameters (20 effective) vs classical 40. Block 200 vs 232. Whole network 68,379 vs 68,411. | The attention block is 0.3% of the network's parameters, so the comparison mostly tests the shared encoders. E6 has fewer effective block parameters than E5. |
| v1 tokens | 4 tokens: weather, RGB sequence, latest RGB, metadata, each projected to width 4 | Attention mixes 4 tokens; the quantum transforms act on each token separately (no cross-token quantum operation) |

## 3. Training and initialisation

- Small-angle θ initialisation (0.1·N(0,1)) puts both circuits close to the identity-plus-encoding regime at the start.
- Stage 7 measured training gradient norms of order 1, i.e. no barren plateau at 4 qubits, as expected for 4 qubits and 2 layers. Stage B2 measures gradient variance over random initialisations directly.
- **v1:** stochastic first-order optimisation with dropout and early stopping. The Stage 2 recovery found E6 seed-to-seed spread larger than the E5–E6 difference.
- **v2:** deterministic quasi-Newton optimisation on a penalised likelihood with multiple restarts. This removes optimiser noise as an explanation for v2's results.

## 4. What the audit implies for Stage B

1. v1's quantum block cannot be evaluated in isolation: it is 200 parameters inside a 68k-parameter network, and its comparator is mismatched. **The v2 head design (circuit as the only learned nonlinearity on fixed inputs) is the right test bed**, and Stage B continues with it. v1 is kept unchanged as historical evidence (doc 06 and the R2 recovery).
2. The architectural factors Stage B should vary, each pre-registered in doc 09 Part A:

| Factor | Variant |
|---|---|
| Depth | 1 layer |
| Re-uploading | Encoding once |
| Input bandwidth | Dense 2-angle encoding of 8 PCs |
| Entanglement | None / chain / ring |
| Readout | Adding ZZ correlators |
| Training | Trainable vs frozen random circuit |
| Feature map | Fixed quantum feature maps (IQP-type ZZ map, wide random frozen circuit) feeding a convex readout |

3. Every quantum variant needs a classical control with the **same inputs** and comparable capacity: linear, tanh, MLP, trigonometric features, random Fourier features, quadratic features, and the 8-PC linear and trigonometric heads. It also needs λ chosen by the **same nested procedure** for every model, to remove the Stage 7 asymmetry where references got one fit and heads got five seeds.

The Fourier finding (§1) **does not** imply that every quantum model is useless. It implies that, for *this* circuit family, any advantage would have to come from inductive bias or trainability rather than expressivity that classical models cannot reach. Stage B tests that empirically.
