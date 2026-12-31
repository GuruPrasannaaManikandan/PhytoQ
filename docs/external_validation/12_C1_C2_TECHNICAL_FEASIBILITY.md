# 12 — Technical feasibility of candidates C1 (RONUM) and C2 (INRAE), from the data files

Investigated 2026-12-31, after doc 11. Evidence below comes from the published files themselves, except where marked
"not verified". No existing manuscript, result, data set or audit document was changed. Downloaded files were kept
outside the repository (session scratchpad); nothing was added to `data/`.

**Outcome: C1 is infeasible — the published progression data hold 6 tracked image series, not individual leaves, and every
series has already had the event at the first observation. C2 could not be verified today because its repository is in
maintenance.** No external-validation claim is made for either.

---

## Priority 1 — C1, RONUM (Zenodo doi 10.5281/zenodo.22216983)

### 1.1 Complete file inventory (Zenodo REST API, record 22216983, v1.0.0, CC BY 4.0, 898.8 MB)
| Bytes | File | MD5 |
|---:|---|---|
| 520,614,004 | `Spray Scans.zip` | `fe58bec0cdadfcb361881ff8ad416e7d` |
| 132,985,942 | `Differentials photos.zip` | `debd6076b5268f96f27fb7c792dda06b` |
| 68,951,888 | `ScanReference.zip` | `f01d56164d9ee593e4fee4b4dc61342e` |
| 64,629,832 | `Fungicide Curve Day 7.zip` | `7f1e135c816fd001d5da96bcbd0c20f8` |
| 55,136,836 | `Detached Leaf Progression.zip` | `aa52c14d21d41cb8f0822f450ffba11e` |
| 41,103,878 | `Differential_Subset_and_ManMasks.zip` | `608f3a8c84ccaf4e75c9dbbf773f2672` |
| 13,723,414 | `Inoculation Trial.zip` | `b30e33b1f6d11e10ba2bde7a19bf64ef` |
| 1,382,805 | `RONUM_DATA_SUMMARY.xlsx` | `b6a89496fbaa02fc87661eec6de47ccc` |
| 245,885 | `Manual_Masks_Reference_Scans.zip` | `c9526bbcaddc32d476a24f587b8c2fbe` |

Sole creator listed: Mann, Christopher (University of Queensland). The record names no related article identifier; the
link to *Plant Methods* doi 10.1186/s13007-026-01590-x rests on matching titles and the description's wording.

### 1.2 What was downloaded
Only `RONUM_DATA_SUMMARY.xlsx` (1.4 MB; MD5 verified against the record). The image archives were **not** downloaded;
the contents were read from each ZIP's central directory using HTTP range requests, which transfers only the index.

### 1.3 Spreadsheet structure (6 sheets)
| Sheet | Shape | Content | Identifier columns |
|---|---|---|---|
| `RONUM_SCAN_VALIDATION` | 23 × 13 | Validation of the tool against manually corrected masks: `Ref_ID`, `Leaf_area_mm2`, corrected and automatic counts and areas, RONUM and RUST outputs | `Ref_ID` (reference scan, one per row) |
| `RONUM_DETACHED_VALIDATION` | 65 × 6 | Per-image, per-leaf pustule-area comparison: `Image_ID`, `Leaf_ID` (1–4), reference, RUST tool, two RONUM variants | `Image_ID` + `Leaf_ID`, **single time point** |
| `FUNGICIDE_CURVE` | 9 × 6 | Propiconazole dose response, 8 concentrations × 4 `Replicate_Mean_Area_mm2` columns | concentration only |
| `SCAN_OVER_TIME` | 9 × 25 | **The whole-plant time course.** 8 rows of days (5, 6, 7, 9, 11, 13, 15, 18) × 4 metric blocks (Total area mm², Area %, Filtered count, Total count), 6 columns each | **none** |
| `PARTICLES_OVER_TIME_SCANNED` | 5,186 × 17 | Individual pustule areas pooled per day, with and without watershed | **none** |
| `DIFFERENTIAL_LINES` | 17 × 16 | Pustule area for 13 wheat lines (FIELDER … WEBSTER), 4 rows each | line name, **single time point** |

A search of every cell in all six sheets for identifier-like headings returned only `Ref_ID`, `Leaf_area_mm2`, `Leaf_ID`
and `Replicate_Mean_Area_mm2`. **No sheet that contains a time course contains a leaf or plant identifier.**

