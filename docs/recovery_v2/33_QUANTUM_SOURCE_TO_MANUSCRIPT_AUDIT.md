# 33 — Independent Source-Code-to-Manuscript Audit of the PhytoQ Quantum Work

**Date:** 2026-12-13. **Mode:** read-only.
- No project file was modified other than creating this report.
- No training was run.
- No artifact was changed.
- Nothing was committed.

**Method**
- Every claim below was re-derived from source code, saved artifacts or the git history.
- Earlier audits (`docs/investigation/02`, docs 08–10, 20) were treated as hypotheses and checked.
- Where a claim could not be checked, it is marked **UNVERIFIED** with the missing evidence named.

**Confidence labels:** **H** high (direct source and artifact evidence) · **M** medium (indirect) · **L** low (no artifact).

---

## 0. Map of implementations, runs and artifacts

| ID | Implementation | Source | Used by (runs) | Results artifacts | Code version that produced the results |
|---|---|---|---|---|---|
| **Q-A** | Original VQC (`VariationalQuantumTransform`) | `src/models/quantum_layers.py:23–86` | inside Q-B | — | — |
| **Q-B** | Quantum attention block (`QuantumEnhancedAttentionBlock`, `use_quantum=True`) | `quantum_layers.py:111–183` | E6 (Track A), Track B, Zenodo | — | — |
| **Q-C** | Original hybrid model E6 (`MultimodalTokenAttentionNet`, `use_quantum=True`) | `src/models/deep_models.py:223–301` | Phase 4 (`src/training/run_deep_and_quantum.py`), Phase 5 ablations (`src/phase5/run_quantum_critical_ablations.py`), recovery R2.3 (`scripts/recovery/run_r2_deep.py`) | `data/processed/phase4/results/deep_and_quantum_summary.csv`, `…/predictions/phase4_deep_quantum_predictions.csv`; `data/processed/phase5/results/p5_qml_*.csv`, `p5_int01_attention_diagnostics.csv`, `p5_ext01_zenodo_wheat_folds.csv`; `runs/recovery_v1/recovery_v1_r2_deep_*.csv` | Phase 4/5 CSVs last written at commit `236b99b` (2026-11-28), **before** fix commit `0b6754d` (2026-12-11). R2.3 written at `11f303e` (environment git sha `30c4339`, after the fix). |
| **Q-D** | Matched classical control E5 (`MatchedClassicalTransform`, `use_quantum=False`) | `quantum_layers.py:89–108` | same as Q-C | same | same |
| **Q-E** | Track B sequence attention (E5/E6) | `deep_models.py:304–351`; `src/training/run_track_b_iot.py` | AgriDataValue vineyard; Lecce soil moisture | `data/processed/phase4/results/track_b_*_results.csv`, `…/predictions/track_b_*` | pre-fix (`236b99b`) |
| **Q-F** | Stage 7 survival head circuit (`vqc_expz`, `Head`) | `src/recovery_v2/quantum_surv.py` | recovery Stage 7 | `runs/recovery_v2/stage7/` | recovery |
| **Q-G** | **Benchmark heads used in the IEEE manuscript** (`circuit`, `HeadB`, `HeadSurv`) | `src/recovery_v2/quantum_surv_b.py`; runner `scripts/recovery_v2/run_stageB_architectures.py`; analysis `run_stageB_analysis.py` | Stage B (1,014 fits, 291 comparisons) | `runs/recovery_v2/stageB/*` (+ `sensitivity_B20000/`), `stageB1/stageB1_circuit_audit.json`, `stageB2_trainability.json` | recovery |
| **Q-H** | Classical controls for Q-G: `lin`, `tanh`, `mlp`, `trig`, `fx_rff`, `fx_poly2` | `quantum_surv_b.py:101–174` | Stage B | same | recovery |

**Not on disk** (expected by code or tests):
- `runs/phase4/*.pt` checkpoints;
- `runs/phase4/bundles/*`;
- per-epoch training histories (the code returns them but never writes them, `run_deep_and_quantum.py:143`, `_record_experiment`);
- `data/processed/sensors/agridatavalue_vine_real_only_cleaned.csv`;
- the Zenodo raw zip.

## 1. Part 1 — Implementations, specified separately

### Q-A Original VQC (one copy)

| Item | Value (source) |
|---|---|
| Input / output | (…, 4) → (…, 4); `forward` reshapes to (N, 4) (l.78–86) |
| Qubits | 4 (`n_qubits=d_model=4`) |
| Encoding | RX(a_q), a = π·tanh(s⊙x + b) (l.82); s, b ∈ ℝ⁴ trainable (l.51–52) |
| Trainable gates | per layer and qubit: RY(θ[l,q,0]), RZ(θ[l,q,1]) (l.65–68); θ ∈ ℝ^{2×4×2}, init 0.1·N(0,1) (l.54) |
| Entanglement | CNOT chain 0→1→2→3 plus closing CNOT 3→0 (ring) per layer (l.69–73) |
| Repetitions | L = 2; RX re-uploaded before every layer when `reupload=True` (l.62–64) |
| Measurement | **four separate** ⟨Z_q⟩ (l.74), stacked as a 4-vector (l.85). **Not averaged.** |
| Parameters | s 4 + b 4 + θ 16 = **24** |
| Simulator / differentiation | PennyLane `default.qubit`, analytic (no shots), `diff_method="backprop"`, `interface="torch"` (l.56–59): exact state vector with torch autograd |
| v1 default | `final_rz=True`, so the last-layer RZ gates are present (l.38) |

