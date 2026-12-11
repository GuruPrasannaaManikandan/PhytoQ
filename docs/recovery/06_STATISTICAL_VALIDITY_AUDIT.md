# 06 — Statistical Validity Audit (Stage 8, Part 8) and R1 Results

Date: 2026-12-11.

## A. Historical statistics: verification

| Reported issue | Verification | Status |
|---|---|---|
| P-values stored in wrong columns (brier / val_pr_auc reused) | Fixed in commit `0b6754d` for the Zenodo, Track B and strict-cohort runners. Historical CSVs produced **before** that fix are unchanged, so in those files any "p-value" read from a brier or val_pr_auc column is invalid. | VERIFIED (code fixed; historical files still affected) |
| Inconsistent bootstrap replicate counts | B = 400 (`phase5/run_strict_cohort_eval.py:277`), 600 (`phase5/run_external_zenodo_wheat.py:214`, `run_quantum_critical_ablations.py:145`), 800 (`run_deep_and_quantum.py:464`, `run_tabular_baselines.py:252`, `run_track_b_iot.py:229`, `run_year_gen_multiseed.py:130`), 1000 (phase6 scripts). Replicates whose resample contains only one class are silently dropped, so the effective B is lower than stated. | VERIFIED |
| Unclustered tests where data are dependent | `clusters=None` in Zenodo (L214–215) and Track B (`run_track_b_iot.py:229`): **sample-level** bootstrap on autocorrelated daily or within-plot data. CIs are too narrow and p-values too small. Applies to the "+0.010 Zenodo" and "+0.14–0.18 AgriDataValue 1-day" results. | VERIFIED. Those p-values are not trustworthy. |
| Seed variation ignored | Paired tests and TOST use the **mean prediction across 3 seeds** (`p6_part_bf_reproduction_and_stats.py:397–402`), then bootstrap over plots only. Uncertainty from initialisation is excluded, so conclusions apply to a 3-seed ensemble, not to "the model". | VERIFIED |
| TOST scope | TOST = 90% plot-cluster bootstrap CI inside ±0.03 or ±0.05 (`p6_part_bf...:400–420`). Done for 2 pairs (4q vs 4d, 6q vs 6d) at the horizons run. No evidence that the margin was fixed before the results were seen. | VERIFIED. Equivalence may be stated only as "3-seed-ensemble PR-AUC difference within ±0.05 on the plot-split test set at horizon X". |
| Holm correction | Applied to 12 Phase 5 QML comparisons in phase6 (L429–437). Not applied in the original Phase 4/5 outputs. | VERIFIED (partial) |
| Bootstrap p-value method | `2·min(P(d≤0), P(d≥0))` over the bootstrap distribution of Δ. This is a percentile-inversion p-value: acceptable as an approximation, but resolution is limited to 2/B. | NOTE |

### Test specification template (used for all new R1 tests)

- **H0:** ΔPR-AUC(A − B) = 0 on the test population. **H1:** ≠ 0 (two-sided).
- **Statistical unit:** test images. **Resampling unit:** plot (paired: the same resampled plots for A and B).
- **B = 2000**, seed 20261211. 95% percentile CI.
- **Multiplicity:** Holm across the 12 comparisons (4 pairs × 3 horizons) within each label threshold.
- **Assumptions:** plots are exchangeable; the test set is representative. **Limitations:** a single fixed split with about 15 test plots; leaves nested within plots are not modelled separately; a non-significant result is not equivalence.

## B. R1 results

All numbers come from `runs/recovery_v1/` (new files, prefix `recovery_v1_`). Script: `scripts/recovery/run_r1.py`. Module: `src/recovery/r1.py`. Environment: `recovery_v1_environment.json`. Models are logistic regression with fixed C = 1 (no tuning) and no image pixels, weather or deep models (those inputs are absent locally).

### B1. Label rebuild (R1.1)
Labels rebuilt independently from `eth_739194_leaf_observations_normalized.csv` **match the stored H3/H5/H7 labels exactly: 0 mismatches out of 1,628 at each horizon.** The label code does what doc 01 describes.

Threshold sensitivity (same 1,628 samples):

| Threshold | H3 pos/neg/cens | H5 | H7 | Note |
|---|---|---|---|---|
| n_lesion ≥ 1 (current) | 596/1018/14 | 998/609/21 | 1224/378/26 | |
| n_lesion ≥ 2 | 355/1251/22 | 763/829/36 | 1054/521/53 | |
| first pycnidia | 876/748/4 | 1161/458/9 | 1352/264/12 | **417 samples already have pycnidia while n_lesion = 0.** The segmentation reports pycnidia without a lesion, so it is internally inconsistent. These samples are excluded from pycnidia-threshold analyses. |

### B2. Confound baselines (R1.2/R1.3), PR-AUC