### 1.4 Are individual leaves repeatedly observed? No.
The ZIP index of `Spray Scans.zip` holds 48 TIFF scans named `day <D>-<U>.tif_crop.tif`: days 5, 6, 7, 9, 11, 13, 15, 18 ×
units 1–6, complete (one name is mistyped `dau 6-5`, one `day 9 -3`). So the whole-plant assay tracks **6 units over 8
days**, and each image is a scan holding several leaves. `Detached Leaf Progression.zip` holds 24 images named
`d<D> 1-<U>_crop.tif`: days 4, 5, 6, 7, 8, 10 × units 1-1…1-4, i.e. **4 detached leaves over 6 days**.

`SCAN_OVER_TIME` matches the 6 × 8 layout. Its counts are multiples of 0.25 (day 5 total counts 1.75, 2.00, 3.00, 4.25,
5.50, 5.75), so each published value is a mean over four leaves; the per-leaf values behind those means are not released.

### 1.5 Can an observation be linked to its image? Only by day, not by unit.
In `SCAN_OVER_TIME` the Total-count block ascends across the six columns in every one of the 8 rows, while the
Total-area and Filtered-count blocks do not. Per-row sorting is the straightforward reading, and it means the column
position does not identify a fixed unit. An observation can therefore be tied to an imaging day but not to one of the
six scans, let alone to a leaf inside it.

### 1.6 Can a reproducible time-to-event endpoint be defined? No.
| Endpoint attempt | Evidence | Result |
|---|---|---|
| First pustule (total count > 0) | At day 5, the first observation, all six series already show 1.75–5.75 pustules | Event already past for every series: empty risk set, fully left-censored |
| First size-filtered pustule (filtered count > 0) | Filtered count is 0 for all six at day 5 and 0.5–10.75 at day 6 | Every event falls in the single interval (5, 6]; no discrimination |
| Severity threshold (area %) | Area % rises from 0 to 3.3–5.3 by day 9 in all series | All six cross any threshold within one or two intervals |

Events: 6 of 6. Right-censored: 0. Distinct event intervals: 1. No covariate varies between series (one isolate, one
host, one treatment in the time course), so no contrast exists to test.

### 1.7 Could the images feed a PhytoQ-style feature pipeline? Partly, but it would not help.
The scans are large TIFFs (37–52 MB each) of several leaves, so colour features could in principle be computed after
segmentation. But there are only 48 scans in total, no persistent leaf identity across days, and no released
leaf-to-scan mapping, so the per-leaf covariate–event pairs the benchmark needs cannot be formed from the release as it
stands. Re-deriving those records would mean re-segmenting and re-tracking every leaf, i.e. building a new data set.

### 1.8 Cluster-aware statistics
Not possible in any useful sense: 6 series in one experiment, one imaging operator, one sampling schedule. There is no
plot stratum and no imaging-date stratum crossing the units, which is the dependence the PhytoQ three-test rule exists
to correct. The validation sheets (23 reference scans; 65 image–leaf rows) and the differential-line sheet (13 lines × 4
rows, one time point) are cross-sectional.

### 1.9 Decision for C1
**Category D — unsuitable.** Neither direct model transfer nor methodological replication is possible: transfer fails
because no per-leaf covariate–event records exist, and replication fails because 6 series with a single event interval
cannot support the interval-censored model, let alone the equivalence rule, whose minimum detectable effect on the real
design is already 0.05–0.08 nats per leaf. C1's actual value is as a leaf-rust quantification tool, which is what it was
published as.

---

## Priority 2 — C2, INRAE BIOGER rust aggressiveness data

### 2.1 Provenance of all three data sets (from indexed records)
| DOI | Year | Creators | Material |
|---|---|---|---|
| 10.57745/MZ8TDK | 2022 | Fontyn, Meyer, Boixel, Delestre, Piaget, Picard, Suffert, Marcel | 44 *Puccinia triticina* isolates (pathotypes 106 314 0 and 166 317 0, genotypes G1/G2), 5 experimental series, bread wheat seedlings of Apache, Michigan Amber, Aubusson, Premio, Sankara, Expert, Bermude; 9 XLSX + 2 R scripts |
| 10.57745/QDF06W | 2023 | Fontyn, Meyer, Boixel, Picard, Destanque, Marcel, Suffert, Goyeau | 23 isolates of pathogenotypes 106 314 0-G2 and 166 317 0-G1 on bread wheat seedlings; XLSX + R scripts |
| 10.57745/JIYL1I | 2024 | Meyer, Leconte, Vidal, Goyeau, Suffert | *P. striiformis* f. sp. *tritici*: 10 European isolates collected 2010–2020 plus 3 reference isolates, warm and cold thermal regimes; files `Raw_data_LP_…`, `Raw data IE LP…`, `Raw_data_IE_…`, `READ ME.txt` |

All three are deposited by INRAE BIOGER (Thiverval-Grignon/Palaiseau, France) in Recherche Data Gouv, each tied to a
preprint from that group.

