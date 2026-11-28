# PHYTOQ — PHASE 3: TECHNICAL RESEARCH, DATASET AUDIT AND METHODOLOGY DOCUMENTATION

**Subtitle:** Evidence-Based Investigation of Longitudinal Wheat Disease Data, Pre-Lesion Forecasting Feasibility, and Hybrid Quantum-Classical Architecture  
**Version:** 1.0  
**Date:** 2026-11-27  
**Status:** Research Investigation and Methodology Documentation (Pre-Modeling Baseline Ready)  
**Repository:** `PhytoQ` (`https://github.com/GuruPrasannaaManikandan/PhytoQ.git`, commit `e45cc70`)

---

## Document Control

| Field | Value |
|---|---|
| **Document Title** | PhytoQ — Phase 3: Technical Research, Dataset Audit and Methodology Documentation |
| **Version** | 1.1 (v1.0 Preserved) |
| **Preparation Date** | 2026-11-27 |
| **Document Status** | Research investigation and methodology documentation |
| **Scope** | Dataset audit, primary publication analysis, source code verification, data leakage prevention, architecture feasibility, experimental protocol, and implementation preparation |
| **Primary Dataset** | ETH Zurich Leaf Image Sequences (`10.3929/ethz-b-000739194`, CC BY 4.0) |
| **Companion Code** | `and-jonas/sympathique-wheat` (GitHub, commit `d580937`) |
| **Verification Baseline** | `pytest` (`5 / 5` passed in `41.02 s`), `validate_dataset.py` (`overall_passed: True`, `1,628` samples) |

### Evidence and Confidence Label Legend

- `[VERIFIED — PRIMARY SOURCE]` Directly observed in the peer-reviewed publication XML (`PMC12913674`), ETH DSpace API records, or official dataset documentation.
- `[VERIFIED — LOCAL DATA]` Directly measured by inspecting or executing read-only queries on locally downloaded raw/processed files.
- `[VERIFIED — SOURCE CODE]` Directly read from `sympathique-wheat` or `PhytoQ` Python source files and verified test runs.
- `[INFERRED — SCIENTIFIC INTERPRETATION]` Scientific or methodological deduction derived from multiple verified facts.
- `[PROPOSED — NOT IMPLEMENTED]` Architectural or methodological design proposed for Phase 4; no model code written yet.
- `[PLANNED — FUTURE EXPERIMENT]` Experimental protocol (`E1`–`E7`) scheduled for execution after baseline implementation.
- `[UNVERIFIED — REQUIRES INVESTIGATION]` Claim or artifact that could not be verified with current local tools or environment.
- `[BLOCKED — RESOURCE UNAVAILABLE]` Resource inaccessible locally (e.g., full `377.9 GiB` raw dataset or external `leaf-toolkit` package).

---

## Table of Contents

- **Chapter 1** — Project Identity and Research Objective
- **Chapter 2** — Phase 3 Investigation Overview
- **Chapter 3** — Foundation Paper Documentation
- **Chapter 4** — Dataset Acquisition and Organization
- **Chapter 5** — Image Processing and Geometric Alignment
- **Chapter 6** — Symptom and Annotation Documentation
- **Chapter 7** — Temporal Dataset Audit
- **Chapter 8** — Pre-Lesion Forecasting Feasibility
- **Chapter 9** — Environmental Data Documentation
- **Chapter 10** — IoT Data Investigation
- **Chapter 11** — GitHub Repository and Source Code Audit
- **Chapter 12** — Data Quality and Data Leakage Audit
- **Chapter 13** — Methodological Decisions and Why We Made Them
- **Chapter 14** — Proposed PhytoQ Architecture
- **Chapter 15** — Quantum Machine Learning Design
- **Chapter 16** — Experimental Design
- **Chapter 17** — Evaluation and Scientific Validation
- **Chapter 18** — Existing PhytoQ Repository Status
- **Chapter 19** — Reproducibility and Environment
- **Chapter 20** — Limitations and Future Work
- **Chapter 21** — Next Development Phase
- **Section 22** — Outstanding Verification Issues
- **Appendix A** — Operational Audit Log
- **Appendix B** — Complete Artifact Inventory
- **Appendix C** — Technical Glossary
- **References**

---

## CHAPTER 1 — PROJECT IDENTITY AND RESEARCH OBJECTIVE

### 1.1 What PhytoQ Is and What Problem It Addresses
**PhytoQ** is a multimodal temporal machine learning research project designed to forecast foliar plant disease emergence **before visible necrotic lesions develop**, rather than merely classifying leaves after symptoms are obvious (`[PROPOSED — NOT IMPLEMENTED]`). In field crop protection (specifically winter wheat, *Triticum aestivum*), fungicide applications and targeted scouting are most valuable *before* necrotic lesions expand and produce secondary inoculum (`[VERIFIED — PRIMARY SOURCE]`).

Ordinary static image classification (such as PlantVillage or PlantDoc) answers *"what disease is visible in this single snapshot?"* (`[VERIFIED — LOCAL DATA]`). That formulation fails for forecasting because:
1. **Static images lack temporal directionality:** A single RGB photograph contains no record of how long a leaf has been exposed to conducive microclimate conditions or whether tissue reflectance is subtly drifting across days (`[INFERRED — SCIENTIFIC INTERPRETATION]`).
2. **Environmental drivers precede visual symptoms:** Fungal pathogens such as *Zymoseptoria tritici* (Septoria tritici blotch) and *Puccinia* spp. (brown and yellow rust) require moisture/humidity and permissive temperature windows days to weeks before necrotic lesions become macroscopically visible (`[VERIFIED — PRIMARY SOURCE]`).
3. **Multimodal fusion & temporal attention:** Jointly encoding longitudinal RGB sequences and causal hourly weather histories via cross-modal temporal attention allows a model to weigh *which* pre-lesion visual cues and *which* preceding meteorological windows carry predictive signal (`[PROPOSED — NOT IMPLEMENTED]`).
4. **Quantum temporal attention exploration:** PhytoQ explores whether a low-dimensional compressed bottleneck (`d = 4–8`) passed through a Parameterized Quantum Circuit (PQC) attention layer can match or complement parameter-matched classical attention on small-sample, high-uncertainty biological time series (`[PROPOSED — NOT IMPLEMENTED]`). Quantum advantage is **never assumed** and must be tested empirically (`[PLANNED — FUTURE EXPERIMENT]`).

### 1.2 Four-Level Diagnostic vs. Forecasting Taxonomy

| Level | Task Definition | Visual State at Prediction Time `t0` | Target Output | PhytoQ / ETH 739194 Support |
|---|---|---|---|---|
| **1. Disease Detection** | Identify an already visible lesion | `n_lesion > 0` | Current class/mask | Not PhytoQ's goal (trivialized by existing lesions) |
| **2. Early Diagnosis** | Detect subtle visible symptoms (e.g., rust pustules, pycnidia, or `< 1000 px` spots) | `n_lesion == 0` but `n_rust > 0`, `n_pycn > 0`, or small `mask == 85` fragments | Current/near-term severity | `999 / 1,628` Phase 2 origins fall here (`[VERIFIED — LOCAL DATA]`); used as stratified control |
| **3. Pre-Lesion Emergence Forecasting** | Predict future first visible necrotic lesion (`n_lesion > 0`) within `H` days | `n_lesion_at_t0 == 0` (plus strict `598`-sample `0`-rust/`0`-pycnidia subset) | Binary hazard `Y_H(t0) in {0, 1}` for `H in {3, 5, 7}` | **SUPPORTED** (`[VERIFIED — LOCAL DATA]`): `456` transitioning leaves (`1,029`-seq pool); `1,628` origins (`260`-seq subset) |
| **4. Genuine Pre-Symptomatic Infection Forecasting** | Predict latent biological/molecular infection before *any* visual or physiological cue | Confirmed uninfected vs. molecularly infected (`qPCR`) | True latent infection state | **UNSUPPORTED** (`[VERIFIED — PRIMARY SOURCE]`): per-leaf inoculation date & `qPCR` absent |

![Figure 1: PhytoQ Task Taxonomy](figures/fig01_research_taxonomy.png)
*Figure 1 — PhytoQ Task Taxonomy distinguishing static detection, early diagnosis, supported pre-lesion emergence forecasting, and unsupported molecular pre-symptomatic infection forecasting (Original Schematic based on verified ETH 739194 audit).*

### 1.3 Original vs. Revised Scientifically Defensible Title
- **Original Proposed Title:** *"Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction Using RGB Images, Environmental Dynamics, and IoT Sensor Data."*
- **Why Modification Is Mandatory:** Two claims in the original title are unsupported by ETH 739194 (`[VERIFIED — LOCAL DATA]`):
  1. **"IoT Sensor Data":** ETH 739194 contains **zero** soil moisture, soil pH, electrical conductivity, or leaf-wetness IoT probes; external Parma (`318.28 km`) and Lecce (`1,090.98 km`) IoT datasets cannot be fused with Swiss wheat leaves.
  2. **"Pre-Symptomatic":** Without molecular assays, absence of `n_lesion > 0` indicates **pre-lesion-detection**, not guaranteed absence of latent infection or secondary rust/pycnidia (`999 / 1,628` origins have `n_rust > 0`).
- **Recommended Revised Title:** *"PhytoQ: A Hybrid Quantum-Classical Multimodal Temporal Framework for Pre-Lesion Foliar Disease Emergence Forecasting from Longitudinal Leaf Imagery and Meteorological Dynamics"* (with standalone IoT temporal-encoder validation decoupled as Track B).

---

## CHAPTER 2 — PHASE 3 INVESTIGATION OVERVIEW

This chapter documents the 14-stage end-to-end investigation executed before any model code is written.

![Figure 2: Phase 3 Investigation Workflow](figures/fig02_phase3_workflow.png)
*Figure 2 — 14-Stage Phase 3 Technical Investigation Workflow from primary publication identification through experimental protocol specification (Original Schematic).*

