# 11 — Independent wheat-only longitudinal candidate search (2026-12-31)

Scope: wheat only; ETH 739194 (doi 10.3929/ethz-b-000739194) and anything derived from it excluded by construction.
Nothing in the manuscript, Overleaf, the existing experiments or docs 00–10 was changed by this search. No data set was
downloaded except four small INRAE tables that were attempted and failed (see Limitations).

**Answer: no independent wheat cohort was found that can validate the PhytoQ benchmark as it stands.** The candidates
fail on cohort structure, endpoint, or because the data are classification sets rather than longitudinal ones.

**Updated 2026-12-31 after the file-level investigation in [doc 12](12_C1_C2_TECHNICAL_FEASIBILITY.md).** C1 was ranked
first here as a candidate worth verifying; its files were then inspected and it is **unsuitable (category D)**: the
published progression data cover 6 tracked image series, not individual leaves, and every series has already had the
event at the first observation. C2's files could not be read (repository in maintenance). The rankings below are kept as
written, with each verdict corrected in place.

## 1. Search strategy and repositories examined
| Source | How queried | Volume |
|---|---|---|
| DataCite (covers Zenodo, Dryad, Figshare, Dataverse, ETH, Ag Data Commons, ICPSR, Science Data Bank, Curtin, …) | 5 thematic queries (`time series`/`disease progress`/`latent period`/`AUDPC`/`lesion`, restricted to `resource-type-id=dataset`), then 12 pathogen-specific queries (*Zymoseptoria tritici*, *Puccinia triticina*, *P. striiformis*, *Pyrenophora tritici-repentis*, *Parastagonospora nodorum*, *Blumeria graminis*, plus disease names), 2 pages × 100 each; titles and descriptions filtered for wheat, then for longitudinal wording | 94 wheat dataset records screened; 58 with time-course wording |
| Zenodo API | 14 phrase queries (`type=dataset`) | 350 hits, 162 unique |
| Dryad API | same 14 queries | 2 unique wheat records |
| Figshare API | same 14 queries | 118 unique (nearly all journal supplements) |
| B2FIND (EUDAT aggregator, European repositories) | 6 queries | 1 relevant record |
| Crossref | article lookups, bibliographic search | — |
| Europe PMC + NCBI E-utilities | abstracts and open-access full texts | 4 full texts retrieved |
| Web search | 8 searches across repositories, preprints and institutional portals | — |
| Author-centred sweep | all DataCite records by the INRAE BIOGER wheat-epidemiology group (Suffert, Boixel): 128 and 88 records | yielded C2 |

Not reachable today, so covered only indirectly through DataCite: Harvard Dataverse (HTTP 429), CIMMYT Dataverse (401),
Recherche Data Gouv API (503), NSW DPI CKAN (non-JSON), OpenAIRE (405), Elsevier Data Search (DNS).

## 2. Ranked candidates

### C1 — RONUM wheat leaf rust assays (Mann et al.) — **verified unsuitable, see doc 12**
| Field | Value |
|---|---|
| Publication | Mann, Periyannan, Carroll, Gardiner, Sawyer, "A rapid, semi-automated image-based method for quantitative assessment of rust disease progression in wheat", *Plant Methods*, 2026-09-04, doi 10.1186/s13007-026-01590-x |
| Data | Zenodo doi 10.5281/zenodo.22216983, v1.0.0, 2026-08-31, CC BY 4.0, 899 MB, 9 files (`Detached Leaf Progression.zip`, `Spray Scans.zip`, `ScanReference.zip`, `Manual_Masks_Reference_Scans.zip`, `Inoculation Trial.zip`, `Differentials photos.zip`, `Fungicide Curve Day 7.zip`, `RONUM_DATA_SUMMARY.xlsx` 1.4 MB) |
| Provenance | University of Queensland, Australia; independent of ETH in site, programme, authors and pathosystem |
| Disease | Wheat leaf rust (*Puccinia triticina*), artificial inoculation, controlled environment |
| Longitudinal structure | The abstract reports "a soil-free whole-plant assay for non-destructive tracking of leaf rust development over an 18-day infection time course", plus a detached-leaf assay. Non-destructive tracking implies the same leaves are imaged repeatedly |
| Per-leaf measurements | Pustule count and pustule area from the ImageJ workflow; manually corrected reference masks for validation |
| Unique leaves / observations per leaf | **Not established** (article behind a login wall) |
| Environmental metadata | Not established |
| Time-to-event endpoint | Plausible: time to first pustule per leaf, interval-censored by the imaging schedule — *conditional on the spreadsheet holding per-leaf, per-day records* |
| Feasibility | **D — unsuitable (file evidence, doc 12 §1.4–§1.8).** The whole-plant assay is 6 image series × 8 days (48 scans) and the detached assay 4 leaves × 6 days; no time-course sheet carries a leaf or plant identifier; all 6 series already show pustules at the first observation, and every size-filtered event falls in one interval. 6 events, 0 censored, 1 distinct event interval |
| Limitations | Controlled environment and artificial inoculation, so no plot/date hierarchy of the kind the PhytoQ decision rule corrects for; one pathogen; a single host and a single treatment in the time course, so no contrast to test; the fungicide and differential-line data are single-date, as the file names indicate |
| Status | Investigated and closed. Its value is as a leaf-rust quantification tool, which is what it was published as |

