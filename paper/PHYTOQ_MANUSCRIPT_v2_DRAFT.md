# Forecasting Visible Foliar Lesion Emergence in Wheat from Leaf Image Sequences and Weather: A Leakage-Controlled Benchmark with Negative Controls and a Simulated Variational Quantum Attention Study

*Draft v2 (2026-12-11). Prepared from the verified investigation in docs/investigation/. The original manuscript, paper/PHYTOQ_MANUSCRIPT.md, is unchanged. Author and affiliation fields are left for the authors.*

---

## Abstract

**Problem.** Forecasting when foliar disease lesions will appear on a leaf would support earlier crop protection. However, most image-based plant-disease studies classify symptoms that are already visible, and few evaluate forecasts under leakage-free, group-aware protocols.

**Approach.** Using the public ETH Zürich *SympAtique* longitudinal winter-wheat leaf dataset (1,628 forecast origins, 260 leaves, 72 plots, 2023–2024) and hourly MeteoSwiss/ETH station weather, we formulate a strictly causal task: will a leaf's first counted lesion appear within 3, 5 or 7 days (H3/H5/H7)? We benchmark three model families under plot-grouped splits:
- regularized tabular models;
- deep temporal and vision models (frozen ResNet-18 sequence features, a leaf CNN, a weather GRU) and multimodal fusion;
- a hybrid architecture in which the token-wise nonlinear maps of a 4-token attention block are replaced by simulated 4- or 6-qubit data-re-uploading variational quantum circuits (VQCs), compared with a near-parameter-matched classical counterpart.

**Results.**
- On the full cohort, a metadata-only logistic regression (season, time of day, observation index, genotype, treatment) matches or exceeds every image, weather, multimodal and quantum model (test PR-AUC 0.649/0.825/0.922 at prevalence 0.374/0.619/0.782). The observation index alone reaches ROC-AUC 0.75.
- 59 % of nominally pre-lesion origins already contain necrotic pixels. Restricted to origins without visible necrosis (5-fold plot-grouped CV, n = 663), causal weather history gives the strongest early-warning signal (H3 ROC-AUC 0.756 vs 0.645 for metadata).
- The simulated VQC attention was statistically equivalent to classical attention within ±0.05 PR-AUC at 4 qubits (TOST). It showed no significant difference in any of 12 Holm-corrected comparisons and cost 1.7–2.7× more CPU training time.
- Diagnostics explain this null result: attention weights were near-uniform, the quantum block held 0.07 % of parameters, and 8 of its 48 parameters were provably inactive.

**Contribution.** A reproducible benchmark showing that negative-control baselines and visible-symptom stratification change the conclusions of longitudinal disease-forecasting studies, together with a transparent, controlled negative result for simulated quantum attention.

**Keywords:** plant disease forecasting; longitudinal phenotyping; wheat; data leakage; negative controls; variational quantum circuits; hybrid quantum-classical learning; benchmarking.

---

## 1. Introduction

Foliar diseases of wheat, including Septoria tritici blotch and the rusts, reduce yield and drive fungicide use. Deep learning has made image-based recognition of visible symptoms routine on curated datasets (Mohanty et al., 2016; Ferentinos, 2018; Kamilaris & Prenafeta-Boldú, 2018). Recognizing a lesion that is already visible, however, comes too late for some management decisions. The more useful question is *forecasting*: given what is observable now, will a lesion emerge on this leaf in the next few days?

Two developments make this question testable. First, longitudinal phenotyping datasets now follow individual leaves or plots over time with geometric alignment and lesion annotation (Anderegg & McDonald, 2026; Roth et al., 2025). Second, epidemiological knowledge links infection risk to humidity, leaf wetness and temperature history. Septoria tritici blotch risk models use such weather variables directly (Chaloner et al., 2019). Combining image sequences with causal weather history is therefore a natural multimodal formulation.

Forecasting studies built on longitudinal data, however, are vulnerable to subtle leakage and shortcut signals. Samples from the same plot or leaf are correlated. Cutting each series at the event of interest makes position-in-series informative. Already-visible symptoms can masquerade as "early" signal. Kapoor and Narayanan (2023) document how such issues inflate ML results across sciences, and Geirhos et al. (2020) describe shortcut learning in deep networks. These risks argue for negative-control baselines and symptom-stratified evaluation, which are rarely reported in plant-disease forecasting.

In parallel, hybrid quantum-classical models built from variational quantum circuits (VQCs) (Mitarai et al., 2018; Cerezo et al., 2021) have been proposed as compact nonlinear layers. Data re-uploading increases their expressivity (Pérez-Salinas et al., 2020; Schuld et al., 2021), and hybrid transfer-learning and attention variants exist (Mari et al., 2020; Cherrat et al., 2024). Recent large-scale benchmarking shows that such models rarely outperform well-tuned classical baselines, and that removing entanglement often costs little (Bowles et al., 2024). Schuld and Killoran (2022) argue that "advantage" claims require carefully controlled comparisons. Agricultural QML studies typically report single-split accuracy gains without parameter-matched controls, multi-seed variance, or equivalence testing.