| Stage | Objective | Inputs | Tools / Methods Used | Operations & Outputs | Key Finding & Status |
|---|---|---|---|---|---|
| **1. Publication ID** | Confirm canonical bibliographic & repository links | DOI `10.1038/s41597-026-06567-y`, `10.3929/ethz-b-000739194` | Crossref, DataCite, EuropePMC, DSpace 8 APIs | Saved `PMC12913674_Anderegg_2026.xml`, `eth_739194_*.json` | Verified CC BY 4.0 Open Access (`[VERIFIED — PRIMARY SOURCE]`) — **Complete** |
| **2. Publication Audit** | Extract methods, scope, validation & caveats | Full-text XML (`91,271` B) | Complete line-by-line reading (`Sec1`–`Sec7`, Figs. 1–5, Refs) | Section-by-section synthesis (Ch. 3) | Identified `0.16 mm` alignment error, white marks, single-site scope (`[VERIFIED — PRIMARY SOURCE]`) — **Complete** |
| **3. Dataset Acquisition** | Obtain metadata, `.rds` tables & representative images | ETH Nextcloud WebDAV (`Agn94FpGxtKyLkd`) | `scripts/download_datasets.py`, `download_selected_sequences.py` | `100%` `meta/` & `res/` + `260` selected `reg/` sequences (`3,768` files) | Full `377.9 GiB` raw archive too large; selective subset verified (`[VERIFIED — LOCAL DATA]`) — **Complete** |
| **4. Metadata Inspection** | Verify schemas, plot linkage & cultivar/treatment counts | `data_leaf.rds`, `data_lesions.rds`, `experimental_design.csv`, `heading_date.csv` | Python `pyreadr`, `pandas` (`inspect_metadata.py`, Phase 3 audit) | Verified `1,029` leaves, `95` plots, `15` cultivars, `60,207` lesions | `dataset_2023` & `dataset_2024` `.rds` are byte-identical (`[VERIFIED — LOCAL DATA]`) — **Complete** |
| **5. Image Inspection** | Audit format, EXIF, dimensions & mask values | Raw `MPO` JPGs (`8`), aligned crops (`2,059`), masks (`2,055`) | Pillow `getexif().get_ifd(0x8769)`, NumPy | Verified `8192×5464` raw `+01:00` EXIF; stripped EXIF in crops; `{0,42,85,127,212,255}` | Discovered Frame-0 blue-plate artifact & `958/1,628` sub-threshold `85` pixels (`[VERIFIED — LOCAL DATA]`) — **Complete** |
| **6. Sequence Analysis** | Classify all `1,029` leaves into A–E usability tiers | `data_leaf.rds` (`11,768` obs) | Python `groupby('leaf_UID')` audit | `369` A1, `87` A2, `565` B, `4` C, `4` D; `2,023` pre-lesion obs | `456` transitioning leaves; only `5` never develop `n_lesion > 0` (`[VERIFIED — LOCAL DATA]`) — **Complete** |
| **7. Onset & Horizons** | Evaluate `H1/H3/H5/H7` statistical power & censoring | `data_leaf.rds`, `samples.csv`, `generate_labels.py` | Horizon distribution & censoring calculation | `H1` (`9.8%` pos, `<24 h` lag noise) rejected; `H3/H5/H7` feasible | Strict `<NA>` right-censoring; `598` zero-rust/pycnidia subset (`[VERIFIED — LOCAL DATA]`) — **Complete** |
| **8. Weather Audit** | Verify units, missingness, timezone & causal cutoffs | `weather_covariates.csv`, MeteoSwiss `KLO`/`PFA`, NASA POWER, ERA5 | `inspect_timeseries.py`, `align_weather.py` | `1,628 × 336 × 9` causal hourly tensors (`0` NaNs) | Confirmed `weather_covariates.csv` is UTC vs `+01:00` camera (`[VERIFIED — LOCAL DATA]`) — **Complete** |
| **9. IoT Audit** | Audit ETH IoT presence & external IoT datasets | Zenodo (`14989522`, `20092399`, `17398551`), Mendeley (`35wh56287y`, `c837v6p8ph`, `2tvpsht4s4`) | `inspect_timeseries.py`, `timeseries_audit_summary.json` | Verified Parma (`318 km`), Lecce (`1,091 km`), AgriDataValue | Zero ETH soil IoT; external IoT isolated to Track B (`[VERIFIED — LOCAL DATA]`) — **Complete** |
| **10. GitHub Audit** | Inspect upstream alignment, segmentation & tracking code | `research/source_links/sympathique-wheat/` (`d580937`) | Direct reading of `01`–`06`, `Processors/*`, `DatasetTools/*` | Documented exact `SymptomTracker.py` & `RoiAligner.py` logic | Confirmed zero forecasting/ML models in upstream repo (`[VERIFIED — SOURCE CODE]`) — **Complete** |
| **11. Data Quality Audit** | Identify shortcuts, leakage vectors & split protocols | `samples.csv`, `splits/*.csv`, `processed/rgb/` | `validate_dataset.py`, `pytest`, mask pixel audit | Verified `0` plot/leaf overlap; found `mask==85` sub-threshold issue | Dual plot-grouped + `2023->2024` split verified (`[VERIFIED — LOCAL DATA]`) — **Complete** |
| **12. Feasibility Verdict** | Assess pre-symptomatic forecasting validity | All evidence from Stages 1–11 | Multidisciplinary synthesis | Verdict: **Partially supports** (pre-lesion emergence, not molecular) | Revised research claim & title (`[INFERRED — SCIENTIFIC INTERPRETATION]`) — **Complete** |
| **13. Architecture** | Evaluate Vision, Weather, Fusion & QML components | Image sizes (`~6000×750`), `N=1,628` (`72` plots), `336×9` weather | Domain & capacity analysis | Designed Track A & Track B architectures | Model implementation deferred to Phase 4 (`[PROPOSED — NOT IMPLEMENTED]`) — **Complete** |
| **14. Exp. Design** | Specify baselines `E1`–`E7`, metrics & statistics | All verified splits & strata | Experimental protocol design | Defined 7 experiments, 5-seed protocol, calibration & tests | Execution scheduled for Phase 4 (`[PLANNED — FUTURE EXPERIMENT]`) — **Complete** |

---

## CHAPTER 3 — FOUNDATION PAPER DOCUMENTATION

### 3.1 Bibliographic Record
- **Title:** *High-Resolution Leaf Image Sequences with Geometric Alignment for Dynamic Phenotyping of Foliar Diseases* `[VERIFIED — PRIMARY SOURCE]`
- **Authors:** Jonas Anderegg (`ORCID: 0000-0002-3345-4696`) and Bruce A. McDonald, Plant Pathology Group, Institute of Integrative Biology, ETH Zurich, Switzerland.
- **Journal & Year:** *Scientific Data* (Nature Publishing Group), Vol. 13, Article 247, 2026 (epub `2026-01-23`; PMCID: `PMC12913674`; PMID: `41577730`).
- **Publication DOI / URL:** `10.1038/s41597-026-06567-y` (`https://pmc.ncbi.nlm.nih.gov/articles/PMC12913674/`).
- **Dataset DOI / Handle:** `10.3929/ethz-b-000739194` / `20.500.11850/739194` (CC BY 4.0).

### 3.2 Scientific Motivation, Field Design & Acquisition Methodology
Anderegg & McDonald created this dataset because canopy-level disease ratings conflate multiple resistance mechanisms (infection efficiency, latent period, lesion expansion, spore production), while fixed laboratory leaf-clamping cameras do not scale to field experiments (`[VERIFIED — PRIMARY SOURCE]`). To enable high-throughput field phenotyping of individual leaves across time:
- **Experimental Design:** Winter wheat plots were grown at ETH Lindau-Eschikon (`47.449°N, 8.682°E`, `520 m a.s.l.`, eutric cambisol) during the `2022–2023` and `2023–2024` seasons. Twenty registered European cultivars were planted in a replicated factorial design with four treatments (`0FI1`, `FI2`, `F0I`, `0F0I`), using a 10-strain *Z. tritici* artificial inoculum mixture alongside substantial natural *Z. tritici*, *Puccinia triticina* (brown rust), and *Puccinia striiformis* f.sp. *tritici* (yellow rust) pressure. Fifteen cultivars were imaged across 2–3 seasonal batches (Batch 1: penultimate leaves; Batches 2–3: flag leaves) (`[VERIFIED — PRIMARY SOURCE]`).
- **Imaging Hardware & Protocol:** Leaves were manually flattened against an acrylic glass base plate mounted on a custom 3D-printed spacer (`Plate.stl`, `Foot.stl`, `Lens Adapter 1/2.stl`) attached to a full-frame 45-MP mirrorless camera (Canon EOS R5, RF 35 mm f/1.8 IS Macro STM lens; `1/200 s` or `1/160 s`, `F7.1`, auto ISO `< 2000`, `+0.3/+0.7` EV, daylight WB, uniform operator shadow), yielding constant spatial resolution of `~0.03 mm/pixel` (`[VERIFIED — PRIMARY SOURCE]`).
- **Registration, Segmentation & Tracking:** White ink reference marks were applied manually along leaf margins at Frame 0 and detected using YOLOv8-pose (trained on 133 CVAT-annotated images). Frames were cropped (`2024`), rotated, and warped onto Frame 0 via Delaunay piecewise affine transformations (assisted by SIFT+RANSAC when needed). Separately, unwarped crops were segmented by deep learning models (`leaf-toolkit`, Zenkl et al., 2025) for semantic disorder classes and keypoint fruiting bodies/pustules, warped using the estimated transforms, and tracked across frames by watershed object overlap (`[VERIFIED — PRIMARY SOURCE]`, `[VERIFIED — SOURCE CODE]`).
- **Environmental Data & Validation:** On-site canopy temperature and RH were logged hourly (`weather_covariates.csv`), alongside heading dates (`heading_date.csv`) and 2022–2023 plot-level incidence/severity reference data. Manual landmark validation established a **median alignment error of `0.16 mm` (≈ 5 pixels)**, excluding severely misaligned or marker-washed-off segments (`[VERIFIED — PRIMARY SOURCE]`).

### 3.3 Paper Contribution vs. PhytoQ Relevance
In our technical assessment, the authors' core contribution is **a geometrically aligned field-phenotyping benchmark for post-onset symptom dynamics and quantitative resistance genetics**, NOT a pre-symptomatic forecasting benchmark (`[INFERRED — SCIENTIFIC INTERPRETATION]`). For PhytoQ, the dataset provides rare high-resolution longitudinal observations capturing the transition from `n_lesion == 0` to `n_lesion > 0` across 456 leaves (`[VERIFIED — LOCAL DATA]`), while imposing strict methodological constraints: mandatory masking of white ink dots, handling of mixed pathogen co-occurrence, single-site generalization limits, and reliance on external meteorological stations for precipitation/radiation/wind (`[INFERRED — SCIENTIFIC INTERPRETATION]`).

---

## CHAPTER 4 — DATASET ACQUISITION AND ORGANIZATION

### 4.1 Provenance, Access Mode & Remote vs. Local Footprint
- **Origin & Access:** Hosted on the ETH Zurich Research Collection (`10.3929/ethz-b-000739194`, item UUID `71c5b6be-74ff-4ef3-bf05-35bd92a628b4`), which points to a public Open-Access Nextcloud/WebDAV repository (`https://libdrive.ethz.ch/index.php/s/Agn94FpGxtKyLkd`, no login required, CC BY 4.0) (`[VERIFIED — PRIMARY SOURCE]`).
- **Total Remote Size vs. Local Constraints:** Full remote dataset size is `377.9 GiB` (`~405.80 GB` decimal: `raw/` `240.40 GB`, `processed/` `163.06 GB`, `meta/` `2.31 GB`, `models/` `23.39 MB`). Because local `C:` storage (`190 GB` free at Phase 1) could not safely hold `405.8 GB` alongside supplementary datasets, PhytoQ downloaded **100% of metadata and compiled `.rds` tables** (`1,029` leaves) plus **`3,768` verified files (`2.53 GB`)** covering all `260` selected longitudinal sequences' `result/piecewise/*.JPG` and `mask_aligned/piecewise/*.png` frames up to lesion onset, `8` raw 45-MP `.JPG` frames, and `10` sequences' `processed/ts/` samples (`[VERIFIED — LOCAL DATA]`). Unfetched folders (`raw/` 12,512 remaining 45-MP frames, `meta/markers/` 2.31 GB, `models/best.pt`, `771` unselected `reg/` sequences) remain publicly retrievable via `scripts/download_selected_sequences.py` (`[VERIFIED — SOURCE CODE]`).

![Figure 3: ETH Dataset Structure](figures/fig03_eth_dataset_structure.png)
*Figure 3 — Complete ETH Zurich 739194 directory architecture (`meta/`, `raw/`, `processed/{res,reg,ts}`) and linkage to PhytoQ constructed tables (Original Schematic verified against ETH libdrive & local files).*

### 4.2 Important File & Directory Inventory