### Q-B Quantum attention block

- Two Q-A copies: `q_transform` (query/key latent) and `v_transform` (value latent) (l.128–139).
- LayerNorm `norm1` (l.164) → `qk_latent = q_transform(x_norm)`, `v_latent = v_transform(x_norm)`.
- Q = W_q·qk_latent, K = W_k·qk_latent (4×4 linear, with bias).
- Scores QKᵀ/√4; **softmax over the 4 tokens** (l.171–178); dropout on the attention weights.
- `agg = attn·v_latent` (**no value projection**).
- `h = tokens + out_proj(agg)` (**residual**), then `h + FFN(norm2(h))` (l.181–182).
- Quantum parameters: 48 nominal. The whole block has 200 (`stageB1_circuit_audit.json` → `v1_block.trainable_params = 200`).

### Q-C Original hybrid model E6

- Weather 14 d × 11 channels → Conv1d + GRU + attention pooling (48).
- RGB: **precomputed frozen ResNet-18 embeddings** (512) × 4 frames → linear + LayerNorm + GRU head.
- Metadata → linear (48).
- Four tokens of dimension 4: weather, RGB sequence, RGB t0, metadata (l.290–298).
- Q-B, then flatten (16) → MLP(16) → logit (l.268–273, 299–300).
- Parameters: **68,475** (primary) / 68,379 (year protocol), from `deep_and_quantum_summary.csv`.
- **Quantum share 48 / 68,475 = 0.070%**; the block is 200 / 68,475 = 0.29%.

### Q-D Classical control E5

- `MatchedClassicalTransform`: s, b (8) + two bias-free 4×4 linears (32) = **40 per transform**, against 24 for the VQC. It is **not parameter-matched**.
- Model total **68,507**, i.e. 32 more than E6.
- Function: h = tanh(s⊙x + b); h ← tanh(W h + h), twice.

### Q-G Benchmark heads (manuscript §IV-D, §V-C)

- `circuit(a, θ, n=4, L∈{1,2}, encoding rx|dense, reupload, ent ring|chain|none, obs z|zz)`.
- The angles a = π·tanh(s⊙x + c) are **identical for the circuit and the trig control** (`HeadB.forward` l.130–137).
- Inputs: the first 4 PCs of the RGB block (8 in `q3_dense8`, dense encoding on **4 qubits**). **Every trainable circuit has n = 4** (verified from `stageB_fits.csv` specs). The fixed "wide" circuit is wide in its angle range (θ ~ U(−π, π)), not in qubits (`fixed_features`, l.162–164).
- Simulator: own PyTorch state vector. Equivalence chain:
  - `test_simulator_matches_pennylane`: PennyLane Q-A ≡ `vqc_expz`, 1e-12;
  - `test_q1_equals_stage7_circuit`: `vqc_expz` ≡ `circuit` q1, 1e-12;
  - both pass in `runs/recovery_v2/stageG/integrity/pytest_all_main_consolidation.xml`.
- Training: **full-batch L-BFGS**, strong-Wolfe line search, ≤ 300 iterations (`survival.py:_fit` l.67–68), on the penalised interval-censored likelihood.
- λ chosen by inner CV on training plots. Three restarts; the **lowest training objective** is kept (`run_stageB_architectures.py` l.116–123); test log-likelihood is recorded but not used for selection.

### Q-H Controls

| Control | Definition |
|---|---|
| `lin` | u = s⊙x + c |
| `tanh` | tanh(u) |
| `mlp` | tanh(tanh(u)Aᵀ + tanh(u)) |
| `trig` | [sin a, cos a, sin 2a, cos 2a] (16 features for 4 inputs) |
| `fx_rff` | random Fourier features, m = 10 |
| `fx_poly2` | x plus pairwise products |

## 2. Part 2 — Original circuit verification (Q-A)

| # | Question | Answer | Evidence | Conf. |
|---|---|---|---|---|
| 1 | RX encoding correct? | Yes: `qml.RX(angles[..., q], wires=q)` | l.64 | H |
| 2–4 | a = π·tanh(s·x + b)? Trainable? | Yes, exactly. s, b are `nn.Parameter`, so trainable. | l.51–52, 82 | H |
| 5 | Gate order | RX (encode) → RY → RZ → CNOT ring, per layer | l.61–73 | H |
| 6 | Ring | Yes: CNOT(0,1), (1,2), (2,3), then (3,0) | l.70–73 | H |
| 7 | Re-uploading | Yes: RX before both layers when `reupload=True` | l.62 | H |
| 8 | Two copies | Yes: Q/K and V | l.128–139 | H |
| 9–10 | Measurement / average of four Z? | Four separate ⟨Z_q⟩ form a 4-vector. **No averaging.** Any description as "average of four Z" is **incorrect**. | l.74, 85 | H |
| 11–12 | Differentiable in training? | Yes: backprop through the state vector under autograd; optimiser over `model.parameters()` | l.56–59; `run_deep_and_quantum.py:80` | H |