### C2 — INRAE BIOGER rust aggressiveness data sets — *the only confirmed per-leaf time-to-event data*
| Field | Value |
|---|---|
| Data | Recherche Data Gouv: doi 10.57745/MZ8TDK (2022, 44 *P. triticina* isolates, 5 series, varieties Apache, Michigan Amber, Aubusson, Premio, Sankara, Expert, Bermude; 9 XLSX + 2 R scripts); doi 10.57745/QDF06W (2023, 23 isolates); doi 10.57745/JIYL1I (2024, *P. striiformis* f.sp. *tritici*, 10 recent European isolates + 3 references, warm and cold regimes) |
| Publications | Fontyn et al., bioRxiv 10.1101/2022.08.29.505401 and 10.1101/2023.06.09.544363; Meyer et al., bioRxiv 10.1101/2023.08.11.552914 |
| Provenance | INRAE BIOGER, France; fully independent of ETH |
| Measurements | Infection efficiency, **latency period**, sporulation capacity, on seedlings under controlled conditions |
| Time-to-event endpoint | Yes — latency period is itself a time to an event on an individual leaf, which is why these records rank here |
| Feasibility | **B-limited.** A survival-style re-analysis of latency period is possible, but the covariates are isolate, variety and temperature regime. **There are no images and no colour features, so the quantum-versus-classical image-component comparison — the paper's entire subject — cannot be run.** It would validate the modelling style, not the benchmark |
| Limitations | Seedlings in a growth chamber, not field leaves; no plot or imaging-date hierarchy; the tables could not be downloaded today (repository 503), so sample sizes per data set are unverified; licence not stated in the DataCite record |

### C3 — INRAE Montpellier hyperspectral septoria series
| Field | Value |
|---|---|
| Publication / data | Latchoumane et al., *Data in Brief* 2025, doi 10.1016/j.dib.2025.111404 (CC BY 4.0); data Recherche Data Gouv doi 10.57745/WVP0FJ |
| Provenance | INRAE Montpellier, France, growth chamber, 2021; independent of ETH |
| Design | Two durum wheat genotypes (EPO_067, EPO_068); 48 pots (24 per genotype; 12 inoculated with *Z. tritici* strain P1a and 12 mock per genotype), 6 plants per pot; first ligulated leaf; growth chamber 23 °C, 12 h light |
| Temporal resolution | 18 acquisition dates from 1 day before inoculation to 20 dpi, two cameras (VNIR, SWIR) |
| Scale | 1,175 images and 3,326 leaf records per spectral range (infected 1,652 / non-infected 1,674); ENVI `.hyspex` + `.hdr`, reconstructed `.jpg`, per-leaf pixel-coordinate `.csv` |
| Annotations | Symptoms assessed by visual inspection; necrosis from 7 dpi, pycnidia later; a plant pathologist confirmed the disease at the end. **No per-leaf, per-date symptom table is described** |
| Feasibility | **C/D.** Labels identify pot and side (`NUM_SIDE`), not a persistent leaf identity across dates, so leaves would have to be re-identified before any time-to-event could be built; leaves were also destructively sampled at 4, 7, 10, 14 and 17 dpi; the article itself reports that senescence appeared early and was confused with disease; features are hyperspectral, not the paper's RGB colour components |

### C4 — Karisto, Dora & Mikaberidze, infection-efficiency greenhouse series
Dryad doi 10.5061/dryad.k0n0676 (CC0, 0.3 MB; primary article doi 10.1111/ppa.12932). Living wheat leaves fixed to plates
and imaged daily for up to three weeks, so lesion appearance per leaf is recorded in two 2018 experiments. Already assessed
in Supplement S21.10 and rejected: the release holds lesion-appearance tables only, no images or colour features.
**Independence: independent in provenance** — this 2018 greenhouse experiment shares no samples, plots, experiments or
source records with the 2023–2024 ETH field release. (An earlier draft of this document called it only "partially
independent" because the authors were at ETH Zurich; that reasoning is withdrawn in doc 12 §2.2, since provenance is
judged on samples and experiments, not author affiliation.) Feasibility **D** for this benchmark, for the separate
reason that no images or features are released.