| Item | What It Is | Why It Exists | What PhytoQ Uses It For | Status |
|---|---|---|---|---|
| `meta/experimental_design.csv` | `544 × 16` CSV of plot layout, genotype, fungicide & inoculation treatments | Links `plot_UID` to biological factors | Plot-grouped split stratification & confound control (`E3`) | `[VERIFIED — LOCAL DATA]` (100% local) |
| `meta/heading_date.csv` | `336 × 2` CSV (`plot_UID`, `hd`; `19` missing) | Records wheat heading date (phenology) | Optional phenological covariate | `[VERIFIED — LOCAL DATA]` (100% local) |
| `meta/weather_covariates.csv` | `12,073 × 3` hourly UTC CSV (`timestamp`, `mean_tmp`, `mean_rh`) | On-site canopy microclimate log | Primary weather time series (`eth_temp_c`, `eth_rh_pct`) | `[VERIFIED — LOCAL DATA]` (100% local) |
| `processed/res/dataset_2023/data_leaf.rds` | `11,768 × 25` compiled R DataFrame (`1,029` leaves) | Summarizes per-frame leaf area & symptom counts | Sequence selection, `t0`, `first_lesion_timestamp`, labels (`dataset_2024/` copy is byte-identical) | `[VERIFIED — LOCAL DATA]` (100% local) |
| `processed/res/dataset_2023/data_lesions.rds` | `209,892 × 39` compiled R DataFrame (`60,207` lesions) | Tracks individual lesion geometry/pycnidia over time | Audit reference only (not used as forecasting input) | `[VERIFIED — LOCAL DATA]` (100% local) |
| `processed/res/*/data_leaf_aug.rds`, `data_lesions_aug.rds` | Augmented R tibbles (`119 MB` total across `res/`) | `tbl_df` / `data.frame` containing nested list-column `design` | **Resolved root cause:** `librdata` rejects nested list-columns; all columns reconstructible via `data_leaf.rds` + `experimental_design.csv` | `[VERIFIED — LOCAL DATA]` |
| `raw/{2023,2024}/YYYYMMDD/*.JPG` | 45-MP Canon EOS R5 `MPO` RGB (`8192×5464`, `+01:00` EXIF) | Unprocessed field acquisitions | EXIF timezone verification (`8` local samples) | `[VERIFIED — LOCAL DATA]` (8/12,520 local) |
| `processed/reg/<leaf_UID>/result/piecewise/*.JPG` | Aligned leaf RGB crops (`0` EXIF, variable `W×H`) | Co-registers each leaf frame to Frame 0 | Primary visual input after leaf masking | `[VERIFIED — LOCAL DATA]` (`2,059` local across `260` seqs) |
| `processed/reg/<leaf_UID>/mask_aligned/piecewise/*.png` | Aligned 8-bit grayscale mask (`{0,42,85,127,212,255}`) | Warped semantic + keypoint symptom mask | **Strictly `mask > 0` silhouette masking only** | `[VERIFIED — LOCAL DATA]` (`2,055` local across `260` seqs) |
| `processed/reg/<leaf_UID>/roi/*.json`, `*.pkl` | `rotation_matrix` (`2×3`), `bounding_box` (4 pts), `PiecewiseAffineTransform` | Replays geometric registration | Alignment provenance verification | `[VERIFIED — LOCAL DATA]` (selective local) |
| `processed/ts/<leaf_UID>/instance_mask/*.png` | 8-bit grayscale watershed lesion ID mask (`0, 1, 2...`) | Tracks unique lesion instances across time | Audit reference (`41` local PNGs) | `[VERIFIED — LOCAL DATA]` (10 seqs local) |
| `processed/ts/<leaf_UID>/leaf_data/*.txt` | Per-frame 1-row CSV (`18` metrics) | Raw per-frame input compiled into `data_leaf.rds` | Verified 1:1 parity with `data_leaf.rds` | `[VERIFIED — LOCAL DATA]` (10 seqs local) |

### 4.3 Core Domain Identifiers
- **`exp_UID`:** Experiment code (`ESWW007` = 2023 harvest year; `ESWW009` = 2024 harvest year).
- **`plot_UID`:** Unique field plot (`{exp_UID}{plot_4digit}`, e.g., `ESWW0070020`). Primary anti-leakage grouping unit.
- **`leaf_UID`:** Unique tracked physical leaf (`{plot_UID}_{leaf_nr}`, e.g., `ESWW0070020_1`).
- **`lesion_UID`:** Unique tracked necrotic lesion across frames inside `data_lesions.rds`.
- **`genotype_name`:** Registered European wheat cultivar name (`15` cultivars imaged).
- **`trt`:** Factorial fungicide × inoculation code verified in `experimental_design.csv`: `0F0I` (No Fungicide, No Inoculation), `0FI1` (No Fungicide, Early Inoculation1), `F0I` (Fungicide, No Inoculation), `FI2` (Fungicide, Late Inoculation).

---

## CHAPTER 5 — IMAGE PROCESSING AND GEOMETRIC ALIGNMENT

![Figure 4: Original sympathique-wheat Pipeline](figures/fig04_sympathique_pipeline.png)
*Figure 4 — Upstream `sympathique-wheat` pipeline (`01_detect.py` through `06_track.py`) illustrating marker detection, cropping, piecewise affine alignment, symptom inference, mask warping, and watershed lesion tracking (Original Schematic verified against `sympathique-wheat` source code).*

### 5.1 Pipeline Stages & Mechanics (`sympathique-wheat`)
1. **Raw Image Acquisition:** 45-MP `8192×5464` `MPO` JPEGs captured at `~0.03 mm/px` with white ink alignment dots drawn on the leaf.
2. **White Marker Detection (`01_detect.py`):** `YOLO('models/best.pt')` detects white dots (`conf=0.3`), outputting normalized YOLO-pose coordinate files.
3. **2024 Cropping (`02_crop.py`):** Because 2024 images used refined marking/cropping (`RoiAligner2`), crops around the marker bounding rectangle are extracted first (`crop/`).
4. **ROI Alignment & Piecewise Affine Warping (`03_align_img.py`, `RoiAligner` / `RoiAligner2`):** Rotates each frame so the marker bounding box is horizontal (`0°`), extracts the ROI, matches white keypoints across frames (supplemented by SIFT + RANSAC on leaf-masked crops in 2024), builds a Delaunay triangulation, and warps Frames `2..T` onto Frame 1 via `skimage.transform.PiecewiseAffineTransform`.
5. **Symptom Inference & Mask Alignment (`04_predict.py`, `05_align_msk.py`, `MaskAligner.py`):** Runs `leaf-toolkit` on unwarped crops, combines semantic (`0..4`) and keypoint (`5, 6`) masks, removes points before warping, warps regions and keypoints separately via `tform_piecewise`, and rescales classes by `* 255 / 6`.
6. **Watershed Lesion Tracking (`06_track.py`, `SymptomTracker.py`):** Extracts `mask == 85`, removes objects `< 500 px`, applies morphological dilate/erode, restricts to the keypoint polygon `leaf_mask`, applies watershed with `size_th=1000`, pastes undetected lag lesions (`overlap < 0.1`), and writes `leaf_data/*.txt` and `instance_mask/*.png`.

### 5.2 Significance of Alignment for Longitudinal Analysis & Residual Errors
- **Why Alignment Matters:** Without co-registration, leaf curvature, wind/hand repositioning, and camera tilt prevent comparing the same leaf tissue region across days (`[VERIFIED — PRIMARY SOURCE]`).
- **Significance of `0.16 mm` (~5 px) Median Error:** A 5-pixel drift is small relative to `>= 1,000 px` necrotic lesions (~`0.9 mm²`), making lesion-level tracking viable, **but too coarse for pixel-by-pixel differencing or tracking `7 px` rust pustules directly** (`[VERIFIED — PRIMARY SOURCE]`). Moreover, Frame 1 (`tform=None`) retains raw unwarped background (blue acrylic plate in 2024) whereas Frames `2+` are warped onto zero-padded canvases—requiring PhytoQ's leaf masking (`[VERIFIED — LOCAL DATA]`).

---

## CHAPTER 6 — SYMPTOM AND ANNOTATION DOCUMENTATION

### 6.1 Mask Pixel Encoding & Derived Counters
Verified directly against `MaskAligner.py` (lines 38–117) and `SymptomTracker.py` (lines 172–348) (`[VERIFIED — SOURCE CODE]`):

| Pixel Value | Formula (`k * 255 / 6`) | Meaning | Extracted Leaf Metric & Exact Source Rule | Leakage Risk if Fed as Model Input |
|---:|---|---|---|---|
| `0` | `0` | Non-leaf background / outside ROI | Excluded from `la_tot = H*W - count(mask==0)` | **Safe** if used solely as binary `mask > 0` silhouette |
| `42` | `1 × 255/6` | Healthy green leaf tissue | `la_healthy = count(mask==42)` | **HIGH LEAKAGE** — encodes classifier decision |
| `85` | `2 × 255/6` | Necrotic lesion tissue | Watershed objects `>= 1000 px` inside keypoint polygon $\rightarrow$ `n_lesion`; `placl = count(85 or 212) / (la_tot - la_insect)` | **CRITICAL LEAKAGE** — `958/1,628` pre-lesion masks already hold sub-threshold/edge `85` pixels! |
| `127` | `3 × 255/6` | Insect damage | `la_insect = count(mask==127)` | **HIGH LEAKAGE** — non-target damage mask |
| `170` | `4 × 255/6` | Powdery mildew (`leaf-toolkit` `POWDERY_MILDEW = 4`; `0` px in cohort) | Defined in `leaf-toolkit`, `0` occurrences across `1,628` masks | **HIGH LEAKAGE (ZERO COHORT COUNT)** |
| `212` | `5 × 255/6` | *Z. tritici* pycnidia | `n_pycn = count(mask==212)` | **HIGH LEAKAGE** — direct fungal fruiting body cue |
| `255` | `6 × 255/6` | Rust pustules | `n_rust = len(filter_points(mask==255, min_distance=7))` | **HIGH LEAKAGE** — direct rust symptom cue |

### 6.2 Automatically Detected Symptoms vs. Biological Infection
- **`first_lesion_timestamp` Definition:** Earliest observation in `data_leaf.rds` where `n_lesion > 0` (`[VERIFIED — SOURCE CODE]`, `select_sequences.py`).
- **Critical Distinction:** `n_lesion == 0` does **not** mean "pathogen-free." Specifically: (1) fungal latent periods span days before macroscopic necrosis; (2) `249 / 461` Frame-0 leaves already have `la_damaged > 0`; and (3) our audit across all `1,628` Phase 2 masks revealed **`958` masks (`58.8%`) contain raw `mask == 85` pixels** (`201` have `>= 1,000` total `85`-pixels, max `8,872`) excluded from `n_lesion` because individual blobs were `< 500/1000 px` or lay outside the keypoint polygon `leaf_mask` (`[VERIFIED — LOCAL DATA]`).
- **Anti-Leakage Rule:** `mask_aligned` class IDs (`42..255`) must **never** be passed to any PhytoQ forecasting model; only `leaf_mask = (mask > 0)` is used to zero out background (`[VERIFIED — LOCAL DATA]`).

---

## CHAPTER 7 — TEMPORAL DATASET AUDIT

### 7.1 Quantitative Audit Across All `1,029` Sequences (`data_leaf.rds`)
Computed directly via read-only Python query on `data_leaf.rds` and `experimental_design.csv` (`[VERIFIED — LOCAL DATA]`):
- **Totals:** `11,768` observations, `1,029` `leaf_UID`s, `95` `plot_UID`s, `15` cultivars, `60,207` tracked lesions (`209,892` lesion rows).
- **Years:** `2023` = `385` sequences (`5,312` obs); `2024` = `644` sequences (`6,456` obs).
- **Treatments:** `0FI1` (`584`), `FI2` (`258`), `F0I` (`119`), `0F0I` (`68`).
- **Diseases:** `1,024` leaves ever have `n_lesion > 0`; `1,022` ever have `n_rust > 0`; `1,022` ever have `n_pycn > 0`; `1,019` exhibit mixed rust + necrotic lesions.
- **Sequence Lengths & Timing:**
  $$\bar{n}_{\text{obs}} = 11.44 \pm 3.35 \quad (\text{median } 11.0,\ \min 1,\ \max 18)$$
  $$\overline{\Delta t}_{\text{seq}} = 13.68 \pm 3.63\text{ d} \quad (\text{median } 13.98\text{ d},\ \max 19.88\text{ d}), \quad \overline{\Delta t}_{\text{step}} = 31.45 \pm 26.24\text{ h} \quad (\text{median } 23.93\text{ h})$$

