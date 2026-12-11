# Deliverable A: Repository architecture and model inventory

Everything below is traced to source code or result CSVs (see INVESTIGATION_LOG.md, batches 1–5). **[UNKNOWN]** marks what the repo cannot establish.

## 1. Directory map: what is actually used

| Path | Purpose | Used in final experiments? | Used in manuscript? |
|---|---|---|---|
| `scripts/download_*.py`, `select_sequences.py`, `construct_samples.py`, `generate_labels.py`, `align_weather.py`, `preprocess_images.py`, `create_splits.py` | Phase 1–2 data building: ETH SympAtique leaves → 1,628 origins, labels, weather windows, 96×384 crops, plot-grouped splits | Yes (ran once; outputs are in `data/processed/`) | Indirectly (dataset section) |
| `src/data/config.py` | Paths, horizons, weather variables, **forbidden-feature list** | Yes | — |
| `src/data/weather_loader.py` | Loads 336 h × 11 channel causal weather tensors; 14-d summary features; `TrainOnlyScaler` | Yes | Yes |
| `src/data/image_loader.py` | Leaf crops (aspect-preserved 96×384), white-marker suppression, 14 handcrafted colour indices | Yes | Yes |
| `src/data/resnet_cache.py` | **Frozen** ImageNet ResNet-18 → 512-d embedding per image | Yes | Yes |
| `src/data/sequence_builder.py` | Causal K = 4 frame history per origin (same leaf, earlier timestamps only) | Yes | Yes |
| `src/data/metadata_features.py` | doy/hour sin-cos, obs_index_in_seq, leaf_fg_pct, treatment and genotype one-hot (22 dims in the primary protocol) | Yes | Yes |
| `src/data/track_b_iot.py` | AgriDataValue and Lecce windows (Track B, isolated) | Yes | Only mentioned |
| `src/models/classical_tabular.py` | LR / RF / LightGBM with validation-PR-AUC grid search | Yes | Yes |
| `src/models/deep_models.py` | E1, E2, E4, E5/E6 shell, Track B attention net | Yes | Yes |
| `src/models/quantum_layers.py` | VQC (PennyLane) + matched classical transform + attention block | Yes | Yes |
| `src/training/run_tabular_baselines.py` | E0–E4 tabular runs, both protocols | Yes | Yes |
| `src/training/run_deep_and_quantum.py` | E1, E2, E4, E5, E6 deep runs, both protocols | Yes | Yes |
| `src/training/run_year_gen_multiseed.py` | Extra seeds for the cross-year protocol | Yes | Yes |
| `src/training/run_track_b_*.py` | Track B | Yes | **No (omitted)** |
| `src/phase5/*` | Strict cohorts, QML ablations, Zenodo external benchmark, robustness, interpretability | Yes | Partly |
| `src/evaluation/metrics.py` | Metrics, validation threshold, cluster bootstrap | Yes | Yes |
| `src/inference/*`, `src/pipeline.py` | Checkpoint bundles, CLI stages, smoke test | Packaging only | No |
| `src/field_data/*` (41 files) | Field deployment platform (IoT ingestion, daily operations, dashboards) | **No.** Out of scope (hardware or field). | Must not be |
| `docs/phase*/`, `docs/ultimate_audit/`, `docs/learning/` | Earlier AI-generated documentation | No (claims only) | — |
| `runs/final_phase16/*.csv`, `data/processed/phase4|5/` | Result tables and raw predictions | Evidence | Yes |

**Not present locally:** `data/raw/` (images, weather, Zenodo, IoT), `runs/phase4/*.pt` checkpoints, `.venv`; `lightgbm` is not installed. **The numbers can be re-verified from the prediction CSVs, but no model can be retrained or re-run here** until the raw data is downloaded again.

## 2. End-to-end data flow (Track A)

```
ETH SympAtique (leaf RGB series + lesion masks + metadata)    MeteoSwiss KLO + ETH station (hourly)
        │ select_sequences / construct_samples                         │ align_weather
        ▼                                                              ▼
1,628 forecast origins t0  (only frames BEFORE the leaf's first counted lesion)
  labels: H_k = 1 if first lesion ∈ (t0, t0+k d], k ∈ {3,5,7}; censored if follow-up too short
        │ create_splits: plot-grouped 70/15/15 (44/10/18 plots), no plot/leaf overlap
        ▼
Per origin, model inputs (all known at t0):
  • RGB t0 crop 96×384  ─┬─► 14 handcrafted colour indices ─────────────────────► tabular E2
                         ├─► frozen ResNet-18 → 512-d ─► last 4 frames (K=4) + Δt ─► deep E2/E4/E5/E6
                         └─► raw pixels ─► LightLeafCNN (trained end-to-end) ──────► deep E2
  • weather 336 h × 11 ch ─┬─► 14-d summary stats ─────────────────────────────────► tabular E1
                           └─► sequence ─► Conv1d + GRU encoder ─────────────────► deep E1/E4/E5/E6
  • metadata 22-d ──────────────────────────────────────────────────────────────► tabular E3 / deep E4–E6
        │ train (AdamW, BCE with pos_weight, early stop on val PR-AUC) or tabular grid search
        ▼
p̂ = P(lesion within k days) → threshold tuned on validation → metrics on test (S0, strata, cohorts)
        │ paired plot-cluster bootstrap, Holm, TOST
        ▼
runs/final_phase16/*.csv → paper/TABLES, FIGURES → manuscript
```

Protocols: **primary_plot_grouped** (above) and **year_generalization** (train 2023 → test 2024). Strict-cohort 5-fold CV runs inside Cohort_B and C2 (`StratifiedGroupKFold` by plot). Zenodo and Track B have their own splits and are never merged with Track A.

