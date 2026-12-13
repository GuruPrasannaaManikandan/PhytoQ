# 02 — Data and Label Remediation (recovery_v2, Part 3)

**Code:**
- `src/recovery_v2/cohort.py`
- `scripts/recovery_v2/run_stage3_labels.py`
- `scripts/recovery_v2/cohort_survival_structure.py`

**Tests:** `tests/recovery_v2/test_cohort.py` (3 passed).

**Outputs:**
- Cohort samples: `runs/recovery_v2/recovery_v2_samples_full_cohort.csv`
- Reports in `runs/recovery_v2/data_quality/`:
  - `v1_label_consistency.json`
  - `label_distribution_by_cohort.csv`
  - `selection_bias_v1_vs_excluded.csv`
  - `distribution_by_{year,trt,genotype_name}.csv`
  - `missingness_and_consistency.json`
  - `leaf_event_table.csv`
  - `empirical_daily_hazard_by_doy.csv`

## 1. What was reconstructed, and from what

- **Source.** Labels were rebuilt from `eth_739194_leaf_observations_normalized.csv`. This is the repository's normalisation of the ETH 739194 per-image segmentation `.txt` outputs, covering 1,029 leaves and 11,768 observations.
- **Limitation.** This is a reconstruction from *processed segmentation outputs*, not from raw pixels. The ETH segmenter was not re-run, so the segmentation itself is not independently verified.
- **Consistency with v1.** The new builder (`build_samples`) reproduces all 1,628 v1 samples, with **0 label mismatches at H3, H5 and H7**.
- **Integrity checks on the observation table:**
  - 0 duplicated (leaf, timestamp) pairs.
  - 0 missing values in `n_lesion`, timestamp, plot, treatment or genotype.
  - Every leaf maps to exactly one plot, treatment and genotype (enforced by the groupby; no conflicts).
  - 2 leaves show a lesion that later disappears ("reversion"). They are kept, because the first event is what defines onset.

## 2. Label semantics (corrected)

| Label | Exact meaning |
|---|---|
| Event | First image with automated-segmentation `n_lesion > 0`, i.e. ≥1 region of the class "lesion or leaf damage". The class is not pathogen-specific. |
| Y(t0,k)=1 | The first lesion image falls in (t0, t0+k]. |
| Y(t0,k)=0 | The leaf is still segmenter-lesion-free at an image at or after t0+k, or its first lesion image is later than t0+k. **It does not mean healthy, uninfected or pathogen-free.** In this cohort 98.9% of such leaves later show a lesion. |
| NaN (censored) | No lesion is seen and follow-up ends before t0+k. This affects 15 / 22 / 27 samples at H3 / H5 / H7. |

Three further points about what the labels cannot show:
- Inoculation is a treatment, not evidence of infection. Non-inoculated leaves (0F0I) also reach 100% events.
- Future lesions are not used as evidence of infection at t0.
- No label is described as "pathogen-negative" anywhere in recovery_v2.

## 3. New remediation 1: interval-censored onset makes many labels ambiguous

The true onset lies somewhere in (L, R], from the last lesion-free image to the first lesion image. v1 dated it at R. A k-day label is *ambiguous* when L < t0+k < R, because the true onset could fall on either side of the horizon.

| Horizon | Full at-risk cohort: ambiguous share | v1 260 leaves | Extra 201 leaves |
|---|---|---|---|
| H3 | **18.4%** (372 / 2,023) | 16.3% | 27.1% |
| H5 | 11.9% | 9.8% | 20.5% |
| H7 | 7.9% | 5.8% | 16.7% |

**Consequences:**
- About one H3 label in six could flip under a different but equally valid placement of the onset.
- This puts a ceiling on achievable discrimination, and it argues against reading small PR-AUC differences as real.

**Remediation in the analysis plan:**
1. **Primary model.** An interval-aware discrete-time hazard likelihood: the event is assigned to the whole gap, not to its right end.
2. **Sensitivity analysis.** Every binary result is re-reported on the "certain" subset only (`interval_Hk ∈ {certain_pos, certain_neg}`).
3. **Reporting.** The ambiguity share is reported next to every metric.

## 4. New remediation 2: the selection bias of the historical 260-leaf cohort

`scripts/select_sequences.py`:
- requires ≥3 pre-lesion images and ≥14 days of weather history;
- ranks leaves by the number of pre-lesion images;
- hard-codes 10 leaves.

| | v1 260 leaves | Excluded 201 at-risk leaves |
|---|---|---|
| Mean lesion-free images per leaf | 6.26 | **1.97** |
| Median days from entry to onset | 7.80 | 7.00 |
| Share from 2024 | 48.8% | **79.1%** |
| H3 positive rate | 0.369 | 0.561 |

**What the table shows.** The excluded leaves are mainly *sparsely imaged* 2024 leaves and earlier-onset leaves. The v1 cohort is therefore not representative of the dataset:
- The year balance differs.
- The observation density differs: sparse imaging is exactly what widens the onset intervals.
- The base rates differ.