### 7.2 Mutually Exclusive Sequence Classification & Right-Censoring

| Class | Criterion (`data_leaf.rds`, `N = 1,029`) | Count | Share | Notes |
|---|---|---:|---:|---|
| **A1** | `n_lesion[0] == 0`, transitions to `n_lesion > 0`, `n_pre_lesion_obs >= 2` | **369** | 35.9% | Multi-frame pre-lesion trajectories (`317` have `>=3`, `183` have `>=5`) |
| **A2** | `n_lesion[0] == 0`, transitions to `n_lesion > 0`, `n_pre_lesion_obs == 1` | **87** | 8.5% | Single pre-lesion frame before onset |
| **B** | `n_lesion[0] > 0` (already necrotic at Frame 0) | **565** | 54.9% | Excluded from onset forecasting |
| **C** | `n_lesion == 0` throughout & `n_obs >= 2` (never-lesion controls) | **4** | 0.4% | **Right-censored** (`ESWW0070023_10`, `ESWW0070141_4`, `ESWW0090132_6`, `ESWW0090214_4`) |
| **D** | `n_obs == 1` (single observation only) | **4** | 0.4% | Unusable (`ESWW0090053_1`, `ESWW0090057_4`, `ESWW0090066_3`, `ESWW0090129_8`) |
| **E** | Unusable timestamps or unmatched plots | **0** | 0.0% | Zero missing metadata links |

**Right-Censoring Explained:** For the 4 multi-frame leaves in Category C (`35` observations in the Phase 2 subset), `first_lesion_timestamp` is unobserved before monitoring stopped at `t_end`. If `(t_end - t0) < H`, whether a lesion emerged within `H` days is **unknown (right-censored)** and must be coded `<NA>`, never `0`.

![Figure 5: Sequence Classification & Sub-Symptom Filtering](figures/fig05_sequence_classification.png)
*Figure 5 — Left: Mutually exclusive classification of all `1,029` ETH sequences (`A1/A2/B/C/D`). Right: Pre-lesion origin counts across full `1,029`-sequence pool (`2,023`), Phase 2 `260`-sequence subset (`1,628`), strictly `0`-rust/`0`-pycnidia subsets (`814` and `598`), and `la_damaged == 0` origins (`326`) (Original Figure from verified `data_leaf.rds` & `samples.csv` audits).*

---

## CHAPTER 8 — PRE-LESION FORECASTING FEASIBILITY

### 8.1 Exact Label Formulation Implemented in `scripts/generate_labels.py`
Let $t_0$ denote an eligible pre-lesion observation (`n_lesion_at_t0 == 0` and $t_0 < t_{\text{lesion}}$ when `has_future_lesion == True`), $t_{\text{lesion}}$ the earliest `n_lesion > 0` timestamp, $t_{\text{end}}$ the final observed timestamp of the leaf sequence, $\Delta t_{\text{les}} = (t_{\text{lesion}} - t_0)/86400$, and $\Delta t_{\text{end}} = (t_{\text{end}} - t_0)/86400$. Directly verified from `assign_horizon_label()` in `scripts/generate_labels.py` (`[VERIFIED — SOURCE CODE]`):

$$
Y_H(t_0) =
\begin{cases}
1, & \text{if } \texttt{has\_future\_lesion} \land 0 < \Delta t_{\text{les}} \le H \quad (\texttt{observed\_positive}) \\
0, & \text{if } \texttt{has\_future\_lesion} \land \Delta t_{\text{les}} > H \quad (\texttt{observed\_negative\_future\_lesion\_after\_horizon}) \\
0, & \text{if } \neg \texttt{has\_future\_lesion} \land \Delta t_{\text{end}} \ge H \quad (\texttt{observed\_negative\_no\_lesion\_full\_followup}) \\
\texttt{<NA>}, & \text{if } \neg \texttt{has\_future\_lesion} \land \Delta t_{\text{end}} < H \quad (\texttt{censored\_insufficient\_followup})
\end{cases}
$$

**Why `generate_labels.py` uses exact `float(k)` day differences (`<= H`):** Unlike day-rounded labels, exact timestamp arithmetic prevents off-by-one boundary shifts across morning vs. afternoon field campaigns (`[VERIFIED — SOURCE CODE]`).

![Figure 6: Pre-Lesion Forecasting Timeline](figures/fig06_forecasting_timeline.png)
*Figure 6 — Exact pre-lesion origin definition (`t0`), horizon evaluation (`H3/H5/H7`), right-censored `<NA>` tail handling, and interval-censoring uncertainty `(t_last_zero, t_lesion]` (Original Schematic).*

### 8.2 Full Pool (`1,029` Seq) vs. Selected Subset (`260` Seq) vs. Strictly Symptom-Free Strata
We strictly separate all four cohorts (`[VERIFIED — LOCAL DATA]`):

| Cohort & Origin Scope | Horizon | Positive (`1`) | Negative (`0`) | Neg (No-Lesion Ctrl) | Censored (`<NA>`) | Total Valid | Positive Rate |
|---|---|---:|---:|---:|---:|---:|---:|
| **All `1,029` seqs** (`2,023` pre-lesion, `461` leaves, `81` plots) | **H1 (1d)** | 197 | 1,819 | 29 | 7 | 2,016 | **9.77%** *(Rejected)* |
| **All `1,029` seqs** (`2,023` pre-lesion) | **H3 (3d)** | 817 | 1,191 | 21 | 15 | 2,008 | **40.69%** |
| **All `1,029` seqs** (`2,023` pre-lesion) | **H5 (5d)** | 1,245 | 756 | 14 | 22 | 2,001 | **62.22%** |
| **All `1,029` seqs** (`2,023` pre-lesion) | **H7 (7d)** | 1,507 | 489 | 9 | 27 | 1,996 | **75.50%** |
| **All `1,029` strictly `0`-rust/`0`-pycn** (`814` origins) | **H1 / H3 / H5 / H7** | 54 / 165 / 328 / 456 | 757 / 645 / 479 / 350 | 10 / 9 / 6 / 5 | 3 / 4 / 7 / 8 | 811 / 810 / 807 / 806 | 6.66% / **20.37%** / **40.64%** / **56.58%** |
| **Phase 2 `260`-seq subset** (`1,628` origins, `72` plots) | **H3 (3d)** | **596** | **1,018** | 21 | **14** | **1,614** | **36.93%** |
| **Phase 2 `260`-seq subset** (`1,628` origins, `72` plots) | **H5 (5d)** | **998** | **609** | 14 | **21** | **1,607** | **62.10%** |
| **Phase 2 `260`-seq subset** (`1,628` origins, `72` plots) | **H7 (7d)** | **1,224** | **378** | 9 | **26** | **1,602** | **76.40%** |
| **Phase 2 strictly `0`-rust/`0`-pycn** (`598` origins) | **H3 / H5 / H7** | **86 / 236 / 342** | **509 / 356 / 249** | — | **3 / 6 / 7** | **595 / 592 / 591** | **14.45% / 39.86% / 57.87%** |

### 8.3 Why H1 Was Rejected & Interval-Censoring Verdict
1. **Why H1 Was Rejected:** The median inter-frame imaging gap is `23.93 h` (`mean 31.45 h`, `p95 = 72.55 h`), and the median interval immediately preceding `first_lesion_timestamp` in the 256 transitioning sequences is **`24.34 h`** (`p90 = 45.47 h`, `max = 119.69 h`). A `24 h` (`H1`) horizon therefore has extreme label noise (only `6.66%` positive in strictly symptom-free origins) and reflects imaging schedule timing rather than biological progression (`[VERIFIED — LOCAL DATA]`).
2. **Interval Censoring & Latent Infection Uncertainty:** Because leaves are photographed ~daily rather than continuously, true morphological necrosis emerges inside $(t_{\text{last\_zero}}, t_{\text{lesion}}]$. Consequently, PhytoQ forecasts **future observed visible lesion emergence** (`n_lesion > 0`), NOT exact molecular infection onset (`[INFERRED — SCIENTIFIC INTERPRETATION]`).

![Figure 7a (Empirical): Disease Emergence Timeline & Class Distributions](../data/processed/statistics/figures/class_distributions.png)
*Figure 6B — Empirical Phase 2 horizon class distributions (`H3`, `H5`, `H7`) across plot-grouped `train` (`1,142`), `validation` (`244`), and `test` (`242`) splits (PhytoQ Empirical Output from `scripts/generate_visualizations.py`).*

---

## CHAPTER 9 — ENVIRONMENTAL DATA DOCUMENTATION

### 9.1 On-Site ETH Weather & External MeteoSwiss Enrichment
- **On-Site (`weather_covariates.csv`):** `12,073` hourly rows (`2022-11-08 15:00` to `2024-07-19 14:00` UTC), capturing `mean_tmp` (`-13.24` to `40.60 °C`) and `mean_rh` (`22.31` to `100.00%`). Contains **0 missing values during both active 2023 and 2024 growing seasons** (`1` expected off-season gap of `2,784 h`, `2023-07-14` to `2023-11-07`). Midnight rows omit `00:00:00`, requiring `pd.to_datetime(..., format="mixed")` (`[VERIFIED — LOCAL DATA]`).
- **MeteoSwiss OGD-SMN (`KLO`, `11.49 km` away; `PFA`, `9.72 km` away):** `KLO` provides `15,049` gap-free hourly UTC rows (`0` missing across all 7 key meteorological covariates) supplying rainfall, solar radiation, dew point, station pressure, and wind speed absent from ETH's on-site logger (`[VERIFIED — LOCAL DATA]`).

### 9.2 Timezone Synchronization & Strict Causal Window Construction
Verified via raw Canon EOS R5 EXIF IFD `0x8769` (`OffsetTime: +01:00`, `OffsetTimeOriginal: +01:00`) and diurnal solar radiation alignment against `KLO` (`[VERIFIED — LOCAL DATA]`, `[VERIFIED — SOURCE CODE]`):
- **UTC Conversion:** $\text{t0\_utc} = t_0 - 1\text{ hour}$ (`scripts/construct_samples.py`, line 75).
- **Causal Cutoff (`scripts/align_weather.py`, lines 77–86):**
  $$\text{window\_end\_utc} = \lfloor \text{t0\_utc} \rfloor_{\text{1h}} - 1\text{ hour}$$
  - **7-day window (`168` rows):** $[\text{window\_end\_utc} - 167\text{ h},\ \text{window\_end\_utc}]$
  - **14-day window (`336` rows):** $[\text{window\_end\_utc} - 335\text{ h},\ \text{window\_end\_utc}]$
- **Why Hourly Data Is Retained:** Daily averaging destroys diurnal relative-humidity spikes (`>= 90% RH` night dew/splash windows coinciding with permissive temperature) that drive fungal spore germination (`[INFERRED — SCIENTIFIC INTERPRETATION]`).
- **Verified Completeness:** Across all `1,628 × 336 = 547,008` window rows, **all 9 variables** (`eth_temp_c`, `eth_rh_pct`, `klo_temp_c`, `klo_rh_pct`, `klo_dewpt_c`, `klo_precip_mm`, `klo_solar_wm2`, `klo_pressure_hpa`, `klo_wind_ms`) have **`0` missing values (`0.0%`)** and `0` timestamps `>= floor(t0_utc, 'h')` (`[VERIFIED — LOCAL DATA]`).

![Figure 7: Weather Synchronization Diagram](figures/fig07_weather_sync.png)
*Figure 7 — Timezone conversion (`+01:00` CET to UTC) and strict causal hourly window construction (`168 h` and `336 h`) merging ETH on-site canopy weather with MeteoSwiss `KLO` (Original Schematic verified against `align_weather.py`).*

