# 30 — PhytoQ Paper Material Inventory (Phase 2, analysis only)

**Date:** 2026-12-13.

**Repository state**
- `main` at `ac4dc84`, identical to `origin/main`. The GitHub repository is **private**, under the MIT licence.
- Untracked: docs 27, 28, 28R, 29 and this file.
- One known working-tree exception: `smoke_workflow_report.json` (doc 25 §12).

**Purpose**
- Record every item of material available for the IEEE paper, and where it is.
- Classify each item: **verified result**, **descriptive finding**, **unsupported or withdrawn claim**, **missing information**, or **author-provided information still required**.

**Not done in this phase:** no paper or LaTeX was written; Overleaf, the manuscript, the supplement and the figures were not modified; nothing was committed.

**Classification basis**
- The claim-to-evidence matrix (doc 22 §1; scale: Supported / Partially supported / Inconclusive / Not supported / Not testable / Withdrawn / Descriptive).
- The model decision (doc 21 §5).
- The G10 number check (96/96 numbers recomputed from saved outputs and found verbatim; `runs/recovery_v2/stageG/integrity/check_manuscript_numbers_g10.json`).

---

## 1. Source map: what is authoritative

| Material | Path | Status | Use in the paper |
|---|---|---|---|
| G10 manuscript | `paper/PHYTOQ_MANUSCRIPT_DRAFT.md` (≈ 8,700 words incl. references; ≈ 6,300 words of body prose; abstract ≈ 470 words) | **Authoritative** (accepted 2026-12-13; title selected by the authors) | Content source for every section |
| G10 supplement | `paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md` (≈ 18,400 words; S0–S18) | **Authoritative** | Supplementary material; numbers and details for the main text |
| Figures | `paper/figures_recovery_v2/fig1–fig5.png` + `*_source*.csv`; generator `scripts/recovery_v2/make_paper_figures_g10.py` | **Authoritative data**; graphics not template-compliant (§7) | Five figures |
| Verified references | `paper/REFERENCES_VERIFIED_recovery_v2.md` (38 entries; 37 cited) | **Authoritative** | Reference list |
| G10 change log | `paper/G10_CHANGE_SUMMARY.md` | Record | Provenance |
| Stage G evidence | `docs/recovery_v2/16`–`23` | **Authoritative** | Claims, wording, limitations |
| Release and Git | docs 24, 25, 26 | Record | Data and code statement facts |
| Template and venue analyses | docs 27, 28, 28R, 29 | Planning | Format (doc 29 is the authority) |
| Earlier recovery docs | docs 00–15 (errata in doc 22 §3) | Historical, with errata | Background only |
| Stage F drafts | `paper/archive_preG10/` | **Archived, superseded** | Do not use |
| Pre-recovery package | `paper/PHYTOQ_MANUSCRIPT.*`, `SUPPLEMENTARY_MATERIAL.md`, `COVER_LETTER.md`, `AUTHOR_CHECKLIST.md`, `FIGURES/`, `TABLES/`, `REFERENCES.bib`, `PHYTOQ_MANUSCRIPT_v2_DRAFT.md`, `docs/phase5/paper/` | **Superseded** (`paper/SUPERSEDED.md`): withdrawn claims | **Do not use** |
| README | `README.md` | Status box current; **text below the box is pre-recovery and withdrawn** | Do not quote below the box |

## 2. Manuscript structure available (G10)

