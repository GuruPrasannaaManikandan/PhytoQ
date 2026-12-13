# 17 — RGB Biological Validity Audit (Stage G, G1)

**Status:** written 2026-12-13 from verified Stage G outputs. The user accepted G1 as the completed experimental record.

**Sources:**
- doc 16, sections P1, P2, P4, P5, P9 and P10;
- `runs/recovery_v2/stageG/analysis/g1_*`, `stageG/features/`, `stageG/diag/`.

Nothing in this document replaces a historical result. Docs 05, 11 and 12 remain as written; their corrections are listed in §7.

**Outcome:** *first segmenter-counted lesion object (size- and area-gated)*. This means the first time the ETH SymptomTracker counts a class-85 connected component that is at least 1,000 px after morphology and lies inside the white-ink marker polygon. It is not infection onset, pathogen detection or the first biological symptom.

---

## 1. Question

Does the hand-crafted RGB signal (29 features: 14 at the origin, 14 changes since the previous origin, and a history flag) carry information beyond:
- the damage the segmenter already sees at the origin;
- season identity;
- calendar progression?

## 2. What the "lesion-free" origins contain (exact definitions; doc 16 P1–P2)

| Statistic | Numerator / denominator | Value |
|---|---|---|
| Origins with ETH PLACL > 0 | 1,268 / 2,023 origins | 62.7% |
| Origins with class-85 pixels in the aligned mask | 1,229 / 2,023 | 60.8% |
| Origins with any detected damage class (85, 127, 170, 212, 255) | 1,620 / 2,023 | 80.1% |
| Origins with no detected damage | 403 / 2,023 | 19.9% |

- PLACL = (85 + 212) / (42 + 85 + 212). It includes pycnidia and excludes insect damage and rust.
- The 39 origins with PLACL > 0 but no class-85 pixel carry pycnidia only.
- Mask-class meanings were verified against the ETH tables for all 2,023 origins: class 42 equals `la_healthy`, class 127 equals `la_insect`, and `la_tot` equals the sum of classes 42 + 85 + 127 + 212 + 255; all exact.

**3-day onset prevalence (certain labels):**

| Origins | Prevalence |
|---|---|
| No detected damage | 0.130 |
| No class-85 pixels | 0.297 |
| With class-85 pixels | 0.626 |
| Class-85 ≥ 1,000 px | 0.849 |

For most origins, the forecast is therefore *when existing sub-threshold damage becomes a counted object*. It is not the first appearance of damage on a clean leaf.

## 3. Feature construction (verified in code)

**Historical R (unchanged):**
1. masked JPEG (mask > 0 kept);
2. 96 × 384 bilinear canvas;
3. white-mark suppression;
4. 14 statistics over foreground pixels.

Every class contributes, including damage classes.

**Healthy-pixel R42 (new, `src/recovery_v2/images_g.py`):**
- the same canvas and the same statistics;
- pixel **selection**, with no zeroing, so no shape artefact (contrast Phase 4 DEC-03);
- excludes every canvas pixel whose bilinear resampling footprint contains a damage-class pixel, after an 8-px full-resolution dilation for JPEG bleed;
- `rgb_fg_canvas_frac` keeps its whole-leaf meaning (leaf geometry).

R42 describes *pixels labelled class 42 away from damage footprints*. It does not describe healthy tissue.

**Checks:**
- 0 empty healthy regions;
- all 403 undamaged origins reproduce the historical features exactly;
- canvas foreground excluded: median 0.34%, p90 3.0%, max 38.7% (1,620 origins);
- 8 dedicated tests pass, including invariance to the colours of excluded pixels and equality with the historical extractor.