**Additional architectural facts**
- **LayerNorm before the circuit removes input degrees of freedom.** Measured Jacobian rank of the LN output per token: 3 of 4 (`stageB1_circuit_audit.json`). Mathematically the LN output lies on a 2-dimensional manifold; ε lifts the numerical rank.
- **LN γ/β (8) followed by s, b gives two consecutive element-wise affine maps.** Only one is identifiable per path (`v1_redundant_affine_note`).

**Reconstructed circuit** (per copy):

|ψ⟩ = C_ring·[⊗RZ·RY](θ₂)·⊗RX(a)·C_ring·[⊗RZ·RY](θ₁)·⊗RX(a)|0000⟩; output (⟨Z₀⟩, …, ⟨Z₃⟩).

This matches `docs/investigation/02` §1 and the manuscript's description of the original model.

## 3. Part 3 — Inert and redundant parameters

| Class | Parameters | Location | Evidence | Status |
|---|---|---|---|---|
| **Structurally unobservable (every input, every θ)** | `θ[1, q, 1]`, q = 0–3, in each copy: **8 of 48** | last-layer RZ | RZ is diagonal; it is followed only by CNOTs (permutations of the computational basis) and Z measurements (diagonal). So it changes only phases, and every ⟨Z_q⟩ is unchanged. Saved gradients `v1_vqc_theta_grad_abs[1][q][1] = 0.0` for all q (others 1.28–15.0). Tests `test_last_layer_rz_has_no_effect…`, `test_v2_circuit_without_final_rz_is_function_identical` pass. | **Confirmed** (H) |
| Other θ | 12 of 16 per copy | — | θ-Jacobian of the 4-vector output has **rank 12 of 16** (256 inputs), so no further θ is dead | Confirmed (H) |
| Output-specific zero gradients | last-layer rotations on qubit 0 w.r.t. ⟨Z₀⟩ only | ring | Heisenberg picture: the ring maps Z₀ → Z₁Z₂Z₃, so ⟨Z₀⟩ ignores qubit-0 last-layer gates. `stageB2_trainability.json` "var_grad_last_RY ≈ 1e-33" measures exactly this ∂⟨Z₀⟩/∂θ[1,0,0]. **It is not a dead parameter for the 4-vector readout.** | Clarified (H) |
| Redundant (not dead) | LN γ/β (8) against s, b | block | consecutive affine maps | Confirmed (H) |
| Small or poorly optimised | — | — | Claim: ‖∇_qk‖ ≈ 2–4·10⁻⁴ vs ‖∇_all‖ ≈ 0.31–0.36 at init (`docs/investigation/02` Q4; `INVESTIGATION_LOG` l.194). **No saved artifact or script.** | **UNVERIFIED** (L) |

**Effective count**
- **40 of 48** quantum parameters are locally identifiable within the two circuits (2 × [12 θ + 8 s,b]), and that number is verified.
- At block level, a further 8 classical LN parameters are redundant with s, b.
- "Effective = 40" is therefore correct for the quantum transforms. It counts local identifiability, not usefulness.

**Benchmark heads (Q-G), from saved Jacobians at the trained solutions** (`stageB_fits.csv` `jac_rank`, 10 fits each):
- q1 rank **24 = n_effective** (28 created, minus 4 RZ). trig 24 of 24; trig8 48 of 48.
- Rank-deficient in some folds: q4_chain 18–24 / 24; q2_L1 11–12 / 16; q3_noreup 21–24 / 24; q_zz 27–30 / 30.
- **`lin` rank 5 of 12, `lin8` 9 of 24**: s⊙w and c·w collapse. The recorded `n_effective` for the linear head therefore **overstates** its capacity.

## 4. Part 4 — Training of the original model (E5/E6)

**Source:** `run_deep_and_quantum.py:_train_binary_model` (l.59–144) and the E5/E6 loop (l.399–433).

| # | Question | Answer | Conf. |
|---|---|---|---|
| 1 | Loss | `BCEWithLogitsLoss(pos_weight = n_neg/n_pos)` (l.76–79) | H |
| 2–3 | Optimiser / lr | AdamW, lr 1e-3, weight decay 5e-4 (l.80, 421) | H |
| 4 | Scheduler | none | H |
| 5 | Batch | 64 (l.375) | H |
| 6 | Epochs | ≤ 28 (E5/E6), ≤ 26 (ablations) | H |
| 7–8 | Early stopping / selection | patience 7 on **validation PR-AUC** (l.111–119) | H |
| 9 | Checkpoints saved | Code writes `runs/phase4/*.pt` (l.124–126). **Files absent.** | H |
| 10 | Best restored before test | yes (`load_state_dict(best_state)` l.122) | H |
| 11 | Gradients cleared | `zero_grad(set_to_none=True)` each step (l.95) | H |
| 12 | Clipping | global norm 2.0 (l.99) | H |
| 13 | All parameters in optimiser | yes (`model.parameters()`); weight decay also applies to θ and s, b | H |
| 14 | Quantum parameters updated? | **Cannot be verified**: no checkpoints, no parameter logs | — |
| 15 | Gradient stability | **Cannot be verified** from artifacts (prior claim UNVERIFIED) | — |
| 16 | NaN / inf | No detection code; no logs; saved predictions are finite | M |
| 17 | Histories saved | **No.** `history` returned but discarded. | H |

