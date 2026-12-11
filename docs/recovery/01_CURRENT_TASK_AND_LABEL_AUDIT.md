# 01 — Current Task and Label Audit (Stage 1)

Date: 2026-12-11 · Branch: `audit/investigation-and-fixes` (clean at start) · No commits made.

Evidence base: repository code, plus processed CSVs in `data/processed/metadata/`.
**The raw ETH files (`data/raw/...`, including `data_leaf.rds` and `experimental_design.csv`) are NOT in this checkout.** Every number below comes from the processed CSVs, which were themselves generated from raw. A full independent rebuild from raw was not possible here.

## 1. Pipeline, step by step

| Step | File / function | What it actually does |
|---|---|---|
| Load | `scripts/select_sequences.py::build_sequence_table` (L20–104) | Reads `processed/res/dataset_2023/data_leaf.rds` from ETH 739194. Gets plot treatment from `experimental_design.csv` (`genotype_name, trt, fungicide_treatment, inoculation_treatment, block`) and heading date from `heading_date.csv`. |
| Sample unit | `scripts/construct_samples.py` L99–166 | One sample = one **image of one leaf at one time point** (`t0`), from before that leaf's first detected lesion. `sample_id = leaf_UID__timestamp`. |
| Repeated measures | same | Yes. The same leaf contributes many samples (1,628 samples from 260 leaves and 72 plots). The median gap between images is 1.0 day (IQR 0.88–1.15, max 9.9). |
| "Lesion threshold" | `select_sequences.py` L44–45 | `first_lesion_ts` = the first image where **`n_lesion > 0`**. There is no area or severity threshold. The threshold is "the segmentation pipeline counts ≥1 lesion". |
| Lesion source | ETH `data_leaf.rds` (`n_lesion`, `placl`, `n_pycn`, `n_rust`) | These are outputs of **ETH's automated segmentation** (leaf-toolkit). They are not manual pathologist scores. Mask class 85 is `LESION_OR_LEAF_DAMAGE` (`src/data/config.py` L22–30), so lesions are **not pathogen-specific**. Only 34% of first-lesion images also show pycnidia (the Septoria signature). |
| Pre-existing lesions | `select_sequences.py` L112–114; `construct_samples.py` L113–122 | Leaves that start with a lesion are excluded (568 of 1,029 leaves). Images at or after the first lesion are excluded. |
| Labels | `scripts/generate_labels.py::assign_horizon_label` L19–29 | **Positive** = first lesion falls in (t0, t0+k] (this is "any time within the horizon", not "at exactly day k"). **Negative** = first lesion comes after t0+k, or no lesion while follow-up lasted ≥k days. **Censored (NaN)** = no lesion and follow-up was shorter than k. |
| Missing future images | same | These are handled through censoring only. Because images are about daily, "lesion first seen at t1" means it appeared somewhere in (t_prev, t1]. This **interval censoring is ignored**, which makes the label noisy at the boundary (roughly ±1 day). |
| Weather | `scripts/align_weather.py`; `construct_samples.py` L137 | Camera time is treated as CET, so UTC = t0 − 1 h. 7/14-day lookback from ETH and MeteoSwiss KLO stations. Every plot shares **one site-level weather record**. |
| Selection | `select_sequences.py::select_sequences` L107–181 | 260 leaves selected from an eligible pool of 321. The selection is not random: it uses hard-coded `already_local` leaves, ≥2 per plot, and priority for ≥5 pre-lesion images. |
| Splits | `scripts/create_splits.py::assign_grouped_splits` | Train, validation and test are split by plot, balanced on label rate and year. **All splits cover the same calendar dates in both years.** No test is held out by time or by year (a year split is listed only as "secondary"). |

## 2. Class structure

| | H3 | H5 | H7 |
|---|---|---|---|
| Positive | 596 | 998 | 1,224 |
| Negative | 1,018 | 609 | 378 |
| Censored | 14 | 21 | 26 |

**256 of 260 selected leaves (98.5%) eventually develop a lesion.** Across all 1,029 ETH leaves, the figure is 99.6%.
Almost every "negative" is therefore a leaf whose first lesion comes later than k days. It is not a leaf that stays healthy.
The task is in effect a **thresholded time-to-first-detected-lesion problem**, not a "will it ever get disease" problem.

## 3. Infection-related metadata in the dataset (verified from processed CSVs)

The plot-level columns `fungicide_treatment` and `inoculation_treatment` exist (`trt` ∈ {0F0I, 0FI1, F0I, FI2}).

| trt | inoculation | selected leaves | leaves that ever get a lesion (all 1,029) |
|---|---|---|---|
| 0FI1 | Inoculation1 | 215 | 99.1% |
| FI2 | Inoculation | 26 | 100% |
| F0I | No_Inoculation (+fungicide) | 12 | 100% |
| 0F0I | No_Inoculation | 7 | 100% |

- **Every non-inoculated leaf still develops detected lesions.** This is consistent with natural infection pressure in the field, or with non-pathogen damage counted in class 85. "Not inoculated" therefore does **not** mean "uninfected", and inoculation does not separate the outcomes.
- The data contain no infection date per leaf, no molecular, PCR or qPCR result, no microscopy, and no confirmed-negative leaves.
- "Healthy / zero-lesion" in this pipeline means category **A, visually symptom-free according to an automated segmenter**. It does not mean B (experimentally uninfected) or C (molecularly negative).

## 4. Problems found

1. **Date confounding.** Weather is identical for all leaves on the same day, and train and test share the same dates. A weather model can learn "late in the season → lesion soon" and still score well on a plot split. The safe-metadata list also includes `day_of_year` and **`obs_index_in_seq`** (`config.py` L36–41). The position in the sequence correlates with time remaining before a lesion, because sequences start at enrolment. This is a soft leakage risk that should get an ablation.
2. **The threshold is minimal (≥1 segmented lesion of any cause).** It is sensitive to segmentation false positives. Two leaves even "lose" their lesion later.
3. **Negatives are hardly ever true non-progressors** (4 leaves). Horizon labels mostly encode timing.
4. **Interval censoring is ignored.** With about daily imaging, horizon labels carry about ±1 day of uncertainty. H3 is the most affected.
5. **Selection is non-random**, and the hard-coded `already_local` list is documented only in code.
6. **Within-leaf correlation.** About 6 samples per leaf. Any resampling must be by leaf or plot, not by sample (this is checked in Stage 8).

## 5. What could not be verified

- Rebuilding the labels from raw `.rds` (raw files absent). The processed CSVs are internally consistent with the code.
- Exact inoculum, pathogen and inoculation dates: the Scientific Data paper (DOI 10.1038/s41597-026-06567-y) redirected to a login page and was not read.
- What separates "Inoculation1" from "Inoculation".

## 6. Conclusion

The current task is correctly called **forecasting the first automated-segmentation-detected visible lesion within k days**. Even that wording over-states pathogen specificity. It is **not** infection detection. No field in the pipeline can support an infection label.