**Resize boundary audit (`stageG/diag/resize_boundary_summary.json`):**
- Of the class-42 pixels in a nearest-neighbour resized mask, a median of 0.18% (p90 1.6%, max 22%; 1,617 origins) have damage colour mixed in by bilinear RGB resampling. R42 excludes all of them.
- A plain nearest-neighbour class-42 rule would shift the spread-type features by 0.35–0.68 SD **even on undamaged leaves**, because the mask edge and the RGB foreground edge differ (IoU 0.978). That rule was therefore rejected.
- R42 differs from historical R by 0.004–0.05 SD on average.

**Dmg (existing detected damage):**
- log1p of the class-85, 127, 212 and 255 pixel fractions, plus pycnidia present;
- circular with the event instrument by design: it is the control, never evidence.

## 4. Results (grouped CV, 460 leaves, 2,018 intervals, 81 plots, 45 imaging dates)

Δ is the held-out log-likelihood per leaf (nats).

| | Contrast | Δ | Req. 1: plot bootstrap 95% CI | Req. 2: plot × date 95% CI (per interval) | Holm p, req. 1 / 2 / 3 | Classification |
|---|---|---|---|---|---|---|
| GP1 | R − cal | +0.147 | 0.074, 0.215 | 0.001, 0.066 | 0.009 / 0.32 / 0.076 | inconclusive |
| GP2 | YR − Y | +0.144 | 0.074, 0.214 | 0.002, 0.065 | 0.009 / 0.32 / 0.099 | inconclusive |
| GP3 | DR − D | +0.108 | 0.039, 0.178 | −0.002, 0.053 | 0.009 / 0.32 / 0.101 | inconclusive |
| GP4 | R42 − cal | +0.138 | 0.069, 0.206 | 0.001, 0.063 | 0.009 / 0.32 / 0.099 | inconclusive |
| GP5 | YR42 − Y | +0.130 | 0.060, 0.196 | 0.002, 0.060 | 0.009 / 0.32 / 0.101 | inconclusive |
| GP6 | DR42 − D | +0.095 | 0.031, 0.160 | −0.004, 0.047 | 0.015 / 0.32 / 0.101 | inconclusive |
| GP7 | DDmgR − DDmg | +0.075 | 0.018, 0.135 | −0.004, 0.041 | 0.022 / 0.32 / 0.101 | inconclusive |
| GP8 | DDmgR42 − DDmg | +0.072 | 0.015, 0.130 | −0.004, 0.039 | 0.022 / 0.32 / 0.101 | inconclusive |
| GP9 | Dmg − cal | +0.228 | 0.150, 0.304 | 0.018, 0.085 | 0.009 / 0.081 / < 0.001 | inconclusive |

All estimates are positive. **None is statistically supported** under the three-part rule (doc 20). Positive estimates are reported as estimates, not findings.

**Descriptive (90% plot-bootstrap CI against ±0.03):**

| Contrast | Δ (90% CI) | Reading |
|---|---|---|
| R − R42 | +0.009 (−0.008, 0.024) | **equivalent** |
| DR − DR42 | +0.014 (0.002, 0.024) | equivalent |
| Y − cal | +0.010 (−0.013, 0.028) | equivalent; year adds nothing to calendar time within season |
| R − Y | +0.138 | — |
| Season share of the R gain, 1 − GP2/GP1 | 0.02 (95% CI −0.14, 0.15) | — |

**Secondary subsets (descriptive; held-out interval log-likelihood per interval, R − cal):**

| Cohort (distinct populations) | Origins / leaves / plots | 3-day positives (certain) | R − cal per interval (95% CI) |
|---|---|---|---|
| C0 all eligible at-risk origins | 2,023 / 461 / 81 | 817 / 1,636 | +0.034 (0.017, 0.049) |
| C1 no class-85/212 pixels at the origin | 755 / 268 / 60 | 170 / 598 | −0.000 (−0.022, 0.022) |
| C2 no detected damage at this origin image | 403 / 231 / 55 | 43 / 330 | +0.012 (−0.015, 0.044) |
| C3 all origins of leaves whose first image had no detected damage | 1,110 / 212 / 55 | 384 / 897 | +0.028 (0.009, 0.045) |