**Remediation.** The primary cohort is now **all 461 at-risk leaves**: 2,023 prediction origins in 81 plots. v1's 260-leaf cohort is kept as a sensitivity analysis, so the historical results remain comparable.
- The RGB images and masks for the 395 lesion-free observations of the 201 extra leaves were downloaded on 2026-12-12: **790 of 790 files, 0 failures, 0.69 GB**. SHA-256 checksums are in `data/raw/recovery_v2_download_manifest_extra_leaves.json`. The 2.6 GB estimate in doc 01 assumed every observation; only lesion-free observations are needed.
- 81 plots, not 95: 14 plots contribute no leaf that was lesion-free at entry.

## 5. Label-quality report (full at-risk cohort)

| | H3 | H5 | H7 |
|---|---|---|---|
| Samples / leaves / plots | 2,023 / 461 / 81 | same | same |
| Positive | 817 (40.7%) | 1,245 (62.2%) | 1,507 (75.5%) |
| Negative | 1,191 | 756 | 489 |
| Censored | 15 | 22 | 27 |

- **Follow-up and onset.**
  - Median time from entry to onset: 7.05 days (IQR 3.9–9.9).
  - Only 5 of the 461 leaves are right-censored at leaf level.
  - Onset window: day-of-year 146–177 in 2023 and 150–175 in 2024. Empirical daily hazard peaks at 0.36–0.64 (`empirical_daily_hazard_by_doy.csv`).
- **Year.**
  - 2023: 1,017 samples, 175 leaves, 31 plots; H3 positive rate 0.37, H7 0.80.
  - 2024: 1,006 samples, 286 leaves, 50 plots; H3 0.44, H7 0.71.
- **Treatment (samples / leaves / plots; H3 → H7 positive rate).**
  - 0F0I: 58 / 13 / 4; 0.29 → 0.74.
  - 0FI1: 1,704 / 376 / 48; 0.39 → 0.73.
  - F0I: 92 / 22 / 8; 0.42 → 0.79.
  - FI2: 169 / 50 / 21; 0.63 → 0.95.
  - **Caution:** the treatment groups are very unbalanced (84% of samples are 0FI1). The FI2 difference is not interpretable causally, because treatment is confounded with plot, date and year coverage.
- **Genotype.** 14 genotypes with 3–350 samples each, 1–10 plots per genotype. Several genotypes have ≤2 plots, so genotype effects cannot be estimated reliably. Genotype is used only as a design covariate.
- **Missingness.**
  - Median gap between images: 1.0 day. 90th percentile: 2.1 days. 99th percentile: 7.0 days.
  - 11.1% of gaps are longer than 2 days.
  - Gaps are not imputed.

## 6. Annotation reliability: what can and cannot be quantified

**What can be measured:**
- **Internal inconsistency.** 320 images have pycnidia > 0 while `n_lesion == 0`, and 2 leaves show lesion reversions.
- **Specificity proxy.** Only 34% of first-lesion images also contain pycnidia. At first detection, most "lesions" are not segmenter-confirmed Septoria signs.
- **Size at detection.** Median `n_lesion` = 1 and median PLACL = 0.17%. These are minimal detections that sit close to the segmenter's sensitivity limit, which plausibly feeds both false onsets and late onsets.

**What cannot be measured:**
- The repository contains no independent pixel-level or expert ground truth for these images. Segmenter precision and recall, and the false-positive and false-negative rates for lesions, **are therefore not estimated**, and no accuracy figure is reported for them.
- The ETH data paper (Anderegg & McDonald 2026, Sci. Data) may report segmentation validation. It could not be accessed (login wall), so it is **not verified** here and must be checked by the author.

**Sensitivity analyses carried into Parts 5–8:**
1. Event = `n_lesion ≥ 2`.
2. Event = first pycnidia (secondary "segmenter-detected Septoria sign" target).
3. The "certain-interval" subset.

## 7. Decisions recorded

- **Primary cohort:** full at-risk, 461 leaves. The v1 260 leaves are kept as a sensitivity cohort.
- **Primary label handling:** interval-aware hazard. The binary readout is kept, together with its ambiguity flag.
- **Not changed:** the event definition (`n_lesion > 0`). It reproduces exactly and is the dataset's own output; alternative thresholds are sensitivity analyses only.


> **Correction appended 2026-12-12 (Stage A audit, `STAGE_A_EVIDENCE_AND_REPRODUCIBILITY_AUDIT.md` §A0).** The 34% pycnidia share is the share at the first lesion image of all 1,024 leaves that ever show a lesion. Most of those leaves were already lesioned at their first image, so that image is not an onset. For the onset images of the 461-leaf at-risk cohort that is actually modelled (456 events), the share with `n_pycn > 0` is **76.3%**. The target remains *first segmenter-detected lesion or damage* (pycnidia are also segmenter outputs). Arguments that rely on '34% of onsets' must use 76.3%. The original text above is unchanged.