Plot split (the historical test set, n = 238 at H3):

| Model | H3 | H5 | H7 |
|---|---|---|---|
| B0 base rate | 0.374 | 0.619 | 0.782 |
| B1 date only (doy, hour, year) | 0.461 | 0.710 | 0.850 |
| D1 treatment + genotype only | 0.424 | 0.678 | 0.849 |
| B2 date + treatment + genotype | 0.532 [0.456, 0.772] | 0.752 | 0.869 |
| B3 = B2 + obs_index | 0.573 | 0.729 | 0.855 |
| B2F = B2 + leaf_foreground_pct | 0.520 | 0.735 | 0.862 |

Repeated plot-grouped CV (5×5, mean of 25 folds): B2 = **0.596 / 0.809 / 0.894** (H3/H5/H7). Leave-one-year-out: B2 tested on 2023 = 0.462 / 0.698 / 0.847, and on 2024 = 0.653 / 0.874 / 0.935.

Paired plot-cluster bootstrap, lesion ≥ 1, Holm-adjusted across 12 tests:
- **Date only vs base rate:** +0.087 (H3), +0.092 (H5). Holm p < 0.001. +0.068 at H7 (Holm p = 0.08). **Timing alone carries substantial signal.**
- Design (treatment + genotype) on top of date: +0.072 / +0.041 / +0.019. Not significant after Holm.
- obs_index on top of B2: +0.041 (H3, n.s.) and −0.023 (H5). **No consistent leak**, but it is not needed and should be dropped from the "safe" inputs.
- leaf_foreground_pct: no gain.

### B3. Comparison with historical image models (same test set; not paired, different pipelines)

| H3 PR-AUC | Value |
|---|---|
| Historical E3 "metadata" logreg (tuned C; includes obs_index, hour, foreground) | 0.649 |
| Historical handcrafted RGB logreg | 0.640 |
| Historical E6 quantum (3-seed mean) | 0.603 |
| Historical E5 classical (3-seed mean) | 0.588 |
| **New B2 date + design (untuned)** | 0.532 |

Interpretation: on this single split, the historical RGB model is about 0.1 above the untuned date+design baseline at H3. The historical "metadata" model reaches about the same level **without any image**. Whether the image adds information beyond date and design can **only** be answered by the paired R2.1 test (M2 vs B2), which needs the RGB feature cache. **This is the paper's central open question.**

### B4. Discrete-time hazard (R1.4), test plots, 241 intervals, 40 events

| Model | ROC-AUC | Brier | Log-loss |
|---|---|---|---|
| gap length only | 0.608 | 0.138 | 0.449 |
| + date | 0.631 | 0.185 | 0.544 |
| + date + design | 0.726 | 0.142 | 0.437 |

The date term worsens calibration on held-out plots (year/date extrapolation). Event counts are small (40), so this is exploratory.

### B5. Caveats specific to these results
- The percentile cluster bootstrap for PR-AUC is **asymmetric and upward-skewed** (e.g. 0.532 [0.456, 0.772]): average precision gets inflated when resampled plots are duplicated. Prefer the paired-Δ CIs and the repeated-CV spread over single-model CIs.
- With only about 15 test plots, all plot-split results are fragile. LOYO shows large differences between years (2024 is much easier).
- "p = 0.000" means p < 1/2000.

### B6. Implications
1. The labels are correct as implemented.
2. **Date alone gets a large part of the way to the reported image and deep-model performance.** Any paper claim about image value must be stated as gain over B2 under plot-grouped CV and LOYO.
3. The conclusions about baseline structure hold for all three thresholds (≥1, ≥2, pycnidia). The ranking is stable.

## C. R2 results: do images or weather add information beyond date + design?

Data restored from public sources on 2026-12-11. There are 1,628 aligned RGB images plus masks from ETH 739194, ETH weather, and MeteoSwiss KLO hourly weather. The manifest with SHA-256 checksums is `data/raw/recovery_v1_download_manifest*.json`.
**Reproduction check:** re-running the historical `preprocess_images.py` and `align_weather.py` regenerated `samples_images.csv` and `samples_weather.csv` identical to the committed versions (differences ≤ 3e-21 from float formatting). The committed files were then restored. The historical numbers are reproduced exactly: handcrafted-RGB logreg H3 = 0.640, metadata logreg = 0.649 / 0.825 / 0.922.

Models: validation-tuned logistic regression (historical `fit_tabular_model`). Script: `scripts/recovery/run_r2_tabular.py`.
Feature sets:
- B1 = date (doy, hour, year).
- B2 = B1 + treatment + genotype.
- R = handcrafted RGB (t0 + delta from the previous frame).
- W = 14-day weather summary.
- M2 = B2 + R, M3 = B2 + W, M4 = B2 + R + W.