C2 is not pathogen-negative or infection-free.

**Cross-season (descriptive, requirement-1 CI):**

| Contrast | 2023 → 2024 | 2024 → 2023 |
|---|---|---|
| R − cal | +0.27 (0.19, 0.35) | +0.03 (−0.08, 0.14) |
| GP7 | −1.57 (−4.60, 0.23) | — |

**Event-definition robustness (G4, doc 16 P13):**

| Variant | R − cal |
|---|---|
| Primary (fixed penalties, Stage D S0) | +0.151 (0.078, 0.221) |
| Event intervals > 5 d removed | +0.256 (0.170, 0.338) |
| Event intervals > 3 d removed | +0.288 (0.206, 0.361) |
| Alternative ≥ 100 whole-leaf class-85-pixel event (286-leaf cohort) | +0.008 (−0.066, 0.073); negative across seasons |

The cohort change and the definition change cannot be separated in the ≥ 100-px variant.

## 5. Pre-specified decisions (doc 16 P5)

| Question | Rule outcome |
|---|---|
| G1-E1 healthy-tissue colour vs damage pixels | **mixed / inconclusive.** R and R42 are equivalent, but GP5 and GP6 are not statistically supported. |
| G1-E2 beyond detected damage | **inconclusive** (GP7 and GP8 not supported; GP7 not equivalent to 0) |
| G1-E3 beyond season | **not established** (GP2 not supported). Descriptively, season explains almost none of the gain. |
| Independent early-warning signal (GP5, GP6, GP8 all supported) | **not met** |

## 6. Classification of the RGB signal

**Insufficiently identifiable, with a pattern most consistent with tracking progression of already-present damage.**

The evidence:
1. Excluding damage pixels changes nothing measurable (R ≈ R42). The colour information is not *in* the damage pixels themselves, but it may still describe the leaf state around existing damage.
2. On origins with no lesion pixels (C1, C2), the R − cal difference is indistinguishable from zero. Those subsets are smaller, so this is not a demonstration of absence.
3. When the event moves earlier to a 100-px whole-leaf threshold, the gain disappears. That threshold removes leaves already damaged at entry and shortens the time to event.
4. Year identity explains almost none of the within-season gain.

These patterns are consistent with the colour features describing the state of a leaf whose damage is approaching the detector's object gate (lesion growth, chlorosis or senescence around lesions, rust). They are not consistent with an independent pre-visual signal.

None of the contrasts reaches statistical support, so this classification is an interpretation of estimates, not a confirmed mechanism. Chlorosis, senescence, rust and lesion growth cannot be separated with these data.

**Permitted wording:** "Hand-crafted RGB features improved within-season held-out likelihood of the segmenter-counted lesion-object time by about 0.15 nats per leaf. The improvement was not statistically supported under cluster-aware and corrected tests, was not distinguishable from zero on origins without detected lesion pixels, and did not persist when the event was defined at an earlier lesion-pixel threshold."

**Not permitted:**
- independent early-warning information;
- pre-symptomatic detection;
- healthy-tissue colour as a mechanism.

## 7. Corrections to earlier records (appended here; the originals are not edited)

- **Doc 05 / doc 11:** describing R as "non-circular" omitted that the RGB features include damage pixels and that 80% of origins carry detected damage. Phase 3 and Phase 4 had documented the class-85 issue (doc 16 F19).
- **Doc 12 C.7 claim 12:** the "PLACL = 0 origins" analysis (598 certain origins, PR-AUC 0.533 vs 0.439) used the PLACL definition. The G1 C1 subset (class-85/212 = 0; the same 598 certain origins) gives R − cal per interval −0.000 (−0.022, 0.022) on the survival likelihood. The binary ranking gain is not matched by a likelihood gain.
- **Docs 11 and 12, "RGB improves prediction":** this is an estimate, statistically supported only under the plot bootstrap (requirement 1); it is inconclusive under the agreed rule (doc 20).