![Figure 7B (Empirical): Example 14-Day Weather Sequences](../data/processed/statistics/figures/sample_14d_weather_sequences.png)
*Figure 7B — Empirical 14-day (`336 h`) strictly causal hourly weather trajectories (`hours_before_t0 < 0`) for 2023 and 2024 sample origins (PhytoQ Empirical Output from `scripts/generate_visualizations.py`).*

---

## CHAPTER 10 — IoT DATA INVESTIGATION

### 10.1 Measurement Taxonomy (Strict Provenance Separation)
1. **Actual In-Situ Sensors:** Physical probes installed at the plant/plot (ETH `mean_tmp`/`mean_rh` canopy logger; Parma & Lecce soil probes).
2. **Nearby Weather Stations:** Federal ground stations (`MeteoSwiss KLO` `11.49 km`, `PFA` `9.72 km` from ETH).
3. **Modelled Reanalysis:** Gridded atmospheric/land models (`Open-Meteo ERA5` `0–7 cm` soil temp/moisture at `~9–28 km` grid, `NASA POWER`). **Not in-situ IoT.**
4. **Derived Proxies:** Rule-based calculations (e.g., thresholded RH leaf-wetness estimates; **not** measured).

### 10.2 Supplementary IoT Dataset Audit & Track B Decision
ETH 739194 has **zero** in-situ soil moisture, soil pH, EC, or leaf wetness sensors (`[VERIFIED — LOCAL DATA]`). All six external IoT datasets audited locally cannot be fused with ETH wheat leaves:
- **AgriDataValue (`10.5281/zenodo.14989522`, CC BY 4.0):** EU grapevine daily weather + mildew labels. Contains `1,511` real rows (`2020–2024`) **mixed in the archive with `6,044` Gaussian Copula / Gaussian-noised synthetic rows** (`[VERIFIED — LOCAL DATA]`). Incompatible with ETH (different crop, daily-only, no soil, no RGB), but valid for **Track B** using strictly `*_original_*` files.
- **Parma Tomato LoRaWAN (`10.17632/35wh56287y.2`, CC BY 4.0):** `10,964` env + `32,668` 20 cm soil rows (`10 min`, Summer 2023), **`318.28 km`** from ETH, tomato crop, zero disease labels (`[VERIFIED — LOCAL DATA]`). Track B sensor-encoder validation only.
- **Lecce Multi-Sector Irrigation (`10.17632/c837v6p8ph.2`, CC BY 4.0):** `47,068` rows across 5 zones (`10 min`, Feb–Sep 2025), **`1,090.98 km`** from ETH, real soil moisture/pH/EC + Open-Meteo weather; `DATA_DICTIONARY.md` flags `80.9%–91.9%` platform-interpolated (`is_raw=False`) rows (`[VERIFIED — LOCAL DATA]`). Track B sensor-encoder validation only.
- **Greenhouse IoT (`10.17632/2tvpsht4s4.1`), HRZSI (`10.5281/zenodo.20092399`), SKILIKET (`10.5281/zenodo.17398551`):** Rejected (clock anomalies `2026-04-23` with `42,383` invalid timestamps; oil palm; 9-day campus sensor) (`[VERIFIED — LOCAL DATA]`).

**Decision:** Maintain a strictly decoupled **Track B** for standalone real-only IoT temporal benchmarking; **never** fabricate cross-site ETH+IoT multimodal rows (`[INFERRED — SCIENTIFIC INTERPRETATION]`).

---

## CHAPTER 11 — GITHUB REPOSITORY AND SOURCE CODE AUDIT

Inspected directly at `research/source_links/sympathique-wheat/` (`https://github.com/and-jonas/sympathique-wheat`, commit `d580937`) (`[VERIFIED — SOURCE CODE]`).

### 11.1 Script-by-Script Audit (`01_detect.py` – `06_track.py`)

| Script | What & Why | Consumes | Processing Performed | Produces | Downstream Consumer | PhytoQ Status |
|---|---|---|---|---|---|---|
| `01_detect.py` | Detects manual white ink dots via YOLOv8-pose | `raw/{2023,2024}/*/*.JPG`, `models/best.pt` | Batched `model.predict(conf=0.3, save_txt=True)` | `runs/pose/predict/labels/*.txt` | `02_crop.py`, `03_align_img.py` | **Not needed** (we use published `reg/` outputs) |
| `02_crop.py` | Crops `2024` raw images around marker bbox | `raw/2024/*`, YOLO labels | `RoiAligner2(..., path_leaf_masks=None)` | `processed/<uid>/crop/*.JPG` | `04_predict.py` | **Not needed** |
| `03_align_img.py` | Geometrically co-registers leaf frames to Frame 1 | `raw/`, YOLO labels (+ leaf masks in 2024) | `RoiAligner` (2023) / `RoiAligner2` (2024): Delaunay piecewise affine + SIFT/RANSAC | `result/piecewise/*.JPG`, `roi/*.json`, `*.pkl` | `05_align_msk.py`, `06_track.py` | **Reuses outputs** (`result/piecewise/*.JPG`) |
| `04_predict.py` | Predicts semantic & keypoint symptom masks | `processed/ESWW*/crop` | Calls external `leaf.inference.Predictor` (`leaf-toolkit`) | `predictions/symptoms_{seg,det}/pred/*.png` | `05_align_msk.py`, `03` (2024) | **Blocked/Not run** (`leaf-toolkit` external); **reuses published masks** |
| `05_align_msk.py` | Warps unaligned masks to aligned Frame-1 canvas | `symptoms_seg/pred`, `symptoms_det/pred`, `roi/*.pkl` | `MaskAligner.transform_mask()`: separates points & regions, warps, scales `*255/6` | `mask_aligned/piecewise/*.png` | `06_track.py` | **Reuses outputs** (`mask > 0` silhouette only) |
| `06_track.py` | Tracks watershed lesions & exports leaf tables | `mask_aligned/piecewise`, `result/piecewise`, `keypoints` | `SymptomTracker`: `size_th=500/1000`, polygon mask, lag pasting (`overlap<0.1`) | `leaf_data/*.txt`, `lesion_data/`, `instance_mask/*.png` | Compiled into `data_leaf.rds` | **Reuses `data_leaf.rds`** as onset ground truth |

### 11.2 Core Classes & Distinction From PhytoQ Code
- **`RoiAligner` / `RoiAligner2` (`Processors/RoiAligner.py`):** Manages rotation, bounding-box cropping, point matching, and `PiecewiseAffineTransform` estimation.
- **`MaskAligner.transform_mask` (`Processors/MaskAligner.py`):** Warps segmentation masks and keypoints cleanly into `{0, 42, 85, 127, 170, 212, 255}`.
- **`SymptomTracker` (`Processors/SymptomTracker.py`):** Computes `la_tot`, `la_damaged`, `n_pycn`, `n_rust`, `n_lesion`, `placl`, and tracks lesion IDs over time.
- **`LeafDataset` / `KeypointEditor` (`DatasetTools/LeafImageSeries.py`):** Interactive inspection and manual keypoint correction toolkit (not executed; `testing_class.py` contains hardcoded author path `C:/Users/anjonas/PycharmProjects/sympathique-wheat`).
- **Critical Boundary:** `sympathique-wheat` contains **zero** predictive forecasting models, weather encoders, splits, or quantum code. All PhytoQ pipeline scripts (`scripts/*.py`) and validation tests (`tests/*.py`) are original PhytoQ implementations (`[VERIFIED — SOURCE CODE]`).

---

## CHAPTER 12 — DATA QUALITY AND DATA LEAKAGE AUDIT

![Figure 8: Data Leakage Prevention](figures/fig08_leakage_prevention.png)
*Figure 8 — Four verified data leakage/shortcut hazards and PhytoQ's dual plot-grouped + cross-year splitting protocol (`0` plot & `0` leaf overlap) (Original Schematic).*

![Figure 8B (Empirical): Leaf-Masked RGB & Mask QC](../data/processed/statistics/figures/sample_rgb_masks_qc.png)
*Figure 8B — Empirical pre-lesion leaf-masked RGB crops and aligned segmentation masks showing background artifact removal across splits (PhytoQ Empirical Output from `scripts/generate_visualizations.py`).*

1. **Frame-0 Non-Black Background / 2024 Blue Acrylic Plate:** Discovered visually via contact sheets (`[VERIFIED — LOCAL DATA]`). In `samples.csv`, `260` samples (`250` Frame-0 + `10` later frames) had `> 5%` non-black background (blue plate in 2024; unwarped crop border in 2023). **Mitigation:** `preprocess_images.py` zeros all `mask == 0` pixels; verified visually in `qc_preprocessing_contact_sheet.png`.
2. **White Ink Reference Marks:** Present on every leaf (`mean 0.3304%`, `max 2.2841%` of leaf pixels). **Mitigation status:** Quantified in `samples.csv`; **deterministic white-mark masking in the PyTorch loader is required in Phase 4** (careful not to confuse pale chlorosis with ink dots—see Section 22).
3. **Sub-Threshold `mask == 85` Pixels (`958 / 1,628` Masks):** Discovered during Phase 3 verification (`[VERIFIED — LOCAL DATA]`). Never feed `mask_aligned` class values into models; binarize strictly to `mask > 0`.
4. **Leaf & Plot Leakage:** Random frame splitting leaks leaf identity (up to `15` pre-lesion frames/leaf) and plot microclimate/cultivar/inoculum. **Mitigation:** Strict `plot_UID`-grouped split (`train` `1,142` / `44` plots, `val` `244` / `10` plots, `test` `242` / `18` plots) + `2023` (`936`, `28` plots) vs `2024` (`692`, `44` plots) cross-year test; verified `0` overlap in `test_splits.py` and `validate_dataset.py` (`[VERIFIED — SOURCE CODE]`).
5. **Weather UTC Shift (`+01:00` vs UTC):** Fixed via `t0_utc = t0 - 1h` and `floor(t0_utc, 'h') - 1h` cutoff (`0` violations across `547,008` rows).
6. **Censoring, Imbalance & Geography:** `<NA>` censoring preserved; `PR-AUC`/calibration prioritized over accuracy; single-site scope explicitly disclosed.

---

## CHAPTER 13 — METHODOLOGICAL DECISIONS AND WHY WE MADE THEM

| Decision | Reason | Alternatives Considered | Supporting Evidence | Consequence for PhytoQ |
|---|---|---|---|---|
| **Select ETH 739194 as primary RGB dataset** | Only open-access dataset with near-daily aligned individual-leaf RGB transitions & canopy weather | Mendeley Pomegranate (`7 d` lag, fruit, Excel date bug); Zenodo `22769969` (no raw RGB) | `dataset_compatibility_matrix.csv`, `data_leaf.rds` (`1,029` leaves) | Anchors Track A on wheat foliar diseases |
| **Reframe task as Pre-Lesion Emergence Forecasting** | Latent infection dates (`qPCR`) and large persistent healthy controls (`5/1,029`) are absent | Binary healthy-vs-diseased classification (severely imbalanced & non-causal) | `456` transitioning leaves; `1,628` pre-lesion origins | Honest, peer-reviewable problem formulation |
| **Choose `H3, H5, H7` & Reject `H1`** | `~24.3 h` median onset interval lag invalidates `H1` (`9.77%` / `6.66%` pos) | `H1` (`1d`) or multi-week `H14` (exceeds `13.98 d` median sequence span) | Horizon feasibility audit across all `2,023` & `1,628` origins | Clean multi-horizon hazard prediction |
| **Retain `1 h` weather (`168 h` / `336 h`)** | Fungal infection depends on hourly temp × RH × rain coincidence | Daily averages (loses nocturnal dew/humidity spikes) | `weather_statistics.csv` (`0` NaNs across `547,008` rows) | `336×9` causal hourly input tensors |
| **Enforce `plot_UID` + Cross-Year splits** | Prevents leaf morphology & plot microclimate/inoculum memorization | Random frame split or `leaf_UID`-only split | `split_summary.json` (`0` plot/leaf overlap) | Realistic out-of-plot & out-of-year generalization |
| **Mask `mask==0` bg & white marks; keep aspect-preserving patches** | Eliminates Frame-0 blue-plate shortcut & preserves `0.03 mm/px` texture (`~6000×750`) | Naive `224×224` resizing (blurs early symptoms) or raw unmasked crops | `qc_preprocessing_contact_sheet.png`, `samples.csv` dims | Clean visual inputs without artificial shortcuts |
| **Use `ResNet-18`/`EfficientNet-B0` + `GRU`/`TCN`** | Strong inductive bias for `N=1,628` across `72` plots | From-scratch ViT / large hourly Transformer (high overfit risk) | Sample & plot count audit | Strong classical baselines before complexity |
| **Isolate Quantum Attention to `d=4..8` bottleneck & match classical control** | NISQ/simulator qubit limits (`4–8` qubits) & strict scientific falsifiability | Direct high-dim quantum encoding (infeasible) or uncompared VQC claims | QML capacity constraints | Prevents unverified quantum advantage claims |
| **Decouple IoT datasets into Track B** | Zero ETH soil IoT; Parma (`318 km`) & Lecce (`1,091 km`) are incompatible crops/years | Cross-site synthetic/nearest-date join (invalid fabrication) | `timeseries_audit_summary.json` | Preserves scientific integrity |

