# PHYTOQ PHASE 7 — COMPLETE SYSTEM INTEGRATION & SCIENTIFIC ACCEPTANCE REPORT

**Date:** 2026-11-28  
**Repository:** `C:\Users\CH.SC.U4CSE24138\PhytoQ` (`main`)  
**Companion Artifacts:** [`MODEL_EXECUTION_COVERAGE_MATRIX.csv`](MODEL_EXECUTION_COVERAGE_MATRIX.csv) | [`tensor_shape_audit.json`](tensor_shape_audit.json) | [`forecasting_causality_audit.json`](forecasting_causality_audit.json) | [`reproducibility_manifest.json`](reproducibility_manifest.json) | [`track_a_raw_inference_verification.csv`](track_a_raw_inference_verification.csv) | [`track_b_raw_inference_verification.csv`](track_b_raw_inference_verification.csv)

---

## 1. Complete Implemented Architecture & Dependency Diagram (Stage 1)

Every proposed component of the PhytoQ architecture is implemented and connected in executable code (`src/data/`, `src/models/`, `src/inference/`, `src/training/`, `src/phase5/`, `src/evaluation/`, `src/pipeline.py`). **Zero documented components remain disconnected in code.**

```mermaid
flowchart LR
    subgraph Inputs["Causal Raw Inputs (Track A)"]
        RGB["Leaf-Masked RGB .jpg\n(mask-path guard active)"]
        WX["Causal Weather .csv\n(336h x 11, hours_before_t0 < 0)"]
        META["Observable Metadata\n(DOY/HOD, trt, genotype, fg%)"]
    end

    subgraph Preproc["Preprocessing & Sequence Construction"]
        IMG_P["image_loader.py\nAspect 96x384 + Strategy S4"]
        RES["resnet_cache.py / predict.py\nFrozen ResNet-18 (512d)"]
        SEQ["sequence_builder.py\nCausal K<=4 frames, dt_days<=0"]
        W_SC["TrainOnlyScaler\n(fit train only)"]
        M_ENC["MetadataEncoder\n(fit train only, 18d/22d)"]
    end

    subgraph Encoders["Domain Encoders & Tokenization"]
        W_ENC["WeatherSequenceEncoder\nConv1d(4,2)->GRU(48)->Attn -> (B,48)"]
        V_SEQ["TemporalSequenceHead\nProj(48)->GRU(48)+dt -> (B,48)"]
        V_T0["Latest Frame t0 -> (B,48)"]
        M_PROJ["Metadata MLP -> (B,48)"]
    end

    subgraph Fusion["Multimodal Fusion & Quantum/Classical Attention"]
        TOK["4 Tokens (B, 4, d_bot=4/6)\n[W, V_seq, V_t0, Meta]"]
        VQC["E6: VariationalQuantumTransform\nRX(pi*tanh) -> RY,RZ + Ring CNOT\nPennyLane default.qubit PauliZ"]
        CLS["E5: MatchedClassicalTransform\nOrthogonal Linear + tanh"]
        ATTN["Self-Attention + FFN\n(B,4,4) attn weights"]
    end

    subgraph Output["Forecasting Head & Calibration"]
        HEAD["MLP Head -> Logit (B,)"]
        SIG["Sigmoid Prob + Val-Selected Threshold\n(H3, H5, H7 Alerts)"]
    end

    RGB --> IMG_P --> RES --> SEQ --> V_SEQ
    IMG_P --> V_T0
    WX --> W_SC --> W_ENC
    META --> M_ENC --> M_PROJ
    W_ENC & V_SEQ & V_T0 & M_PROJ --> TOK
    TOK --> VQC & CLS --> ATTN --> HEAD --> SIG
```

