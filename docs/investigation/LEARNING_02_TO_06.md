# Lessons 2–6: Entanglement, the attention block, classical models, training, and statistics

Every lesson follows the same order: what it is, why we need it, how it works, the math, where it is in PhytoQ, an example, limitations, and a quiz. Answer keys are at the bottom of the file.

---

## Lesson 2: Entanglement, CNOT, and the full 4-qubit circuit

**What is it?** With n qubits, the state is a vector of 2ⁿ amplitudes, one for each bit string |0000⟩, |0001⟩ … |1111⟩. The state is *entangled* when it cannot be written as a product of separate single-qubit states. For example, (|00⟩ + |11⟩)/√2 cannot be split into "qubit 1 does this, qubit 2 does that".

**CNOT(c→t)** flips the target qubit t when the control qubit c is 1. As a 4 × 4 matrix on two qubits, it swaps the amplitudes of |10⟩ and |11⟩. Applied after rotations that put qubits into superposition, it creates entanglement.

**Why PhytoQ uses it.** Without CNOTs, each output ⟨Zᵢ⟩ would depend only on its own input aᵢ: four independent 1-d functions. The CNOT ring 0→1→2→3→0 makes every output depend on all four inputs, so the circuit can mix features, like a dense layer does.

**Evidence from the experiments.** Removing entanglement (E6_qattn_4q_noent) changed PR-AUC by +0.016 (H3) and +0.061 (H5) relative to the entangled version, with p = 0.74 and 0.10. Neither is significant. Bowles, Ahmed and Schuld (2024) report the same pattern across 160 datasets: removing entanglement rarely hurts.

**Why the last RZ rotations do nothing (defect Q1).** RZ only multiplies amplitudes by phases e^{±iφ/2}. It does not move probability between bit strings. A CNOT just relabels bit strings. ⟨Z⟩ depends only on the probabilities of bit strings. So an RZ placed right before the final CNOTs and the measurement cannot change any output. We checked this numerically: the gradient is 3·10⁻⁸, and shifting those angles by 1.3 rad changes the output by 10⁻⁷.

**Draw it yourself.** Use the diagram in Lesson 1 §4. Per layer, in order: RX on every qubit, then RY, then RZ, then CNOT 0→1, 1→2, 2→3, 3→0. Repeat for 2 layers, then measure Z on every qubit.

**Quiz 2**
1. What would the outputs ⟨Z₁⟩…⟨Z₄⟩ depend on if `entanglement="none"`?
2. Why can RZ in layer 1 matter while RZ in layer 2 cannot?
3. How many numbers does the simulator store for 6 qubits?

---

## Lesson 3: The attention block (E5 vs E6), one sample at a time

**What is attention?** Each token asks "which other tokens are relevant to me?" It computes a query q and a key k for every token. The score between tokens i and j is q_i·k_j/√d, and a softmax over j turns the scores into weights that sum to 1. The token's new value is the weighted average of the value vectors v_j (Vaswani et al., 2017).

**In PhytoQ** (quantum_layers.py:152, deep_models.py:275), one sample flows like this:
1. **Four encoders** each produce a 48-d vector:
   - weather: Conv1d + GRU over 336 h, then attention pooling;
   - RGB sequence: ResNet embeddings → GRU over 4 frames;
   - RGB at t0: the last frame;
   - metadata.
2. **Four linear layers** shrink each 48-d vector to 4 numbers, giving tokens T (4 × 4).
3. **LayerNorm** gives each token mean 0 and standard deviation 1.
4. **f_qk and f_v** are applied to each token:
   - E6: VQC_qk and VQC_v, each 4 qubits, 2 layers, 24 parameters.
   - E5: tanh(s·x + b), followed twice by h ← tanh(W h + h); 40 parameters.
5. Q = W_q f_qk(X), K = W_k f_qk(X), A = softmax(QKᵀ/√4): a 4 × 4 matrix.
6. H = T + W_o(A · f_v(X)). This is a **residual connection**: the model can simply keep T if attention is useless.
7. H ← H + FFN(LayerNorm(H)). Flatten to 16 numbers, then an MLP gives one logit.