| G10 section | Content | Tables / figures / equations |
|---|---|---|
| Title | "What do colour features add to time-to-lesion-detection models? An interval-censored survival analysis of field wheat leaf image sequences, with simulated quantum and classical comparisons" | — |
| Abstract | Structured (Background, Data, Methods, Results, Conclusions), bulleted, ≈ 470 words | — |
| §1 Introduction | Motivation; time-to-event requirements; quantum ML context; audit history; 6 contributions | — |
| §2 Related work | 5 topic blocks | — |
| §3 Dataset | Source; event definition; mask classes; cohort; damage at origins; event time; horizon labels | Table 1; Fig. 1 |
| §4 Methods | 4.1 survival model; 4.2 covariate sets; 4.3 healthy-pixel features; 4.4 simulated quantum heads; 4.5 validation design; 4.6 statistics; 4.7 forward chaining, heading, event definitions | 5 display equations; covariate table; validation table |
| §5 Results | 5.1 covariate comparison; 5.2 image signal; 5.3 quantum; 5.4 robustness; 5.5 cross-season and heading; 5.6 forward chaining | Tables 2–8; Figs. 2–5 |
| §6 Discussion | Colour features; non-claims; inference; time; embedding; quantum; 4 methodological lessons | — |
| §7 Limitations | 13 items | — |
| §8 Conclusion and future work | 3 conclusions; 4 future-work items | — |
| Data and code availability | Dataset DOI; weather; code (outdated, §11) | — |
| References | 37 (APA style) | — |

## 3. Verified results

These are results whose numbers are verified against outputs (G10 check 96/96; Stage G verification, doc 23 §4) and whose classification is fixed by doc 22.

### 3.1 Supported or partially supported

| # (doc 22) | Result | Values (G10) | Classification | Required wording (doc 22) |
|---|---|---|---|---|
| 16 | Interval censoring matters | R − cal **+0.067** (95% CI −0.007 to 0.139) when the event is dated at the first counted image, versus +0.151 (fixed penalties) / +0.147 | **Supported** (methodological; pre-registered sensitivity) | "treating onset as exact roughly halved the estimate" |
| 8 | Hand-crafted RGB better than the ResNet-18 embedding | E − R **−0.089** (−0.144, −0.032); Holm p 0.025 (plot bootstrap) / 0.23 (corrected t); embedding season SMD 0.94 | **Partially supported** (plot bootstrap only) | "worse ... under the plot bootstrap, but not under the corrected test" |
| 9 | RGB adds beyond PLACL | RP − P **+0.112** (0.043, 0.181); Holm 0.025 / 0.23 | **Partially supported** (PLACL circular) | as #8 |
| 15 | Calibration | Within season slope ≈ 1 (0.93 → 1.04), intercepts +0.34 / +0.65 / +0.83 (under-prediction); fails out of time | **Partially supported** (within-season CV only) | "under-predicted risk within season; not calibrated out of time" |

### 3.2 Verified estimates with inconclusive inference

All of these report the estimate with its CI and state that it is "not statistically supported".

| # | Result | Values | Classification |
|---|---|---|---|
| 1 | RGB over calendar, within season | R − cal **+0.147** (plot bootstrap 0.074–0.215); requirement 2 CI per interval 0.001–0.066; Holm 0.009 / 0.32 / 0.076 | **Inconclusive** |
| 2 | RGB beyond design | DR − D **+0.108** (0.039–0.178) | Inconclusive |
| 3 | RGB beyond season | YR − Y +0.144; Y − cal +0.010 (equivalent); season share 0.02 (−0.14, 0.15) | Inconclusive |
| 5 | Healthy-pixel features | R42 − cal +0.138; R − R42 **+0.009** (90% CI −0.008, 0.024), equivalent | Inconclusive (diagnostic equivalence only) |
| 12 | Heading-relative time | Cross-season gain +1.43 → +0.08 as λ_spl rises; within season n.s. (+0.013 to +0.041) | Inconclusive (retrospective; heading unknown at **40.4%** of origins, 688 / 1,704) |
| — | Image family rule outcome | 9 / 9 contrasts inconclusive (requirement 1 rejected all; requirement 2 none; requirement 3 only GP9) | Rule outcome |
| — | Registered Stage C family | 13 contrasts; plot bootstrap Holm < 0.05 for #3, #4, #5, #7; corrected t: none | Both inference columns required |

### 3.3 Verified negative findings (reportable as results)

