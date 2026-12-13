# 18 — Prediction-Time and Leakage Audit (Stage G, G2)

**Status:** written 2026-12-13.

**Sources:**
- code inspection: `src/recovery_v2/*.py`, `scripts/recovery_v2/run_stage{C,D,G}_*.py`;
- doc 16 (G2, P6, P11, P12);
- Stage G verification (`runs/recovery_v2/stageG/verify_stageG.json`).

## 1. Feature availability at the forecast origin t₀

| Feature | Source | Known at t₀? | Future information? | Deployable? | Used in |
|---|---|---|---|---|---|
| Calendar day (fractional doy) | timestamp | yes | no | yes | all survival models |
| Year / season | design | yes | no | within season only: it identifies the environment and cannot transfer | D, Y sets |
| Treatment, genotype, block, leaf tag | design | yes | no | yes | D, X sets |
| Plot identity | design | yes | no | grouping unit only, never a covariate | CV and bootstrap |
| **Heading date** | plot phenology | **no for 688 / 1,704 complete-case origins (40.4%)**; 2023: 370 / 1,017, 2024: 318 / 687 | **yes** | **no**: retrospective / explanatory only | Stage C hd_cc / hd_imp, Stage G G6 |
| RGB at t₀, change since the previous origin, history flag | images at or before t₀ | yes | no: the change uses the leaf's *previous origin* | yes, but they encode existing damage (doc 17) | R, R42 |
| ResNet-18 PCs | image at t₀; PCA fitted on training origins | yes | no | yes (same caveat) | E sets |
| PLACL and other segmenter damage measures at t₀ | segmenter at t₀ | yes | no | available, but **circular** with the event instrument; only an explicit existing-damage control | P, SG, Dmg |
| Weather, 14-day causal window | MeteoSwiss station | yes | no | available; exploratory (181 unique vectors, station about 10 km away) | docs 05, 07, 14 |
| Covariate standardisation | training rows only (`survival.py`, `survival_c.py`) | — | no | ok | all |
| Images per leaf, images before onset, sequence length | full sequence | no | **yes** | banned; never used in Stage C/D/G covariates (Stage D D2 code scan) | — |
| dt_L, dt_R, dt_end, interval status, labels | event time | no | **yes** (target) | banned as covariates | evaluation only |
| Certain-label subset for binary metrics | event time | — | yes, by construction | evaluation only; outcome-dependent selection biases calibration (doc 12 Part D) | binary metrics |

## 2. Leakage checks, with status

| # | Check | Status | Evidence |
|---|---|---|---|
| L1 | Outer test leaves never used in fitting, inner selection or standardisation | **passed** | Stage A C4. G1 reproduction: 135 / 135 fits identical to Stage C, including train / test leaf sets (`stageG/g1/reproduction_check.json`). |
| L2 | ResNet PCA fitted on training origins only | passed | `run_stageC_models.zfun` |
| L3 | RGB change features causal | passed | `images.rgb_features`, `images_g.add_causal_deltas` |
| L4 | G3 training window: no interval with tb > cutoff, no test-plot leaf, λ selected inside the window, base rate from training rows resolvable by the cutoff | **passed** | `survival_g` tests (finite / bounded predictions; before / at / after cutoff; training window and baseline unchanged when post-cutoff and test data are altered); independent re-derivation for all 25 fits (`verify_stageG.json` g3) |
| L5 | G3 window labels reproduce the historical certain-label rule with no cutoff | passed | all 2,023 origins, H3 / H5 / H7, exact |
| L6 | **Stage D forward chaining** | **failed (historical)**. BSS reference was the *test* prevalence (oracle); λ was fixed from full-season fits containing test plots and the post-cutoff period; calendar spline extrapolated. | doc 16 F5 / F6 / §G3; corrected design in G3 (doc 19) |
| L7 | **Stage D cross-season sensitivity columns** | **failed (historical)**: fixed penalties chosen on folds including the target season | doc 12 Part D §1 |
| L8 | **Heading imputation** (Stage C hd_imp) used genotype means including test plots | **failed (historical, sensitivity analysis only)** | doc 13 E6 #17. G6 uses the complete-case cohort without imputation. |
| L9 | Genotypes unseen in training coded as the reference level | **limitation** | LOYO (doc 13 E6 #18); G3: 3–4 test genotypes per season unseen in training plots (`g3_fits.csv`, `unseen_test_genotypes`) |
| L10 | Heading-anchored time used as if available | **limitation (oracle)**: future information for 40.4% of origins | Stage C D-C6; G6 availability (`g6_decision.json`) |
| L11 | Outcome-dependent evaluation subset (certain labels) | **limitation**: bounds reported (ambiguous = 0 / 1) | doc 12; doc 17 subsets |

## 3. Three categories

- **Prediction-time information (deployable in principle):** calendar time, design factors, RGB and ResNet image features at t₀, segmenter damage at t₀ (circular), weather.
- **Retrospective explanatory information:** heading-relative time.
- **Future information or leakage (excluded from all Stage C, D and G covariates):** sequence-derived counts and event-time quantities.

Historical analyses with leakage (L6, L7, L8) are corrected or reclassified in docs 19 and 21. Their outputs are preserved unchanged.

## 4. Consequences for claims

- Stage D's "no model beats the base rate" (doc 12 C.3) is **withdrawn as evidence**; it is replaced by doc 19.
- Stage D cross-season sensitivity columns are not effect estimates (doc 12 Part D).
- Heading-time results are oracle analyses, and confounded with smoothing (G6, doc 19 §4).