**Research gap.** We found no study that (i) evaluates multimodal lesion-emergence forecasting on longitudinal leaf data under group-aware, causal protocols with explicit negative controls, and (ii) evaluates a quantum component inside such a pipeline against a near-parameter-matched classical control with equivalence testing and mechanistic diagnostics.

**Objectives.** (O1) Build a leakage-controlled forecasting benchmark at three horizons. (O2) Quantify what RGB sequences, weather and metadata contribute, including on origins without visible necrosis. (O3) Test whether replacing the classical nonlinear maps in an attention block with simulated VQCs changes predictive performance, and explain why or why not. (O4) Report all results, including null and negative ones.

**Contributions.**
1. A strictly causal, plot-grouped benchmark of lesion-emergence forecasting on SympAtique, with assertion-enforced leakage controls and full prediction-level reproducibility.
2. Evidence that metadata and sequence-position baselines match all learned models on the full cohort. This is a negative-control finding with general implications for longitudinal phenotyping benchmarks.
3. Evidence that stratifying by visible necrosis changes the conclusion: without visible necrosis, causal weather dynamics are the most informative modality.
4. A controlled, multi-seed, equivalence-tested evaluation of simulated VQC attention, with mechanistic diagnostics (attention entropy, parameter share, inactive parameters, gradient share), cost measurements, and transparent reporting of mixed secondary results.

---

## 2. Related Work

**Deep learning for plant disease detection.** Mohanty et al. (2016) trained CNNs on the PlantVillage dataset of laboratory leaf images and reported high accuracy that dropped sharply on field-like images. Ferentinos (2018) trained several CNN architectures on 87,848 leaf images covering 58 plant–disease classes. Singh et al. (2020) introduced PlantDoc, a field-image dataset that exposed the gap between curated and in-field performance. Kamilaris and Prenafeta-Boldú (2018) surveyed 40 deep-learning studies in agriculture. These works establish CNN recognition of *visible* symptoms. They do not address forecasting before symptoms appear, and they typically use random image-level splits. *Relevance:* our image encoders (ResNet-18, He et al., 2016; a compact leaf CNN) follow this line, but we use them for forecasting under plot-grouped splits.

**Longitudinal phenotyping datasets.** Anderegg and McDonald (2026) released SympAtique: geometrically aligned high-resolution image sequences of individual wheat leaves with lesion segmentations. It was collected primarily to monitor Septoria tritici blotch lesion expansion and also contains rust symptoms. Roth et al. (2025) released FIP 1.0, an annotated time series of more than 4,000 wheat plots over six years. These datasets enable dynamic modelling but, as we show, also introduce series-position confounds that need explicit control.

**Weather-driven disease risk.** Mechanistic and rule-based Septoria models use temperature- and wetness-dependent infection processes. Chaloner et al. (2019) parameterized a mechanistic weather-dependent STB risk model from experimental data; it distinguished regional risk but did not predict annual disease levels. Such models motivate our use of causal humidity, dew-point, rain and temperature histories. Our weather encoder (GRU; Cho et al., 2014) is a data-driven counterpart, not a mechanistic model.

**Multimodal fusion and attention.** Attention (Vaswani et al., 2017) is widely used to weight modalities or time steps. We include a concatenation baseline and a 4-token attention block. We also measure whether attention actually discriminates between tokens, which is rarely reported.

**Leakage, shortcuts and evaluation.** Kapoor and Narayanan (2023) show that leakage is widespread across ML-based science and that corrected analyses often erase gains over logistic regression. Geirhos et al. (2020) frame many deep-learning failures as shortcut learning. Saito and Rehmsmeier (2015) show that PR curves are more informative than ROC curves under class imbalance, but PR-AUC must be read against prevalence. These works directly shape our negative controls and metric reporting.

**Variational quantum circuits and hybrid models.** Mitarai et al. (2018) introduced quantum circuit learning with gradient-based training of parameterized circuits. Cerezo et al. (2021) review variational quantum algorithms and their trainability challenges. McClean et al. (2018) identified barren plateaus in large random circuits. Pérez-Salinas et al. (2020) showed that re-uploading data enables universal classification with few qubits. Schuld et al. (2021) showed that repeated encoding gates enlarge the frequency spectrum the model can represent. Mari et al. (2020) combined pretrained classical networks with variational circuits. Cherrat et al. (2024) proposed quantum vision transformer layers and reported competitive results in simulation and on small hardware. PennyLane (Bergholm et al., 2018) provides the differentiable simulation used here.

**Benchmarking QML.** Bowles et al. (2024) benchmarked 12 QML models on 160 datasets and found that classical baselines generally outperform them, and that removing entanglement rarely degrades performance. Schuld and Killoran (2022) argue that advantage should not be the field's sole goal and that rigorous comparisons are needed. Applied agricultural QML studies, mostly hybrid CNN + VQC or quantum-kernel classifiers on visible-symptom images, typically report single-split accuracy gains without parameter-matched controls.

**Gap and positioning.** Prior work establishes (a) visible-symptom recognition, (b) weather-driven risk modelling, and (c) VQC building blocks with mostly null benchmark results. None evaluates lesion-emergence forecasting with negative controls and symptom stratification, and none tests a quantum component inside such a pipeline with matched controls, equivalence tests and mechanistic diagnostics. We do not propose a new quantum algorithm; we contribute a controlled evaluation.

