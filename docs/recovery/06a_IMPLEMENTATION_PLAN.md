# 06a — Implementation Plan (Stage 7)

Date: 2026-12-11. This is a plan only. Nothing below has been run yet.

## 1. What can actually run in this checkout (verified)

| Input | Present? | Evidence |
|---|---|---|
| Sample table, labels, splits (`data/processed/metadata/samples.csv`, `phase4_sample_manifest.csv`) | **Yes** | 1,628 rows. Includes day_of_year, hour, obs index, trt, genotype, leaf_foreground_pct, mask pixel counts |
| Per-leaf observation table (`eth_739194_leaf_observations_normalized.csv`) | **Yes** | All 1,029 leaves, every timestamp, n_lesion / n_pycn |
| RGB images (`data/processed/rgb/images/`) | **No** | Path in samples.csv does not exist |
| Weather windows (`data/processed/weather/...`) | **No** | Same |
| Feature caches (`phase4/results/feature_cache/*.npz`), ResNet embeddings, checkpoints | **No** | No .npz/.npy/.parquet anywhere in the repo |
| Raw ETH data (`data/raw/`) | **No** | — |

**Consequence:** any experiment needing image pixels, weather, or deep and quantum training is **blocked** until the data are restored (from the original download machine, or by re-running `scripts/download_datasets.py`; size and source to be confirmed with the user before downloading).

## 2. Work package R1 — runnable now (Stage 8a)

Every item gets a new module under `src/recovery/`, a new script `scripts/recovery/run_r1.py`, outputs in `runs/recovery_v1/`, and tests in `tests/recovery/`.

| ID | Change | Why | Files |
|---|---|---|---|
| R1.1 | **Label rebuild and threshold sensitivity**: recompute H3/H5/H7 from the observation table at thresholds n_lesion ≥ 1 (must reproduce the current labels exactly), ≥ 2, and first pycnidia > 0 | Checks the label pipeline independently. Robustness to segmentation noise. | `src/recovery/labels.py` (reuses `assign_horizon_label` logic, no edit to the original) |
| R1.2 | **Confound baselines** B0–B3 (base rate, date-only, date+trt+genotype, +obs_index), logistic regression, on (a) the existing plot split, (b) 5×5 repeated GroupKFold by plot, (c) leave-one-year-out | Quantifies how much of the "signal" is timing or design | `src/recovery/confound_baselines.py` |
| R1.3 | **Mask-free "leaf_foreground_pct" only** and B2 + foreground | This is the only image-derived feature available without pixels. Flagged as weak. | same |
| R1.4 | **Discrete-time hazard model** (date + trt + genotype) with censoring | Primary timing analysis without labels collapsed to horizons | `src/recovery/survival.py` |
| R1.5 | **Statistics module**: plot-cluster bootstrap (B = 2000), paired ΔPR-AUC, Holm correction, one fixed RNG seed | A single correct implementation for all new numbers. Cross-checked against `src/evaluation/metrics.py::cluster_bootstrap_ci` on the same inputs. | `src/recovery/stats.py` |
| R1.6 | **Historical statistical audit** (Part 8): re-read stored p-values and CIs, check bootstrap B, column placement and resampling unit | Required for doc 06 | read-only over `runs/`, `docs/` |
| R1.7 | **Function-preserving v2 circuit**: optional `final_rz=False` flag in `quantum_layers.py` (default keeps current behaviour) plus a test that outputs are identical to v1 for random inputs | Dead parameters removed responsibly. Historical behaviour unchanged by default. | `src/models/quantum_layers.py`, `tests/models/` |

Expected runtime: minutes on CPU. Environment and package versions are recorded into `runs/recovery_v1/environment.json`.

## 3. Work package R2 — blocked on data (Stage 8b)

| ID | Experiment |
|---|---|
| R2.1 | Handcrafted RGB vs B2: primary test Δ(M2 − B2), plot split + LOYO |
| R2.2 | Weather-only vs date-only |
| R2.3 | E5 / E6 / frozen-attention / no-VQC / v2 circuit, ≥ 10 seeds, plot split + LOYO |
| R2.4 | History-length and window ablations |

Estimated at 1–2 CPU-days for the deep part. A shell script and config will be prepared so they run unattended once data exist.

## 4. Not planned (and why)

- No changes to historical CSVs, manuscripts, or the existing split (continuity).
- No hyperparameter search beyond the small grids already in `run_tabular_baselines.py`.
- No new datasets: Stage 2 found none suitable and accessible.
- No commits until you ask.

## 5. Decision needed from the project owner

1. Approve R1 (runnable now).
2. For R2: can you restore `data/processed/rgb`, `data/processed/weather` and `phase4/results/feature_cache` (or `data/raw`) from wherever Phase 4–16 was run? Otherwise, should I re-download ETH 739194 (I will report size and source before downloading)?
