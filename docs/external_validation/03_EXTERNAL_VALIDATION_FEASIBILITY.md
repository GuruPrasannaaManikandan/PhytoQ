# 03 — External-validation feasibility decision (Phase C)

**Decision: D. External validation scientifically unsuitable** (with this candidate). Implementation stops here, as the
prompt requires; downstream documents 04–09 record "not applicable" with reasons instead of results.

| # | Question | Answer |
|---|---|---|
| 1 | Is the cohort sufficiently independent? | **No.** Same data record (doi 10.3929/ethz-b-000739194), images, leaves, plots, site, seasons and annotations (doc 01). |
| 2 | Can leaves be tracked longitudinally? | Yes (1,029 tracked sequences), but these are PhytoQ's own leaves. |
| 3 | Can the event be defined consistently? | Yes, identically, because it is the same segmentation output. |
| 4 | Event times? | Yes (interval-censored), already used. |
| 5 | Right censoring? | Yes (5 right-censored at-risk leaves), already used. |
| 6 | Enough leaves and events? | 461 at risk, 456 events: the PhytoQ analysis set itself. |
| 7 | Observation frequency? | Near-daily (median gap 1.0 day). |
| 8 | Covariates? | Yes, the same colour features and design variables. |
| 9 | Can preprocessing be reproduced? | Yes; it is the existing pipeline. |
| 10 | Can trained models accept the features? | Yes, but evaluating the trained models would only re-score the training cohort. |

Questions 2–10 are all "yes" only because the data are the same; that is the reason the candidate fails question 1, which is
decisive. Under each category:
* **A (full external model validation):** impossible: there is no unseen cohort.
* **B (external methodological replication):** impossible: replicating the method on the same leaves is a re-run, not a
  replication; the five-fold plot-grouped cross-validation repeated five times, the second fold map, the cross-season stress
  test and the seed study already cover within-cohort robustness.
* **C (partial external validation):** impossible: no subset of the release is independent of the analysed leaves (doc 02).

## Alternatives considered
The repository's inventory of 26 public candidates (`research/dataset_inventory/dataset_inventory.md`) and Supplement S21.10
(Stage J search, 2026-12-30), plus one further web search on 2026-12-31, found no independent public data set with tagged,
repeatedly imaged field leaves and lesion segmentation:
* FIP 1.0 (ETH, doi 10.1093/gigascience/giaf051): canopy-level plot images, no leaf-level lesion onset.
* Thermal–multispectral UAV stripe-rust data (Zenodo 22769969): tile features, no RGB leaf sequences.
* Karisto et al. greenhouse lesion counts (doi 10.5061/dryad.k0n0676): no images, so the image-component heads cannot be fed.
* Wheat disease image sets found in the search (NWRD segmentation set; WSDD11 recognition benchmark): described as
  single-image collections, not tagged-leaf time series.

**Outcome: E. The data set is unsuitable for external validation.** The original research is kept unchanged; no external
validation is claimed.
