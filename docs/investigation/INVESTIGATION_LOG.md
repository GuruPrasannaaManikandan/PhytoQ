# PhytoQ Investigation Log (persistent)

Started 2026-12-11. One section per batch. Tags: **[VERIFIED]** checked against code or CSV · **[CLAIM]** written in docs but not yet checked · **[UNKNOWN]** cannot be established from the repo.

---

## Batch 1: Repository map and quantum core

### Files inspected
README.md, src/models/quantum_layers.py, src/models/deep_models.py, src/training/run_deep_and_quantum.py,
src/phase5/run_quantum_critical_ablations.py (partial), src/evaluation/metrics.py::paired_cluster_bootstrap_test,
runs/final_phase16/quantum_classical/*.csv, runs/final_phase16/deep_learning/deep_quantum_primary_s0_test.csv,
paper/PHYTOQ_MANUSCRIPT.md (abstract, intro, conclusion).

### Repository shape (635 tracked files)
| Area | Role | In final pipeline? |
|---|---|---|
| src/data/ | manifest, weather loader, frozen ResNet-18 feature cache, causal sequence builder, metadata encoder | Yes |
| src/models/ | classical_tabular, deep_models (E1–E6), quantum_layers (VQC) | Yes |
| src/training/ | run_tabular_baselines (E0–E3 tabular), run_deep_and_quantum (E1–E6), year-gen, Track B | Yes |
| src/phase5/ | quantum ablations, strict cohorts, Zenodo external benchmark, interpretability | Yes |
| src/evaluation/ | metrics, bootstrap tests, plots, PDF render | Yes |
| src/field_data/ (41 files) | field-deployment platform (ingestion, IoT, LoRa-style ops, dashboards) | **No.** This is hardware or field tooling that the constraints rule out. Exclude it from the paper. |
| docs/phase*/, docs/ultimate_audit/ | AI-generated provenance and audits | Documentation only, treated as [CLAIM] |
| runs/final_phase16/ | curated result CSVs | Source of the numbers |
| paper/ | manuscript (MD, PDF, DOCX), 5 figures, 7 tables, BibTeX | Target of the rewrite |

**Local state:** `runs/phase4/` checkpoints (.pt) and `.venv` are **not present** (they are git-ignored). Result CSVs can be checked, but you **cannot re-run inference from checkpoints right now** without retraining.

### Actual task (from code and README)
This is binary forecasting on ETH SympAtique wheat leaves. Will a leaf cross the visible-lesion threshold (class 85) within +3, +5 or +7 days of the forecast origin? It is **not** biological pre-symptomatic infection detection. There are no qPCR labels, so that claim cannot be made.

### Quantum implementation [VERIFIED]
`VariationalQuantumTransform` (quantum_layers.py:23):
- Input x ∈ R^4 (one token). Encoding angle: a_i = π·tanh(s_i·x_i + b_i), with s and b trainable.
- Each of L=2 layers: RX(a_i) on every qubit (re-uploaded each layer), then RY(θ_{l,i,0}), RZ(θ_{l,i,1}), then a CNOT ring 0→1→2→3→0.
- Output: ⟨Z_i⟩ for i=1..4, each in [−1, 1].
- Backend: PennyLane `default.qubit` (exact state-vector simulator, no shot noise), `diff_method="backprop"`, so gradients come from PyTorch autograd through the simulator.
- Trainable parameters per transform: 4 + 4 + 2·4·2 = **24**. There are two transforms (Q/K and V), so **48 quantum-side parameters** in a model of **68,475** (0.07 %).

`QuantumEnhancedAttentionBlock`: there are 4 tokens (weather, RGB-sequence, RGB-t0, metadata), each 4-d. The VQC replaces only the Q/K and V pre-maps. The block has a residual connection (`h = tokens + out_proj(agg)`) and a feed-forward network.