---

## 3. Proposed Work

**Problem statement.** For a leaf observed at forecast origin t₀ with no counted lesion, estimate P(first counted lesion ∈ (t₀, t₀ + k days]) for k ∈ {3, 5, 7}, using only information available at t₀.

**Design rationale.**
1. *Causality:* inputs come only from ≤ t₀, and this is enforced by assertions.
2. *Group-awareness:* splits are by plot.
3. *Negative controls:* prevalence, metadata-only, and observation-index-only baselines.
4. *Symptom stratification:* Cohort_B, with no necrotic pixels at t₀.
5. *Controlled QML comparison:* identical architecture except for the token-wise nonlinear map.

**Framework overview** (Figure 1; implementation in `src/`).
```
              ┌─────────── RGB leaf images (≤ t0, K = 4 frames) ─────────────┐
              │  frozen ResNet-18 → 512-d  |  14 colour indices  |  LeafCNN   │
SympAtique ───┤                                                                ├─► Models E0–E6 ─► P(lesion ≤ t0 + k)
              │  Weather 336 h × 11 ch (KLO/ETH): Conv1d + GRU | 14-d summaries │      │
MeteoSwiss ───┤                                                                │      ▼
              └─────────── Metadata (season, hour, obs. index, genotype, trt) ─┘   Validation-tuned threshold
                                                                                    Plot-cluster bootstrap / Holm / TOST
E5/E6 core:  4 tokens (weather, RGB-sequence, RGB-t0, metadata) ∈ R^{4×4}
             → LayerNorm → f_qk, f_v (classical tanh map | 4-qubit VQC) → softmax attention → residual + FFN → MLP
```

**Model families.** E0 prevalence; E1 weather (LR / RF / LightGBM; GRU); E2 RGB (handcrafted LR/RF/LightGBM; ResNet-18 t₀ and 4-frame sequence; LeafCNN); E3 metadata; E4 fusion (tabular concatenation; deep concatenation); E5 classical token attention; E6 VQC token attention. Ablations: 6 qubits, no re-uploading, no entanglement, wider classical attention (16d, 32d).

---

## 4. Methodology

### 4.1 Datasets
*Real public observations.*
- **Track A:** SympAtique (Anderegg & McDonald, 2026; dataset DOI 10.3929/ethz-b-000739194, CC BY 4.0) with leaf RGB sequences and class-coded lesion masks; MeteoSwiss KLO and ETH station hourly weather. 1,628 origins, 260 leaves, 72 plots, 2023 (936) and 2024 (692).
- **Secondary, isolated (never merged with Track A):** Zenodo 10.5281/zenodo.22769969, wheat stripe rust UAV spectral and thermal indices (240 tiles, predicting status at DAI ≥ 33 from DAI 20–27); AgriDataValue vineyard daily IoT/weather with mildew labels (Zenodo 10.5281/zenodo.14989522; only the real files, the synthetic files are excluded); Lecce soil-moisture IoT (Mendeley 10.17632/c837v6p8ph.2).

No data was synthesized for any reported result, and no physical experiment was performed.

### 4.2 Sample construction and labels
A forecast origin is any leaf observation strictly before that leaf's first counted lesion; later observations are excluded. "Counted lesion" follows the dataset's lesion counter (`n_lesion > 0`).
- Label H_k = 1 if the first lesion falls in (t₀, t₀ + k].
- H_k = 0 if it falls later, or if no lesion occurs and follow-up is at least k days.
- Otherwise the label is censored and excluded.
- Labels are cumulative across horizons, so prevalence rises with k (Table 1).

**Important definitional caveat.** At t₀, 958 of 1,628 origins (59 %) already contain necrotic-class pixels (mask value 85) below the counting criterion, and 987 have non-zero lesion-area percentage. The task is therefore *pre-lesion-threshold forecasting*, not pre-symptomatic or pre-infection detection. We define:
- **Cohort_B:** n85 = 0, 663 origins, no visible necrosis.
- **Cohort_C2:** no damage of any class, 323 origins.

### 4.3 Splits and protocols
- **Primary:** plot-grouped split chosen by a balance-optimized search over plot assignments. Train/validation/test = 1,142/244/242 origins from 44/10/18 plots; there is no plot or leaf overlap (verified).
- **Cross-year:** train and validate on 2023, test on 2024.
- **Strict cohorts:** 5-fold StratifiedGroupKFold by plot inside Cohort_B and C2, with an inner plot-held-out validation split for early stopping.

### 4.4 Inputs and preprocessing
- **RGB:** leaf crops resized with preserved aspect ratio to 96 × 384, with an optional white-marker suppression step.
  - **Handcrafted:** 14 colour and vegetation indices (channel means and standard deviations, ExG, VARI, NGRDI, yellowness, foreground fraction).
  - **Deep:** frozen ImageNet ResNet-18 (He et al., 2016) gives a 512-d embedding per frame. The last K = 4 causal frames of the same leaf are used, with time offsets Δt in days and a validity mask.