### C1. Repeated plot-grouped CV (5×5 = 25 folds), mean PR-AUC

| | H3 | H5 | H7 |
|---|---|---|---|
| B2 date + design | 0.588 | 0.802 | 0.886 |
| M2 B2 + RGB | 0.620 | 0.820 | 0.897 |
| M3 B2 + weather | 0.616 | 0.824 | 0.890 |
| M4 B2 + RGB + weather | **0.641** | **0.835** | 0.899 |

Fold-paired Δ(M2 − B2): **+0.032 ± 0.041 (H3), +0.019 ± 0.027 (H5), +0.011 ± 0.024 (H7)**. M2 is better in 76% / 80% / 64% of folds. Folds share training plots, so the SD understates the true uncertainty.

### C2. Fixed plot split and leave-one-year-out (paired plot-cluster bootstrap, B = 2000, Holm across 15 tests per protocol)

- **RGB over date + design (M2 − B2):** plot split +0.069 / +0.077 / +0.028; test-on-2023 +0.030 / +0.006 / +0.008; test-on-2024 +0.045 / −0.001 / +0.026. The direction is positive in 8 of 9 cases. **No case is significant after Holm** (smallest Holm p = 0.072).
- **Weather does not transfer across years.** Trained on 2023 and tested on 2024, adding weather *reduces* PR-AUC by 0.28 (H3) and 0.26 (H7) (Holm p < 0.001). Weather-only falls below date-only by 0.31 to 0.35. With only two seasons, weather features act as season identifiers, which makes them a confound, not transferable biology.

### C3. Interpretation (honest)

1. The leaf image carries a **small, directionally consistent** signal beyond date and design: roughly +0.01 to +0.03 PR-AUC in grouped CV. **It is not statistically established** in any single held-out test after multiplicity correction.
2. **Weather helps within a season mix but fails across years.** The multimodal "weather + image" story is not supported for temporal generalisation.
3. The earlier apparent superiority of the RGB model over date + design (0.640 vs 0.532) was partly due to an untuned baseline. Against a tuned B2 (0.560 on the plot split), the gap is +0.069 and not significant.

## D. R2.3 deep/quantum results (recovery_v1, run 2026-12-11/12)

Script: `scripts/recovery/run_r2_deep.py`. Outputs: `runs/recovery_v1/recovery_v1_r2_deep_seed_results.csv` (225 runs) and `recovery_v1_r2_deep_comparisons.csv`.
Simulator only (PennyLane default.qubit). Frozen ResNet-18.
- Primary protocol: plot-grouped split, 10 seeds.
- Year-generalisation protocol: 5 seeds.
- Comparisons: seed-wise deltas, plus a paired plot-cluster bootstrap on the seed-ensemble predictions (B=2000), Holm-corrected within each protocol.

Mean test PR-AUC across seeds (SD in brackets):

| Protocol | H | E5 classical | E5 uniform attn | E6 quantum | E6 uniform attn | noVQC |
|---|---|---|---|---|---|---|
| plot-grouped | 3 | 0.582 (.044) | 0.581 | 0.579 (.042) | 0.576 | 0.596 (.043) |
| plot-grouped | 5 | 0.823 (.034) | 0.818 | 0.802 (.022) | 0.815 | 0.828 (.021) |
| plot-grouped | 7 | 0.901 (.028) | 0.885 | 0.875 (.033) | 0.877 | 0.897 (.025) |
| year-gen | 3 | 0.673 | 0.674 | 0.661 | 0.663 | 0.681 |
| year-gen | 5 | 0.865 | 0.861 | 0.842 | 0.852 | 0.868 |
| year-gen | 7 | 0.879 | 0.894 | 0.830 | 0.856 | 0.879 |

Findings:
1. **E6 (quantum) never beats E5 (classical).**
   - Plot-grouped split: ensemble ΔPR is −0.014 / −0.022 / −0.013, and no comparison is Holm-significant.
   - Year generalisation: E6 is significantly *worse* at H5 (Δ −0.018, Holm p=0.020) and at H7 (Δ −0.043, Holm p<0.001).
2. **Removing the VQC entirely (noVQC) is as good as or better than E6 everywhere.**
   - Significantly better at year-gen H5 (Holm p=0.011) and H7 (Holm p<0.001).
   - The historical E6 > E5 at H3 (3 seeds: 0.603 vs 0.588) does not replicate with 10 seeds (0.579 vs 0.582).
3. **Uniform attention ≈ learned attention** on the plot-grouped split (no Holm-significant difference). The attention mechanism contributes nothing measurable there.
4. **Deep models do not beat the tabular baselines.**
   - Plot-grouped H3: deep models ~0.58–0.60, vs metadata logreg 0.649 (historical split) and the tuned date+design grouped-CV baseline ~0.59.
5. Negative results are retained as-is.