**Data handling** (verified on `phase4_sample_manifest.csv`)
- Split sizes 1,142 / 244 / 242, with **0 plots and 0 leaves in more than one split**.
- Scalers and metadata encoders are fitted on training rows only (l.262–273).
- Year protocol: validation is held-out 2023 plots; test is 2024 (`run_tabular_baselines.py:_prepare_protocol_masks`).
- Labels: the recovery rebuilt them with **0 mismatches** (doc 02 §1).
- Test data are not used for selection.
- **Known cohort issue:** 260 of 1,029 leaves selected (selection bias, doc 02).

**Training validity**
- Selected epochs are very early: E5 primary H3 epoch 3 in all seeds; E6 epochs 3–11. Every run stopped 7 epochs later.
- With 244 validation samples, early stopping on PR-AUC is noisy.
- Whether the circuits *learned* cannot be shown from saved evidence. The functional tests below show that they **contributed nothing measurable**.

## 5. Part 5 — Did quantum attention attend?

- **Computation:** softmax(QKᵀ/2), where Q and K are linear maps of the Q/K-circuit outputs (bounded in [−1, 1]). Weights are input-dependent by construction.
- **Saved diagnostic** (`p5_int01_attention_diagnostics.csv`; seed 42 checkpoints, primary test set; `run_interpretability_suite.py` l.173–226):

| Model | Entropy (nats) | Deficit from ln 4 = 1.38629 | Weight per token |
|---|---|---|---|
| E6 | 1.38406–1.38472 | **0.0016–0.0022** | 0.2412–0.2542 (maximum deviation from 0.25 = 0.009) |
| E5 | 1.38215–1.38387 | 0.0024–0.0041 | 0.2387–0.2723 |

- **Near-uniform attention is shared by the classical control. It is a property of the design (bounded latents, small initial projections), not of the circuit.**
- **Causal test** (`recovery_v1_r2_deep_comparisons.csv`, 10 seeds primary / 5 year; `E6_uniform` = Q/K projections zeroed and frozen):
  - E6 − E6_uniform ensemble ΔPR is within ±0.02 and not significant in 5 of 6 cells.
  - Year H7: −0.030 (Holm < 0.001), **uniform better**.
- **Conclusion:** the attention did not measurably attend in any useful sense. The model is effectively a mean of the V-circuit outputs plus a residual. Not established: per-sample variability across seeds or epochs (not saved). (H)

## 6. Part 6 — ResNet and multimodal architecture

| Question | Answer | Evidence |
|---|---|---|
| Pretrained | Yes, ImageNet `ResNet18_Weights.DEFAULT` | `src/data/resnet_cache.py:35–36` |
| Frozen / fine-tuned | **Frozen**: `fc = Identity`, `eval()`, `no_grad`; embeddings cached to `.npy`; no ResNet parameters in E5/E6 | l.37–45 |
| Fusion | 4 tokens of dimension 4 → attention → flatten (16) → MLP | `deep_models.py:290–300` |
| Missing values | `TrainOnlyScaler`: training medians imputed, then standardised; frame padding by repetition plus a mask | `weather_loader.py:161–`; `run_deep_and_quantum.py:171–172` |
| Could the residual bypass the circuit? | **Yes**: `h = tokens + out_proj(agg)` | `quantum_layers.py:181` |
| Quantum share | 48 / 68,475 = **0.07 %** | summary CSV |
| Removing the circuit | `noVQC` (identity transforms) is never worse than E6. It is significantly better in year generalisation: H5 Δ(E6 − noVQC) = −0.024 (Holm 0.011); H7 −0.052 (Holm < 0.001). | R2 comparisons |

**"Hybrid quantum multimodal" accuracy:** it is literally true that a simulated circuit sits inside a multimodal network. But that circuit is 0.07% of the parameters, can be bypassed through the residual, and its removal does not hurt. The label overstates the quantum role. (H)

## 7. Part 7 — Quantum versus classical comparisons

### 7.1 Original E5 vs E6

| Item | E6 | E5 |
|---|---|---|
| Transform | VQC (24) ×2 | tanh-MLP (40) ×2 |
| Model parameters | 68,475 | 68,507 |
| Input / output | identical tokens; identical heads | |
| Budget / optimiser / tuning | identical (AdamW, lr 1e-3, ≤ 28 epochs) | |
| Seeds | Phase 4: 3; R2: 10 primary, 5 year | |
| Pairing | Phase 4 (pre-fix): **batch order not paired** (global RNG consumed differently); R2 (post-fix): paired loader | |