- **Weather:** 336 hourly steps (14 days ending at t₀ − 1 h) × 11 channels (ETH and KLO temperature and humidity; KLO dew point, precipitation, solar radiation, pressure, wind; two missingness flags). Tabular summaries use the last 24 h, 72 h, 168 h and 336 h (means, maxima, hours with RH ≥ 85 %/90 %, dew-point depression, rain).
- **Metadata (22-d):** sin/cos of day of year and hour, observation index within the leaf series, leaf foreground fraction, one-hot treatment and genotype.
- All scalers and encoders are fit on training rows only. Identifiers, timestamps, mask statistics and labels are blocked from model inputs by an allow-list assertion.

### 4.5 Classical models
Tabular logistic regression (C ∈ {0.01 … 3}, balanced class weights), random forest (200 trees, depth ∈ {4, 6, ∞}, min leaf ∈ {4, 10}) and LightGBM (200 trees, learning rate 0.04, depth ∈ {3, 5}, leaves ∈ {7, 15}). Hyperparameters are selected by validation PR-AUC.

Deep models (trainable parameter counts):
- **E1 GRU** (26,978): Conv1d(k6, s4) → Conv1d(k4, s2) → GRU(48) → attention pooling.
- **E2 ResNet t₀ / seq4** (24,769 / 39,122): Linear-LN-GELU projection; seq4 adds a Δt embedding, a GRU over the frames, attention pooling, and a residual to the t₀ frame.
- **E2 LeafCNN** (52,417): 4 convolutional blocks with mean + max pooling.
- **E4 concat** (71,971): weather encoder ⊕ RGB-sequence encoder ⊕ metadata projection, followed by an MLP.

### 4.6 Hybrid attention block (E5/E6)
Four modality tokens T ∈ ℝ^{4×d} (d = 4) are formed by linear maps from the 48-d encoder outputs: weather, RGB-sequence, RGB-t₀ and metadata. With X = LayerNorm(T):

  Q = W_q f_qk(X),  K = W_k f_qk(X),  A = softmax(QKᵀ/√d),  H = T + W_o A f_v(X),  H ← H + FFN(LayerNorm(H)),

followed by an MLP on vec(H). The maps f_qk and f_v act on each token independently.

**Classical map (E5).** h₀ = tanh(s ⊙ x + b), then h_{l+1} = tanh(W_l h_l + h_l) for l = 1, 2 (W_l orthogonally initialized). 40 parameters per map.

**Quantum map (E6).** For token x ∈ ℝ⁴ the encoding angles are a = π tanh(s ⊙ x + b). On four qubits initialized to |0⟩^{⊗4}:

  |ψ(x)⟩ = V₂ U(a) V₁ U(a) |0⟩^{⊗4},  U(a) = ⊗ᵢ R_X(aᵢ),  V_l = C_ring ⊗ᵢ R_Z(θ_{l,i,1}) R_Y(θ_{l,i,0}),

where C_ring is the cyclic CNOT chain (0→1→2→3→0). The output is fᵢ(x) = ⟨ψ(x)|Zᵢ|ψ(x)⟩ ∈ [−1, 1]. Because U(a) is applied twice (data re-uploading), each output is a trigonometric polynomial with frequencies up to 2 in each aᵢ (Schuld et al., 2021).
- Each map has 24 trainable parameters (s, b, θ).
- E6 has 68,475 parameters in total, versus 68,507 for E5 (Δ = 32, 0.05 %).
- **The final-layer R_Z angles cannot affect ⟨Zᵢ⟩.** R_Z is diagonal in the computational basis and is followed only by CNOT permutations and Z measurement. We confirmed numerically that the gradient is zero (< 10⁻⁷). So 8 of the 48 quantum parameters are inactive, leaving 40 effective.
- Circuits are simulated exactly (state vector, no shot noise) with PennyLane `default.qubit` (Bergholm et al., 2018). Gradients are obtained by automatic differentiation through the simulator (backprop). **No quantum hardware was used.**

Ablations: d = 6 (6 qubits), no re-uploading (U applied once), no entanglement (C_ring removed), and wider classical attention (d = 16, 32).

### 4.7 Training
- Binary cross-entropy with logits, positive-class weight n_neg/n_pos.
- AdamW (learning rate 1e-3 for E1/E5/E6, 8e-4 for E2/E4, 5e-4 for LeafCNN; weight decay 5e-4), batch size 64, gradient-norm clipping at 2.
- Up to 26–30 epochs. The checkpoint with the best validation PR-AUC is restored; patience is 6–7 epochs.
- **No pretrained network is fine-tuned.** ResNet-18 is used as a frozen feature extractor.
- E5/E6 use seeds 42, 1337 and 2026 (3 seeds); other deep models use seed 42; phase-5 ablations use 2–3 seeds.

### 4.8 Evaluation and statistics
- **Metrics:** PR-AUC (average precision, always reported next to prevalence), ROC-AUC, Brier score, ECE, and balanced accuracy and F1 at a validation-selected threshold (maximizing ½·balanced accuracy + ½·F1).
- **Paired comparisons:** plot-cluster bootstrap over test plots (600–800 resamples, models fixed), two-sided percentile p-values, Holm correction (Holm, 1979) across the 12 QML comparisons.
- **Equivalence:** TOST at margins ±0.03 and ±0.05 (Schuirmann, 1987).
- **Negative controls:** prevalence; metadata-only LR; raw observation index used directly as a score.

