# 05 — Improved Experimental Design (Stage 6, Path B)

Task (from 02b): forecast the first automated-segmentation lesion detection on a leaf within (t0, t0+k], k ∈ {3, 5, 7}. All outputs go to a **new** directory, `runs/recovery_v1/`. Historical runs are not modified.

## 1. Most important design change: confront the confounding

Stage 5 found that a **metadata-only model (day-of-year, obs index, treatment, genotype) beats every image and deep model**. The paper's key question therefore has to be:

> *Does the leaf image add predictive information beyond when the image was taken and the plot's treatment and genotype?*

Required controls:

| ID | Model | Purpose |
|---|---|---|
| B0 | Base rate | Floor |
| B1 | **Date-only**: day-of-year + year (logreg / spline) | Seasonal-timing confound |
| B2 | Date + trt + genotype | Design-level confound |
| B3 | B2 + `obs_index_in_seq` | Measures the leak through enrolment position. **Report separately. Exclude from the "safe" set.** |
| B4 | Weather-only (site aggregates) | Weather is the same across plots per day, so B4 can only add over B1 through the 2023/2024 difference. Compare against B1 explicitly. |
| M1 | Handcrafted RGB only | Image signal |
| M2 | B2 + handcrafted RGB | **Primary test: Δ(M2 − B2)** |
| M3 | Frozen ResNet-18 embedding + logreg / small MLP | State "frozen" explicitly |
| M4 | E5 classical attention fusion | Deep fusion |
| M5 | E6 quantum attention fusion + Q-ablations from 04 §4 | Secondary |

## 2. Data and validation

- **Primary split:** plot-grouped (existing split, kept for continuity), plus **repeated grouped CV**: 5-fold GroupKFold by plot × 5 repeats, stratified by year.
- **Temporal generalisation:** leave-one-year-out (train 2023 → test 2024 and the reverse). This is the only test where date and weather do not leak across splits.
- **Within-season forward split** (sensitivity): train on t0 before a date cutoff, test after it.
- **Unit of resampling:** plot (72 plots). Leaf-level effects are nested inside it.
- **Exclusions:** unchanged (doc 01). Additionally report results with the 4 never-lesion leaves removed.
- **Censoring:** keep the current NaN rule. Add a **discrete-time survival model** (logistic hazard per day, with intervals given by observation gaps) as the primary timing analysis. The horizon labels then become derived views.
- **Threshold sensitivity:** (a) n_lesion ≥ 1 (current), (b) n_lesion ≥ 2, (c) first image with pycnidia > 0 (more STB-specific). Labels can be rebuilt from the processed observation table `eth_739194_leaf_observations_normalized.csv`; raw data are not needed.
- **Imbalance:** report the base rate with every metric. No resampling for the headline results.

## 3. Evaluation

- Primary metric: **PR-AUC lift over base rate**, plus ROC-AUC. Calibration: Brier score and reliability curve (10 bins), and ECE as secondary.
- Thresholded metrics (precision, recall, F1, confusion matrix) only at a threshold **chosen on validation** (max F1). State it.
- CIs: plot-cluster bootstrap, **B = 2000**, percentile intervals. A single B value everywhere.
- Paired comparisons: plot-cluster paired bootstrap on ΔPR-AUC. Holm correction within each family (per horizon × comparison set).
- Seeds: ≥10 for any stochastic model. Report mean, SD, and seed-pooled bootstrap (resampling plots and seeds).
- Equivalence: TOST at a margin pre-registered in this document (**±0.05 PR-AUC**), stated only for the evaluated split, horizon and seeds.

## 4. Ablations

RGB vs weather vs metadata (above); history length (1 vs 4 frames); weather window (7 vs 14 days); classical vs quantum attention; frozen-attention; v2 circuit (dead RZ removed); qubits 4 vs 6 and layers 1–3 (existing configurations, more seeds); residual on vs off.

## 5. Reproducibility

Each run writes `config.json` (seed, git SHA, package versions from `pip freeze`, CPU info) and `predictions.csv` with per-sample probabilities, so every metric can be recomputed. New result files carry the prefix `recovery_v1_`.

## 6. Compute estimate (CPU)

- Tabular and logistic models: minutes.
- E5: about 5–20 s per run.
- E6: about 25–45 s per run (observed in `qml_ablations.csv`).

10 seeds × 3 horizons × ~6 deep configurations × 25 CV folds ≈ 4,500 runs, which is about **1.5–2 days of CPU** for the deep part. Feasible, but it should be cut to the plot split plus LOYO for the deep models and full CV for the cheap ones.

**Blocker:** deep/image models need `data/raw` images or cached ResNet embeddings. Check `src/data/resnet_cache.py` outputs before Stage 8.