### Architecture Component Summary (15-Point Trace)
1. **RGB image processing:** `load_processed_rgb` (`src/data/image_loader.py`) enforces `assert_non_mask_path` and resizes aspect-preserving to `(96, 384)`.
2. **Leaf/lesion preprocessing:** `suppress_white_marks_constrained` (`Strategy S4`) removes outer-margin neutral-chroma alignment dots without masking sunlit central veins; segmentation masks (`0/42/85/127/170/212/255`) are strictly blocked from model inputs.
3. **Temporal image sequences:** `build_causal_sequence_index` (`src/data/sequence_builder.py`) builds same-leaf, same-split windows (`K <= 4`, `dt_hours_before_t0 <= 0.0` ending at `0.0`).
4. **Meteorological processing:** `load_weather_window` (`src/data/weather_loader.py`) asserts `hours_before_t0 < 0` and strictly increasing timestamps across 9 ETH/KLO continuous channels + 2 ETH missingness flags (`C=11`).
5. **Weather sequence construction:** `load_weather_sequence_tensor` backfills sporadic ETH NaNs with KLO values while retaining `is_missing_eth_*` flags (`(N, 336, 11)`).
6. **Classical feature extraction:** `extract_weather_summary_features` (`76d`) + `extract_rgb_handcrafted_features` (`14d` + `14d` delta + `has_prev` = `29d`) + `MetadataEncoder` (`18d` or `22d`).
7. **Deep image extraction:** Frozen ImageNet-1K `ResNet-18` (`512d` embeddings) and end-to-end 4-block `LightLeafCNN` (`(B, 48, 6, 24)` feature map for Grad-CAM).
8. **Temporal learning:** `WeatherSequenceEncoder` (`Conv1d` stride `4,2` + `GRU(48)` + attention pooling) and `TemporalSequenceHead` (`GRU(48)` + `dt_days` embedding + `t0` residual).
9. **Classical attention (`E5`):** `MatchedClassicalTransform` orthogonal linear + `tanh` residual layers inside `QuantumEnhancedAttentionBlock`.
10. **Quantum encoding (`E6`):** Angle encoding `RX(pi * tanh(x * in_scale + in_shift))` across `n_qubits` (`4` or `6`).
11. **Variational circuits:** `n_layers` (`1/2/3`) of trainable `RY`, `RZ` rotations + `CNOT` entanglement (`ring`, `linear`, or `none`), optional data re-uploading (`reupload=True/False`).
12. **Quantum measurements:** Pauli-Z expectation values `[qml.expval(qml.PauliZ(q))]` on `default.qubit` CPU statevector simulator (`diff_method="backprop"`).
13. **Multimodal fusion:** `MultimodalConcatNet` (`E4` concatenation) and `MultimodalTokenAttentionNet` (`E5`/`E6` 4-token attention).
14. **Forecasting heads:** Independent binary classification heads per horizon (`H3`, `H5`, `H7`) trained with class-balanced `BCEWithLogitsLoss`; Track B regression uses `SmoothL1Loss` with z-score target standardization.
15. **Final prediction & evaluation:** Validation-selected probability thresholds (`select_validation_threshold`), PR-AUC/ROC-AUC/Brier/ECE, and plot-clustered bootstrap tests (`src/evaluation/metrics.py`).

---

## 2. Raw-Input-to-Prediction Verification (Stages 2 & 3)

- **Track A (`docs/phase7/track_a_raw_inference_verification.csv`):** Executed raw RGB `.jpg` + causal weather `.csv` + metadata inference without retraining across **15 model families** (`E1_weather_gru_14d/7d`, `E2_rgb_resnet_t0/seq4`, `E2_lightcnn_e2e`, `E4_multimodal_concat`, `E5_matched_cattn_4d/6d`, `E6_quantum_attn_4q/6q/4q_noreupload`, `E1_weather__lgbm`, `E2_rgb_supp__rf`, `E3_metadata__logreg`, `E4_tabular_fused__lgbm`) across **`H3`, `H5`, `H7`** (`126` finite, calibrated predictions, `0` mask leaks).
- **Track B Isolated (`docs/phase7/track_b_raw_inference_verification.csv`):** Executed raw CSV window construction -> saved bundle scaler (`already_scaled=False`) -> inference across:
  - `AgriDataValue` (`down_mildew` & `powdery_mildew`, `1d/3d/7d`, `E5` & `E6`): `12` finite calibrated predictions.
  - `Lecce` Zone 1 (`target_point_24h`, `E5` & `E6`): `2` finite soil-moisture predictions.
  - Strictly isolated from Track A (different crops, sites, sensors, and biological tasks).

---

## 3. Tensor-Shape & Multimodal Integration Audit (Stage 5)

Verified via live forward hooks (`docs/phase7/tensor_shape_audit.json`):
- `WeatherOnlyNet`: `(B, 336, 11)` $\rightarrow$ encoder `(B, 48)`, attention `(B, 42)` $\rightarrow$ logits `(B,)`.
- `RGBPrecomputedNet`: `(B, 4, 512) + (B, 4) + (B, 4)` $\rightarrow$ logits `(B,)`.
- `RGBEndToEndCNNNet`: `(B, 3, 96, 384)` $\rightarrow$ fmap `(B, 48, 6, 24)`, emb `(B, 48)` $\rightarrow$ logits `(B,)`.
- `MultimodalConcatNet`: `W(B,336,11) + R(B,4,512) + M(B,22)` $\rightarrow$ logits `(B,)`.
- `MultimodalTokenAttentionNet` (`E5` & `E6`): `W+R+M` $\rightarrow$ `4` domain tokens `(B, 4, 4)` $\rightarrow$ `q_transform`/`v_transform` `(B, 4, 4)` $\rightarrow$ attention `(B, 4, 4)` (rows sum to `1.0`) $\rightarrow$ logits `(B,)`.
- `TrackBSequenceAttentionNet`: `(B, 14, 9)` $\rightarrow$ stride-2 pooled `(B, 7, 4)` $\rightarrow$ attention `(B, 7, 7)` $\rightarrow$ logits `(B,)`.
- **Silent broadcasting / duplicate scaling check:** Fixed double-scaling in `predict_track_b_sample` (`already_scaled=True` when fed pre-scaled loader tensors).

---

## 4. Forecasting Causality & Scientific Acceptance (Stages 6 & 7)