## 3. Model inventory

Parameter counts were verified by instantiating the classes (primary protocol, meta_dim = 22).

| ID | Model | Class / function | Input | Trainable params | Training |
|---|---|---|---|---|---|
| E0 | Prevalence dummy | — | none | 0 | train-set rate |
| E1-tab / E2-tab / E3 / E4-tab | Logistic regression, random forest, LightGBM | `fit_tabular_model` | weather summaries / 14 colour indices / 22 metadata / concatenations | — | grid search on val PR-AUC |
| E1 | Weather GRU | `WeatherOnlyNet` | (B, 336, 11) | 26,978 | AdamW lr 1e-3, ≤ 30 ep, patience 7 |
| E2 t0 | ResNet-18 embedding + MLP | `RGBPrecomputedNet(use_sequence=False)` | (B, 4, 512); last frame used | 24,769 | lr 8e-4 |
| E2 seq4 | ResNet-18 sequence + GRU | `RGBPrecomputedNet(use_sequence=True)` | (B, 4, 512) + Δt + mask | 39,122 | lr 8e-4 |
| E2 CNN | LightLeafCNN end-to-end | `RGBEndToEndCNNNet` | (B, 3, 96, 384) | 52,417 | lr 5e-4, ≤ 18 ep |
| E4 | Multimodal concatenation | `MultimodalConcatNet` | weather + RGB seq + metadata | 71,971 | lr 8e-4 |
| E5 | Classical token attention | `MultimodalTokenAttentionNet(use_quantum=False)` | same as E4 | 68,507 | lr 1e-3, ≤ 28 ep, 3 seeds |
| E6 | Quantum (VQC) token attention | `MultimodalTokenAttentionNet(use_quantum=True)` | same as E4 | 68,475 (48 inside VQCs) | same as E5 |
| E5/E6 6d/6q | Width ablation | d_bot = 6 | | 69,275 / 69,179 | seed 42 (phase 4) or 3 seeds (phase 5) |
| E6 noreup / noent | Ablations | reupload = False / entanglement = "none" | | 68,475 | |
| E5 wide 16d/32d | Larger classical attention | d_bot = 16/32 | | larger | 3 seeds |
| Track B net | GRU + 4-d token attention (E5/E6) | `TrackBSequenceAttentionNet` | IoT / spectral sequence | ≈ 4.5 k | lr 2e-3 |

**There is no fine-tuning anywhere in the project.** ResNet-18 is frozen (feature extractor only). Every network above is trained from random initialization, except the frozen backbone.

Common training settings (`_train_binary_model`, run_deep_and_quantum.py:48):
- Loss: BCEWithLogits with pos_weight = n_neg/n_pos.
- Optimizer: AdamW (weight_decay 5e-4), batch size 64.
- Gradient clipping: norm 2.0.
- Checkpoint selection: the epoch with the best validation PR-AUC is restored. Early stopping uses a patience of 6–7 epochs (Track A).
- The decision threshold is chosen on validation as the maximizer of 0.5·balanced accuracy + 0.5·F1.

### 3.1 Inside E5 / E6 (shape trace, batch B)
```
weather (B,336,11) ─Conv1d(k6,s4)→Conv1d(k4,s2)→GRU(48)→attention pool ─► zw (B,48)
RGB seq (B,4,512) ─Linear→LN→GELU (48) → +Δt embedding → GRU → attention pool ─► zv (B,48); last frame zv_t0 (B,48)
metadata (B,22) ─Linear→LN→GELU ─► zm (B,48)
4 tokens: Linear(48→4) each → tokens T (B, 4 tokens, 4 dims)
Attention block (quantum_layers.py:106):
   X = LayerNorm(T)
   QK = f_qk(X), V = f_v(X)        ← f = VQC (E6) or tanh-MLP (E5), applied per token, 4→4
   Q = W_q QK, K = W_k QK
   A = softmax(Q Kᵀ / 2)           ← (B,4,4); measured ≈ uniform (entropy 1.384 ≈ ln 4)
   H = T + W_o (A V);  H = H + FFN(LayerNorm(H))
flatten (B,16) → Linear(16) → GELU → Linear(1) → logit
```
The quantum part is 48 parameters out of 68,475 (0.07 %). Since A ≈ uniform, f_qk barely matters, and the model effectively computes T + W_o·mean(f_v(X)) followed by the FFN.

## 4. Evaluation flow
- `compute_binary_metrics`: PR-AUC (average precision), ROC-AUC, Brier, ECE, balanced accuracy, F1, and lead time of true positives.
- Strata: S0 (primary), S3a/b/c, sym0, dt ≥ 0.5 d, per year. Cohorts: A (all), B (n85 = 0), C2 (no damage), B_strict_target.
- `paired_cluster_bootstrap_test`: resamples test **plots** with models fixed. Two-sided p = 2·min(P(Δ ≤ 0), P(Δ ≥ 0)). n_boot = 600–800.
- Holm (post hoc, scripts/audit_recompute_p5.py) and TOST (docs/phase6).

## 5. Unknowns
- [UNKNOWN] Exact library versions used for the original runs. requirements-phase4.txt pins versions, but the machine and run logs are not available.
- [UNKNOWN] Mechanism of the Zenodo E6 seed-2026 collapse (raw data needed).
- [UNKNOWN] Whether ETH's `n_lesion` counting threshold (≥ 500 px component, as replicated in strict_cohorts.py) exactly matches the published SymptomTracker pipeline. The replication in this repo is inferred.