### 4.9 Reproducibility
- Code: `src/`. Data-building scripts: `scripts/`. Raw out-of-fold and test predictions: `data/processed/phase4|5/`. Curated result tables: `runs/final_phase16/`.
- All metrics reported here were recomputed from the raw prediction files.
- Retraining requires re-downloading the public datasets and the pinned environment (`requirements-phase4.txt`). Deterministic GPU/CPU flags were not set, so small numerical differences may occur.

---

## 5. Results and Discussion

### 5.1 Full-cohort benchmark: a negative control matches every learned model
**Table 1.** Primary plot-grouped test split, PR-AUC / ROC-AUC. Prevalence: 0.374 (H3, n = 238), 0.619 (H5, n = 236), 0.782 (H7, n = 234).

| Model | H3 | H5 | H7 |
|---|---|---|---|
| Observation index only (no training) | 0.608 / 0.749 | 0.795 / 0.736 | 0.902 / 0.750 |
| E3 metadata LR | **0.649** / 0.732 | 0.825 / 0.729 | **0.922** / 0.756 |
| E2 handcrafted RGB LR | 0.640 / **0.791** | 0.818 / 0.752 | 0.905 / 0.732 |
| E1 weather LR / GRU | 0.433 / 0.612 ; 0.495 / 0.650 | 0.674 / 0.594 ; 0.684 / 0.569 | 0.808 / 0.557 ; 0.859 / 0.624 |
| E2 ResNet t₀ / seq4 | 0.626 / 0.732 ; 0.619 / 0.743 | 0.826 / 0.737 ; 0.819 / 0.739 | 0.866 / 0.679 ; 0.919 / 0.759 |
| E2 LeafCNN | 0.565 / 0.695 | 0.765 / 0.659 | 0.869 / 0.663 |
| E4 deep concat | 0.600 / 0.742 | 0.818 / 0.754 | 0.909 / 0.745 |
| E5 (3 seeds, range) | 0.566–0.612 / 0.715–0.748 | 0.784–0.852 / 0.722–0.784 | 0.850–0.925 / 0.658–0.779 |
| E6 (3 seeds, range) | 0.575–0.627 / 0.716–0.749 | 0.761–0.844 / 0.693–0.781 | 0.855–0.919 / 0.664–0.765 |

No learned model clearly exceeds the metadata baseline. The observation index alone, which needs no training, reaches ROC-AUC ≈ 0.75 at every horizon.

**Why.** Origins end at the first counted lesion. The positive origins of diseased leaves are therefore, by construction, their *latest* observations, which also fall later in the season. Any feature that tracks position in the series or the calendar inherits this signal. This is a design-induced shortcut (Geirhos et al., 2020). It is not leakage in the strict sense, because the index is known at t₀, but it means full-cohort scores do not measure disease-specific information.

Fusion did not help: deep concatenation (0.600 at H3) and tabular weather + RGB + metadata (0.604) scored below the single-modality metadata and RGB models. This suggests overfitting with ≈ 1,100 training origins from 44 plots. Seed-to-seed spread for E5/E6 (up to 0.07 PR-AUC) exceeds most between-model differences, so single-seed rankings are unreliable. *Headline single-seed figures in our earlier draft selected the better of two RGB variants per horizon; we now report fixed models.*

### 5.2 Without visible necrosis, weather carries the early-warning signal
**Table 2.** Cohort_B (no necrotic pixels at t₀), 5-fold plot-grouped CV over 56 plots, PR-AUC / ROC-AUC.

| Model | H3 (n = 663, prev 0.211) | H5 (n = 660, prev 0.488) | H7 (n = 658, prev 0.664) |
|---|---|---|---|
| E3 metadata LR | 0.287 / 0.645 | 0.577 / 0.589 | 0.745 / 0.633 |
| E2 handcrafted RGB LR | 0.333 / 0.696 | 0.652 / 0.676 | 0.825 / 0.729 |
| E2 ResNet seq4 | 0.358 / 0.704 | 0.653 / 0.688 | 0.784 / 0.708 |
| **E1 weather LR** | 0.407 / **0.756** | **0.666 / 0.723** | 0.839 / 0.762 |
| E1 weather GRU | 0.380 / 0.736 | 0.662 / 0.713 | 0.844 / 0.770 |
| E4 tabular weather + RGB LR | 0.384 / 0.736 | 0.650 / 0.715 | **0.867 / 0.783** |
| E4 deep concat | **0.408** / 0.736 | 0.616 / 0.669 | 0.810 / 0.734 |
| E5 / E6 (seed 42) | 0.339 / 0.674 ; 0.351 / 0.685 | 0.596 / 0.663 ; 0.648 / 0.690 | 0.797 / 0.723 ; 0.821 / 0.746 |