### C5–C14 — examined and rejected
| Candidate | Why rejected |
|---|---|
| Science Data Bank doi 10.57760/sciencedb.0185u — multi-date field RGB of Fusarium head blight (2,320 images, 30 dates, 0–34 dpi, 82 GB, CC BY 4.0) | Wheat **heads**, not leaves; the unit is the image with YOLO boxes, with no tracked organ across dates |
| Curtin doi 10.25917/curtin.35214226 — yellow leaf spot, 24 cultivars, Western Australia 2024 | Plot level (144 subplots), only two assessment dates, destructive leaf scans |
| Dryad doi 10.5061/dryad.r2280gbb5 / Zenodo 3979476 — Tunisian durum cultivar mixtures, individual-leaf STB severity (3,074 leaves, CC0) | Leaves are collected and scanned once; no repeated observation of the same leaf |
| Dryad doi 10.5061/dryad.171q4 — 21,420 scanned leaves, 335 cultivars | Destructive single-time scans; also partly ETH-affiliated |
| Dryad doi 10.5061/dryad.kkwh70s5r — splash dispersal, pycnidia counts | Spatial gradients, not per-leaf time series |
| Zenodo 10.5281/zenodo.13734021 — Macrobot / BluVision multispectral macro images | One time point per disease (8 or 15 dpi) |
| Zenodo 10.5281/zenodo.22769969, 25801744 — thermal–multispectral UAV stripe rust | Tile-level features, no leaves (already in the repository inventory) |
| Zenodo 10.5281/zenodo.21672928 (NUST), 24455348 (FRDI), 14889286 (RustNet-3D), 24275534 (restricted access), Mendeley 5gc7hwydwg, arXiv WSDD11 | Single-image recognition or segmentation sets: the classification data the brief warns against confusing with longitudinal data |
| Ag Data Commons 10.15482/usda.adc/1529310, 1529123; ICPSR e250551, e250856 — tan spot and septoria nodorum GWAS panels | Seedling ratings at one point after inoculation, aggregated to genotype means |
| Zenodo 10.5281/zenodo.8349020 — Watkins yellow rust scores | Several field dates, but scored per plot or accession on the Cobb scale; no leaf identity, no images |
| Recherche Data Gouv 10.15454/FK7WHW — moisture regimes, 48 isolates | Only the first three days after inoculation; isolate-level responses |
| Dryad 10.5061/dryad.mcvdnckch — multi-pathogen priority effects | Sequential-inoculation experiment quantified by digital PCR, not per-leaf time series |

## 3. Feasibility decision
* **Full external model validation (category A): impossible** with every candidate found. No public wheat data set other
  than ETH 739194 combines tagged field leaves, repeated RGB imaging and an automated lesion-threshold endpoint.
* **External methodological replication (category B): only in the weak sense, and only possibly.** C2 measures a time to
  an event but releases no image features, so it cannot test the circuit-versus-classical comparison; its files were
  unreadable today, so even that remains undetermined (doc 12 §2.4).
* **Partial external validation (category C): no candidate left.** C1, the only one that might have offered both images
  and repeated per-leaf observation, does not (doc 12 §1).
* Therefore the manuscript's existing statement stands: one site, two seasons, no external validation.

## 4. Limitations of this search
* Covers public, indexed, English-language records reachable on 2026-12-31. An unsuccessful search does not prove absence;
  unindexed institutional releases, data available on request and embargoed records are out of reach.
* Six repository APIs were unavailable (section 1), so those holdings were seen only through DataCite.
* Three publisher sources refused automated reading and were not worked around: the live PMC page (reCAPTCHA), the RONUM
  article (Springer login redirect) and *Data in Brief* on ScienceDirect (403). The *Data in Brief* text was read instead
  from the NCBI open-access copy; the RONUM design rests on the publisher-deposited abstract alone.
* The four small INRAE latency-period tables returned HTTP 503 and were not retrieved, so C2's per-data-set sample sizes
  and licence are unverified.
* One delegated read of a preprint's methods section was stopped by a safeguard on this session, so the per-leaf
  latency-period protocol behind C2 was not read in the primary source and is described only from the repository
  descriptions and the published abstracts.
