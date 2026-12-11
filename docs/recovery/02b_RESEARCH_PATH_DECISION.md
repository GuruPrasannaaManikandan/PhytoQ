# 02b — Research Path Decision (Stage 3)

Inputs: 01 (label audit) and 02 (dataset investigation).

## Path assessment

**Path A, genuine pre-symptomatic infection forecasting: REJECTED.**
- ETH SympAtique has no independent infection status. Non-inoculated plots reach 100% lesion detection, so the inoculation factor cannot act as a label.
- No public wheat RGB dataset with molecular confirmation was found.
- The nearest candidate is Fedotov stem-rust hyperspectral (inoculated vs mock). It is restricted-access, has 12 pots, is hyperspectral and chamber-grown, and has no molecular confirmation. Even if obtained, it would support "classify inoculated vs mock plants at DPI 4–5". It would not support "detect confirmed infection", and the treatment label is per pot rather than per imaged unit.

**Path C, combined framework: REJECTED for now.**
- The second task's data are not accessible (Zenodo record "Restricted").
- It is a different pathogen, modality and setting. It could not share a model or validate Task 1. Adding it would dilute the paper without strengthening its central claim.
- Revisit only if access is granted and the record is checked.

**Path B, stronger visible-lesion-onset forecasting: SELECTED.**

## Decision matrix

| Criterion | Path A | Path B | Path C |
|---|---|---|---|
| Ground-truth validity | No valid label available | Valid for *automated first-lesion detection* (not pathogen-specific) | Task 2: inoculation, not infection |
| Dataset availability | None found | Already in use (CC BY 4.0) | Task 2 restricted |
| Longitudinal suitability | — | Daily, 260 leaves (pool of 1,029) | Task 2: 6 days, 12 pots |
| Reproducibility | — | High (public data, code exists) | Low |
| Scientific contribution | Would be high, but cannot be achieved | Moderate: leaf-level lesion-onset forecasting from RGB + weather appears little studied (see 03) | Low added value |
| Implementation effort | — | Moderate | High |
| Publication potential | — | Realistic in a plant-phenotyping or agri-ML venue, not a quantum-flagship venue | Weak |
| Constraint compatibility | Would need wet lab (forbidden) | Yes | Yes, but adds a modality |

## Exact task statement (Path B)

> Given an RGB image of a wheat leaf with no automatically detected lesion at time t0 (plus optional site weather up to t0), predict whether ETH's segmentation pipeline will first detect ≥1 lesion on that leaf within (t0, t0+k] days, k ∈ {3, 5, 7}.

Terminology to use: "visible lesion onset" or "first detected lesion".
Terminology to drop: "pre-symptomatic infection", "infection detection", "disease detection before infection".

## Required strengthening (detailed in Stage 6)

1. Reframe the problem as **time-to-onset** (discrete-time survival model, censoring-aware). The binary horizons remain secondary views. Since 98.5% of leaves eventually show a lesion, timing is the real signal.
2. Add **temporal/date controls**: a date-only baseline (day-of-year plus year), a leave-one-year-out test, and an ablation of `obs_index_in_seq`.
3. Keep plot-grouped splits. Bootstrap by plot.
4. Report a sensitivity analysis with a stricter threshold (for example ≥2 lesions, or pycnidia present) to show robustness to segmentation noise.
5. Use the inoculation and fungicide treatment as a stratification or covariate, never as a label.