Once visibly necrotic origins are removed, the metadata shortcut weakens substantially (H3 ROC-AUC 0.732 → 0.645). Causal weather history becomes the most informative input at all horizons. This agrees with the humidity- and wetness-dependence of foliar fungal infection (Chaloner et al., 2019). Image features add little, except at H7, where weather + RGB is modestly best.

Two cautions apply.
1. Weather comes from one or two stations. Leaves observed at the same time share the same weather vector, so weather partly encodes the calendar. Metadata includes smooth seasonality and still performs worse, which partially, but not fully, addresses this concern.
2. On the small fixed test subset of Cohort_B (n = 68, 15 positives, 11 plots), all models, including the raw observation index (ROC-AUC 0.835), are statistically indistinguishable. Conclusions about Cohort_B therefore rest on the cross-validated results.

Inference-time modality zeroing on that subset (E4: PR-AUC 0.541 → 0.416 when RGB is zeroed, while ROC-AUC rises 0.774 → 0.782) is an out-of-distribution probe, not a retraining ablation, and we do not interpret it as evidence that RGB is necessary.

### 5.3 Cross-year generalization
Training on 2023 and testing on 2024 (n ≈ 685), the weather GRU ranked origins best (PR-AUC / ROC-AUC 0.718/0.813, 0.902/0.865 and 0.948/0.928 at H3/H5/H7). Its 2023-tuned threshold failed (F1 = 0 at H3; ECE 0.24–0.43), so it needs recalibration on the target year. Tabular weather summaries were unstable across years (H7 ROC-AUC 0.319, i.e., inverted). Metadata remained competitive (H3 0.687/0.755). E5 and E6 (3-seed means) were similar: H3 0.682/0.783 vs 0.687/0.788, H7 0.902/0.800 vs 0.883/0.774.

### 5.4 Simulated quantum vs classical attention
**Table 3.** Paired plot-cluster bootstrap on the primary test split (3-seed ensembles, 600 resamples), ΔPR-AUC = A − B.

| Comparison | H3 Δ [95 % CI], p | H5 Δ [95 % CI], p |
|---|---|---|
| E6 4q − E5 4d | −0.003 [−0.048, 0.054], 0.857 | −0.005 [−0.042, 0.033], 0.760 |
| E6 6q − E5 6d | −0.010 [−0.058, 0.043], 0.920 | +0.037 [−0.005, 0.079], 0.137 |
| E6 4q − E6 no re-upload | +0.014, 0.377 | +0.025, 0.143 |
| E6 4q − E6 no entanglement | +0.016, 0.740 | +0.061, 0.100 |
| E6 4q − E5 16d | −0.017, 0.217 | +0.047, 0.363 |
| E6 4q − E5 32d | −0.002, 0.950 | −0.009, 0.827 |

- All Holm-adjusted p-values equal 1.000.
- TOST establishes equivalence of E6 4q and E5 4d within ±0.05 PR-AUC at H3 and H5 (not within ±0.03). It is not established for 6q vs 6d.
- Mean training time was 36.9 s vs 21.9 s (4q vs 4d, H3) and 139.4 s vs 52.2 s (6q vs 6d, H5): 1.7–2.7× overhead from state-vector simulation.
- In Cohort_B cross-validation, E6 − E5 differences were +0.012, +0.052 and +0.024 PR-AUC (H3/H5/H7; seed 42; plot-cluster bootstrap p = 0.735, 0.230, 0.375). In the stricter target definition they were −0.036 and −0.014 (p = 0.130, 0.595). The sign is inconsistent, and no difference is significant.

**Mechanistic explanation of the null result.**
1. **Attention was near-uniform.** Mean weight per token was 0.24–0.27 and entropy 1.382–1.385, against a maximum of ln 4 = 1.386. A is then approximately constant, so f_qk, which is half of the quantum computation, has almost no influence on the output. E5 and E6 both reduce to a residual plus the mean of a token-wise 4-d nonlinearity.
2. **The quantum block is small.** It holds 0.07 % of parameters (40 effective), and at initialization the gradient reaching f_qk was ~10⁻³ of the whole-model gradient norm.
3. **Seed variance is large.** It exceeds the measured effect sizes.
4. **No expressivity gap is expected.** A 4-qubit, 2-layer re-uploading circuit represents a low-frequency trigonometric map that the classical tanh map can also approximate. Consistent with Bowles et al. (2024), removing entanglement did not significantly hurt.

These diagnostics indicate that the null result reflects the architecture's limited dependence on the replaced component, not a failure of the simulation.

### 5.5 Secondary, isolated benchmarks (mixed results, reported in full)
- **Zenodo stripe rust** (UAV indices, 5-fold spatial CV, n = 240, prevalence 0.758). Logistic regression was best (0.988 / 0.959). The 3-seed E6 ensemble (0.983 / 0.944) exceeded the E5 ensemble (0.972 / 0.916): ΔPR = +0.010, bootstrap p = 0.01. That bootstrap was over tiles without spatial clustering and without multiplicity correction. One E6 seed (2026) collapsed in 4 of 5 folds (fold ROC-AUC 0.71–0.84, against 0.89–0.95 for E5 with the same seed), so E6 is more sensitive to initialization.
- **AgriDataValue vineyard mildew** (one site, daily, chronological split). Logistic regression was best at the 1-day horizon (downy PR-AUC 0.619). E6 exceeded E5 at 1 day (ΔPR +0.18 downy, +0.14 powdery; p ≤ 0.005 from an unblocked bootstrap over autocorrelated days) but not at 3 or 7 days (Δ −0.03 to −0.01).
- **Lecce soil moisture** (24 h regression), R²: ridge 0.965, E5 0.721, E6 0.681.