### Findings
| ID | Severity | Finding | Evidence |
|---|---|---|---|
| F1 | Medium (manuscript accuracy) | The models are **not exactly parameter-matched**. Each classical transform has 40 parameters and each quantum transform has 24. Totals: E5 = 68,507 vs E6 = 68,475 (+32 for the classical model). The comment in the code says "closely". | deep_quantum_primary_s0_test.csv n_params; quantum_layers.py:92 |
| F2 | Medium (manuscript accuracy) | The manuscript says "1,000 resamples", but the code uses **n_boot=600** (phase-5 paired table) and 800 (phase-4). p=0.8567 = 514/600 matches 600. | run_quantum_critical_ablations.py:144; run_deep_and_quantum.py:448; manuscript line 11 |
| F3 | High (interpretation) | The quantum layer is a tiny bottleneck (48 of 68k parameters), and the residual path lets the network skip attention entirely. A null E5-vs-E6 result is therefore expected by design. The experiment tests a 4-d attention pre-map, not "quantum multimodal learning". | deep_models.py:290-300; quantum_layers.py:176 |
| F4 | High (instability source) | The observed "instability" looks like **seed variance plus noisy early stopping**, not NaN or gradient failure. The best epoch is usually 3–5 of 10–18 epochs. Examples: E5 H7 PR-AUC ranges 0.850–0.925 across seeds and E6 H7 ROC 0.664–0.765. Seed-to-seed spread is larger than the E5–E6 difference. Model selection uses validation PR-AUC on a small grouped validation split. | deep_quantum_primary_s0_test.csv |
| F5 | Low | The year-generalization protocol runs E5/E6 with **1 seed only**. The primary protocol uses 3, and some ablations use 2. | run_deep_and_quantum.py:386; ablation script line 56 |
| F6 | Low | `set_seed` does not seed DataLoader workers or set deterministic flags. Results are reproducible on the same machine and library versions only. | run_deep_and_quantum.py:42 |
| F7 | Info | The runtime claims check out: 36.9 s vs 21.9 s (mean of 3 seeds, H3 4q vs 4d), and 139.4 vs 52.2 s (H5 6q/6d). | CSV |

No confirmed crash, NaN or gradient bug has been found in the quantum code so far. **[UNKNOWN]:** the specific "known errors" the user mentioned still need to be identified (by symptoms, logs or the defect register).