| # | Finding | Values | Classification |
|---|---|---|---|
| 4 | RGB independent of detected damage | C1 per interval **−0.000** (−0.022, 0.022); C2 +0.012 (−0.015, 0.044); GP7 / GP8 +0.075 / +0.072 inconclusive | **Not supported** |
| 6 | Early-warning / pre-visual information | ≥ 100-px event: **+0.008** (−0.066, 0.073) | **Not supported** |
| 10 | Design factors add value | D − cal +0.035; X − cal +0.003 | Not supported |
| 11 | Cross-season generalisation | 2023 → 2024 +0.273 (0.184, 0.355), slope 3.27; 2024 → 2023 +0.025 (−0.082, 0.134), BSS negative, intercepts +2.4 to +2.7 | **Not supported** |
| 13 | Forward forecasting within season | No evaluable cutoff met the rule; ΔBS ≤ 0.019; slopes −8.7 to 11.1; 2024 / 157 base-rate shift (0.029 versus 0.846); 2024 / 154 not estimable | **Not supported** ("not established") |
| 18 | Decoupled penalty improves | #10 −0.010, #11 +0.002 | Not supported |
| 19 | Quantum improvement | Registered: all inconclusive (resolution defect). Post-hoc B = 20,000: 5 / 7 four-PC additive circuits worse than linear (−0.032 to −0.045, Holm 0.020–0.048), none better or equivalent; equal to trig (6 / 7 equivalent); cross-season penalty confound (ρ = 0.95) | **Not supported; no quantum advantage** |
| 20 | Weather adds transferable information | Harmful across seasons | Not supported (Limitations only) |

### 3.4 Selected model

- **R** (calendar + 29 hand-crafted RGB features, B1_tv, decoupled penalty) under the registered rule (doc 21 §5, option A).
- Log-likelihood −2.215 versus −2.362 (cal); R beat cal in 92% of outer folds.
- **It must be presented as a retrospective, within-season descriptive model, not a validated forecasting system.**

## 4. Descriptive findings (report as description, not inference)