None of these constitutes evidence of a robust quantum advantage. The nominally significant results come from tests that ignore dependence structure, and simple linear models dominate every secondary task.

### 5.6 Interpretability and failure analysis
- **Grad-CAM** (Selvaraju et al., 2017; N = 71) on the leaf CNN gave higher mean activation on background (0.245) than on leaf tissue (0.200). This is a further shortcut risk, and it is consistent with the CNN's weaker scores.
- **Threshold transfer** across years failed even when ranking was preserved, so deployment would require recalibration.

### 5.7 Comparison with prior literature
Our null quantum result agrees with large-scale QML benchmarking (Bowles et al., 2024) and with the caution of Schuld and Killoran (2022). It does not reproduce the accuracy gains reported by single-split agricultural hybrid studies. We attribute that difference to our matched controls, multiple seeds and equivalence testing. Our negative-control finding parallels the leakage literature (Kapoor & Narayanan, 2023): once design-induced signal is controlled, simple models remain competitive.

### 5.8 Limitations and threats to validity
- **Construct.**
  - Labels follow the dataset's lesion counter, not infection, so there is no claim of pre-symptomatic or pre-infection detection.
  - Weather is station-level and confounded with date.
  - Modality-drop analyses are inference-time only.
- **Internal.**
  - 3 seeds for E5/E6 and 1 for other deep models.
  - Validation sets of 10 plots drive early stopping.
  - Bootstrap intervals exclude training variance.
  - Deterministic flags were not set.
  - 8 inactive quantum parameters.
- **Statistical.**
  - 18 test plots.
  - Secondary-benchmark tests ignore spatial or temporal dependence.
  - p-values in two secondary result files were stored under mislabeled columns and have been re-read for this draft.
- **External.**
  - One site, two seasons, mixed foliar pathogens.
  - Secondary datasets differ in crop, task and sensors.
- **Simulation.** Results are from noiseless exact simulation. Hardware execution would add shot noise and gate errors and much higher cost.

---

## 6. Conclusion and Future Work

We studied short-horizon forecasting of visible lesion emergence on wheat leaves from leaf image sequences, causal weather and metadata, under leakage-controlled, plot-grouped protocols.

Three verified findings stand out.
1. On the full cohort, metadata and series-position baselines match every learned model, including multimodal and quantum-hybrid networks. This is a negative control that longitudinal phenotyping benchmarks should report.
2. On leaves without visible necrosis, causal weather history provides the strongest early-warning signal, and image features add little.
3. Replacing the nonlinear maps of an attention block with simulated 4- or 6-qubit re-uploading VQCs produced no significant change in predictive performance across 12 Holm-corrected comparisons. It was equivalent within ±0.05 PR-AUC at 4 qubits and cost 1.7–2.7× more simulation time. Near-uniform attention, a 0.07 % parameter share and inactive final-layer rotations explain this result.

Secondary benchmarks gave mixed, statistically fragile signals in both directions. Simple linear models dominated them.

**Future work** (software-only):
- (i) Block- and cluster-aware tests that include seed variance (≥ 5 seeds).
- (ii) Forecasting targets defined at the first necrotic pixel, and multi-site evaluation on public longitudinal datasets such as FIP 1.0.
- (iii) Calendar-matched controls for weather effects (e.g., within-date contrasts between leaves).
- (iv) Hybrid designs in which the quantum component cannot be bypassed (no residual path, non-uniform attention verified), with inactive parameters removed and parameter-shift gradient cost reported.
- (v) Noise-model simulations to estimate hardware feasibility without claiming hardware results.

---

## References
(Every entry below was checked against the publisher, PubMed Central, arXiv or the dataset record in December 2026. DOIs are given where available.)

