# 01 — Dataset provenance and independence audit (Phase A)

**Classification: 4. Same underlying cohort.** The candidate is not an external data set. It is the data descriptor of the data
set PhytoQ already analyses.

Reproduce: `python scripts/external_validation/check_candidate_provenance.py` →
`docs/external_validation/artifacts/provenance_check.json` (run 2026-12-31; public Crossref and DataCite metadata only).
Article statements were checked in the full text: the repository's tracked copy
`research/publications/PMC12913674_Anderegg_2026.xml` (added in commit d217caa, 2026-11-27).

## A. Identity of the candidate
| Field | Value | Source |
|---|---|---|
| Title | High-Resolution Leaf Image Sequences with Geometric Alignment for Dynamic Phenotyping of Foliar Diseases | Crossref |
| Authors | Jonas Anderegg, Bruce A. McDonald | Crossref |
| Journal | *Scientific Data* 13, Art. 247 | Crossref |
| Published | 2026-01-23 | Crossref |
| DOI | 10.1038/s41597-026-06567-y | Crossref |
| Licence | CC BY 4.0 | Crossref |
| Data record cited by the article | Anderegg & McDonald, *High-Resolution Leaf Image Sequences with Geometric Alignment for Dynamic Trait Extraction*, doi 10.3929/ethz-b-000739194 (2025) — reference 35 of the article | Crossref reference list |
| Data repository | ETH Research Collection (publisher ETH Zurich, issued 2025-12-08, CC BY 4.0; formats zip, jpeg, csv, txt, binary); article Data availability names the same DOI; files served from ETH libdrive | DataCite; article full text; libdrive location from inventory DS-01 |
| Code | `and-jonas/sympathique-wheat` (already cited in the manuscript, v2.0, commit d580937) | manuscript, inventory |
| Reported scale | 12,520 RGB images (~0.03 mm/pixel), 1,032 leaf image sequences, near-daily (12.1 ± 3.4 images per sequence); brown rust, yellow rust and Septoria tritici blotch; masks from key-point detection and semantic segmentation models, lesion instance masks; experimental design, genotype, treatment, heading dates, on-site weather | article full text (Abstract, Background, Methods, Data Records) |

The live PMC page (PMC12913674) returned a reCAPTCHA interstitial to the automated reader on 2026-12-31; it was not bypassed.
The repository copy of the full text was used instead, and the publisher-deposited reference list gives the same data DOI.

## B. Relationship to the PhytoQ data
| Question | Finding | Evidence |
|---|---|---|
| Same data record? | **Yes.** The article's data record DOI is the DOI PhytoQ downloaded and cites | article Data availability and Crossref ref. 35 = `10.3929/ethz-b-000739194`; manuscript `\cite{andereggmcdonald2026,anderegg2025}` (Data section and Data availability) |
| Same images? | Yes. PhytoQ's raw files were downloaded from this release (`data/raw/longitudinal/eth_739194/processed/reg/…`), checksum-verified in Stage E (4,048 files) | `docs/recovery_v2/artifacts/raw_data_checksum_verification_stageE.csv`, docs 13 and 23 |
| Same site | Yes: ETH Research Station for Plant Sciences, Lindau-Eschikon, Switzerland (47.449°N, 8.682°E) | article Methods; manuscript Data section says "a single ETH Zurich site" (no site name) |
| Same seasons | Yes: article 2022–2023 and 2023–2024 growing seasons, i.e. imaging in 2023 and 2024; PhytoQ table years 2023 and 2024 (first image 2023-05-25, last 2024-06-28) | article Methods; `provenance_check.json` `phytoq_cohort` |
| Same plots, genotypes | Yes: 15 cultivars in both (article: leaves from 15 of the 20 cultivars grown); 95 plots and treatments 0F0I / 0FI1 / F0I / FI2 in the tracked tables (the article gives no plot count; plot IDs share the ESWW00X scheme the article describes) | article Results/Methods; tracked tables |
| Same imaging sessions and annotations | Yes: the per-image segmentation output (`n_lesion` etc.) that defines PhytoQ's event is a field of this release | `docs/recovery_v2/01_REVISED_RESEARCH_PROBLEM.md`; article: images processed with segmentation models |
| Same research programme as SYMPATHIQUE | Yes: the article cites SYMPATHIQUE (Plant Methods 2024, doi 10.1186/s13007-024-01290-4) and Anderegg et al. (Plant Phenomics 2023) as earlier work for its alignment and segmentation methods; same first author | Crossref reference list; article Methods |

**Counts.** The article reports 1,032 sequences and 12,520 images; PhytoQ's normalised per-image table holds 1,029 tracked
leaves and 11,768 observations from the same release (the release's own `data_leaf.rds` tracks 1,029 of the 1,032 sequences;
inventory DS-01). The residual (3 sequences; 752 images not in the per-image table) belongs to the same release (same record, site and
seasons). It was not inspected file by file, but it cannot form a separate cohort.

## Confirmed facts, limitations and unsuccessful searches
**Confirmed from primary records** (article full text, Crossref, DataCite): the article's data DOI equals PhytoQ's data DOI;
site; seasons; 15 cultivars; 12,520 images and 1,032 sequences; model-based segmentation; CC BY 4.0.

**Taken from repository records, not re-checked against the release on 2026-12-31:** ETH libdrive location and size
(about 378 GiB), `data_leaf.rds` tracking 1,029 sequences, image resolution 8192 × 5464 (inventory DS-01); Stage E checksum
verification of the 4,048 downloaded files (all "ok").

**Limitations:** the release was not downloaded again; the 3 untracked sequences and 752 unlisted images were not inspected;
the plot count comes from the tracked tables only; the live PMC page could not be read automatically.

**Unsuccessful searches:** no independent alternative was found (doc 03, "Alternatives considered"). An unsuccessful search
does not prove that no such data set exists.

## Conclusion
The "ETH SympAtique" cohort and the candidate are one data set described by two publications (data record 2025, data
descriptor 2026). Using it for "external validation" would be validation on the training cohort. It must not be called
external validation, independent replication, or generalisation evidence. The manuscript already describes it correctly as
the source of the data and states that there is no external validation (Limitations; Supplement S21.10).