**Results**
- **R2 (10 seeds):** E6 is never better than E5. Ensemble ΔPR is −0.014 to −0.022 in the primary protocol (not significant), and **−0.018 (Holm 0.020) and −0.043 (Holm < 0.001) in year H5/H7**.
- **Phase 5 ablations** (`p5_qml_paired_comparisons.csv`; 3 seeds core, 2 for depth/entanglement; plot-cluster bootstrap, n_boot = 600; pre-fix code): all 12 comparisons are non-significant.
- **Fairness:** the inputs, heads and training are equivalent. The parameter "matching" claim is **false** (24 vs 40 per transform). The controls are adequate but not tuned separately.

**±0.05 PR-AUC "equivalence"** (superseded `paper/PHYTOQ_MANUSCRIPT_v2_DRAFT.md` l.297):
- What it would mean: the true ΔPR lies within ±0.05, shown by a 90% CI inside the margin (TOST).
- **What exists:**
  - only 95% CIs were saved, and no TOST was run;
  - at H3, E6-4q vs E5-4d has 95% CI (−0.048, **+0.054**), which **exceeds** +0.05;
  - at H5, (−0.042, 0.033).
- So "equivalent within ±0.05" was **never formally tested and is not supported at H3**. A non-significant difference does not establish equivalence. The v1 manuscript's statement that wide CIs "preclude claiming formal statistical equivalence" is the correct one.

### 7.2 Benchmark (Q-G vs Q-H; the manuscript's quantum evidence)

**Information**
- Same PCs, same encoding a = π·tanh(s⊙x + c), same survival model, same penalty grid and inner CV.
- **Budget:** identical L-BFGS settings; 3 restarts each, except the fixed maps (1).
- **Unit:** plot-cluster bootstrap on per-leaf Δ.

**Penalty (verified)**
- Penalised terms: design `g`, linear RGB `dz`, spline differences, **readout `w`**, and the MLP `A` (`HeadSurv.fit` l.39–40; `penalised()` returns only `A`).
- **The circuit θ and the encoding s, c are NOT penalised.**
- In the linear head, s⊙w lets the unpenalised s absorb scale, so the w-penalty is **non-binding**. For the circuit and trig heads the outputs are bounded, so the w-penalty binds.
- **Net direction: favours the linear head** (as the manuscript says), **but the manuscript's wording "whereas the circuit parameters were [penalised]" is incorrect.**

**Controls**
- The trig control is input-matched and per-input frequency-matched, but separable (16 terms against up to 5⁴ = 625 Fourier terms).
- Its readout has 16 weights against the circuit's 4.

**Reporting and equivalence**
- All 291 comparisons are reported in the supplement S9, unfavourable ones included.
- Registered B = 2,000 results (resolution defect) and post-hoc B = 20,000 results are labelled separately.
- Equivalence: the ±0.03-nat margin with 90% CI is TOST-style and correctly implemented (`equiv_0p03`); 6 of 7 circuits are equivalent to trig.

## 8. Part 8 — Secondary datasets (legacy; not in the current manuscript)

### AgriDataValue vineyard

Source: `track_b_agridatavalue_results.csv`, predictions file; data file missing.

- **Split:** chronological, 2021 train / 2022 validation / 2023 test, with an embargo at year boundaries.
- **Test windows:** 464 / 462 / 458 (1 / 3 / 7-day horizons), each from a 14-day window advancing one day at a time. The windows overlap heavily and are serially correlated.
- **NEW FINDING (H): downy-mildew and powdery-mildew test labels are identical at every horizon** (100% equal; 75 / 104 / 137 positives).
  - The "two diseases" are one label series. Every two-disease result is a single experiment counted twice.
  - Cause not determinable: the source CSV is not on disk.
- **Results at 1 day** (seed mean):
  - E6 PR 0.513–0.540 against E5 0.408–0.459;
  - ensemble ΔPR **+0.182** (downy) and **+0.141** (powdery).
  - **Logistic regression is best: 0.619 / 0.594.**
  - At 3 and 7 days, E6 − E5 is −0.009 to −0.031.
- **Test:** `paired_cluster_bootstrap_test(…, clusters=None, n_boot=800)`, an i.i.d. bootstrap over **autocorrelated** days, so it is anti-conservative.
  - The p-values were written into legacy columns (fix `0b6754d`): `val_pr_auc` holds 0.000 / 0.005 at 1 day. The mapping to "PR p-value" relies on the fix-commit description.
- **Verdict:** not robust. It must not appear without a blocked or temporal bootstrap, and without resolving the duplicate label.

### Lecce soil moisture (24 h)

Source: `track_b_lecce_results.csv`.