---

## CHAPTER 14 — PROPOSED PHYTOQ ARCHITECTURE

### 14.1 Track A — ETH Wheat RGB + Causal Meteorology (`[PROPOSED — NOT IMPLEMENTED]`)

![Figure 9: Proposed Track A Architecture](figures/fig09_track_a_architecture.png)
*Figure 9 — Proposed Track A Architecture integrating aspect-preserving leaf-masked RGB patches with causal `336×9` hourly meteorology via intermediate cross-attention and multi-horizon prediction heads (`[PROPOSED — NOT IMPLEMENTED]`, Original Schematic).*

1. **RGB Preprocessing & Tiling:** Load leaf-masked crop $I_t \in \mathbb{R}^{3 \times H \times W}$ ($t \le t_0$), apply white-mark masking, extract $P$ fixed-aspect leaf tiles (e.g., $512 \times 512$ sliding crops covering foreground `leaf_mask > 0`, dropping empty border tiles).
2. **Vision Backbone:** Pretrained `ResNet-18` / `EfficientNet-B0` encodes each tile $p \in \{1..P\}$; gated attention pooling aggregates tile vectors into leaf representation $v_t \in \mathbb{R}^{d_v}$ ($d_v = 128$ or $256$). For multi-frame sequences ($t_{-k} \dots t_0$), a temporal encoder produces sequence states.
3. **Weather Preprocessing & Temporal Encoder:** Standardize the causal matrix $W_{t_0} \in \mathbb{R}^{336 \times 9}$ strictly using **training-split mean/std**; encode via a 2-layer `GRU` or `1D-TCN` into hourly hidden states $H \in \mathbb{R}^{T' \times d_w}$ ($T'=336$ or 6h-strided $T'=56$, $d_w = 64$ or $128$).
4. **Intermediate Cross-Modal Fusion & Temporal Attention:** Project $v_{t_0}$ into query $q = W_q v_{t_0} \in \mathbb{R}^{d_k}$ and weather states $H$ into keys/values. Compress context vector into bottleneck $z \in \mathbb{R}^{d}$ ($d \in \{4, 6, 8\}$) for paired classical vs. quantum temporal attention (`Chapter 15`).
5. **Multi-Horizon Heads & Loss:** Three parallel sigmoid heads $\hat{p}_3, \hat{p}_5, \hat{p}_7 = \sigma(f_{\text{head}}([v_{t_0}; w_{\text{attn}}]))$ trained with masked binary cross-entropy / focal loss (ignoring `<NA>` censored entries per horizon):
   $$\mathcal{L} = \sum_{H \in \{3, 5, 7\}} \frac{1}{|M_H|} \sum_{i \in M_H} \ell_{\text{BCE/Focal}}\big(y_{i,H}, \hat{p}_{i,H}\big)$$

### 14.2 Track B — Independent IoT Temporal Benchmark (`[PROPOSED — NOT IMPLEMENTED]`)

![Figure 10: Proposed Track B Architecture](figures/fig10_track_b_architecture.png)
*Figure 10 — Proposed Track B Architecture for independent temporal/quantum attention validation on real-only IoT time series without cross-site fusion to ETH wheat leaves (`[PROPOSED — NOT IMPLEMENTED]`, Original Schematic).*

Consumes strictly real-only `AgriDataValue` (`1,511` daily rows $\rightarrow$ mildew classification), `Parma` (`32,668` soil rows), and `Lecce` (`is_raw=True` subset $\rightarrow$ 24h soil moisture/EC forecasting) using chronological block splits and the identical `GRU`/`TCN` + classical-vs-quantum temporal attention module.

---

## CHAPTER 15 — QUANTUM MACHINE LEARNING DESIGN

![Figure 11: Classical vs Quantum Attention](figures/fig11_classical_vs_quantum_attention.png)
*Figure 11 — Parameter-matched bottleneck comparison between Classical Attention (`E5`) and a `4–8` qubit Variational Quantum Circuit (`E6`) (`[PROPOSED — NOT IMPLEMENTED]`, Original Schematic).*

1. **Why Raw Images Cannot Enter a Small Quantum Circuit:** A single `6000 × 750 × 3` RGB crop contains `~1.35 × 10^7` scalars, and `336 × 9` weather holds `3,024` scalars. Near-term NISQ/state-vector simulation scales exponentially ($2^n$) in qubit count $n$, making direct encoding infeasible (`[INFERRED — SCIENTIFIC INTERPRETATION]`).
2. **Compressed Classical-to-Quantum Bottleneck (`[PROPOSED — NOT IMPLEMENTED]`):** A classical projection reduces each temporal window/token representation to a bounded vector $z_t \in [-1, 1]^n$ via $\tanh$, with **$n \in \{4, 6, 8\}$ qubits**.
3. **Circuit Design (`[PROPOSED — NOT IMPLEMENTED]`):**
   - **Angle Encoding:** $U_{\text{enc}}(z_t) = \bigotimes_{q=1}^{n} R_Y(\pi z_{t,q}) |0\rangle^{\otimes n}$.
   - **Parameterized Ansatz ($L \in \{2, 3, 4\}$ layers):** Single-qubit rotations $R_Y(\theta_{l,q}) R_Z(\phi_{l,q})$ followed by cyclic $\text{CNOT}$ entanglement $(q \rightarrow (q+1) \bmod n)$.
   - **Measurement & Attention Score:** Measure Pauli-Z expectations $e_{t,q} = \langle Z_q \rangle \in [-1, 1]$, map via linear scalar $s_t = w^\top e_t + b$, and normalize across temporal windows via $\alpha_t = \text{softmax}(s_t)$.
4. **Scientific Guardrail & Classical Control (`E5` vs `E6`):** `E6` must be compared directly against **`E5`**, which shares the exact same upstream CNN, GRU, and $d=n$ bottleneck, replacing ONLY the PQC block with a parameter-matched classical dot-product/MLP attention scorer. Quantum utility is claimed **only** if `E6` shows statistically significant gains in PR-AUC or Brier calibration across `5` seeds at matched capacity (`[PLANNED — FUTURE EXPERIMENT]`).

---

## CHAPTER 16 — EXPERIMENTAL DESIGN (`[PLANNED — FUTURE EXPERIMENT]`)

All experiments below are **PLANNED**; no models have been trained and no performance numbers exist yet.

![Figure 12: Experimental Workflow](figures/fig12_experimental_workflow.png)
*Figure 12 — Seven-experiment validation plan (`E1`–`E7`) with 5-seed evaluation, plot-grouped & cross-year splits, and `N=598` symptom-free stratification (`[PLANNED — FUTURE EXPERIMENT]`, Original Schematic).*

| Exp ID | Objective | Inputs | Outputs | Model | Training & Ablations |
|---|---|---|---|---|---|
| **E1** `[PLANNED]` | Quantify predictability from weather alone | `336×9` causal hourly weather (standardized on Train) | `P(H3), P(H5), P(H7)` | 2-layer GRU / 1D-TCN (+ LightGBM tabular control) | `7d` vs `14d` window; ETH-only (`2` vars) vs ETH+KLO (`9` vars) |
| **E2** `[PLANNED]` | Quantify pre-lesion visual signal (`t0` vs sequence) | Leaf-masked RGB patches (`t0` single-frame & `t_{-k}..t_0`) | `P(H3), P(H5), P(H7)` | ImageNet-pretrained ResNet-18 / EfficientNet-B0 + patch attn | White marks masked vs unmasked; stratified on `N=598` `0`-sym |
| **E3** `[PLANNED]` | Audit confounding from experimental priors | `trt`, `genotype_name`, `year`, `day_of_year` | `P(H3), P(H5), P(H7)` | Logistic / MLP baseline | Verifies `E1/E2/E4` exceed static treatment/cultivar priors |
| **E4** `[PLANNED]` | Test classical RGB + weather multimodal gain | Leaf-masked RGB + `336×9` weather | `P(H3), P(H5), P(H7)` | Intermediate cross-attention vs late logistic fusion | Missing-modality test (drop RGB or weather at test time) |
| **E5** `[PLANNED]` | Parameter-matched classical temporal attention control | Shared `d=4..8` multimodal bottleneck | `P(H3), P(H5), P(H7)` | Classical scaled dot-product / low-rank MLP attention | Matched parameter count & identical seeds to `E6` |
| **E6** `[PLANNED]` | Test quantum temporal attention hypothesis | Identical `d=4..8` bottleneck | `P(H3), P(H5), P(H7)` | PennyLane `4–8` qubit VQC attention (`L=2..4`) | Qubit/layer sweep (`n=4,6,8`); wall-clock & circuit eval budget |
| **E7** `[PLANNED]` | Validate temporal/quantum attention on real IoT (Track B) | AgriDataValue real-only (`1,511` d); Lecce/Parma sensors | Mildew risk / 24h soil forecast | Shared `GRU/TCN` + `E5` vs `E6` attention | Chronological block splits; strictly isolated from ETH wheat |

---

## CHAPTER 17 — EVALUATION AND SCIENTIFIC VALIDATION

- **Why Accuracy Alone Is Misleading:** `H3` (`36.93%` pos) and `H7` (`76.40%` pos) are imbalanced; trivial majority prediction achieves `63–76%` accuracy with zero forecasting skill (`[VERIFIED — LOCAL DATA]`).
- **Mandatory Metric Suite (`[PLANNED — FUTURE EXPERIMENT]`):**
  1. **PR-AUC** (primary discrimination metric under class imbalance) & **ROC-AUC**.
  2. **Precision, Recall, F1-score, and False Alarm Rate (FPR)** at validation-tuned probability thresholds.
  3. **Brier Score** and **Expected Calibration Error (ECE)** (essential for agricultural spray-decision risk thresholds).
  4. **Effective Lead Time** (median days before `first_lesion_timestamp` at fixed `FPR <= 0.10` or `Precision >= 0.70`).
- **Statistical & Robustness Protocol:** All experiments run across **5 fixed random seeds** (`mean ± std`), evaluated on both the **unseen plot-grouped test set** (`N=242`, `18` plots) and the **cross-year 2024 test set** (`N=692`, `44` plots), plus the **`N=598` strictly symptom-free stratum**. Statistical significance uses **plot-cluster bootstrap 95% CIs**, **DeLong tests** (ROC-AUC), and **paired permutation tests** (PR-AUC & Brier) between `E4`/`E5`/`E6`.

---

## CHAPTER 18 — EXISTING PHYTOQ REPOSITORY STATUS

Verified directly by inspecting `git ls-tree HEAD` (`82` tracked files), running `python -m pytest -v`, and running `scripts/validate_dataset.py` on `2026-11-27`:

| Component | Status | Verified Evidence | Purpose | Next Action |
|---|---|---|---|---|
| **Git Repo & Hygiene** | **COMPLETED AND VERIFIED** | `e45cc70` pushed to GitHub (`82` files, `15.2 MiB`), [`.gitignore`](../.gitignore), [`README.md`](../README.md), [`LICENSE`](../LICENSE) | Clean reproducible version control | Maintain exclusions on heavy data |
| **Data Discovery & Source Registry** | **COMPLETED AND VERIFIED** | [`dataset_inventory.md`](../research/dataset_inventory/dataset_inventory.md), [`source_registry.md`](../research/source_links/source_registry.md), [`licenses_summary.md`](../research/licenses/licenses_summary.md) | Verified DOIs, licenses, 26 datasets | Reference in manuscript |
| **Sequence Selection & Exclusion Audit** | **COMPLETED AND VERIFIED** | [`scripts/select_sequences.py`](../scripts/select_sequences.py), [`sequence_metadata.csv`](../data/processed/metadata/sequence_metadata.csv), [`exclusions.csv`](../data/processed/metadata/exclusions.csv) | Selected `260` sequences (`72` plots) from `1,029` | Optional: expand beyond `260` if disk allows |
| **Sample Construction & Causal Weather** | **COMPLETED AND VERIFIED** | [`construct_samples.py`](../scripts/construct_samples.py), [`align_weather.py`](../scripts/align_weather.py), [`weather_alignment.csv`](../data/processed/metadata/weather_alignment.csv) | `1,628` pre-lesion origins × `336×9` causal hourly CSVs (`0` NaNs) | Ready for PyTorch tensor loader |
| **Horizon Labeling & Censoring** | **COMPLETED AND VERIFIED** | [`generate_labels.py`](../scripts/generate_labels.py), [`test_labels.py`](../tests/test_labels.py) | `H3/H5/H7` nullable `Int64` targets | Ready for masked loss |
| **Image Background Masking & QC** | **COMPLETED AND VERIFIED** | [`preprocess_images.py`](../scripts/preprocess_images.py), `qc_preprocessing_contact_sheet.png` | Removed Frame-0 non-black bg (`260` samples) | **Add white-mark masking in Phase 4 loader** |
| **Plot-Grouped & Cross-Year Splits** | **COMPLETED AND VERIFIED** | [`create_splits.py`](../scripts/create_splits.py), [`split_summary.json`](../data/processed/splits/split_summary.json), [`test_splits.py`](../tests/test_splits.py) | `1,142 / 244 / 242` (`0` plot/leaf overlap) | Ready for training |
| **Validation & Automated Tests** | **COMPLETED AND VERIFIED** | `python -m pytest -v` (`5/5` passed in `41.02 s`), `validate_dataset.py` (`overall_passed: True`, `1,628` samples) | Enforces integrity, causality & isolation | Add loader/model unit tests in Phase 4 |
| **Phase 3 Documentation & Audits** | **COMPLETED AND VERIFIED** | `docs/PHYTOQ_Phase_3_*.{md,pdf}`, `docs/phase3_*.{json,csv}` | Permanent technical memory | Archive & version-control |
| **White-Mark Masking & Patch Loader** | **NOT STARTED** (`[PROPOSED]`) | Discussed in Ch. 12 & 14; not yet coded | Suppress ink dots & preserve `0.03 mm/px` | Step 1 of Phase 4 |
| **ML/DL/QML Training & E1–E7** | **NOT STARTED** (`[PLANNED]`) | Zero `src/` training code (`Rule 10` honored) | Implement E1–E7 & evaluation | Execute roadmap (Ch. 21) |
| **Full `405.8 GB` Raw ETH Mirror** | **BLOCKED — RESOURCE UNAVAILABLE** | Local `C:` disk capacity vs `377.9 GiB` full archive | Optional expansion to all `461` pre-lesion leaves | Download `~201` extra sequences only if needed |

---

## CHAPTER 19 — REPRODUCIBILITY AND ENVIRONMENT

- **Operating System & Runtime:** Windows (`win32`), Python `3.13.14` (`C:\Program Files (x86)\python.exe`).
- **PhytoQ Verified Dependencies ([`requirements.txt`](../requirements.txt)):** `numpy>=2.0` (`2.5.5`), `pandas>=2.2` (`3.1.1`), `pillow>=10.0` (`13.0.0`), `matplotlib>=3.8` (`3.11.2`), `pyreadr>=0.5` (`0.5.9`), `requests>=2.31` (`2.34.2`), `urllib3>=2.0` (`2.8.0`), `openpyxl>=3.1` (`3.1.5`), `pytest>=8.0` (`9.2.0`).
- **Upstream `sympathique-wheat` Dependencies (Separate):** `env.yml` targets **Linux** (`conda`, `python=3.10.13`, `torch==2.2.0`, `ultralytics==8.0.132`, `opencv-contrib-python==4.9.0.80`, `scikit-image==0.20.0`, `nvidia-*-cu12`, plus external `leaf-toolkit`). Those Linux CUDA wheels will fail directly on Windows via `conda env create -f env.yml`; PhytoQ avoids this by consuming ETH's published `processed/reg/` and `data_leaf.rds` outputs directly (`[VERIFIED — SOURCE CODE]`).
- **Verified Reproduction Commands (from `PhytoQ` root):**
  ```powershell
  python scripts/validate_dataset.py
  python -m pytest -v
  ```
  *Note:* Re-running `scripts/align_weather.py` from scratch requires `data/raw/weather/meteoswiss/ogd-smn_klo_h_historical_2020-2029.csv` processed by `scripts/inspect_timeseries.py`.

---

## CHAPTER 20 — LIMITATIONS AND FUTURE WORK

1. **No Molecular Infection Ground Truth:** No `qPCR` or per-leaf inoculation timestamp; pre-lesion frames may harbor latent infection.
2. **Few Persistent Healthy Controls:** Only `5 / 1,029` leaves remain `n_lesion == 0` throughout (`4` multi-frame).
3. **Single Location & Crop:** Winter wheat at Lindau-Eschikon, Switzerland (`2023–2024`); `15` cultivars.
4. **Sequence Duration & Interval Censoring:** Median `13.98 d` span and `~24.3 h` onset gap prevent `H1` forecasting.
5. **Secondary Symptom Overlap:** `999 / 1,628` pre-lesion samples already show rust/pycnidia (`598` do not).
6. **Sub-Threshold `mask==85` Fragments:** `958 / 1,628` masks contain small or out-of-polygon `85`-pixels.
7. **Artificial White Ink Marks & Rust Decay:** Every leaf has white marker dots; `SymptomTracker` rust detection drops on senescent leaves.
8. **Zero Co-Located Soil/Leaf-Wetness IoT:** Requires future field trials pairing macro-leaf RGB imaging with co-located soil moisture/pH/EC probes, leaf wetness sensors, and `qPCR`/spore-trap ground truth.
9. **Quantum Simulation Overhead:** State-vector simulation restricts practical circuits to small bottlenecks (`4–8` qubits) and requires strict parameter-matched classical controls.

---

## CHAPTER 21 — NEXT DEVELOPMENT PHASE (12-STEP ROADMAP)

![Figure 13: PhytoQ Development Roadmap](figures/fig13_development_roadmap.png)
*Figure 13 — Phased PhytoQ Development Roadmap separating completed & verified data infrastructure (Steps 1–10) from planned modeling and validation (Steps 11–19) (`[PROPOSED — NOT IMPLEMENTED]`, Original Schematic).*

| Step | Objective | Files to Create / Modify | Inputs $\rightarrow$ Outputs | Dependencies | Unit Tests & Completion Criteria |
|---|---|---|---|---|---|
| **1–4** | Dataset loader, white-mark masking, aspect-preserving tiling & `336×9` weather loader | `src/phytoq/data/{dataset,transforms,weather}.py` | `samples.csv`, `rgb/`, `weather_14d/` $\rightarrow$ PyTorch batches | `torch`, `torchvision`, `albumentations` | Assert `0` plot overlap, `mask==85` never loaded, deterministic patch shapes |
| **5** | Unimodal baselines (`E1` Weather GRU/TCN, `E2` RGB CNN, `E3` Metadata) | `src/phytoq/models/{weather,vision,metadata}.py`, `scripts/train_baseline.py` | Batches $\rightarrow$ `H3/H5/H7` probs | `torch`, `timm` (or `torchvision`), `scikit-learn` | Reproducible 5-seed metrics on `val` & `test` + `N=598` slice |
| **6–7** | Unified training & calibration/metrics pipeline | `src/phytoq/train/trainer.py`, `src/phytoq/eval/{metrics,calibration}.py` | Logits & masks $\rightarrow$ PR-AUC, ROC-AUC, Brier, ECE, Lead Time | `scipy`, `scikit-learn` | Unit test censored `<NA>` loss masking (`0` NaN gradients) |
| **8** | Classical multimodal cross-attention (`E4`, `E5`) | `src/phytoq/models/multimodal_classical.py` | RGB + Weather $\rightarrow$ fused predictions + attn weights | `torch` | `E4` beats majority & metadata controls; `E5` parameter budget logged |
| **9** | Quantum temporal attention (`E6`) + Track B (`E7`) | `src/phytoq/models/quantum_attention.py`, `scripts/eval_track_b_iot.py` | `d=4..8` bottleneck / Track B IoT $\rightarrow$ predictions | `pennylane` | Gradient check through PQC, exact parameter parity vs `E5` |
| **10–12** | Explainability, statistical significance & YAML config logging | `src/phytoq/eval/{explainability,significance}.py`, `configs/*.yaml` | Checkpoints $\rightarrow$ Grad-CAM overlays, DeLong/permutation CIs, logs | `captum` / Grad-CAM, `pyyaml` | Visual audit confirms leaf focus; 5-seed reports reproducible |

---

## SECTION 22 — FINAL VERIFICATION SUMMARY & UPDATED DISPOSITION (`v1.1`)

All six items provisionally flagged in `v1.0` were audited in [`PHYTOQ_Phase_3_Final_Data_Integrity_Audit.md`](PHYTOQ_Phase_3_Final_Data_Integrity_Audit.md) (with visual and primary-source verification):

1. **Sub-Threshold / Out-of-Polygon `mask == 85` Pixels (`958 / 1,628`) — RESOLVED `[VERIFIED — SOURCE CODE / LOCAL DATA]`:** Confirmed via `RadekZenkl/leaf-toolkit` (`PredictionIds.LESION = 2`), `MaskAligner.py` (`2×255/6=85`), `SymptomTracker.py`, RGB color profiles (`ExG = 30.9` vs `50.7`), and zoomed crops: `mask == 85` represents semantic necrosis/chlorosis excluded from `n_lesion` either by `<500/1,000 px` connected-component/halo filtering (`1–2 px` collars around `127` insect scars; `41.52%` mean proximity) or by `seg * leaf_mask` outside the white-dot polygon (`33` cases `n85_max_cc >= 1,000 px`, max `3,468 px`). Future `H3+` rises from `21.1%` (`n85==0`) to `75.8%` (`n85_max_cc>=1,000`). **Updated Action:** Retain `mask > 0` RGBs cleanly (never zero out `85`-pixels); replace the `v1.0` single-slice `N=326` plan with mandatory multi-stratum Phase 4 evaluation across **`S0` (`N=1,628`)**, **`S3a` (`n85_max_cc < 500`, `N=1,398`, `test=202`)**, **`S3b` (`n85==0`, `N=670`, `test=68`)**, **`sym0` (`N=598`, `test=61`)**, and **`S3c` (`la_damaged==0`, `N=326`, `test=27`)**, plus `<0.5 d` (`11` pairs including `60 s` flip `ESWW0070180_5`) sensitivity reporting.
2. **Non-Black Background Flag (`250` Frame-0 + `10` Later Frames) — RESOLVED `[VERIFIED — LOCAL DATA]`:** Inspected all `10` non-Frame-0 samples (`ESWW0070087_6`, `ESWW0070087_8`, `ESWW0070138_9`, `ESWW0070173_8`); minor edge strips and surface debris (`mask == 0`, raw `mean RGB = [8..12, 13..17, 9..19]`) were cleanly zeroed to `(0,0,0)`. Zero background artifact remains.
3. **White-Mark Threshold Specificity (`R,G,B > 210`) — PARTIALLY RESOLVED `[VERIFIED — LOCAL DATA]`:** Across `160` sampled images, `99.86%` of `R,G,B > 210` pixels fall on `Healthy(42)` and only `0.01%` on `Mask85(85)`. However, worst-case `ESWW0090110_10__20240605_130524` (`2.28%`, `30.0%` edge band) proves sunlit specular vein glare triggers `R,G,B > 210`. Phase 4 DataLoader must constrain white-mark suppression by neutral chroma (`max-min < 25`) and leaf-margin band (`top/bottom 22%`) and validate via ablation.
4. **`data_leaf_aug.rds` & `data_lesions_aug.rds` Unreadable in `pyreadr` — RESOLVED `[VERIFIED — LOCAL DATA]`:** XDR binary header inspection (`format=v3`, `writer=0x40402`, `top_SEXP=19`) confirms these are `tbl_df`/`data.frame` objects whose failure in `librdata` is caused specifically by the nested tibble list-column `'design'`. All needed fields are reconstructed cleanly from `data_leaf.rds` + `experimental_design.csv`.
5. **`1,032` vs. `1,031` (`processed/reg/`) vs. `1,029` (`data_leaf.rds`) Sequences — PARTIALLY RESOLVED `[VERIFIED — PRIMARY SOURCE]`:** ETH WebDAV `PROPFIND` confirmed `processed/reg = 1,031` and `processed/ts = 1,029`, isolating the exact 2 failed-alignment sequences: `ESWW0090084_18` and `ESWW0090124_2` (containing `crop/` and `overlay/` only). `1,032 -> 1,031` (`1` leaf, `0.10%`) remains upstream in `raw/`.
6. **External `leaf-toolkit` Dependency (`04_predict.py`) — RESOLVED `[VERIFIED — PRIMARY SOURCE]`:** Verified via `RadekZenkl/leaf-toolkit` GitHub source (`flattened_leaves.yaml`, `models.py`, `inference.py`, `metrics.py`, `visualization.py`); local re-execution is unnecessary because pre-computed aligned masks and `data_leaf.rds` are used directly.

**Phase 4 Readiness Verdict:** **`READY FOR PHASE 4 WITH DOCUMENTED LIMITATIONS`** (see [`PHYTOQ_Phase_3_Final_Data_Integrity_Audit.md`](PHYTOQ_Phase_3_Final_Data_Integrity_Audit.md)).

---

## APPENDIX A — OPERATIONAL AUDIT LOG (SUMMARY)

Every operation performed across Phase 1, Phase 2, Git cleanup, and Phase 3 is recorded in machine-readable form at [`docs/phase3_operation_audit_log.json`](phase3_operation_audit_log.json) and [`docs/phase3_operation_audit_log.csv`](phase3_operation_audit_log.csv).

| Op ID | Operation | Purpose | Input | Output / Result | Status |
|---|---|---|---|---|---|
| `OP-01` | Publication API & XML retrieval | Verify primary Sci Data 2026 article | DOI `10.1038/s41597-026-06567-y` | `PMC12913674_Anderegg_2026.xml` (`91,271` B) | Completed |
| `OP-02` | Full publication XML reading | Audit all sections (`Sec1`–`Sec7`, Refs) | `PMC12913674_Anderegg_2026.xml` | Complete Ch. 3 evidence synthesis | Completed |
| `OP-03` | ETH DSpace & WebDAV acquisition | Fetch metadata, RDS & `260`-seq subset | ETH `Agn94FpGxtKyLkd` | `3,768` files (`2.53 GB`), `0` errors | Completed |
| `OP-04` | RDS schema & identity audit | Verify `data_leaf.rds` & `data_lesions.rds` | `processed/res/dataset_{2023,2024}/*.rds` | `11,768` leaf rows (`1,029` seqs), `209,892` lesion rows | Completed |
| `OP-05` | Raw EXIF & aligned mask audit | Verify `+01:00` clock & pixel classes | `raw/*.JPG`, `processed/reg/*` | Confirmed IFD `0x8769` `+01:00`; `{0,42,85,127,212,255}` | Completed |
| `OP-06` | Sequence & horizon audit (`1,029` seqs) | Classify A–E & check H1/H3/H5/H7 | `data_leaf.rds` | `369` A1, `87` A2, `565` B, `4` C, `4` D; `2,023` origins | Completed |
| `OP-07` | Phase 2 construction & validation | Build `1,628`-sample benchmark & splits | `scripts/select_sequences.py`–`validate_dataset.py` | `samples.csv`, `splits/*.csv`, `validation_report.json` | Completed |
| `OP-08` | External weather & IoT audit | Audit KLO/PFA, POWER, ERA5, 6 IoT sets | `data/raw/{weather,iot}/` | `timeseries_audit_summary.json` (`0` KLO/ETH NaNs) | Completed |
| `OP-09` | `sympathique-wheat` code audit | Audit `01`–`06`, `Processors/*`, `DatasetTools/*` | Local clone (`d580937`) | Complete Ch. 11 script & class trace | Completed |
| `OP-10` | Git cleanup, path fixes & push | Fix hardcoded paths, exclude repo/logs, push | Repo files & `origin/main` | `5/5` `pytest` pass; pushed `e45cc70` | Completed |
| `OP-11` | 12-point Phase 3 re-audit | Verify `mask==85`, `sym0=598`, `la_damaged=0` | `samples.csv`, `1,628` PNG masks | Found `958/1,628` `mask==85` (`201 >= 1000 px`) | Completed |
| `OP-12` | Generate 13 diagrams & PDF package | Build permanent Phase 3 documentation | Audit data & Markdown | `PHYTOQ_Phase_3_*.pdf`, `.md`, JSON/CSV logs | Completed |

*(Reconstructed commands for Phase 1/2 prior-session runs are explicitly tagged `is_reconstructed: true` in `phase3_operation_audit_log.json`.)*

---

## APPENDIX B — COMPLETE ARTIFACT INVENTORY (SUMMARY)

Complete machine-readable inventory (all verified files across `data/processed/`, `reports/`, `research/`, `logs/`, `scripts/`, `tests/`, `docs/`) is stored in [`docs/phase3_artifact_inventory.json`](phase3_artifact_inventory.json) and [`docs/phase3_artifact_inventory.csv`](phase3_artifact_inventory.csv). Key artifacts:
- **Final Metadata & Splits (Version-Controlled):** `data/processed/metadata/samples.csv` (`1.46 MB`), `sequence_metadata.csv` (`264 KB`), `weather_alignment.csv` (`293 KB`), `exclusions.csv` (`60 KB`), `excluded_observations.csv` (`143 KB`), `validation_report.json` (`1.1 KB`), `data/processed/splits/{train,validation,test}.csv`, `split_summary.json`.
- **Statistical Summaries & QC Figures (Version-Controlled):** `data/processed/statistics/*.csv`, `data/processed/statistics/figures/*.png` (`7` figures).
- **Heavy Processed Tensors (Git-Ignored, Regenerable):** `data/processed/rgb/{images,masks}/` (`3,256` files, `2,052 MB`), `data/processed/weather/weather_{7d,14d}/` (`3,256` CSVs + `7` cleaned CSVs, `80.3 MB`), `data/processed/sensors/*.csv` (`6.2 MB`), `data/processed/images/qc_preprocessing_contact_sheet.png`.
- **Phase 3 Documentation Package (Version-Controlled):** `docs/PHYTOQ_Phase_3_Technical_Research_and_Documentation_v1.0.pdf`, `.md`, `docs/figures/*.png` (`13` diagrams), `docs/phase3_{operation_audit_log,artifact_inventory}.{json,csv}`.

---

## APPENDIX C — TECHNICAL GLOSSARY

- **Pre-Lesion Origin (`t0`):** An observation where `n_lesion_at_t0 == 0` and `t0 < first_lesion_timestamp` (or never develops a lesion).
- **Right-Censoring (`<NA>`):** Observation whose follow-up ends (`t_end - t0 < H`) before a lesion is observed, making its horizon label unknown rather than negative.
- **Interval Censoring:** Uncertainty in true biological onset time between consecutive discrete imaging visits `(t_last_zero, t_lesion]`.
- **Piecewise Affine Transform:** Local triangulation-based geometric warp (`skimage.transform.PiecewiseAffineTransform`) mapping leaf triangles between frames.
- **Watershed Segmentation:** Region-growing separation of touching necrotic lesions (`SymptomTracker.py`, `size_th=1000`).
- **PLACL:** Percent Leaf Area Covered by Lesions: `(mask == 85 | mask == 212) / (la_tot - la_insect)`.
- **VQC / PQC:** Variational / Parameterized Quantum Circuit trained via hybrid classical-quantum gradient optimization.

---

## REFERENCES

1. Anderegg, J., & McDonald, B. A. (2026). *High-Resolution Leaf Image Sequences with Geometric Alignment for Dynamic Phenotyping of Foliar Diseases.* **Scientific Data**, 13, 247. DOI: `10.1038/s41597-026-06567-y` (`https://pmc.ncbi.nlm.nih.gov/articles/PMC12913674/`).
2. Anderegg, J., & McDonald, B. A. (2025/2026). *High-Resolution Leaf Image Sequences with Geometric Alignment for Dynamic Trait Extraction.* **ETH Zurich Research Collection**. DOI: `10.3929/ethz-b-000739194` (`https://libdrive.ethz.ch/index.php/s/Agn94FpGxtKyLkd`).
3. Anderegg, J. (2025). *sympathique-wheat* GitHub Repository (commit `d580937`). `https://github.com/and-jonas/sympathique-wheat`.
4. Anderegg, J., et al. (2024). *SYMPATHIQUE: image-based tracking of symptoms and monitoring of pathogenesis to decompose quantitative disease resistance in the field.* **Plant Methods**, 20, 170. DOI: `10.1186/s13007-024-01290-4`.
5. Zenkl, R., McDonald, B. A., Walter, A., & Anderegg, J. (2025). *Towards high throughput in-field detection and quantification of wheat foliar diseases using deep learning.* **Computers and Electronics in Agriculture**, 232, 109854. DOI: `10.1016/j.compag.2024.109854`.
6. MeteoSwiss Open Government Data (`ch.meteoschweiz.ogd-smn`). `https://data.geo.admin.ch/api/stac/v1/collections/ch.meteoschweiz.ogd-smn`.
7. NASA POWER Agroclimatology (`https://power.larc.nasa.gov/`) & Open-Meteo ERA5 Archive (`https://archive-api.open-meteo.com/v1/archive`).
8. AgriDataValue Vineyard Environmental Dataset (`10.5281/zenodo.14989522`); Belli et al. Parma Tomato LoRaWAN (`10.17632/35wh56287y.2`); Adamo et al. Lecce Multi-Sector Precision Irrigation (`10.17632/c837v6p8ph.2`).
9. Singh, D., et al. (2020). *PlantDoc: A Dataset for Visual Plant Disease Detection.* **ACM CoDS COMAD**. DOI: `10.1145/3371158.3371196`.
10. PhytoQ Local Verified Artifacts: `data/processed/metadata/samples.csv`, `data/processed/metadata/validation_report.json`, `data/processed/splits/split_summary.json`, `data/processed/weather/timeseries_audit_summary.json`, `reports/*.md`.