### Next batch
1. docs/ultimate_audit/MASTER_DEFECT_REGISTER.csv and DEFECT_REMEDIATION_REPORT.md: compare their earlier claims with the code.
2. Data pipeline: splits (plot-grouped?), label generation, leakage checks (scripts/generate_labels.py, src/data/*).
3. classical_tabular.py and run_tabular_baselines.py (E0–E3).
4. Holm correction: where is it computed, and over which 12 tests?
5. Recompute the headline table numbers from data/processed prediction files.

---

## Batch 2: Labels, splits, leakage, baselines, statistics

### Files inspected
docs/ultimate_audit/MASTER_DEFECT_REGISTER.csv, scripts/generate_labels.py, scripts/create_splits.py, scripts/construct_samples.py (sample selection),
src/data/config.py (FORBIDDEN_FEATURE_COLS), src/data/metadata_features.py, src/data/image_loader.py (handcrafted RGB),
src/training/run_tabular_baselines.py (protocol masks), src/evaluation/metrics.py (threshold, bootstrap, strata),
data/processed/phase4/phase4_sample_manifest.csv, data/processed/phase4/predictions/*.csv.
Environment: global Python has torch 2.13 CPU, pennylane 0.45.1 and sklearn 1.7.2, so **CPU retraining is possible** (with approval).

### Verified OK
- **Splits [VERIFIED]:** plot-grouped. Train/val/test = 1142/244/242 samples, 44/10/18 plots, 180/39/41 leaves. **Zero plot overlap and zero leaf overlap** across all pairs. Prevalence is balanced across splits (H3 0.374/0.344/0.374).
- **Labels [VERIFIED]:** H_k = 1 if the first lesion falls in (t0, t0+k]. Negative if the lesion comes later or the leaf has full follow-up with no lesion. Censored (NaN) otherwise. The labels are cumulative, so H7 ⊇ H5 ⊇ H3 positives, which explains why prevalence rises 0.37 → 0.62 → 0.78. Observations at or after the first lesion are excluded.
- **Feature leakage [VERIFIED]:** mask-derived columns, IDs, labels and timestamps are blocked by `FORBIDDEN_FEATURE_COLS` plus an assert. Model inputs are RGB images or features, weather and metadata (doy sin/cos, hour sin/cos, obs_index_in_seq, leaf_fg_pct, treatment one-hot, genotype one-hot).
- **Scalers and encoders** are fit on training rows only, per protocol.
- **Threshold** is tuned on validation only (0.5·balanced-acc + 0.5·F1). PR-AUC and ROC-AUC do not depend on it.
- **Headline numbers reproduce [VERIFIED]:** I recomputed PR-AUC and ROC-AUC from the prediction CSVs. They match the README and manuscript to 4 decimals (e.g. E2 handcrafted LR H3 0.6402/0.7914; E2 resnet seq4 unsupp H3 0.6464; seq4 H7 0.9191).
- **Holm correction:** computed post hoc in scripts/audit_recompute_p5.py over the 12 phase-5 tests. The smallest raw p is 0.10, so every Holm p is ≥ 1.0 (capped). Correct as reported.
- **Prior defect register (7 items):** these are all manuscript, figure or packaging fixes. None of the earlier AI audits touched model correctness.

### NEW critical findings
| ID | Severity | Finding | Evidence |
|---|---|---|---|
| F8 | **CRITICAL (scientific validity)** | **The metadata-only baseline (E3, logistic regression) is as good as or better than every image, weather, multimodal and quantum model.** Test PR-AUC/ROC: H3 0.649/0.732, H5 0.825/0.729, H7 0.922/0.756. A single integer, `obs_index_in_seq` (how many earlier photos of this leaf exist), used raw as a score, gives H3 PR 0.608 / ROC 0.749. That is about equal to the deep models (ROC 0.72–0.76). The benchmark is dominated by sequence-position and calendar signal. Because origins are cut off at first lesion, positives are by construction the last observations of diseased leaves. The manuscript's claim that "RGB and weather carry genuine signal" must be restated **relative to this baseline**. | phase4_tabular_predictions.csv; manifest diagnostic |
| F9 | **HIGH (label validity)** | **59 % of "pre-lesion" origins (958/1628) already contain class-85 necrotic pixels at t0**, and 987 have PLACL > 0. "First lesion" is the ETH pipeline's lesion-object count (`n_lesion`), not the first necrotic pixel. So the main task is mostly "when will existing necrosis be counted as a lesion". Only Cohort_B (n85 == 0, n = 663) is truly "no visible necrosis". H3 prevalence is 0.21 in Cohort_B vs 0.48 otherwise. Existing necrotic area alone (n85) gives a test H3 ROC of 0.63. | manifest n85, placl_at_t0, n_lesion_at_t0 (= 0 for all rows) |
| F10 | High | **Multimodal fusion does not help.** E4 concat H3 PR 0.600 < RGB-only resnet 0.619–0.646. Tabular fused E4 (0.509–0.604) < single-modality E2 (0.640) and E3 (0.649). Weather-only is weak (H3 ROC 0.61–0.75). | same CSVs |
| F11 | Medium | **Cherry-picked headline variants.** The README and abstract quote the unsuppressed ResNet at H3/H5 but the suppressed seq4 at H7, choosing whichever was higher per horizon from single-seed runs. | README lines 18-19 |
| F12 | Medium (statistics) | The paired bootstrap resamples **only test plots (18 clusters)** with the models held fixed. Its CIs ignore training/seed variance (F4), and with 18 clusters, power is low. "Not significant" ≠ "equivalent". A TOST analysis exists in docs/phase6 (still to be checked). | metrics.py:162-230 |
| F13 | Info | "12 paired comparisons" is a mixed family: 2 are E6-vs-matched-E5, 2 are E6-vs-wide-E5, and the rest are E6 ablations, per horizon. The manuscript wording implies 12 E6-vs-E5 tests. | qml_paired_comparisons.csv |

### What the paper can defensibly claim (provisional)
1. A leakage-checked, plot-grouped forecasting benchmark on SympAtique, with an explicit demonstration that **trivial metadata or sequence-position baselines are competitive**. This is useful methodology for the field (a negative-control finding).
2. On Cohort_B (no visible necrosis), the signal is above chance but small (n = 68 test, 15 positives).
3. Simulated 4- and 6-qubit VQC attention shows no detectable benefit over classical attention and costs 1.7–2.7× CPU time. The quantum block is about 0.07 % of parameters (F3).
These claims are weaker than the current manuscript's framing. That is acceptable, but the framing must change.

### Next batch
- Recompute everything on **Cohort_B only**, including metadata and obs_index baselines. Does RGB beat metadata where no necrosis is visible?
- Check phase-6 TOST, and the year-generalization and Zenodo tables.
- Then the teaching module (quantum fundamentals → this circuit), with quiz questions.

---

## Batch 3: Cohort_B, strict CV, TOST, cross-year, Zenodo

### Files inspected
src/phase5/run_strict_cohort_eval.py, src/phase5/strict_cohorts.py (cohort definitions), src/phase5/run_external_zenodo_wheat.py,
runs/final_phase16/horizon_experiments/strict_cv_h3_h5_h7.csv, runs/final_phase16/cross_year_validation/*.csv,
docs/phase6/results/p6_f_qml_repro_tost.csv, manuscript §5.3.

### Cohort definitions [VERIFIED]
- Cohort_A: n_lesion_at_t0 == 0, which is every origin.
- Cohort_B: A plus n85 == 0 (no necrotic pixels). 663 origins, 56 plots.
- Cohort_C2: no damage of any kind (n85 = n127 = n212 = n255 = 0). 323 origins.
- Cohort_B_strict_target: the target is redefined as the earliest frame with n_lesion > 0 **or** a necrotic component of at least 500 px.

### Result 1: the fixed S0 test split cannot answer the Cohort_B question
Cohort_B test has n = 68, 15 positives, 11 plots. The raw `obs_index_in_seq` score alone gives H3 ROC 0.835, which is as high as the best model (0.836). The estimates are far too noisy to rank models.

### Result 2: 5-fold plot-grouped CV inside Cohort_B (n = 663) is the real evidence [VERIFIED source CSV]
| H3, Cohort_B OOF | PR-AUC | ROC-AUC |
|---|---|---|
| prevalence dummy | 0.209 | 0.494 |
| E3 metadata LR | 0.287 | 0.645 |
| E2 handcrafted RGB LR | 0.333 | 0.696 |
| E2 ResNet seq4 | 0.358 | 0.704 |
| E6 quantum attn | 0.351 | 0.685 |
| E5 classical attn | 0.339 | 0.674 |
| E1 weather GRU | 0.380 | 0.736 |
| **E1 weather LR** | **0.407** | **0.756** |
| **E4 multimodal concat** | **0.408** | 0.736 |

- **The metadata confound weakens a lot inside Cohort_B.** Metadata ROC falls to 0.645, and weather becomes the strongest single signal at all three horizons (H7: weather LR 0.762, tabular weather+RGB LR 0.783).
- RGB adds little on top of weather. In tabular models, weather+RGB beats weather alone only at H7.
- E6 vs E5 OOF differences are +0.012, +0.052 and +0.024 PR-AUC (no test was run on the OOF deltas). In Cohort_B_strict_target, E6 is −0.036 and −0.014. The sign is not consistent.
- **This is the most defensible positive finding:** for leaves with no visible necrosis, causal 14-day weather dynamics predict near-term lesion emergence above both metadata and image baselines.
- **Caveat (threat to validity):** weather comes from one or two stations, so every leaf at the same timestamp gets the same weather vector. Weather therefore also identifies the date and the epidemic phase. Weather vs calendar cannot be fully separated with this data. Metadata does include smooth day-of-year, and it does worse, which partially addresses the concern.

### Potential defect, confirmed NOT triggered
| ID | Severity | Finding |
|---|---|---|
| F14 | Low (latent) | run_strict_cohort_eval.py:195. If the inner validation split lacks a class, early stopping and threshold selection fall back to the **test fold** (leakage). I simulated all 30 fold/cohort/horizon combinations with the same StratifiedGroupKFold and RNG seeds: **0 fallbacks**. The code path is dangerous but did not affect the results. Recommendation: replace it with a raise or skip. |

### TOST equivalence (docs/phase6) [VERIFIED CSV]
- 4q vs 4d at H3 and H5: the 90% CI of ΔPR-AUC lies inside **±0.05**, so equivalence is established at that margin. It is not established at ±0.03.
- 6q vs 6d: not equivalent at ±0.05 (H5 CI reaches +0.077).
- **Defensible claim:** "At 4 qubits, any PR-AUC difference between E6 and E5 is smaller than 0.05 on the S0 test split (TOST, test-sampling uncertainty only)." That is stronger and more precise than "not significant". Caveat F12 still applies, because seed variance is excluded.

### Cross-year 2023 → 2024 [VERIFIED]
- The curated CSV has 3 seeds for E5 and E6 (added by run_year_gen_multiseed.py), so **F5 is partly resolved**.
- The manuscript's E6 H3 PR-AUC of 0.6874 is the 3-seed mean of 0.6948, 0.7038 and 0.6636. ✓
- Thresholds tuned on 2023 transfer badly: the weather GRU gets F1 = 0 and E6 seed 42 gets F1 = 0.15, while ranking metrics stay high. That is miscalibration, not loss of discrimination.

### Zenodo external benchmark: reporting defects
| ID | Severity | Finding |
|---|---|---|
| F15 | Medium | The E6-vs-E5 comparison **stores its p-value in the `brier` column** (run_external_zenodo_wheat.py:214). The 3-seed-ensemble result is E6 − E5 ΔPR = +0.010, ΔROC = +0.028, **p = 0.01**. That is a nominally significant result *in favour of quantum*, and the **manuscript omits it**. It must be reported, with caveats: an unclustered bootstrap over 240 spatial tiles (spatially correlated), no multiplicity correction, and E6 still loses to plain logistic regression (0.9875). |
| F16 | Medium (instability evidence) | **Concrete E6 instability case:** Zenodo E6 seed 2026 collapsed (PR 0.922, ROC 0.789, F1 0.44) while seeds 42 and 1337 reached ROC 0.92. E5 seeds range only 0.893–0.916. This is the clearest evidence of quantum-model seed sensitivity in the repo. Its cause should be diagnosed (initialization, early stopping at a poor epoch, or tanh·π angle saturation). |
| F17 | Low | The manuscript calls Zenodo "stripe rust imagery", but the model inputs are **UAV-derived plot-level spectral and thermal indices** (TIR, NDVI, NDRE, GNDVI, …) fed to TrackBSequenceAttentionNet, not RGB images. The task is also different (DAI 20–27 → status at DAI ≥ 33). |

### Updated picture for the paper
1. **Benchmark and negative control:** sequence-position and calendar metadata alone matches all models on the full cohort (F8). This is a methodological warning for longitudinal phenotyping datasets.
2. **Positive finding:** in leaves with no visible necrosis (Cohort_B, 5-fold plot-grouped CV), weather dynamics give the best early-warning signal (H3 ROC 0.756 vs 0.645 for metadata). Image features add little.
3. **Quantum:** 4-qubit VQC attention is equivalent to classical attention within ±0.05 PR-AUC on Track A. On Zenodo there is a small nominally significant ensemble advantage, with caveats. There is also one seed collapse, and the cost is 1.7–2.7× CPU. Report all three.
4. The claim "pre-symptomatic" must stay out. Use "pre-lesion-threshold" or "pre-necrosis (Cohort_B)".

### Next
- Batch 4: diagnose the F16 seed collapse (read the Zenodo per-seed history if saved, otherwise do a small CPU rerun **with approval**). Check classical_tabular.py hyperparameters and the ResNet-18 feature extractor (frozen ImageNet?).
- Then start the teaching modules.

---

## Batch 4: Quantum instability diagnosis, tabular models, ResNet

### Files inspected
src/phase5/run_external_zenodo_wheat.py, data/processed/phase5/results/p5_ext01_zenodo_wheat_folds.csv, p5_int01_attention_diagnostics.csv,
src/models/classical_tabular.py, src/data/resnet_cache.py. I also ran an initialization diagnostic of TrackBSequenceAttentionNet (seeds 42, 1337, 2026; synthetic input).

### Local environment facts
- data/raw/ is **absent**, so the Zenodo, AgriDataValue and Lecce experiments **cannot be re-run here**. The Track A images and weather files would also need data/raw.
- `lightgbm` is not installed in the global Python. Importing src.training.* fails until `pip install lightgbm`.

### F16 seed collapse, diagnosed [VERIFIED from fold CSV]
| E6 seed 2026, ROC per fold | f1 | f2 | f3 | f4 | f5 |
|---|---|---|---|---|---|
| E6 s2026 | 0.786 | 0.784 | 0.966 | 0.840 | 0.713 |
| E6 s42 | 0.897 | 0.955 | 0.931 | 0.875 | 0.991 |
| E5 s2026 | 0.926 | 0.918 | 0.939 | 0.890 | 0.949 |
- The collapse happens in **4 of 5 folds** for the same seed. `set_seed(seed)` runs right before model construction, so seed 2026 gives **the same initial weights in every fold**. The failure is therefore tied to the **initialization and shuffle order** for that seed, not to one unlucky data fold.
- Hypothesis "tanh angle saturation at init" is **REJECTED**. The fraction of |tanh| > 0.95 at init is 0.000 for all seeds, because LayerNorm over 4 dims bounds |x| ≤ √3.
- **Gradient diagnostic:** at init, the gradient norm reaching the Q/K quantum transform is 0.0002–0.0004, against a whole-model gradient norm of 0.31–0.36. That is a ratio of about 10⁻³: the quantum circuit receives very little learning signal. The classical E5 equivalent is similar (10⁻⁴–10⁻³).
- The exact cause of the seed-2026 failure is **[UNKNOWN]**. It needs a rerun with per-epoch logging of the quantum parameters, which requires data/raw. Leading hypothesis: initialization-dependent optimization on small validation folds (48 tiles) with patience 9, made worse by the weakly trained quantum path.

### F18: attention is uniform, so the Q/K quantum path is effectively inert [VERIFIED, HIGH importance]
p5_int01_attention_diagnostics.csv shows attention to each of the 4 tokens at 0.24–0.27, with entropy 1.382–1.385. The maximum possible is ln 4 = 1.386.
- Uniform attention means `agg ≈ mean(v_latent)`, so **the Q/K transform (one of the two VQCs) has essentially no effect on the output** for either E5 or E6.
- The only quantum contribution that matters is `v_transform`: a 4→4 nonlinear map per token, which is then averaged.
- This is the **mechanistic explanation** for the E5 ≈ E6 equivalence. Both models reduce to "residual + mean of a per-token 4-d nonlinearity + FFN".
- **Consequence for the paper:** it must not describe E6 as "quantum attention that learns cross-modal relevance". Measured attention does not discriminate between modalities.

### Classical tabular models [VERIFIED]
- Logistic regression: C ∈ {0.01, 0.05, 0.1, 0.5, 1, 3}, class_weight=balanced.
- Random forest: 200 trees, depth ∈ {4, 6, None}, min_leaf ∈ {4, 10}, balanced_subsample.
- LightGBM: 200 trees, lr 0.04, depth ∈ {3, 5}, leaves ∈ {7, 15}, scale_pos_weight.
- All models are selected by **validation PR-AUC** only. The scaler is fit on training data. Correct.

### ResNet-18 [VERIFIED]: there is NO fine-tuning
`resnet18(weights=ResNet18_Weights.DEFAULT)` (ImageNet-1k V1) with fc replaced by Identity, `eval()`, `no_grad`. These are **frozen 512-d embeddings** of 96×384 crops. A small MLP + GRU head is trained on top.
- **The only end-to-end trained image model is LightLeafCNN** (4 conv blocks).
- **No fine-tuning of any pretrained network happens anywhere in the project.** The paper must not claim fine-tuning. "Training" for E1–E6 means training from scratch with AdamW, early stopping on validation PR-AUC, and up to 26–30 epochs.

---

## Batch 5: Track B, interpretability, modality drop

### Modality drop (inference-time zeroing) [VERIFIED CSV]
The manuscript says "E4 Cohort_B H3 PR 0.5406 → 0.4162 when RGB is dropped". ✓ matches. But:
- ROC *rises* (0.774 → 0.782), and n = 68 with 15 positives. This is not evidence that RGB is needed.
- Dropping weather from E5 or E6 *improves* Cohort_A PR (E5 0.566 → 0.610; E6 0.608 → 0.642).
- Zeroing a modality at inference only is an out-of-distribution probe, not a retrain ablation. It must be labeled that way.

### Grad-CAM
The background CAM (0.245) exceeds the leaf CAM (0.200) (manuscript ✓). LightLeafCNN partly attends to the background, which is a shortcut risk.

### Track B: real public IoT data, results NOT in the manuscript
**AgriDataValue** (one vineyard, real daily weather, 2020–2024; synthetic files explicitly excluded). Chronological split with a 14-day embargo.
| target, horizon | E6 − E5 ΔPR (3-seed ens.) | p (stored in `val_pr_auc` column!) |
|---|---|---|
| downy, 1 d | **+0.182** | 0.000 |
| downy, 3 d | −0.029 | 0.53 |
| downy, 7 d | −0.021 | 0.45 |
| powdery, 1 d | **+0.141** | 0.005 |
| powdery, 3 d | −0.031 | 0.56 |
| powdery, 7 d | −0.009 | 0.00 (ΔPR −0.009) |
- F19 (Medium): this is the **same column-misuse defect as F15**. p-values are hidden in an unrelated column.
- E6 beats E5 at the 1-day horizon on both diseases, nominally very significantly. **But:**
  - (a) logistic regression beats both (downy 1 d PR 0.619 vs E6 ≈ 0.52);
  - (b) the bootstrap resamples **autocorrelated consecutive days from one site without blocking**, so the p-values are badly overconfident;
  - (c) the sign reverses at 3 d and 7 d;
  - (d) there is no multiplicity correction.
- It is a legitimate, reportable observation, but **not evidence of quantum advantage**.

**Lecce soil moisture** (regression, 24 h ahead):

| Model | R² |
|---|---|
| ridge | **0.965** |
| E5 | 0.721 |
| E6 | 0.681 |
| LightGBM | −1.90 |
| mean baseline | −2.20 |

- Both attention models lose badly to a linear model, and E6 is worse than E5 with 2.2× the training time.
- F20 (Low): LightGBM R² = −1.9 points to chronological drift beyond the training range, since trees cannot extrapolate. It should be explained, not hidden.

### Scope decision for the paper
The title promises "IoT sensor data". The only IoT evidence is Track B, which is **isolated, single-site, and a different crop**. The defensible framing: **Track A** (wheat leaf RGB + station weather) is the core study, and **Track B** is a secondary, isolated feasibility check of the same E5/E6 blocks on public IoT time series. They are never fused.