- Train / validation / test 31,879 / 6,412 / 6,607 with a 48-row embargo.
- R²: **ridge 0.965**, E5 0.721, **E6 0.681**, LightGBM −1.90, mean −2.20.
- E5/E6 are **single-seed**, trained for 16 epochs.
- LightGBM's negative R² indicates a level shift between splits that trees cannot extrapolate.
- **Verdict:** quantum is worse than classical, and both are far worse than ridge. Single seed. Not suitable as evidence beyond "no benefit".

### Zenodo external wheat

Source: `p5_ext01_zenodo_wheat_folds.csv`; data zip missing.

- 5 folds × 48 test samples, base rate ≈ 0.76, so PR-AUC sits near the ceiling (0.91–0.997).
- **E6 seed 2026 has ROC 0.713–0.840 in folds 1, 2, 4 and 5**, against 0.875–0.991 for every other model and seed.

## 9. Part 9 — Seeds and reproducibility

| Item | Finding | Conf. |
|---|---|---|
| Seeding | `set_seed`: `random`, `numpy`, `torch.manual_seed` (`run_deep_and_quantum.py:42–45`); no `use_deterministic_algorithms`; CPU only, so CUDA is not relevant; `default.qubit` analytic, so no simulator RNG | H |
| Loader | Phase 4/5 results: global RNG (pre-fix). R2 and Track B code: seeded generator (post-fix) | H |
| Different seeds give different models? | Yes. Pairwise correlation of test predictions between seeds 0.50–0.95; maximum per-sample difference 0.22–0.95 (`phase4_deep_quantum_predictions.csv`). No seed reuse. | H |
| Reported numbers vs saved predictions | **36 / 36** E5/E6 test PR-AUCs recomputed exactly (max difference 1.1e-16) | H |
| Checkpoints correspond to seeds | **Cannot check**: checkpoints absent | — |
| "Seed collapse" | Zenodo E6 seed 2026 only. `set_seed(seed)` is called per fold, so the same initialisation recurs in every fold, which would explain one bad initialisation repeating. **Plausible, unverified** (no histories). It looks like optimisation variance with early stopping on a small validation set, not a code defect. | M |
| Environment | Phase 4 pinned torch **2.15.0+cpu** / PennyLane 0.45.1 (`requirements-phase4.txt`, UTF-16). The current environment, torch **2.13.0**, **fails the E6 forward pass** (Float vs Double; `test_track_a_deep_and_quantum_forward_shapes_and_determinism`, 3 tests). The R2 environment record lacks torch and PennyLane versions. | H |

## 10. Part 10 — Claim audit of the current IEEE manuscript (`paper/ieee_latex/main.tex`; identical to Overleaf)

| Manuscript claim (line) | Source evidence | Saved evidence | Assessment | Required correction |
|---|---|---|---|---|
| Title "with simulated quantum and classical comparisons" | Q-G | Stage B | **Supported** | — |
| Contribution 5: "pre-specified comparison of simulated variational circuits against input-matched and frequency-matched classical controls" (l.50) | `HeadB` (same a for lin/trig) | Stage B | **Partially supported**: trig is frequency-matched per input only (separable), as §IV-D states | — |
| "benchmark simulations used PyTorch; the original PhytoQ model used PennyLane" (l.69) | Q-A l.56–59; Q-G | tests | **Supported** | — |
| Circuit: 4 qubits; angle encoding with re-uploading; 1–2 layers; ring, chain or none; Z or ZZ readout; 8 inputs in one variant (l.178) | `circuit`; specs | `stageB_fits.csv` | **Supported** (re-uploading omitted in `q3_noreup`, which is a listed variant) | — |
| Original model: "two four-qubit circuits of 24 trainable parameters each (48 per block, of which the 8 last-layer RZ angles are inert) … PennyLane default.qubit" (l.180) | Q-A, Q-B | B1 audit, tests | **Supported** | — |
| "benchmark heads reuse its gate sequence without the inert RZ gates" (l.180) | `quantum_surv.py` docstring; `test_q1_equals_stage7_circuit` | tests | **Supported for q1**; the variants differ by design | — |
| "matches PennyLane default.qubit to 10⁻¹² in unit tests" (l.180) | two chained tests | pytest XML | **Supported** | — |
| "trig … (sin and cos of z_m and 2z_m; 16 features)" (l.180) | `HeadB` l.135–137 | — | **Partially supported**: the arguments are the encoded angles a_m = π·tanh(s z_m + c), not z_m | Say "of the encoded angle a_m and 2a_m" |
| "**The linear head's output scale was not penalised, whereas the circuit parameters were.**" (l.180); supplement l.452; doc 20 l.108 | `HeadSurv.fit` l.39–40; `HeadB.penalised` | — | **Incorrect**: θ and s, c are unpenalised for every head; only the readout w is penalised. The linear head escapes through s⊙w. | Replace with an accurate description; the direction (favours the linear head) is unchanged |
| "1,014 model fits and 291 pre-specified comparisons, all independently recomputed" (l.334) | — | `stageB_fits.csv` 1,014 rows; comparisons 291; `verification/` | **Supported** | — |
| Registered B = 2,000 inconclusive (resolution defect); post-hoc B = 20,000: 5 / 7 worse than linear, Δ −0.032 to −0.045, Holm 0.020–0.048; none better; equivalence to trig 6 / 7 (l.334–336) | — | S9 / `sensitivity_B20000` | **Supported** (G10 number check) | — |
| "Removing entanglement (Meyer–Wallach 0) or freezing θ changed nothing detectable" | MW computed | `stageB_fits` MW 0.000 for q4_none | **Supported** | — |
| Cross-season attributed to penalty (ρ = 0.95) | — | doc 10, 20 | **Supported** as an interpretation | — |
| "No quantum advantage is claimed"; conclusion "no benefit over matched classical models" | — | — | **Supported** | — |
| Discussion: circuits are trigonometric polynomials; a separable trig head matched them (l.433) | `test_circuit_is_finite_fourier_series` | — | **Supported** (empirical equivalence; representability not claimed) | — |
| Limitations: "noise-free classical simulation of **4–8-qubit**, at most 2-layer circuits" (l.448) | specs | `stageB_fits.csv` | **Incorrect**: every circuit in the reported benchmark has 4 qubits (8 = inputs in `q3_dense8`) | "4-qubit circuits (8 inputs in one variant)" |
| Limitations: "The linear control's scale was unpenalised" (l.448) | as above | — | **Supported** as stated (incomplete; see l.180) | — |
| Physical hardware | — | — | **No hardware claim**: "Simulation, not hardware" (l.448) | — |
| Attention, E5/E6, ±0.05 equivalence, vineyard, soil moisture | — | — | **Not claimed** in the current manuscript (only in superseded drafts and the README) | Keep out, or report only with the §5–§8 caveats |