### 2.2 Shared samples, plots, experiments or source records with ETH 739194? None found.
| Dimension | ETH 739194 (PhytoQ) | C2 |
|---|---|---|
| Material | Tagged leaves on plants in field plots | Isolates assayed on seedlings under controlled conditions |
| Identifier scheme | `ESWW00X` plot IDs, leaf numbers (e.g. `ESWW0070020_1`) | Isolate codes with pathotype/genotype labels; no plot or leaf registry |
| Measurement | Automated segmentation of whole-leaf images (`n_lesion`, `n_rust`, `n_pycn`) | Infection efficiency, latency period, sporulation capacity scored per assay |
| Years / place | 2023–2024, Switzerland | French isolate collections, assays dated 2022–2024 |
| Record linkage | — | None of the three records cites the ETH data DOI, and the ETH record cites none of the three |

Only one overlap exists and it is not a sample overlap: **AUBUSSON** is among both the 15 ETH cultivars and the varieties
named in MZ8TDK. Aubusson is a registered European variety grown independently at many sites; a shared cultivar name is
not a shared plant, plot or observation. **These data sets are therefore independent in provenance.** Author
affiliation plays no part in this judgement — which also corrects doc 11's earlier handling of candidate C4, where ETH
affiliation alone was wrongly allowed to weaken an independence rating (see §3).

### 2.3 Leaf identifiers, observation structure, latency-period definition, event and sample counts
**Not verified.** Recherche Data Gouv served HTTP 503 with a maintenance page ("Maintenance en cours / Maintenance in
progress") on every attempt today: the dataset API, the file-download API for `10.57745/MKWSDR`, `WWAFAG`, `51AQHI` and
`Z9TGJD`, and the version endpoint. The legacy `data.inrae.fr` host redirects to the same service. No mirror of these
files was found. So for C2 the following remain unknown: whether rows are individual leaves or leaf segments, how many
of those rows there are, how often each was observed, how latency period is defined operationally in the files, and how many
events each table holds. The licence is also absent from the indexed metadata.

A separate attempt to read the measurement protocol from the group's preprint was stopped by a safety filter on this
session, so the protocol was not read from the primary source either, and nothing about it is asserted here.

### 2.4 Decision for C2
**Undetermined, pending file access.** Provenance is independent and the measured quantity is a time to an event on
plant tissue, so a survival-style replication is plausible in principle. Two limits are already clear from the records
and do not depend on the files: the material is inoculated seedlings rather than field leaves, so the plot × imaging-date
dependence structure does not exist; and **no images or colour features are included, so the circuit-versus-classical
image-component comparison — the question the manuscript exists to answer — cannot be run on these data at all.** At
best C2 could show that the interval-censored modelling and the decision rule behave sensibly on an independent wheat
data set with different covariates. That is worth little to the paper's claims and must not be described as external
validation of the benchmark.

---

## 3. Consequences for doc 11
* C1 moves from "best candidate, unverified" to **category D, unsuitable**, on the evidence in §1.4–§1.8.
* C2 becomes the only remaining candidate, with the status in §2.4.
* C4 (Karisto et al., Dryad 10.5061/dryad.k0n0676) was described in doc 11 as only "partially independent" because the
  authors were at ETH Zurich. That reasoning is wrong and is withdrawn: provenance is judged on samples, plots,
  experiments and source records, and that 2018 greenhouse experiment shares none with the 2023–2024 ETH field release.
  It is **independent in provenance**; it stays unsuitable for the separate reason that the release holds
  lesion-appearance tables with no images or colour features.
* No candidate changes the manuscript's position: one site, two seasons, no external validation.

## 3a. Closure of the external-validation investigation (2026-12-31, later the same day)
Recherche Data Gouv was retried and still returned HTTP 503 with the same maintenance page on every attempt, so C2's
files, identifiers, temporal structure, endpoint definition and licence remain unverified. **The external-validation
investigation is closed on this record**: no currently available independent wheat image-based longitudinal cohort is
suitable (doc 11, doc 12 §1), and the one candidate with genuine event times (C2) releases no images and could not be
inspected. Reopening it needs only the retry in §4 plus a file inspection; nothing else in the project depends on it.

## 4. Reproduction
```
curl -L -o RONUM_DATA_SUMMARY.xlsx \
  "https://zenodo.org/api/records/22216983/files/RONUM_DATA_SUMMARY.xlsx/content"   # MD5 b6a89496fbaa02fc87661eec6de47ccc
```
Sheet shapes and identifier scan: `pandas.ExcelFile`, every cell of all six sheets. ZIP indexes: HTTP `Range` request for
the last 120 KB of each archive, then the central-directory records (`PK\x01\x02`) parsed for names and sizes. Nothing
was written into the repository.
