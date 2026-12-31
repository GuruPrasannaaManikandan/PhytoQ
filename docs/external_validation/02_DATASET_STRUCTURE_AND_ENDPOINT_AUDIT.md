# 02 — Dataset structure and endpoint audit (Phase B)

Because Phase A found the candidate to be the PhytoQ cohort itself, no new download was made (the full release is about
378 GiB according to inventory DS-01). Counts, intervals and dates are computed from the tracked normalised tables
(`data/processed/metadata/eth_739194_*`, `metadata_audit_summary.json`) and
`runs/recovery_v2/data_quality/cohort_survival_summary.json`. Rows marked [A] come from the article full text and rows
marked [I] from the repository's inventory (DS-01).

## Structure
| Property | Value |
|---|---|
| Leaves (tracked sequences) | 1,029 (2023: 385, 2024: 644); release reports 1,032 sequences [A] |
| Observations (images in the per-image table) | 11,768; release reports 12,520 images [A] |
| Observations per leaf | median 11 (10th–90th percentile 7–16; range 1–18) |
| Sequence duration | median 14.0 days (max 19.9) |
| Interval between images | median 1.0 day; 90th percentile 2.1; 18.1% of gaps > 1.5 days |
| Imaging dates | 29 (2023), 26 (2024); leaves of a season share dates |
| Plots / site / seasons | 95 plots (37 in 2023, 58 in 2024); one site, Lindau-Eschikon [A]; two seasons |
| Genotypes / treatments | 15 cultivars; 0FI1 584, FI2 258, F0I 119, 0F0I 68 leaves (fungicide × inoculation) |
| Images | JPEG, ~0.03 mm/pixel, geometrically aligned; masks from segmentation models, lesion instance masks [A]; 8192 × 5464 pixels, PNG masks [I] |
| Diseases | *Z. tritici* (Septoria tritici blotch), *P. triticina* (brown rust), *P. striiformis* f.sp. *tritici* (yellow rust) [A] |
| Weather / phenology | hourly on-site temperature and relative humidity [A]; plot heading dates (19 of 336 missing) |

## Endpoint
PhytoQ's endpoint is the first automated-detector lesion-threshold crossing (first image with `n_lesion` > 0 after entry
lesion-free), interval-censored between consecutive images. It is defined on exactly this release's segmentation output, so
the candidate supports the identical endpoint, trivially, because it is the same data:
* at risk (lesion-free at entry): 461 leaves; events 456; right-censored 5;
* lesion at entry (not at risk, cannot inform onset): 568 leaves;
* median onset 7.05 days after entry; median event-interval width 1.02 days (90th percentile 6.94).

No alternative endpoint was defined. A different endpoint on the same leaves would still not be external data.

## What could, in principle, be held out?
* The 568 leaves with lesions at entry: no onset is observable, so these leaves cannot test the onset model.
* The 3 sequences and 752 images missing from the per-image table: part of the same release (same record, site and
  seasons); not inspected individually; too few to evaluate anything; not independent.
* Season 2023 versus 2024: already used as the cross-season stress test, which the manuscript (Methods) calls "a stress
  test across two environments rather than external validation", and in the season analysis (Stage G). Same site,
  programme and pipeline: an internal stress test, not independent external validation.