**Supplement**
- S9 repeats the incorrect penalty sentence (l.452).
- The supplement does not discuss E5/E6 or the secondary datasets.

## 11. Part 11 — Reproducibility of the quantum results

| Result family | Reproducible from artifacts? | Missing |
|---|---|---|
| Benchmark (manuscript) | **Yes, as far as checked**: code, specs, seeds, λ grid, per-leaf log-likelihoods, comparisons, B = 20,000 sensitivity, checksum manifest (doc 25 §7); pinned environment (`requirements-recovery_v2.txt`). | Convergence flags and iteration counts of L-BFGS (not saved); clean-checkout rerun of Stage B (not done) |
| Original E5/E6 metrics | Metrics are **arithmetically** reproducible from saved predictions | Models are **not** reproducible as saved: checkpoints and bundles absent; histories never saved; the results came from pre-fix code (unpaired shuffles); exact torch 2.15 environment not installed; the current environment fails the E6 forward pass |
| Attention diagnostic | Values saved | The checkpoints used are absent; no per-sample or per-seed data |
| Gradient-magnitude claim | **No** | No script, no output |
| Track B / Zenodo | Predictions saved | Source data absent; Track B duplicate-label cause unknown |

**Proposed diagnostics (NOT executed; need approval)**
1. **E6 forward-pass dtype failure:** a single forward pass under torch 2.13 to locate the Float/Double mismatch. No training. Needed before any E6 rerun.
2. **Gradient-share diagnostic:** one backward pass at initialisation for seeds 42, 1337 and 2026, saving the per-module gradient norms. This would verify or retract the 2–4·10⁻⁴ claim. No training.
3. **Vineyard labels:** if the source CSV can be re-downloaded, compare the two target columns directly.

## 12. Part 12 — Final verdict