### Horizon & Censoring Audit (`docs/phase7/forecasting_causality_audit.json`)
- **H3 (`<= 3.0d`):** `596` pos (`days_until_first_lesion` in `[0.0007, 2.9992]`), `1,018` neg, `14` censored, **`0` censoring errors**.
- **H5 (`<= 5.0d`):** `998` pos (`[0.0007, 4.9917]`), `609` neg, `21` censored, **`0` censoring errors**.
- **H7 (`<= 7.0d`):** `1,224` pos (`[0.0007, 6.9986]`), `378` neg, `26` censored, **`0` censoring errors**.
- **Pre-lesion origin invariant:** `n_lesion_at_t0 > 0`: **`0`**; `t0 >= first_lesion_timestamp`: **`0`**.

### Documented Scientific Limitations (Preserved Without Alteration)
1. **Pre-lesion-threshold vs pre-infection:** ETH *SympAtique* records visible threshold detection (`n_lesion > 0`, `>= 1,000 px`), not molecular inoculation (`t_inf`); `958/1,628` origins contain sub-threshold/margin `mask == 85` pixels (`Cohort D`).
2. **Quantum vs classical parity:** Across multi-seed (`42, 1337, 2026`) Track A wheat benchmarks, `4q` VQC attention (`E6`) achieves parity with `E5` (Holm-corrected `p = 1.000`; TOST inconclusive at `±0.03`). No quantum advantage is claimed.
3. **Simulator-only quantum execution:** All VQC circuits execute on noise-free PennyLane `default.qubit` CPU statevector simulation, not physical QPU hardware.
4. **Meteorological granularity:** `KLO` covariates are regional MeteoSwiss station observations (`11.49 km` from Eschikon), not plot-level IoT sensors.
5. **External & cross-year limits:** `Zenodo 22769969` is a related-task UAV stripe rust benchmark (`B`), not direct ETH wheat external validation; `2023 -> 2024` RGB-only models suffer acquisition/composition drift (`Cohort C` clean-leaf generalization remains weak without weather anchoring).

---

## 5. Reproducibility Manifest & Separate Execution Commands (Stage 8)

- **Environment (`docs/phase7/reproducibility_manifest.json`):** Python `3.13.14` | `Windows-11-10.0.26200-SP0` | `20` CPU cores (no CUDA) | `torch 2.15.0+cpu` | `pennylane 0.45.1` (`default.qubit`, `backprop`) | `scikit-learn 1.9.1` | `lightgbm 4.7.0`.
- **Verified Checksums:** `samples.csv` (`69bead687bd54fad...`), `phase4_base.yaml` (`abf1fc9cae9415d9...`), `E6_H3_s42.pt` (`ff6b9a9e553baa2d...`).

```powershell
# 1. Data validation (1,628 samples & 3,256 causal weather CSVs)
.venv\Scripts\python.exe -m src.pipeline --stage validate

# 2. Track A inference (raw RGB + weather -> H3/H5/H7 forecast)
.venv\Scripts\python.exe -m src.inference.predict --bundle runs/phase4/bundles/primary_plot_grouped_H3_E6_quantum_attn_4q_s42.bundle.json --sample-ids ESWW0070105_7__20230530_131045

# 3. Track B inference (isolated AgriDataValue / Lecce via unified smoke or Python API)
.venv\Scripts\python.exe -m src.pipeline --stage smoke

# 4. Classical model execution (Track A tabular)
.venv\Scripts\python.exe -m src.training.run_tabular_baselines

# 5. Deep-learning & 6. Quantum & 7. Multimodal forecasting execution
.venv\Scripts\python.exe -m src.training.run_deep_and_quantum

# 8. Evaluation (Phase 5 strict cohorts, robustness, QML ablations, interpretability)
.venv\Scripts\python.exe -m src.phase5.run_strict_cohort_eval

# 9. Full automated tests
.venv\Scripts\python.exe -m pytest tests -v
```

---

## 6. Final Stage Classification (Stage 9)

| Requirement / Subsystem | Classification | Evidence |
|---|---|---|
| Stage 1: Architecture & Dependency Audit | **A. Verified complete** | All 15 stages mapped & connected; 0 disconnected components |
| Stage 2: Track A Raw-Input-to-Prediction | **A. Verified complete** | `126` raw predictions across `15` model families x `H3/H5/H7` |
| Stage 3: Track B Independent Pipeline | **A. Verified complete** | `14` raw CSV predictions across AgriDataValue + Lecce; isolated |
| Stage 4: Complete Model Coverage | **A. Verified complete** | `875 / 875` bundles loaded & validated; full coverage matrix saved |
| Stage 5: Multimodal Tensor-Shape Audit | **A. Verified complete** | All 7 architectures shape-checked; double-scaling fixed |
| Stage 6: Forecasting Correctness & Causality | **A. Verified complete** | `0` censoring errors, `0` future leaks across `H3/H5/H7` |
| Stage 7: Scientific Acceptance & Limitations | **A. Verified complete** | All 5 scientific limitations & negative/parity findings preserved |
| Stage 8: Reproducibility & Environment | **A. Verified complete** | Manifest, SHA-256 checksums & 9 separate commands documented |
| Stage 9: Automated Tests & Acceptance | **A. Verified complete** | `pytest tests -v`: **32 / 32 passed** in `57.71s` (`0` failed, `0` skipped) |
