# 21 — Final Model and Modality Decision (Stage G, G8 and G9)

**Status:** written 2026-12-13. **This document proposes; it does not adopt.**

The approved model (doc 11 C.8: **R**, calendar + hand-crafted RGB, B1_tv, decoupled penalty) is unchanged. Any change in its status or framing requires the user's approval (§4).

## 1. Validation matrix (G9)

Δ is the held-out log-likelihood per leaf unless stated. CI is the 95% plot bootstrap.

| Row | Protocol / cohort | Leaves (events) | Plots | Result for R (or the stated contrast) | Inference class | Source |
|---|---|---|---|---|---|---|
| V1 | Grouped CV 5 × 5, full cohort | 460 (456) | 81 | R − cal +0.147 (0.074, 0.215); DR − D +0.108 | Stage G primary: **inconclusive** | doc 17 §4 |
| V2 | Grouped CV, healthy-pixel features | 460 (456) | 81 | R42 − cal +0.138; R − R42 +0.009, equivalent | primary (GP4) inconclusive; equivalence descriptive | doc 17 |
| V3 | Grouped CV, beyond detected damage | 460 (456) | 81 | DDmgR − DDmg +0.075 | inconclusive | doc 17 |
| V4 | Grouped CV, season control | 460 (456) | 81 | YR − Y +0.144; season share of the gain 0.02 (−0.14, 0.15) | inconclusive; share descriptive | doc 17 |
| V5 | Subset C1, no class-85/212 pixels at the origin | 268 leaves, 755 origins | 60 | per interval −0.000 (−0.022, 0.022) | descriptive | doc 17 |
| V6 | Subset C2, no detected damage at the origin | 231 leaves, 403 origins | 55 | per interval +0.012 (−0.015, 0.044) | descriptive | doc 17 |
| V7 | Subset C3, leaves undamaged at first image | 212 leaves, 1,110 origins | 55 | per interval +0.028 (0.009, 0.045) | descriptive | doc 17 |
| V8 | LOYO 2023 → 2024 | 285 (283) | — | R − cal +0.273 (0.188, 0.352) | descriptive | doc 17, Stage C |
| V9 | LOYO 2024 → 2023 | 175 (173) | — | R − cal +0.025 (−0.084, 0.137) | descriptive | doc 17, Stage C |
| V10 | Forward chaining, 2023: cutoffs 154 / 157 / 160 | test 21 / 18 / 12 leaves | 11 / 11 / 8 | BSS vs training base rate 0.08 / 0.15 / 0.32; ΔBS vs cal 0.002 / 0.001 / 0.019; slope 11.1 / 7.0 / 4.7 | pre-specified rule: **not established** | doc 19 |
| V11 | Forward chaining, 2024: cutoffs 157 / 160 (154 not estimable) | test 100 / 55 leaves | 25 / 22 | BSS 0.03 / 0.53; ΔBS 0.006 / −0.001; slope −8.7 / 0.26 | not established | doc 19 |
| V12 | Heading vs calendar time, common λ_spl (complete-case cohort) | 378 | — | cross-season gain shrinks from +1.43 to +0.08 as λ_spl rises; within season n.s. | pre-specified rule: **inconclusive**; oracle | doc 19 |
| V13 | Onset intervals > 5 d excluded (fixed penalty) | 396 (392) | — | R − cal +0.256 (0.170, 0.338) | robustness | doc 16 P13 |
| V14 | Onset intervals > 3 d excluded | 389 (385) | — | +0.288 (0.206, 0.361) | robustness | doc 16 P13 |
| V15 | ≥ 100-px whole-leaf class-85 event | 286 (284) | — | +0.008 (−0.066, 0.073); LOYO −0.76 / −0.14 | robustness; cohort also changes | doc 16 P13 |
| V16 | Calibration within season | 1,636 certain origins | 81 | intercepts +0.34 to +0.83 (under-prediction), slope ≈ 1 at H3 | descriptive (doc 12 C.5) | doc 12 |
| V17 | Quantum heads vs linear / trigonometric (Stage B) | 460 | 81 | registered: all inconclusive; post-hoc B = 20,000: 5 / 7 worse than linear, none better | registered + post-hoc, labelled | docs 09, 10, 20 |

## 2. Modality decision (G8)

| Modality | Within-season predictive | Independent of the label instrument | Available at prediction time | Cross-season | Decision |
|---|---|---|---|---|---|
| Calendar time | baseline | — | yes | fails (phenology / spline) | keep as baseline |
| Design (treatment, genotype, year) | Y − cal equivalent to 0; D − cal not supported | — | yes | unstable | do not claim |
| Hand-crafted RGB (whole leaf) | +0.15 estimate, **inconclusive** | **no**: tracks existing damage progression (doc 17 §6) | yes | 2023 → 2024 partial; 2024 → 2023 none | keep as the descriptive within-season model; **no early-warning claim** |
| Healthy-pixel RGB (class 42) | equivalent to whole-leaf RGB | partially: no damage pixels, but describes damaged leaves | yes | same pattern | diagnostic only |
| Segmenter damage (PLACL, Dmg) | largest estimate (GP9 +0.23), inconclusive | **circular** | yes | unstable (LOYO CIs span 0) | control only, never evidence |
| ResNet-18 embedding | worse than RGB (plot bootstrap only; not re-tested under the three-part rule) | no (same mask; encodes season) | yes | worse | report as negative |
| Weather | excluded | — | yes | harmful | report as negative |
| Heading-relative time | not measurable within season | — | **no** (unknown at 40.4% of origins) | smoothing-dependent | retrospective only |
| Simulated quantum heads | worse than linear (post-hoc) | — | — | penalty-confounded | negative; no advantage |

## 3. What the selected model is, and what it is not

**It is:**
- the best held-out-likelihood candidate under the pre-registered mechanical rule (doc 11 C.8);
- a retrospective, within-season description of how the image state at an origin relates to the time until the segmenter counts a lesion object.

**It is not:**
- a forecasting tool (G3 not established; calibration fails out of time);
- an early-warning or pre-symptomatic detector (doc 17 §6);
- a cross-season model (LOYO 2024 → 2023);
- statistically supported over the calendar baseline under the agreed rule (doc 20).

## 4. Proposal for approval

**Recommended: (A) keep R** as the selected model, with the scope above.
- The selection rule was defined on point estimates and was applied correctly.
- Stage G changes the interpretation and the confidence, not the ranking.
- No model is replaced.

**Alternatives**
- **(B)** Report **cal** as the primary model and R as an exploratory extension, because no image contrast meets the three-part rule. This departs from the registered selection rule and would be a documented protocol deviation.
- **(C)** Report no "selected model", and present a comparison table only.

**Effect on the manuscript:** under (A) the model description stays; the framing changes are listed in doc 22 §3.

---

## 5. Decision record (appended 2026-12-13)

**The user chose option (A): keep R, with the revised scope.**
- R (calendar + hand-crafted RGB, B1_tv, decoupled penalty; doc 11 C.8) remains the selected model. The selection rule and the model specification are unchanged; no protocol deviation arises.
- It is presented as a retrospective, within-season descriptive model of time to the first segmenter-counted lesion object (size- and area-gated).
- It is not presented as a forecasting tool, an early-warning or pre-symptomatic detector, a cross-season model, or as statistically supported over the calendar baseline under the three-part rule (§3; doc 20).
- The manuscript revision (G10) applies this framing. The revision itself, and the title choice, still need separate approval (doc 23 §9).