**The key finding (Q2).** The measured A is ≈ 0.25 everywhere (entropy 1.384 vs the maximum ln 4 = 1.386). Uniform weights mean step 5 is just an average, and **f_qk no longer matters**. Both E5 and E6 reduce to "token + mean of a 4-d nonlinearity". This explains, mechanistically, why the quantum and classical versions are equivalent.

**Quiz 3**
1. If A were exactly uniform, would changing VQC_qk's parameters change the prediction?
2. What fraction of E6's parameters are quantum?
3. Why does the residual connection make it hard for any 4-d attention variant to matter much?

---

## Lesson 4: The classical models

| Model | Plain-language explanation | Math | Where |
|---|---|---|---|
| Logistic regression | A weighted vote of features passed through an S-curve | p = σ(wᵀx + b), with σ(z) = 1/(1 + e^{−z}). Trained by minimizing cross-entropy + (1/C)‖w‖² | classical_tabular.py:62 |
| Random forest | Many decision trees, each grown on a random resample; their votes are averaged | p = mean over trees of leaf frequency | :79 |
| LightGBM | Trees added one at a time, each correcting the previous ones' errors | F_m = F_{m−1} + η·h_m, with h_m fit to the gradient of the loss | :97 |
| GRU (E1, E2 seq) | Reads a sequence step by step, keeping a "memory" vector it updates with gates | z_t = σ(W_z[x_t, h_{t−1}]); r_t = σ(W_r[…]); h̃ = tanh(W[x_t, r_t ⊙ h_{t−1}]); h_t = (1 − z_t)h_{t−1} + z_t h̃ (Cho et al., 2014) | deep_models.py:14, :95 |
| Conv1d stem | Slides small filters over time: 336 h → 84 → 42 steps | y[t] = Σ_k w_k x[st + k] | :19 |
| ResNet-18 (frozen) | An ImageNet-trained CNN used as a fixed "image → 512 numbers" encoder. **Not fine-tuned.** | Residual blocks y = F(x) + x (He et al., 2016) | resnet_cache.py |
| LightLeafCNN | A small 4-block CNN trained from scratch on 96 × 384 leaf crops | Conv → BatchNorm → GELU, then mean + max pooling | deep_models.py:50 |
| E4 concat | Concatenates the weather, RGB and metadata vectors, then an MLP | z = MLP([zw; zv; zm]) | :183 |

**Why the linear models win here.** There are about 1,100 training samples from 44 plots. Deep models with 25–70 k parameters overfit, and early stopping after 2–5 epochs (the best epoch in most runs) shows the validation curve peaks almost immediately. Kapoor and Narayanan (2023) describe the same pattern across many fields: once leakage is removed, complex models often stop beating logistic regression.

**Quiz 4**
1. What is the one difference between E2_rgb_resnet_t0 and E2_rgb_resnet_seq4?
2. Is ResNet-18 trained in this project?
3. Why is pos_weight = n_neg/n_pos used in the loss?

---

## Lesson 5: Training, early stopping, seeds, and "instability"

`_train_binary_model` (run_deep_and_quantum.py:48), step by step:
1. Loss = BCEWithLogits with pos_weight. For one sample: ℓ = −[w·y·log σ(z) + (1 − y)·log(1 − σ(z))].
2. AdamW (lr 1e-3 or 8e-4, weight decay 5e-4). Gradient clipping at norm 2.
3. After every epoch, compute validation PR-AUC. Keep the best weights. Stop after 6–7 epochs without improvement.
4. Restore the best weights, then predict on validation and test.
5. Choose the threshold on validation (maximizing 0.5·balanced accuracy + 0.5·F1).

**What "instability" means here** (no NaNs, no crashes):
- **Seed variance.** The same model with seeds 42, 1337 and 2026 gives E5 H7 PR-AUC 0.850 / 0.917 / 0.925. That spread is larger than the E5–E6 difference.
- **Noisy checkpoint choice.** The validation set has 244 samples from only 10 plots. Picking "the best epoch" on that set is partly picking noise.
- **The quantum path learns slowly.** Its gradient is about 10⁻³ of the total.
- **One real collapse.** Zenodo E6 seed 2026 failed in 4 of 5 folds. The same seed gives the same initial weights in every fold, so the failure depends on initialization. The exact cause is unknown.
- **Barren plateaus** (McClean et al., 2018) are *not* the explanation. They concern circuits with many qubits and deep random layers. Here there are 4 qubits and 2 layers, and the gradients are small because of how the circuit is wired into the network, not because of a plateau.