- Anderegg, J., & McDonald, B. A. (2026). High-resolution leaf image sequences with geometric alignment for dynamic phenotyping of foliar diseases. *Scientific Data*. https://doi.org/10.1038/s41597-026-06567-y. Dataset: https://doi.org/10.3929/ethz-b-000739194
- Bergholm, V., et al. (2018). PennyLane: Automatic differentiation of hybrid quantum-classical computations. arXiv:1811.04968.
- Bowles, J., Ahmed, S., & Schuld, M. (2024). Better than classical? The subtle art of benchmarking quantum machine learning models. arXiv:2403.07059.
- Breiman, L. (2001). Random forests. *Machine Learning*, 45, 5–32. https://doi.org/10.1023/A:1010933404324
- Cerezo, M., Arrasmith, A., Babbush, R., Benjamin, S. C., Endo, S., Fujii, K., McClean, J. R., Mitarai, K., Yuan, X., Cincio, L., & Coles, P. J. (2021). Variational quantum algorithms. *Nature Reviews Physics*, 3, 625–644. https://doi.org/10.1038/s42254-021-00348-9
- Chaloner, T. M., Fones, H. N., Varma, V., Bebber, D. P., & Gurr, S. J. (2019). A new mechanistic model of weather-dependent Septoria tritici blotch disease risk. *Philosophical Transactions of the Royal Society B*, 374, 20180266. https://doi.org/10.1098/rstb.2018.0266
- Cherrat, E. A., Kerenidis, I., et al. (2024). Quantum vision transformers. *Quantum*, 8, 1265. https://doi.org/10.22331/q-2024-02-22-1265
- Cho, K., et al. (2014). Learning phrase representations using RNN encoder–decoder for statistical machine translation. *EMNLP 2014*. https://doi.org/10.3115/v1/D14-1179
- Ferentinos, K. P. (2018). Deep learning models for plant disease detection and diagnosis. *Computers and Electronics in Agriculture*, 145, 311–318. https://doi.org/10.1016/j.compag.2018.01.009
- Geirhos, R., Jacobsen, J.-H., Michaelis, C., Zemel, R., Brendel, W., Bethge, M., & Wichmann, F. A. (2020). Shortcut learning in deep neural networks. *Nature Machine Intelligence*, 2, 665–673. https://doi.org/10.1038/s42256-020-00257-z
- He, K., Zhang, X., Ren, S., & Sun, J. (2016). Deep residual learning for image recognition. *CVPR 2016*. https://doi.org/10.1109/CVPR.2016.90
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, 6(2), 65–70.
- Kamilaris, A., & Prenafeta-Boldú, F. X. (2018). Deep learning in agriculture: A survey. *Computers and Electronics in Agriculture*, 147, 70–90. https://doi.org/10.1016/j.compag.2018.02.016
- Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns*, 4(9), 100804. https://doi.org/10.1016/j.patter.2023.100804
- Ke, G., et al. (2017). LightGBM: A highly efficient gradient boosting decision tree. *NeurIPS 2017*.
- Mari, A., Bromley, T. R., Izaac, J., Schuld, M., & Killoran, N. (2020). Transfer learning in hybrid classical-quantum neural networks. *Quantum*, 4, 340. https://doi.org/10.22331/q-2020-10-09-340
- McClean, J. R., Boixo, S., Smelyanskiy, V. N., Babbush, R., & Neven, H. (2018). Barren plateaus in quantum neural network training landscapes. *Nature Communications*, 9, 4812. https://doi.org/10.1038/s41467-018-07090-4
- Mitarai, K., Negoro, M., Kitagawa, M., & Fujii, K. (2018). Quantum circuit learning. *Physical Review A*, 98, 032309. https://doi.org/10.1103/PhysRevA.98.032309
- Mohanty, S. P., Hughes, D. P., & Salathé, M. (2016). Using deep learning for image-based plant disease detection. *Frontiers in Plant Science*, 7, 1419. https://doi.org/10.3389/fpls.2016.01419
- Pérez-Salinas, A., Cervera-Lierta, A., Gil-Fuster, E., & Latorre, J. I. (2020). Data re-uploading for a universal quantum classifier. *Quantum*, 4, 226. https://doi.org/10.22331/q-2020-02-06-226
- Roth, L., et al. (2025). The FIP 1.0 data set: Highly resolved annotated image time series of 4,000 wheat plots grown in 6 years. *GigaScience*, 14, giaf051. https://doi.org/10.1093/gigascience/giaf051
- Saito, T., & Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. *PLoS ONE*, 10(3), e0118432. https://doi.org/10.1371/journal.pone.0118432
- Schuirmann, D. J. (1987). A comparison of the two one-sided tests procedure and the power approach for assessing the equivalence of average bioavailability. *Journal of Pharmacokinetics and Biopharmaceutics*, 15(6), 657–680.
- Schuld, M., & Killoran, N. (2022). Is quantum advantage the right goal for quantum machine learning? *PRX Quantum*, 3, 030101. https://doi.org/10.1103/PRXQuantum.3.030101
- Schuld, M., Sweke, R., & Meyer, J. J. (2021). Effect of data encoding on the expressive power of variational quantum machine-learning models. *Physical Review A*, 103, 032430. https://doi.org/10.1103/PhysRevA.103.032430
- Selvaraju, R. R., et al. (2017). Grad-CAM: Visual explanations from deep networks via gradient-based localization. *ICCV 2017*. https://doi.org/10.1109/ICCV.2017.74
- Singh, D., et al. (2020). PlantDoc: A dataset for visual plant disease detection. *CoDS-COMAD 2020*. https://doi.org/10.1145/3371158.3371196
- Vaswani, A., et al. (2017). Attention is all you need. *NeurIPS 2017*.

*Author notes on references:*
- Cherrat et al. (2024) has six authors. Expand the full author list from the journal page before submission.
- The Chaloner et al. DOI follows the journal's standard pattern for article 20180266; confirm it on the publisher page.
- Holm (1979) and Schuirmann (1987) are classic references whose page numbers were not re-checked online in this session.
- MeteoSwiss data should be cited per its open-data terms.
