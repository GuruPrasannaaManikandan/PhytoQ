# 22 — Claim-to-Evidence Matrix (Stage G, G12)

**Status:** written 2026-12-13.

This document supersedes the claims tables in doc 12 C.7 and Part D, which remain as historical records.

**Classification scale:** Supported · Partially supported · Inconclusive · Not supported · Not testable.

"Supported" requires a pre-specified analysis that meets its own decision rule. For likelihood contrasts that is the three-part rule (doc 20 §3).

## 1. Matrix

| # | Claim | Evidence (experiment → output) | Result | Main limitation | Classification | Allowed wording |
|---|---|---|---|---|---|---|
| 1 | Hand-crafted RGB improves within-season held-out likelihood over calendar time | G1 GP1 → `g1_primary_family.csv`; Stage C #3 | +0.147 (0.074, 0.215); requirement 1 rejects, requirements 2 and 3 do not | Shared imaging-day dependence; overlapping CV | **Inconclusive** (positive estimate) | "improved held-out likelihood by an estimated 0.15 nats per leaf; not statistically supported under cluster-aware and corrected tests" |
| 2 | RGB adds beyond design (treatment, genotype, year) | GP3; Stage C #4 | +0.108; inconclusive | as #1 | **Inconclusive** | estimate only |
| 3 | RGB adds beyond season identity | GP2; Y − cal equivalent | +0.144; season share 0.02 (−0.14, 0.15) | — | **Inconclusive** (descriptively, season explains little) | "year identity explained little of the estimate" |
| 4 | RGB carries information independent of detected damage | GP7, GP8; subsets C1 and C2 | +0.075 / +0.072 inconclusive; C1 −0.000 (−0.022, 0.022); C2 +0.012 (−0.015, 0.044) | Smaller subsets; damage covariates are circular controls | **Not supported** | "no gain distinguishable from zero on origins without detected lesion pixels" |
| 5 | RGB signal comes from healthy-tissue colour | GP4–GP6, R − R42 | R ≈ R42 (equivalent); GP5 and GP6 inconclusive | Class 42 ≠ healthy tissue; R42 still describes damaged leaves | **Inconclusive**: diagnostic equivalence only | "excluding damage-class pixels did not change the estimate" |
| 6 | RGB provides early-warning / pre-visual information | G1 (#4, #5), G4 ≥ 100-px variant | Gain vanishes with an earlier event threshold (+0.008, CI −0.066, 0.073) | Cohort and definition change together | **Not supported** | must not be claimed |
| 7 | Pre-symptomatic or pathogen-specific detection | — | No infection or pathogen ground truth | Event is a segmenter-counted object | **Not testable** | must not be claimed |
| 8 | Hand-crafted RGB better than ResNet-18 | Stage C #5; doc 12 claim 3 | −0.089 for ResNet; corrected-t Holm 0.23; not re-tested under requirement 2 | One frozen backbone | **Partially supported** (plot bootstrap only; label as such) | "the ResNet embedding performed worse (plot-cluster bootstrap); not robust under the corrected test" |
| 9 | RGB adds beyond PLACL | Stage C #7 | +0.112 (plot bootstrap) | PLACL is circular; corrected t not significant | **Partially supported** (label as #8) | as #8 |
| 10 | Design factors add predictive value | Stage C #1, #2; Y − cal | equivalent / inconclusive | — | **Not supported** | — |
| 11 | Models generalise across seasons | LOYO (V8, V9) | 2023 → 2024 partial; 2024 → 2023 none | Two seasons, one site | **Not supported** | "cross-season transfer was not achieved" |
| 12 | Cross-season failure reflects a phenological offset | G6 | Gain large only with a flexible spline; disappears at λ_spl 100; within season n.s. | Oracle (heading unknown at 40.4% of origins) | **Inconclusive** (smoothing-dependent, retrospective) | "a heading-relative time scale improved cross-season fit only under flexible calendar baselines" |
| 13 | Practical within-season forward forecasting | G3 | Not established at any evaluable cutoff; calibration fails; skill over base rate comes from calendar timing | Small test cohorts; one window not estimable | **Not supported** | "forward forecasting from early-season data was not established" |
| 14 | Stage D "no model beats the base rate" | Stage D D3 | Oracle reference; λ leakage; extrapolation | — | **Withdrawn** (invalid evidence) | do not cite |
| 15 | Predicted probabilities are calibrated | doc 12 C.5; G3 | Within season: slope ≈ 1 but intercepts +0.34 to +0.83; out of time: fails | Certain-label subset is outcome-dependent | **Partially supported** (within-season CV only) | "under-predicted risk within season; not calibrated out of time" |
| 16 | Interval censoring matters | Stage D S2 | R − cal +0.067 (−0.007, 0.139) under right-end dating vs +0.147 | Sensitivity only | **Supported** as a methodological finding (descriptive, pre-registered sensitivity) | "treating onset as exact roughly halved the estimate" |
| 17 | RGB estimate robust to onset-window width | G4 (> 5 d, > 3 d excluded) | Estimate rises (+0.256, +0.288) | Fixed penalties | Descriptive robustness | "larger when wide onset windows were excluded" |
| 18 | Decoupling the penalty improves the model | doc 11 #10–11 | equivalent within season; worse across seasons | — | **Not supported** | — |
| 19 | Simulated quantum circuits improve on classical heads | Stage B registered (B = 2,000) and post-hoc (B = 20,000) | Registered: inconclusive (resolution defect). Post-hoc: 5 / 7 worse than linear; none better or equivalent; equivalent to trig control | Separable control; asymmetric lin penalty | **Not supported**; no quantum advantage | "no advantage; registered result inconclusive; post-hoc sensitivity found circuits worse than a linear head" |
| 20 | Weather adds transferable information | docs 05, 07, 14 | Harmful across seasons | 181 unique vectors | **Not supported** | — |

**Tally:**

| Classification | Count |
|---|---|
| Supported | 1 (methodological #16) |
| Partially supported | 3 (#8, #9, #15) |
| Inconclusive | 5 (#1, #2, #3, #5, #12) |
| Not supported | 8 (#4, #6, #10, #11, #13, #18, #19, #20) |
| Not testable | 1 (#7) |
| Withdrawn | 1 (#14) |
| Descriptive | 1 (#17) |

## 2. Manuscript and supplement consistency audit

Audited files: `paper/PHYTOQ_MANUSCRIPT_DRAFT.md` (dated 2026-12-13, Stage F, before Stage G) and `paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md`.

The F3 numeric check (62 numbers) remains valid for the *numbers it checks*. The issues below concern statements Stage G has made wrong or incomplete. **They are blocking** unless marked otherwise.

| # | Location (manuscript line) | Current statement | Problem | Required change | Claim |
|---|---|---|---|---|---|
| M1 | Title options (14–17); 8, 23, 43, 64, 126, 352, 386 | "first visible (foliar) lesion", "lesion-free" / "symptom-free leaves", "Forecasting …" in the recommended title | The outcome is a segmenter-counted object; 80% of "lesion-free" origins carry detected damage; G3 did not establish forecasting | Use the outcome name *first segmenter-counted lesion object (size- and area-gated)*; describe origins as "without a counted lesion object"; drop "Forecasting" from the title, or qualify it. **Title still needs your approval.** | #1, #7, #13 |
| M2 | Abstract 34; Table row 232 | "+0.147 … Holm p = 0.003" presented as significant | Inconclusive under the agreed rule | Report the estimate and CI; state that it is not supported under the date-aware bootstrap and the corrected t | #1 |
| M3 | 35, 252 | ResNet worse "Holm p = 0.025"; feature-group Holm p | Plot bootstrap only | Label the inference method; add the corrected-t result | #8 |
| M4 | 41, 342–343, 375; Supplement S5 | "Forward forecasting … never beat the base rate"; "BSS −0.14 to −5.36" | Oracle reference, λ leakage, extrapolation (Stage D) | Replace with G3 (doc 19). Supplement S5 must be relabelled "withdrawn (oracle reference)" or replaced by the G3 tables. | #13, #14 |
| M5 | 40, 335–340, 367; Supplement S4 rows | Heading +1.45 "consistent with a phenological offset" | G6: smoothing-dependent, inconclusive | Replace with the G6 result; keep the oracle and availability caveat | #12 |
| M6 | 352, 386 (Discussion, Conclusions) | Colour features carry information "on a still lesion-free leaf", on "symptom-free leaves" | Contradicted by G1 C1 / C2 and G4 | Rewrite following doc 17 §6 permitted wording | #4, #6 |
| M7 | 167, 379 (caveat on R and E) | 63% PLACL > 0 disclosure | Incomplete | Add the G1 results (R ≈ R42; subsets; G4) | #4, #5 |
| M8 | 258, 310 | BSS values (0.127 → 0.206; ΔBSS) | BSS reference is the evaluation-sample prevalence | Label "relative to evaluation-sample prevalence" (non-blocking wording fix) | #15 |
| M9 | 31, 93, 211 (Methods) | Inference = plot-cluster bootstrap + Holm | Stage G three-part rule not described | Add the rule (doc 20 §3) and the pigeonhole citation (verify first) | — |
| M10 | 266–282 (quantum) | Registered vs post-hoc labelled | Consistent with doc 20 §5 | Add the asymmetric lin-head penalty caveat (E6 #23). Non-blocking. | #19 |
| M11 | Limitations 373–381 | Present | Add G3 window non-estimability; ≥ 100-px construct caveat; class-42 ≠ healthy | Extend (non-blocking) | — |
| M12 | Supplement | Tables S1–S… from Stage C / D | No Stage G tables | Add Stage G tables (G1 primary, subsets, G3 cutoff table, G6, G4); regenerate with `make_supplementary.py` | — |
| M13 | `check_manuscript_numbers.py` | 62 numbers | Does not cover Stage G numbers | Extend after the revision | — |

## 3. Errata register for approved records (appended corrections; originals unchanged)

| Doc | Item | Correction |
|---|---|---|
| 05, 11 | R called "non-circular" | R includes damage pixels; 80% of origins carry detected damage (doc 17 §7) |
| 10 §2 | "worse" / "better" for non-Holm-significant cells (E6 #20) | Read as descriptive direction, not significance |
| 10 | Trig control described as matched (E6 #13) | It is separable (16 terms vs 625); ρ = 0.95 is a penalty confound |
| 11 C.4 / C.9 | "+0.09 PR-AUC" (E6 #3) | Registered fold-averaged gain is +0.057; +0.09 is pooled |
| 11 | "practical value" (E6 #4) | Net-benefit gain 0.079 → 0.082 without CI; no practical-value claim |
| 11 | LOYO significance bolding (E6 #9) | Descriptive only |
| 11 | λ_spl at 0.01 "in both directions" (E6 #10) | False for 2023 → 2024 (7 of 13 sets chose 0.1) |
| 11 C.7 | Heading delay "6–9 days" (E6 #17) | 2–8.75 days (median 7.5) |
| 11 | E log-likelihood −2.305 (E6 #21) | −2.304 in the saved output (rounding) |
| 12 C.3 | "All 24 BSS < 0" | Withdrawn as evidence (oracle reference); see doc 19 |
| 12 C.7 claim 7 | Phenological offset "inconclusive (confounded)" | Now tested at common λ_spl (G6): inconclusive, smoothing-dependent |
| 12 C.7 claim 12 | PLACL = 0 binary gain | The survival-likelihood gain on the same subset is −0.000 (doc 17 §7) |
| 16 §G7 | "0.217 vs 0.128" gap | Withdrawn; verified values in doc 16 P14 / doc 20 §5 |
| Stage B | lin-head penalty asymmetry (E6 #23) | Limitation recorded in doc 20 §5 |

A pointer to this register is appended to docs 10, 11 and 12.

---

## 4. G10 manuscript revision: claim locations and resolution of M1–M13 (appended 2026-12-13)

The revised drafts are `paper/PHYTOQ_MANUSCRIPT_DRAFT.md` and `paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md`; the Stage F versions are archived in `paper/archive_preG10/`.

The classifications in §1 are unchanged; no new evidence was added. Each claim now appears in the manuscript as follows.

| # | Claim (§1) | Classification | Where and how it appears in the revised manuscript |
|---|---|---|---|
| 1 | RGB improves within-season likelihood over calendar | Inconclusive | Abstract; §5.1 Table 2; §5.2 Table 3 (GP1). Stated as an estimate "not statistically supported". |
| 2 | RGB beyond design | Inconclusive | Table 2 #4; Table 3 GP3 |
| 3 | RGB beyond season | Inconclusive | §5.2 (Y − cal equivalent; season share 0.02) |
| 4 | RGB independent of detected damage | Not supported | Abstract; §5.2 Table 4 (C1, C2); §6 |
| 5 | Signal from healthy-tissue colour | Inconclusive (diagnostic equivalence) | §4.3; §5.2 (R − R42 equivalent); §6 point 2; class 42 ≠ healthy tissue stated |
| 6 | Early-warning / pre-visual information | Not supported | §6 ("not evidence of … early-warning"); Conclusions |
| 7 | Pre-symptomatic / pathogen-specific detection | Not testable | §3 (event definition); §6; Limitations |
| 8 | Hand-crafted RGB better than ResNet | Partially supported | §5.1: "worse … under the plot bootstrap, but not under the corrected test" |
| 9 | RGB beyond PLACL | Partially supported | Table 2 #7, both inference columns |
| 10 | Design factors add value | Not supported | §5.1 "Design" |
| 11 | Cross-season generalisation | Not supported | §5.5 Table 6; Conclusions |
| 12 | Phenological offset | Inconclusive | §5.5 Table 7; §6 "Time" |
| 13 | Forward forecasting | Not supported | Abstract; §5.6 Table 8; Conclusions |
| 14 | Stage D "no model beats the base rate" | Withdrawn | §5.6 last bullet; Supplement S5b labelled WITHDRAWN |
| 15 | Calibration | Partially supported (within season only) | §5.1 (positive intercepts); §5.6 (fails out of time) |
| 16 | Interval censoring matters | Supported (methodological) | §5.4; §6 lesson 1 |
| 17 | Robust to onset-window width | Descriptive | §5.2 Table 5 |
| 18 | Decoupled penalty | Not supported | Table 2 #10–11 |
| 19 | Quantum improvement | Not supported; no advantage | §5.3 (registered vs post-hoc labelled; lin-head penalty caveat) |
| 20 | Weather | Not supported | Limitations |

**Resolution of the doc 22 §2 items**

| Item | Resolution |
|---|---|
| M1 | Outcome renamed throughout ("first segmenter-counted lesion object (size- and area-gated)"). "Lesion-free / symptom-free" removed except in one methodological lesson that quotes it. Title options withdrawn; **title not chosen** (author decision pending). |
| M2 | The abstract and Table 2 report the estimate with CI. Table 2 gives both inference columns; Table 3 applies the three-part rule (all inconclusive). |
| M3 | ResNet, PLACL and feature-group significance labelled "plot bootstrap"; corrected-t Holm p added (Table 2). |
| M4 | §5.6 and Table 8 replaced with G3. Supplement S5a added (all sets and horizons); S5b retained as WITHDRAWN. |
| M5 | Phenological-offset reading replaced by G6 (Table 7; inconclusive, smoothing-dependent). |
| M6 | Discussion and Conclusions rewritten (doc 17 §6 permitted wording). |
| M7 | Damage-at-origin Table 1, §4.3 healthy-pixel construction, §5.2 Tables 3–5. |
| M8 | BSS reference labelled "evaluation-sample prevalence" (§4.6, §5.1, §5.4, Table 6). |
| M9 | §4.6 describes the three-part rule. Owen (2007) verified (§3.2 read; reference record #38), and its mild conservativeness stated with ν values. |
| M10 | The linear-head penalty asymmetry is stated in §4.4, §5.3 and Limitations. |
| M11 | Limitations extended: damage at origins; alternative-event construct; unavailable first-event masks; a non-estimable window; conservativeness. |
| M12 | Supplement S0 and S12–S18 added (Stage G), generated from outputs by `make_supplementary_g10.py`. S6 seed-label note and S9 post-hoc label added. |
| M13 | `check_manuscript_numbers_g10.py`: 96 / 96 numbers verbatim; 5 / 5 figures; 37 references, all in the verified record. |

**Figures:** regenerated with outcome wording only (`make_paper_figures_g10.py`); the data files behind all five figures are byte-identical to Stage F. The Figure 2 title now says that its significance marks hold under the plot bootstrap only.