| # | Question | Answer | Evidence | Conf. |
|---|---|---|---|---|
| 1 | Genuine quantum circuit? | **Yes, simulated.** Exact noise-free state-vector simulation of 4-qubit parameterised circuits (PennyLane `default.qubit`; own PyTorch simulator in the benchmark, equivalent to 1e-12). **No quantum hardware.** | `quantum_layers.py:56–74`; `quantum_surv_b.py:circuit`; tests | H |
| 2 | Implemented correctly? | **Yes, as specified.** Encoding, order, ring, re-uploading and readout all match. Design inefficiencies: 8 inert RZ angles (v1); LN–affine redundancy; LN removes input degrees of freedom. **No functional bug found in the circuit code.** | §2–3 | H |
| 3 | Differentiable? | Yes (backprop or autograd; L-BFGS gradients) | §2 | H |
| 4 | Did quantum parameters train? | **Original model: cannot be shown** (no checkpoints, histories or gradient logs). **Benchmark:** θ is a trainable L-BFGS variable; trained q1 is locally full-rank (24 / 24); training θ gave no detectable gain over frozen θ. | §4; `stageB_fits` | M |
| 5 | Meaningful representations? | **No evidence of any.** Removing the circuits (`noVQC`) never hurts and helps in year generalisation; the benchmark circuits equal a separable trig map | R2; Stage B | H |
| 6 | Did quantum attention attend? | **No.** Entropy deficit ≤ 0.0022 nats; forcing uniform attention changes nothing (5 of 6 cells). Equally true of classical attention. | §5 | H |
| 7 | ResNet trained or frozen? | **Frozen**, ImageNet-pretrained, precomputed | `resnet_cache.py` | H |
| 8 | Comparisons fair? | **Original:** same inputs, budget and tuning; parameter "match" false (24 vs 40); Phase 4 batch order unpaired. **Benchmark:** fair in inputs and budget; penalty asymmetry favours the linear head; trig control separable. All disclosed except the inaccurate penalty wording. | §7 | H |
| 9 | Numbers trustworthy? | **Benchmark: yes** (recomputed; G10 check). **Legacy E5/E6:** metrics consistent with saved predictions, but models irreproducible. **Vineyard: no** (duplicate labels, i.i.d. test on autocorrelated data). | §8, §11 | H |
| 10 | Conclusions justified? | The current manuscript's conclusion (no quantum advantage; circuits ≈ trig control; worse than an unpenalised linear head post-hoc) is **justified**. | §10 | H |
| 11 | False or exaggerated claims in the manuscript? | **Two incorrect statements:** (a) "circuit parameters were [penalised]" (l.180; supplement S9; doc 20); (b) "4–8-qubit" (l.448). **One imprecision:** trig "sin/cos of z_m" (it acts on a_m). No advantage or hardware claim. The earlier exaggerations ("hybrid quantum multimodal", ±0.05 equivalence, vineyard gains) are in superseded drafts and the README, not in this manuscript. | §10 | H |
| 12 | Publishable as a negative/comparative result? | **Yes, the benchmark part**, as it stands with the two corrections. It is pre-specified (internal plan), fully reported, uses frequency-matched controls and states its limits. **Not the original E5/E6 work** without new reruns: there are no checkpoints, and the forward pass fails in the current environment. | — | M–H |
| 13 | Most serious weaknesses | (i) Original model: no checkpoints or histories; pre-fix code; environment drift breaks the E6 forward pass. (ii) Vineyard duplicate labels and anti-conservative tests. (iii) Quantum share 0.07% with a residual bypass. (iv) The penalty description in the paper is wrong. (v) Benchmark circuits are tiny (4 qubits, ≤ 2 layers), noise-free, on 4 PCs. (vi) No L-BFGS convergence records. | — | H |
| 14 | Defensible before a reviewer | The circuit is implemented and simulated correctly; the benchmark design, its full reporting and the negative result; equivalence to a frequency-matched classical map; inert-parameter analysis; frozen ResNet; no hardware or advantage claims | — | H |
| 15 | Not currently defensible | Any claim that the original model's quantum attention learned or attended; any E5/E6 equivalence claim; vineyard and soil-moisture quantum results; "parameter-matched" E5; the 2–4·10⁻⁴ gradient claim | — | H |

**Manuscript corrections indicated** (not made; awaiting your decision):
1. l.180 and supplement S9: the penalty sentence.
2. l.448: "4–8-qubit" → "4-qubit (8 inputs in one variant)".
3. l.180: the trig features act on the encoded angles.

## Addendum — corrections applied (2026-12-13, on approval "Yes, fix both")

| Location | Before | After |
|---|---|---|
| `main.tex` §IV-D (local and Overleaf) | "The linear head's output scale was not penalised, whereas the circuit parameters were." | "Only the readout weights were penalised, for every head; the linear head's unpenalised input scale can absorb that penalty, whereas the bounded circuit outputs cannot, so the comparison favours the linear head." |
| `main.tex` Limitations (local and Overleaf) | "… simulation of 4--8-qubit, at most 2-layer circuits." | "… simulation of 4-qubit, at most 2-layer circuits (8 inputs in one variant)." |
| `paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md` S9 | "The linear head's output scale was unpenalised, while the circuit parameters were penalised." | the same corrected wording as §IV-D |

**Verification**
- Local and Overleaf `main.tex` are identical: 66,787 characters, hash 2589447979.
- Overleaf compile: 12 pages, 4 template-baseline warnings, 0 errors.
- The new text was verified in Overleaf's compiled `output.pdf` (build `1a27028920c-5d68e66b35c7a5be`); the old wording is absent; no unresolved references.

**Not changed**
- `docs/recovery_v2/20` (historical record; its l.108 wording is superseded by this addendum).
- The trig-feature imprecision (§IV-D, "sin and cos of z_m"), which is still open.

**Further correction (on approval "Yes, fix it")**
- `main.tex` §IV-D (local and Overleaf): "(sin and cos of $z_m$ and $2z_m$; 16 features)" → "(sin and cos of the encoded angle $a_m$ and of $2a_m$, where $a_m = \pi\tanh(s_m z_m + c_m)$ is the angle the circuit receives; 16 features)". Source: `quantum_surv_b.py` `HeadB.forward` l.135–137.
- The supplement has no corresponding sentence.
- Local and Overleaf `main.tex` are identical: 66,881 characters, hash 2888724131.
- Overleaf compile (build `1a2702c31af-602edcb961ffc40b`): 12 pages, 4 template-baseline warnings, 0 errors. The new text was verified in `output.pdf`; the earlier two corrections are still present; no unresolved references.
- All three manuscript findings of §10 are now resolved.