**Quiz 5**
1. Why does having only 10 validation plots make results seed-sensitive?
2. Give two reasons why "barren plateau" is the wrong diagnosis for E6.
3. Why is it acceptable to tune the threshold on validation but not on test?

---

## Lesson 6: Metrics and statistics

- **ROC-AUC** is the probability that a random positive gets a higher score than a random negative. 0.5 means chance. It does not depend on prevalence.
- **PR-AUC (average precision)** is the area under the precision–recall curve. Its chance level **equals the prevalence**: 0.374 at H3, but 0.782 at H7. So "H7 PR-AUC 0.92" is less impressive than it sounds. Always quote PR-AUC next to the prevalence (Saito & Rehmsmeier, 2015).
- **Brier score** = mean (p − y)². **ECE** is the average gap between predicted probability and observed frequency, computed per bin.
- **Paired cluster bootstrap.** Resample the 18 test plots with replacement 600 times, and recompute ΔPR = PR(E6) − PR(E5) each time. This gives a 95 % CI and a two-sided p = 2·min(P(Δ ≤ 0), P(Δ ≥ 0)). It resamples **plots** because leaves within a plot are correlated. It ignores **training randomness**, because the models are held fixed.
- **Holm correction.** Sort the m p-values from smallest to largest and multiply the k-th smallest by (m − k + 1). This controls the family-wise error rate (the chance of even one false positive).
- **TOST (equivalence).** "Not significant" ≠ "equal". TOST asks whether the 90 % CI of Δ lies entirely inside ±δ. With δ = 0.05, E6 4q vs E5 4d *is* equivalent at H3 and H5.
- **Cross-validation (StratifiedGroupKFold).** Five folds, each holding out whole plots. Every Cohort_B sample is tested exactly once, which gives 663 test predictions instead of 68.

**Quiz 6**
1. A model has PR-AUC 0.80 at H5 (prevalence 0.62) and 0.60 at H3 (prevalence 0.37). Which is better relative to chance?
2. Why resample plots rather than individual images?
3. What does p = 0.857 for E6 vs E5 allow you to say, and what does it not allow?

---

## Answer keys

**Quiz 2**
1. Each ⟨Zᵢ⟩ would depend only on aᵢ and its own rotations (there is no mixing).
2. A layer-1 RZ is followed by RX/RY gates, which turn phase differences into probability differences. A layer-2 RZ is followed only by CNOTs and a Z measurement, which cannot convert phases into probabilities.
3. 2⁶ = 64 complex amplitudes.

**Quiz 3**
1. Barely. If A is constant, the output does not depend on Q or K at all.
2. 48 / 68,475 ≈ 0.07 % (40 effective, since 8 are dead).
3. H = T + small correction. The 16-number output is dominated by T, which comes from the classical encoders.

**Quiz 4**
1. seq4 aggregates the last 4 frames with a GRU plus the time gaps; t0 uses only the last frame.
2. No. It is a frozen ImageNet feature extractor.
3. Positives and negatives are unbalanced (37 % at H3). The weight stops the model from ignoring the minority class.

**Quiz 5**
1. Early stopping and checkpoint choice depend on about 10 groups. Small changes in training produce a different "best" epoch, and the test score jumps accordingly.
2. (a) There are only 4 qubits and 2 layers, while plateaus grow exponentially with qubit count. (b) The VQC's own gradients are O(1) (|∇θ| ≈ 1.8–4.3 in the standalone test). It is the surrounding network that shrinks the signal reaching it.
3. The test set must stay untouched to give an unbiased estimate. Tuning on validation keeps the test independent.

**Quiz 6**
1. Relative to chance: H3 gains 0.60 − 0.37 = 0.23 and H5 gains 0.80 − 0.62 = 0.18. Normalized, H3 = 0.23/0.63 = 0.37 and H5 = 0.18/0.38 = 0.47, so H5 is slightly better. The conclusion depends on the normalization, so report ROC-AUC as well.
2. Images from the same plot (and leaf) are not independent. Resampling images would understate the uncertainty.
3. It allows: "no evidence of a difference". It does not allow: "they are equal". That is what TOST is for, and TOST supports equivalence only at ±0.05.