| Finding | Values (G10) | Source |
|---|---|---|
| Cohort | 1,029 imaged → 568 excluded (counted object at first image) → **461 leaves** (175 / 286), 81 plots, 14 genotypes, 4 treatments; **2,023 origins**; **456 events, 5 censored**; one single-image leaf (460 scored) | G10 §3; S1 |
| Damage at origins | Lesion-class pixels **60.8%**; rust 57.9%; pycnidia 15.8%; any damage **80.1%**; none 19.9%; 3-day event rate 0.130 (none) → 0.849 (≥ 1,000 lesion px); lesion share median 0.011% | Table 1; S0 |
| Event intervals | Median width 1.02 d (IQR 0.89–1.81; max 9.91); persistence 434 / contradicted 1 / last image 21 | G10 §3 |
| Season timing | Event midpoint DOY 159.0 (2024) versus 151.6 (2023); heading 156.8 versus 148.9 | Fig. 1 |
| Ambiguous horizon labels | 372 / 240 / 160 at k = 3 / 5 / 7 | G10 §3 |
| Binary metrics (3 d) | PR-AUC 0.724 → 0.781; ROC-AUC 0.728 → 0.787; within-day 0.467 → 0.553 (PLACL 0.633); BSS vs evaluation-sample prevalence 0.127 → 0.206; ECE 0.118 → 0.072 | §5.1; S7 |
| Feature groups | yellowness +0.085, change +0.067 (plot bootstrap) | §5.1 |
| Subset C3 | +0.028 (0.009, 0.045) per interval | Table 4 |
| Event-definition robustness (#17) | > 5 d excluded +0.256; > 3 d excluded +0.288 | Table 5 |
| Sensitivity (13 analyses) | positive in 13, CI excludes 0 in 12; values 0.130–0.174; origin-only RGB +0.093 | §5.4; S6 |
| Healthy-pixel construction checks | 403 undamaged origins reproduce historical features exactly; excluded share median 0.34% (max 38.7%); 0.18% mixed pixels | §4.3; S15 |
| Two-way bootstrap conservativeness | ν = 43.6 (plots), 113.5 (dates); inflation ≈ 5% / 2%; residual tripled | §4.6; doc 20 §7 |
| Quantum run scale | 1,014 fits; 291 pre-registered comparisons | §5.3 |

## 5. The nine scientific boundaries

**Status: all present in G10. Each must survive conversion.**

| Boundary | G10 location(s) | Doc 22 / 21 basis |
|---|---|---|
| Outcome = first segmenter-counted lesion object (size- and area-gated) | Abstract; §3 | #7; doc 17 |
| Not molecularly confirmed infection onset | §3; §6; Limitations | #7 |
| Not pre-symptomatic detection | §6; Limitations | #7 |
| RGB not established as independent early-warning information | Abstract; §5.2; §6 | #4, #6 |
| Reliable forecasting not demonstrated | Abstract; §5.6; §8 | #13 |
| Heading improvement inconclusive; unavailable at 40.4% | Abstract; §4.2; §5.5 | #12 |
| No quantum advantage | Abstract; §5.3; §8 | #19 |
| Cross-season generalisation not established | Abstract; §5.5; §8 | #11 |
| R is retrospective, not a validated forecasting system | §5.1; §6; §8 | doc 21 §3, §5 |

## 6. Unsupported and withdrawn claims (must not appear)

| Claim | Status | Source |
|---|---|---|
| Pre-symptomatic / pathogen-specific detection | Not testable | doc 22 #7 |
| Early-warning / pre-visual information from colour | Not supported | #6; doc 17 §6 |
| Healthy-tissue colour as the mechanism | Not permitted wording | doc 17 §6 |
| Statistically significant RGB gain | Inconclusive under the rule | #1 |
| Forecasting tool, practical value | Not supported; the "practical value" erratum | #13; doc 22 §3 |
| Cross-season or external validation | Not supported; no external cohort | #11 |
| Phenological offset explains cross-season failure | Inconclusive | #12 |
| Quantum benefit or advantage | Not supported | #19 |
| "No model beats the base rate" (Stage D forward chaining) | **Withdrawn** (oracle reference) | #14; S5b |
| "First visible lesion", "lesion-free" / "symptom-free" origins, "Forecasting" titles | Withdrawn (G10 M1) | G10 change summary |
| Pre-recovery claims (pre-lesion forecasting framing, 1,628-origin cohort, E5/E6 results, Grad-CAM, Zenodo external OOF, PR-AUC values in the README) | Superseded | `paper/SUPERSEDED.md`; README box |
| R described as "non-circular"; trig control "matched"; "+0.09 PR-AUC"; heading delay "6–9 days" | Errata | doc 22 §3 |

## 7. Figures

| G10 figure | File / source data | Result shown | Current graphic | Template compliance (doc 29 §3.11) |
|---|---|---|---|---|
| Fig. 1 Event timing by season | `fig1_onset_timing_by_season.png`; `fig1_source_onset_intervals.csv` | Event midpoints by season; mean heading | PNG 1280 × 840, 200 dpi (6.4 in) | Panel titles inside the image; matplotlib default font family (the generator sets no Times/Helvetica/Arial family); raster. Needs regeneration (R7). |
| Fig. 2 Registered contrasts | `fig2_primary_contrasts.png`; `fig2_source_primary_contrasts.csv` | 13 contrasts, plot-bootstrap CIs; inference caveat in the in-image title | PNG 1280 × 880 | In-image title holds a required caveat, which must move to the caption; duplicates Table 2 |
| Fig. 3 Quantum vs classical | `fig3_quantum_vs_classical.png`; `fig3_source_quantum_vs_classical.csv` | Circuits vs linear / trig heads | PNG 1800 × 760 (9 in) | `suptitle` inside; 251 dpi at page width |
| Fig. 4 Reliability (3 d) | `fig4_reliability_H3.png`; `fig4_source_reliability.csv` | Within season and both cross-season directions | PNG 2000 × 700 (10 in) | 279 dpi at page width |
| Fig. 5 Sensitivity | `fig5_sensitivity_RGB_gain.png`; `fig5_source_sensitivity.csv` | 13 sensitivity analyses | PNG 1280 × 880 | In-image title |

- **The source data are present for all five figures.** G10 states that the data are byte-identical to Stage F.
- **Ordering issue:** Fig. 5 is cited (§5.4) before Fig. 4 (§5.6).
- **Not to be used:** `paper/FIGURES/*` (superseded) and `paper/archive_preG10/figures_recovery_v2_stageF/` (archived).

## 8. Tables

**Main-text tables (G10)**

| Table | Content | Source output |
|---|---|---|
| Covariate sets | cal, Y, D, X, R, R42, E, P, Dmg (circularity marked) | G10 §4.2; S2 |
| Validation design | 3 protocols and their names | G10 §4.5 |
| 1 | Damage at the 2,023 origins (7 strata) | `stageG/diag/origin_mask_classes.csv`; S0 |
| 2 | 13 registered contrasts, both inference columns | Stage C; S4 |
| 3 | 9 image-family contrasts, three requirements | `stageG/analysis/g1_primary_family.csv`; S12 |
| 4 | Subsets C1–C3 | `g1_subsets_*`; S14 |
| 5 | Event definitions | `g4_sensitivity.csv`; S17 |
| 6 | Cross-season stress test | Stage C; S13 |
| 7 | Heading vs calendar at 3 λ_spl | `g6_heading_vs_calendar.csv`; S16 |
| 8 | Forward chaining (6 cutoffs) | `g3_forward_chaining.csv`; S5a |

**Supplementary tables**

| Section | Content |
|---|---|
| S0 | Event and damage strata |
| S1 | Cohort |
| S2 | Covariates |
| S3 | Leakage |
| S4 | Inference-unit comparison |
| S5a | G3, full |
| S5b | **WITHDRAWN** Stage D |
| S6 | Sensitivity (+ S6b) |
| S7 | Binary metrics |
| S8 | Secondary families |
| S9 | Quantum (post-hoc B = 20,000) |
| S10 | Deviations |
| S11 | QC |
| S12 | G1 inference record |
| S13 | Descriptive / cross-season |
| S14 | Subsets |
| S15 | Healthy-pixel diagnostics |
| S16 | G6 |
| S17 | G4 |
| S18 | Penalty selection |

**Do not use:** `paper/TABLES/*` (superseded pre-recovery CSVs).

## 9. References

| Item | Status |
|---|---|
| Cited in G10 | **37**, all in the verified record (37 / 37 check) |
| In the verified record | 38. Pedregosa et al. 2011 (#33) is verified but **not cited**. |
| Verification state | All VERIFIED. Caveats: Holm 1979 (secondary sources; no DOI); Efron & Tibshirani 1993 (**publisher unconfirmed**: Springer US versus Chapman & Hall); Paszke 2019 (**pages not confirmed**); Cox 1972 pp. 187–202 (corrected); Lindsey & Ryan 1998 (author list corrected); Zenkl 2022 (vol. 12, published 2022) |
| Preprints | Bowles et al. 2024 (arXiv 2403.07059) and Bergholm et al. 2018 (arXiv 1811.04968). Whether a peer-reviewed version of Bowles exists is **unchecked**. |
| No DOI | Holm 1979, Koh 2021 (PMLR), Paszke 2019 (NeurIPS), Pedregosa 2011 (JMLR) |
| **Missing for the template's author rule** (doc 28R A15) | Full author lists not in the record for **7** references: Karisto 2018 (8 authors), Zenkl 2022 (8), Roberts 2017 (14), Cerezo 2021 (11), Koh 2021 (23), Paszke 2019 (21), Bergholm 2018 (many; only the first two checked) |
| **Missing citations** | (a) the dataset's processing code that defines the event (leaf-toolkit segmentation and the SymptomTracker counter, G10 §3 and S0): named, never cited; source not verified. (b) MeteoSwiss data: named in the data statement; terms of use unverified. |
| Style | G10 uses APA author–year; the template requires numeric IEEE (doc 29 §3.14–3.15). Journal abbreviations are not yet compiled. |
| Superseded | `paper/REFERENCES.bib`: do not use |

## 10. Methodology and model descriptions available

| Topic | Main-text source | Detail source |
|---|---|---|
| Event definition and detector gates | G10 §3 | S0; doc 17 §2 |
| Interval-censored delayed-entry model (B1_tv, A1_tv), spline baseline, penalties, risk formula | G10 §4.1 (5 equations) | docs 11, 14; S18 |
| Covariate sets, leakage exclusions | §4.2 | S2, S3; doc 18 |
| Healthy-pixel features | §4.3 | S15; doc 17 §3 |
| Quantum circuits and classical controls (function-class caveat, penalty asymmetry) | §4.4 | docs 08–10, 20 §5; S9 |
| Validation protocols | §4.5 | doc 12 |
| Inference (registered family; three-part rule; pigeonhole bootstrap) | §4.6 | doc 20 §3, §7; S4, S12 |
| Forward chaining, heading, event definitions (pre-specified) | §4.7 | doc 19; doc 16; S5a, S16, S17 |
| Deviations from protocol | — | S10 (14 entries) |

## 11. Reproducibility, validation and availability evidence

| Evidence | Status | Source |
|---|---|---|
| Environment | Python 3.13.9, CPU; pinned `requirements-recovery_v2.txt` (numpy 2.4.6, pandas 2.3.3, scipy 1.17.1, scikit-learn 1.7.2, torch 2.13.0, ...) | doc 23 §1 |
| Reproduction procedure | Stages 3–8 and A–F (doc 13 §E5); Stage G G-0 to G-8 with timings | doc 23 §3 |
| Independent recomputation | G1, G3, G6, G4 recomputed exactly or to ≤ 6e-16 | doc 23 §4 |
| Tests | recovery_v2 67 / 67; legacy 95 / 105 (10 known failures unrelated to recovery code) | doc 25 §6 |
| Number checks | Manuscript 96 / 96; docs 17–23 90 / 90; figures 5 / 5; references 37 / 37 | `check_manuscript_numbers_g10.json`; doc 23 §4 |
| Output integrity | 4,170 / 4,170 files match `runs_recovery_v2_SHA256.tsv`; code hashes for 70 files | doc 25 §7; doc 23 §3 |
| Raw data integrity | 4,048 files re-hashed | ARTIFACTS doc §2 |
| **Not done** | End-to-end clean-checkout rerun of Stage G | doc 23 §3 |
| Dataset | Anderegg (2025), doi 10.3929/ethz-b-000739194, **CC BY 4.0**; paper: Anderegg & McDonald (2026) | verified record #1, #2 |
| Data limitation | Masks of first-event images absent locally (1 / 456) | doc 23 §2 |
| Weather data | MeteoSwiss Kloten; **terms not verified**; exploratory only | doc 23 §2 |
| Code | GitHub `GuruPrasannaaManikandan/PhytoQ`, `main` at `ac4dc84`; **private**; MIT licence ("Copyright (c) 2026 Prasannaa V") | `gh repo view`; LICENSE |
| Experiment outputs | `runs/recovery_v2/` (353 MB) local and backed up; **not deposited** in a citable archive | ARTIFACTS doc §3 |
| **G10 data statement is outdated** | Names the retired branch `recovery/full-scientific-remediation` and says "Not yet committed or archived". The code is now on `main` (doc 25), but the repository is private and has no release or DOI. | G10 "Data and code availability" |

## 12. Missing information (the repository cannot supply it)

| # | Item | Effect |
|---|---|---|
| M1 | Full author lists for 7 references (§9) | Needed if the template's "use them all" rule applies |
| M2 | Verified citation for the event-defining processing code | The event definition rests on it; currently uncited |
| M3 | Bowles 2024: published version check; Efron & Tibshirani: publisher; Paszke 2019: pages | Reference accuracy |
| M4 | MeteoSwiss terms of use | Data statement |
| M5 | Journal-title abbreviations for 30+ periodicals | Template reference style |
| M6 | Public code location with a persistent identifier; archival deposit of `runs/recovery_v2/` | Data and code statement |
| M7 | Clean-checkout rerun of Stage G | Optional reproducibility strengthening (not required to write) |
| M8 | Pathological ground truth, extra sites and seasons | Scientific limits (reported as limitations; not obtainable) |

## 13. Author-provided information still required

| # | Item | Where it goes (doc 29) |
|---|---|---|
| U1 | Author names in order, with full names or initials | `\author` |
| U2 | Affiliations, cities, countries, emails | `\address[n]` |
| U3 | IEEE membership grades (if any) | `\IEEEmembership` |
| U4 | Corresponding author | `\corresp` |
| U5 | Funding / support statement (or "none") | `\tfootnote` and/or the Acknowledgment |
| U6 | Acknowledgment text (including any disclosure the authors or faculty require) | `\section*{Acknowledgment}` |
| U7 | Biographies and 1 × 1.25 in photos, if the faculty requires them | `IEEEbiography` |
| U8 | Decision on making the code public and archiving outputs (DOI) | Data and code statement |
| U9 | Short running-head title and the first author's surname | `\markboth` |
| U10 | Index terms (alphabetical) | `keywords` |
| U11 | Faculty answers to doc 29 §15 / doc 28R §B.10 (placeholders, table numbering, references, page counting, spelling, file naming) | Throughout |

**Note:** the only personal name in tracked, non-superseded files is the LICENSE copyright holder ("Prasannaa V"). The author list cannot be inferred from it.

## 14. Inconsistencies found across the material

These must be resolved by wording only during conversion; no result changes.

| # | Location | Issue | Resolution |
|---|---|---|---|
| I1 | G10 "Data and code availability" | Outdated branch and status (§11) | Update facts only (doc 28R R4) |
| I2 | G10 figure order | Fig. 5 cited before Fig. 4 | Renumber in citation order |
| I3 | G10 Fig. 2 / Table 2 | Same 13 contrasts shown twice | Keep both (default) or move Fig. 2 (contingency) |
| I4 | Supplement | 3 legacy "onset" labels (S6 rows "onset dated at right end R / midpoint"; exclusions) versus the main text's "event" | Wording alignment in the supplement |
| I5 | Supplement | 18 repository source paths (`stageG/...`) inside the text | Keep for the repository; replace by an archive pointer in a submitted supplement |
| I6 | G10 references to "Supplementary Table S1/S3/S6" | The supplement is organised by sections S1/S3/S6 (tables within them) | Cite as "Supplementary §S1" or label the tables |
| I7 | Doc 23 §9 | "NOT ready" and open decisions predate G10 | Superseded by the G10 acceptance (G10 change summary) |
| I8 | Doc 22 §2 | Its header describes the Stage F draft | Historical; §4 records the G10 resolution |
| I9 | G10 abstract | ≈ 470 words, structured, abbreviations | Must become 150–250 words in one paragraph (doc 29 §3.5) |
| I10 | G10 style | Bullet-heavy Markdown | Convert to prose (no meaning change) |
| I11 | Doc 27 venue recommendation | Out of scope by your instruction | Ignore for implementation; doc 29 governs the format |

## 15. Readiness summary

| Area | Ready? | Notes |
|---|---|---|
| Scientific content and numbers | **Yes** | G10 + supplement, verified 96/96; claims fixed by doc 22 |
| Boundaries | **Yes** | All nine present (§5) |
| Figures (data) | **Yes** | Source CSVs present |
| Figures (graphics) | **No** | Regeneration needed for template compliance (R7) |
| Tables | **Yes** (content) | Typesetting only |
| References (content) | **Mostly** | 37 verified; M1–M3, M5 open; style conversion needed |
| Data and code statement | **No** | U8, M4, M6 |
| Author information | **No** | U1–U11 |

**Before LaTeX writing can start, from you or the faculty:**
1. Approval of doc 28R.
2. U1–U4 and U9 (or approval to use marked placeholders).
3. The R8 reference rule. If it is "all names", the M1 lists must be verified first.
