# 10 — Final execution report: independent external validation

Date 2026-12-31. Branch `research/stageHIJ-tqe-extensions` (HEAD `0d64048` at start). Nothing pushed, published, deleted or
submitted; Overleaf untouched.

## Result
**The candidate data set is the PhytoQ data set.** "High-Resolution Leaf Image Sequences with Geometric Alignment for
Dynamic Phenotyping of Foliar Diseases" (Anderegg & McDonald, *Sci. Data* 13:247, 2026, doi 10.1038/s41597-026-06567-y) is
the data descriptor of the ETH Research Collection record doi 10.3929/ethz-b-000739194, the release from which every PhytoQ
image, mask and label was taken. The publisher's reference list (Crossref, reference 35) names that DOI as the article's
data record; the manuscript already cites both as its data source.

| Phase | Outcome | Document |
|---|---|---|
| A Provenance | Classification **4. Same underlying cohort** (same record, images, leaves, plots, site, seasons, annotations, programme) | 01 |
| B Structure / endpoint | Endpoint supported identically, because the data are identical (461 at risk, 456 events, 5 censored) | 02 |
| C Feasibility | **D. Unsuitable**; implementation stopped as the prompt requires | 03 |
| D–G Pipeline, experiments, statistics, reproducibility | Not applicable; no results fabricated; provenance check scripted and reproducible | 04–08 |
| H Interpretation | **Outcome E**: no external validation exists; the original research stands as it is | 06 |
| I–J Manuscript / Overleaf | No change needed; the manuscript already states "there is no external validation" | 09 |

## Final scientific audit (Phase K)
| Check | Status |
|---|---|
| Provenance verified from primary records (article full text, Crossref, DataCite), not from titles | done |
| Independence not inferred from different titles, filenames or counts (1,032 vs 1,029 sequences; 12,520 vs 11,768 images explained in doc 01) | done |
| No replication on the same leaves presented as external validation | done |
| No new numbers in the manuscript; no equivalence claimed from non-significance | done |
| No hardware or measured-noise claims | unchanged |
| Live PMC page behind reCAPTCHA: not bypassed; the repository's tracked copy of the full text was used | recorded |
| Season split described as an internal stress test, not external validation (docs 02, 03; manuscript Methods) | done |
| Confirmed facts separated from repository-record facts, limitations and unsuccessful searches (doc 01) | done |

## Files added
* `docs/external_validation/00_PRESERVATION_REPORT.md` … `10_FINAL_EXECUTION_REPORT.md`
* `docs/external_validation/artifacts/provenance_check.json`
* `scripts/external_validation/check_candidate_provenance.py`

## What would make external validation possible
A cohort from another site or season or programme, with tagged leaves imaged at most two days apart and lesion masks from
the same detector (or re-segmented with it). The pre-registration for that case is fixed in doc 05 (frozen-model transfer,
methodological replication, power gate with the Stage J Monte Carlo study). Options: the data owners at ETH Zurich (further
seasons of the same imaging protocol would be a different-season, same-site cohort, i.e. partial independence only), or a new
collaboration at another site.
