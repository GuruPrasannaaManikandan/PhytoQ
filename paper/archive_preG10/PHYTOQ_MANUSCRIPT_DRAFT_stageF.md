# [TITLE PENDING AUTHOR APPROVAL — see "Title options" below]

**Status: DRAFT for author review — not submitted, not peer-reviewed.** Generated 2026-12-13 from the recovery_v2 evidence (docs `docs/recovery_v2/08`–`13`). Every number is drawn from saved outputs and checked by `scripts/recovery_v2/check_manuscript_numbers.py` (§F3 record in the Supplementary draft). Supersedes the earlier drafts in `paper/` and `docs/phase5/paper/`, which contain claims that have been withdrawn (pre-symptomatic detection, quantum benefit, external validation).

### Title options (F1; the original title is not defensible)

The original title, *"Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction Using RGB Images, Environmental Dynamics, and IoT Sensor Data"*, is rejected for four reasons:
- the target is the first **visible** lesion, so "pre-symptomatic" is false;
- no IoT or sensor data are used;
- weather was exploratory and excluded;
- the quantum models did not help.

Proposed alternatives (the authors choose one):
1. **Forecasting the first visible foliar lesion on field-grown wheat leaves from image sequences: an interval-censored survival analysis with a pre-registered quantum–classical comparison** *(recommended)*
2. Interval-censored survival modelling of visible lesion onset in wheat: image features, cross-season shift and simulated variational quantum circuits
3. Do simulated variational quantum circuits help forecast visible lesion onset in wheat? A multimodal survival benchmark on two field seasons
4. Multimodal survival models for visible lesion-onset forecasting in wheat: hand-crafted colour features outperform deep embeddings and simulated quantum circuits

---

## Abstract

**Background.** Forecasting when foliar lesions will first become visible could support targeted crop monitoring. Image-based plant disease studies, however, often report classification accuracy without temporal validation, uncertainty about the event time, or matched baselines.

**Data.** We used a public dataset of geometrically aligned leaf image sequences of field-grown wheat (ETH Zurich; one site, two seasons). From it we built a cohort of 461 tagged leaves that were lesion-free when first imaged: 456 reached a first segmenter-detected lesion and 5 were censored. The cohort provides 2,023 lesion-free prediction origins from 81 plots.

**Methods.**
- Onset is known only within the interval between consecutive images (median 1.0 day). We therefore fitted interval-censored survival models: a calendar-time spline baseline hazard with delayed entry, plus time-varying covariates.
- Covariate sets: experimental design; 29 hand-crafted RGB colour features; a ResNet-18 embedding; and the segmenter's own lesion-area output.
- We replaced the classical covariate head with simulated four-qubit variational circuits and compared them with input-matched linear and frequency-matched trigonometric controls.
- The analysis was pre-registered: plot-grouped 5 × 5 cross-validation as internal validation; leave-one-season-out as a cross-season stress test; plot-cluster bootstrap; Holm correction.

**Results.**
- Within season, adding hand-crafted RGB features to the calendar baseline improved held-out log-likelihood by 0.147 nats per leaf (95% CI 0.074–0.217; Holm p = 0.003) and PR-AUC for 3-day onset from 0.724 to 0.781.
- The ResNet-18 embedding was worse than the hand-crafted features (−0.089 nats per leaf; Holm p = 0.025).
- The RGB gain was positive in all 13 sensitivity analyses. It weakened (+0.067, CI −0.007 to 0.139) when onsets were dated at the first lesion image instead of being treated as intervals.
- Its multiplicity-corrected significance depended on the inference method: no contrast survived Holm correction under a fold-level corrected resampled t-test.
- No simulated circuit beat its matched classical control within season. Five of seven were worse than a linear head (−0.032 to −0.045 nats per leaf).
- Models transferred poorly between seasons. Training on 2024 and testing on 2023 gave negative Brier skill for every model.
- An oracle heading-date time scale recovered much of the cross-season loss (+1.45 nats per leaf for the calendar model). This is consistent with a phenological offset between seasons, but it is confounded with a change in the selected spline penalty.
- Forward forecasting within a season from early-season data never beat the base rate.

**Conclusions.** Simple colour features carry modest, within-season information about the timing of the first visible lesion. Cross-season transfer and early-season forecasting are not achieved. Small simulated variational circuits provide no benefit over matched classical models.

---

## 1. Introduction

Foliar diseases of wheat, such as Septoria tritici blotch, cause substantial yield losses (Fones & Gurr, 2015; Savary et al., 2019). Imaging-based phenotyping can quantify symptoms at scale (Mahlein, 2016; Karisto et al., 2018). Deep learning now detects and segments foliar lesions in field images (Mohanty et al., 2016; Zenkl et al., 2025).

A natural next question is **when** visible symptoms will first appear on a currently symptom-free leaf. Answering it requires three things:
- an explicit time-to-event formulation;
- honest handling of the fact that onset is observed only between imaging dates;
- validation that respects the clustered, seasonal structure of field trials (Roberts et al., 2017).

Quantum machine learning has been proposed for such small-data problems (Biamonte et al., 2017; Havlíček et al., 2019; Schuld & Killoran, 2019). However, careful benchmarks show that claimed advantages often disappear against well-tuned classical baselines (Bowles et al., 2024).

This study began as a "hybrid quantum multimodal framework for pre-symptomatic disease prediction". An audit of that work found:
- label and leakage problems;
- unsupported pre-symptomatic and quantum-benefit claims;
- a cross-season evaluation that had been described as external validation.

We report the remediated study. Its contributions are:
1. **Target.** A clearly defined event: the first lesion detected by the dataset's segmenter on a tagged leaf that was lesion-free when first imaged. We make no claim about infection or pathogen identity.
2. **Model.** An interval-censored, delayed-entry survival model with a calendar-spline baseline and time-varying image covariates, evaluated by held-out log-likelihood together with calibration and discrimination at 3, 5 and 7 days.
3. **Representations.** A pre-registered comparison of design, hand-crafted colour, deep-embedding and segmenter-derived covariates.
4. **Quantum comparison.** A pre-registered comparison of simulated variational quantum circuits against input-matched and frequency-matched classical controls.
5. **Robustness.** Analyses of event dating, inference unit, calibration, temporal forecasting and cross-season shift, including negative results.

## 2. Related work

**Wheat disease phenotyping.**
- Septoria tritici blotch is a major disease of European wheat (Fones & Gurr, 2015). Pathogens and pests cause large global yield losses (Savary et al., 2019).
- Automated image analysis of leaves has ranked cultivar resistance to Septoria tritici blotch (Karisto et al., 2018).
- High-resolution canopy imaging combined with deep learning and dynamic modelling separates disease from senescence (Anderegg et al., 2023).
- Deep segmentation detects and quantifies lesions and pycnidia in the field (Zenkl et al., 2022, 2025).
- The image sequences used here come from the dataset of Anderegg & McDonald (2026); the data record is Anderegg (2025).
- Imaging-sensor approaches to disease detection are reviewed by Mahlein (2016).

**Image-based plant disease modelling.** Convolutional networks classify disease from leaf images with high accuracy under laboratory conditions (Mohanty et al., 2016). That success does not transfer automatically to field conditions or to forecasting. We use an ImageNet-pretrained ResNet-18 (He et al., 2016) as the deep-embedding baseline.

**Survival modelling with interval censoring.**
- Interval-censored data arise whenever an event is detected only at inspection times (Turnbull, 1976; Lindsey & Ryan, 1998).
- Proportional-hazards regression (Cox, 1972) and flexible parametric spline baselines (Royston & Parmar, 2002) underlie our model.
- We follow prediction-model reporting guidance (Collins et al., 2015) and treat calibration as a primary property (Van Calster et al., 2019). Clinical usefulness is summarised by net benefit (Vickers & Elkin, 2006).

**Multimodal learning and generalisation.**
- Multimodal fusion is surveyed by Baltrušaitis et al. (2019).
- Distribution shift between environments is a central failure mode of applied machine learning (Koh et al., 2021).
- With clustered and temporally structured data, cross-validation must block on the dependence structure (Roberts et al., 2017).
- Repeated cross-validation needs corrected variance estimates (Nadeau & Bengio, 2003).
- Bootstrap inference with clustered data should resample clusters (Field & Welsh, 2007; Efron & Tibshirani, 1993).
- Multiple comparisons are controlled with Holm's procedure (Holm, 1979).

**Quantum machine learning and feature maps.**
- Variational circuits and quantum kernels embed data in Hilbert space (Havlíček et al., 2019; Schuld & Killoran, 2019; Cerezo et al., 2021).
- Angle-encoded circuits compute truncated Fourier series of their inputs (Schuld et al., 2021). This motivates our frequency-matched trigonometric control.
- Trainability can be limited by barren plateaus (McClean et al., 2018).
- Effective dimension has been proposed as a capacity measure (Abbas et al., 2021).
- Classical models trained on data can match quantum models on many tasks (Huang et al., 2021).
- Systematic benchmarks find that classical baselines frequently match or outperform small quantum models (Bowles et al., 2024).
- The simulations used PyTorch (Paszke et al., 2019); the legacy model used PennyLane (Bergholm et al., 2018).

## 3. Dataset

**Source.** High-resolution leaf image sequences with geometric alignment (Anderegg, 2025; Anderegg & McDonald, 2026; CC BY 4.0). Tagged wheat leaves in field plots were photographed repeatedly over two seasons, 2023 and 2024, at one ETH Zurich site. The images come with aligned segmentation masks and per-image lesion counts, lesion area (PLACL) and pycnidia, plus plot-level design (genotype, treatment, block) and heading dates.

**Cohort** (Supplementary Table S1):
- Of 1,029 imaged leaves, 568 already carried a lesion in their first image and were excluded, because they are not at risk of a first onset.
- The remaining **461 at-risk leaves** (175 in 2023, 286 in 2024; 81 plots; 14 genotypes; 4 treatments) contribute **2,023 lesion-free prediction origins**.
- **456 leaves** reached an onset; **5** were right-censored.
- One leaf had a single image and contributes no likelihood interval.

**Event and event time.**
- The event is the first image in which the segmenter records at least one lesion.
- Onset lies in the interval (L, R] between the last lesion-free image and that image: median width 1.02 days (IQR 0.89–1.81; maximum 9.91).
- The first lesion persisted in the next image for 434 leaves and was contradicted for 1. For 21 leaves the onset image was the last image.
- Onsets clustered later in 2024 than in 2023: median interval midpoint day of year 159.0 vs 151.6 (Fig. 1). Mean heading was also later (156.8 vs 148.9).

**Labels for discrimination metrics.**
- For horizon k ∈ {3, 5, 7} days, an origin is a certain positive if R ≤ t₀ + k, and a certain negative if L ≥ t₀ + k or the leaf is censored after t₀ + k.
- Otherwise it is ambiguous: 372, 240 and 160 origins for k = 3, 5, 7.
- Ambiguous origins are excluded from the primary binary metrics; bounds with ambiguous = 0 and ambiguous = 1 are reported.

![Figure 1](figures_recovery_v2/fig1_onset_timing_by_season.png)
*Figure 1. Timing of the first segmenter-detected lesion (midpoint of the onset interval) by season, with the mean plot heading date (dashed). Leaves with a lesion at their first image are excluded.*

## 4. Methods

### 4.1 Survival model

For leaf *i* with consecutive image times $t_{i0} < t_{i1} < \dots$, each interval $(a_{ij}, b_{ij}]$ carries the covariates $x_{ij}$ observed at its start $a_{ij}$ (a prediction origin). The hazard on the calendar time scale *u* (fractional day of year) is

$$h_i(u) = \exp\{s(u) + x_{ij}^\top\beta\}, \qquad s(u) = \sum_{m} b_m B_m(u), \quad u \in (a_{ij}, b_{ij}],$$

with a cubic B-spline baseline $s$ (6 knots over day of year 140–190). The cumulative hazard over an interval is

$$\Lambda_{ij} = e^{x_{ij}^\top\beta}\int_{a_{ij}}^{b_{ij}} e^{s(u)}\,du .$$

It is integrated exactly on a 0.05-day grid (model **B1_tv**). In the variant **A1_tv**, the baseline is held constant within each interval. Each interval contributes

$$\ell_{ij} = -\Lambda_{ij}\,(1-y_{ij}) + y_{ij}\log\{1-e^{-\Lambda_{ij}}\},$$

where $y_{ij}=1$ only for the interval in which the onset occurred. Leaves enter the risk set at their first image (delayed entry). Censored leaves contribute only $y=0$ intervals.

The penalised objective is

$$-\sum_{ij}\ell_{ij} + \lambda_{\mathrm{cov}}\lVert\beta\rVert^2 + \lambda_{\mathrm{spl}}\lVert\Delta^2 b\rVert^2,$$

with the pair (λ_cov, λ_spl) chosen from a 9 × 6 grid by inner plot-grouped 5-fold cross-validation on training plots only.

The predicted risk of onset within *k* days of an origin $t_0$ is

$$\hat r_k(t_0) = 1-\exp\{-\textstyle\int_{t_0}^{t_0+k} h(u)\,du\}.$$

### 4.2 Covariate sets

| Code | Content |
|---|---|
| cal | Calendar baseline only |
| D | Year, treatment and genotype (design) |
| X | Year, block and leaf tag (layout) |
| **R** | 29 hand-crafted RGB features at the origin: channel means and SDs, excess-green mean and 10th percentile, VARI, NGRDI, yellowness mean and 90th percentile, foreground fraction; their changes since the previous image; and a history indicator |
| E | 16 principal components of an ImageNet ResNet-18 embedding, PCA fitted within each training fold |
| P | Segmenter percentage leaf area covered by lesions (PLACL). **Circular**: it comes from the instrument that defines the event, so it is reported for context only. |

**Caveat on R and E.** The RGB and ResNet features are computed inside the segmenter's leaf mask, which also contains lesion-class pixels. At 1,268 of the 2,023 "lesion-free" origins (63%) the segmenter reports PLACL > 0 below the lesion-count threshold, and 319 (16%) report pycnidia. R is therefore not independent of the labelling instrument. The RP − P contrast (+0.112) shows that R adds information beyond PLACL, but sub-threshold lesion pixels may contribute to it.

Combinations are concatenations (for example DR = D + R).

**Banned as leakage** (Supplementary Table S3):
- per-leaf sequence length and number of images before onset;
- any quantity derived from L, R or the label;
- heading date as a deployable covariate, because it is unknown at 40% of origins (688 of 1,704 with a heading date).

### 4.3 Simulated quantum heads

The circuit $f_\theta(z) = \langle 0|U^\dagger(z,\theta)\,M\,U(z,\theta)|0\rangle$ acts on the first four principal components *z* of the RGB block (eight in one variant):
- four qubits;
- angle encoding with re-uploading;
- 1–2 trainable layers;
- ring, chain or no entanglement;
- Pauli-Z or ZZ readout.

It enters the log-hazard either **added** to the linear term or **replacing** it. Further variants: frozen random θ, a fixed IQP feature map and a fixed wide random circuit.

Simulation was exact, noise-free statevector simulation in PyTorch. Because angle-encoded circuits compute low-order trigonometric polynomials of *z* (Schuld et al., 2021), each circuit was compared with two controls:
- an **input-matched linear head**;
- a classical trigonometric head (trig) with the same per-input frequencies (sin and cos of $z_m$ and $2z_m$; 16 features), plus random-Fourier-feature and quadratic controls for the fixed maps.

The trig head is separable across inputs: it lacks the cross-frequency terms a circuit can represent. It is therefore matched in frequency content per input, not in function class.

Circuit unitarity, gradients and the reduction to classical trigonometric polynomials are unit-tested.

### 4.4 Validation design

| Protocol | What it is | Name used here |
|---|---|---|
| Grouped CV | Plot-grouped 5-fold CV, repeated 5 times; each leaf's held-out log-likelihood averaged over repeats | **Internal validation** |
| LOYO | Train on one season, test on the other | **Cross-season stress test**, not external validation |
| Forward chaining | Within each season, train on early-season intervals of half the plots, test after cutoffs at day 154, 157 and 160 on the other half | **Temporal evaluation** |

No external cohort exists.

### 4.5 Statistics

**Primary metric:** held-out log-likelihood per leaf (nats).

**Contrasts:** paired differences, with a plot-cluster bootstrap (B = 20,000; seed fixed). Equivalence margin ±0.03 nats.

**Primary family:** 13 pre-registered contrasts, Holm-corrected (Fig. 2).

**Sensitivity of inference to the resampling unit:** we also report a naive leaf bootstrap and the Nadeau–Bengio corrected resampled t-test on the 25 fold-level differences.

**Binary metrics at 3, 5 and 7 days on certain origins:**
- discrimination: PR-AUC, ROC-AUC, and within-day ROC-AUC (ranking among origins imaged on the same day, which removes calendar information);
- calibration: Brier skill score (BSS), calibration intercept and slope, ECE;
- net benefit.

**Final-model selection rule:** the covariate set with the best grouped-CV log-likelihood, or the simplest set within 0.03 nats of the best (90% CI). All decisions were fixed before the results were seen. Deviations are listed in Supplementary §S5.

## 5. Results

### 5.1 Covariate comparison (internal validation)

**Table 1.** Primary contrasts, grouped CV, B1_tv; 460 leaves, 456 events, 81 plots, 25 outer folds. Δ is the held-out log-likelihood per leaf (nats) of the first model minus the second; plot-cluster bootstrap 95% CI.

| # | Contrast | Δ | 95% CI | Holm p | Reading |
|---|---|---|---|---|---|
| 1 | D − cal | +0.035 | −0.016, 0.076 | 1.00 | inconclusive |
| 2 | X − cal | +0.003 | −0.020, 0.020 | 1.00 | equivalent |
| 3 | **R − cal** | **+0.147** | **0.074, 0.217** | **0.003** | **better** |
| 4 | DR − D | +0.108 | 0.039, 0.177 | 0.030 | better |
| 5 | E − R | −0.089 | −0.144, −0.032 | 0.025 | worse |
| 6 | P − cal | +0.150 | 0.010, 0.241 | 0.31 | inconclusive (circular) |
| 7 | RP − P | +0.112 | 0.043, 0.181 | 0.025 | better |
| 8 | DXR − DR | −0.004 | −0.021, 0.013 | 1.00 | equivalent |
| 9 | DXRE − DXR | −0.008 | −0.052, 0.032 | 1.00 | inconclusive |
| 10 | DR decoupled − coupled penalty | −0.010 | −0.021, −0.001 | 0.23 | equivalent |
| 11 | cal decoupled − coupled | +0.002 | −0.013, 0.017 | 1.00 | equivalent |
| 12 | DR B1 − A1 | +0.012 | −0.008, 0.031 | 1.00 | equivalent |
| 13 | cal B1 − A1 | +0.026 | −0.013, 0.064 | 1.00 | inconclusive |

**Season identification.** The calendar baseline is a single spline shared by both seasons, and year enters only through D and X. Several image groups are strongly associated with season, so part of R − cal may reflect identification of the season. The DR − D contrast, which holds year, treatment and genotype fixed, is the cleaner estimate of the image effect: +0.108 nats per leaf.

**Selection.** Under the pre-registered rule, the selected final model is **R** (calendar + hand-crafted RGB, B1_tv), with log-likelihood −2.215 per leaf against −2.362 for calendar only. R beat the calendar model in 92% of outer folds.

**Design.** Design (D) and layout (X) covariates added nothing detectable.

**Deep embedding.** The ResNet embedding was worse than the hand-crafted features. A within-fold diagnostic showed that it is strongly associated with season (standardised difference between years 0.94).

**Feature groups.** Added to D, the yellowness (+0.085, Holm p = 0.010) and change-since-previous-image (+0.067, Holm p = 0.032) groups carried the within-season signal.

**Discrimination and calibration** (3-day horizon, 1,636 certain origins, prevalence 0.50):
- PR-AUC rose from 0.724 (cal) to 0.781 (R). The lower bound with ambiguous = 0 is about 0.13–0.15 lower for both.
- ROC-AUC rose from 0.728 to 0.787.
- Within-day ROC-AUC was 0.467 (cal) and 0.553 (R); PLACL reached 0.633.
- BSS improved from 0.127 to 0.206, calibration slope moved from 0.93 to 1.04, and ECE fell from 0.118 to 0.072.
- Calibration intercepts stayed positive (R: +0.34, +0.65, +0.83 at 3, 5, 7 days), so risk is systematically under-predicted. The certain-label subset excludes ambiguous origins by an outcome-dependent rule, which can bias calibration.

![Figure 2](figures_recovery_v2/fig2_primary_contrasts.png)
*Figure 2. Pre-registered primary contrasts (grouped CV). Blue squares: Holm-adjusted p < 0.05. Grey band: ±0.03-nat equivalence margin.*

### 5.2 Simulated quantum circuits (negative result)

**Scale.** The quantum comparison had 1,014 model fits and 291 pre-registered comparisons, all independently recomputed.

**Registered analysis (B = 2,000).** A test-resolution defect (minimum attainable Holm p) left every circuit formally "inconclusive".

**Post-hoc sensitivity analysis (B = 20,000; same test and seed; Fig. 3).**
- Within season, **5 of 7 four-PC circuits in additive mode were worse than the linear head**: Δ = −0.032 to −0.045 nats per leaf, Holm p = 0.020–0.048.
- **No circuit was better than or equivalent to the linear head.**
- **Against the trigonometric control, no circuit differed** (all CIs include 0); equivalence within ±0.03 was shown for 6 of 7.
- Removing entanglement (Meyer–Wallach entanglement 0) or freezing θ changed nothing detectable.
- Eight input PCs did not help.
- The fixed IQP and wide random circuits matched a random-Fourier-feature classical map.

**Cross-season.**
- 2023→2024: two circuits were worse.
- 2024→2023: three circuits were better and eight worse. These differences tracked the selected penalty (ρ = 0.95 between λ and performance), and a classical trigonometric head was the best model in that direction. We therefore attribute them to penalty selection, not to the circuits.

**No quantum advantage is claimed.**

![Figure 3](figures_recovery_v2/fig3_quantum_vs_classical.png)
*Figure 3. Simulated four-qubit circuits versus the input-matched linear head (left) and the frequency-matched trigonometric head (right), grouped CV, additive mode, post-hoc B = 20,000 bootstrap.*

### 5.3 Robustness of the image signal

**Sensitivity analyses** (pre-specified; Fig. 5; Supplementary Table S6). With fixed penalties, the within-season R − cal gain was:
- +0.151 nats per leaf (95% CI 0.078–0.221) at baseline;
- **positive in all 13 analyses**, with a CI excluding 0 in 12;
- 0.152 after excluding the one contradicted onset;
- 0.166 in the main treatment only;
- 0.130 with genotype in both models;
- 0.137–0.174 under 4 or 10 spline knots;
- 0.133 with half the images removed;
- 0.146–0.156 under three alternative fold seeds.

Two analyses changed the picture:
- **Onset dated at the first lesion image** (an exact-time approximation, as in the original analysis): the gain fell to +0.067 (CI −0.007 to 0.139). Interval-censored handling is therefore material.
- **Origin-level RGB only** (no change features): +0.093.

**Inference unit** (Supplementary Table S4):
- The direction of all 13 primary contrasts, and whether their CI excludes zero, agreed between the plot bootstrap and the corrected fold-level t-test in 12 of 13 cases.
- The naive leaf bootstrap gave narrower intervals, as expected from within-plot correlation.
- Under the corrected t-test with Holm correction, **no contrast reached p < 0.05** (smallest Holm p = 0.12; R − cal unadjusted p = 0.010).
- The effect sizes are therefore stable, but the claim of multiplicity-corrected significance depends on the inference method.

**Ranking vs probability.**
- Within season, R improved both discrimination (ΔROC-AUC +0.05 to +0.06 across horizons) and calibration (ΔBSS +0.07 to +0.11).
- Its within-day ranking gain was smaller (+0.03 to +0.09).
- Part of the log-likelihood gain therefore reflects better-calibrated timing, not better ranking of leaves imaged on the same day.

![Figure 5](figures_recovery_v2/fig5_sensitivity_RGB_gain.png)
*Figure 5. Within-season gain of calendar + RGB over calendar only, under pre-specified sensitivity analyses (fixed penalties; 95% plot bootstrap CI).*

### 5.4 Cross-season transfer and temporal forecasting (negative results)

**Table 2.** Cross-season stress test (B1_tv, selected penalties). Log-likelihood per leaf; 3-day metrics on certain origins. Each direction is a single training fit, and the bootstrap resamples test plots only, so the intervals ignore training and season variability. Read them descriptively.

| Direction | Leaves | ll cal | ll R | Δ R − cal (95% CI) | BSS cal / R | Calibration slope R |
|---|---|---|---|---|---|---|
| 2023 → 2024 | 285 | −2.703 | −2.430 | +0.273 (0.184, 0.355) | −0.039 / 0.134 | 3.27 |
| 2024 → 2023 | 175 | −3.975 | −3.950 | +0.025 (−0.082, 0.134) | −0.429 / −0.446 | 0.26 |

**Train 2024 → test 2023.**
- Every model had negative Brier skill.
- Calibration intercepts of +2.4 to +2.7 mean that onset risk in 2023 was badly under-predicted.
- The constant-within-interval model A1 beat B1 by 0.98 nats per leaf (cal), so the flexible calendar baseline transferred worst.

**Train 2023 → test 2024.**
- The calendar-only model was anti-ranked (ROC-AUC 0.43).
- R corrected part of this but was under-dispersed (slope 3.3).

**Heading-date time scale.** Replacing calendar time with time relative to plot heading (an **oracle** analysis, because heading is future information at 40% of origins):
- 2024→2023: improved the calendar model by **+1.45 nats per leaf** (CI 1.02–1.88; complete-case 175 leaves);
- 2023→2024: improved it by +0.41;
- within season: changed little (+0.02 to +0.05, not significant).

This is consistent with a phenological offset that a calendar baseline cannot absorb. However, heading-time fits also selected a much smoother baseline (λ_spl = 1 or 1000, against the grid floor of 0.01 for calendar time), so phenology and smoothing are confounded. A comparison at a common λ_spl was not run.

**Forward chaining** (within season; 24 fits; Supplementary Table S5):
- **No model achieved positive Brier skill at any cutoff.** BSS ranged from −0.14 to −5.36.
- The RGB model often ranked better: PR-AUC 0.84–0.88 vs 0.64–0.82 for calendar at the later cutoffs.
- Early-season training cannot learn the later part of the seasonal hazard. Two caveats: the penalties were fixed at values selected in Stage C on full-season data (λ information from after the cutoff), and the weakly smoothed calendar spline is extrapolated beyond the cutoff. 2023 test windows contain only 12–22 events.

![Figure 4](figures_recovery_v2/fig4_reliability_H3.png)
*Figure 4. Reliability of predicted 3-day onset risk (10 equal-count bins, certain origins), within season and in each cross-season direction.*

## 6. Discussion

**What the image features add.** Colour features computed at the prediction origin carry modest information about how soon the first visible lesion will appear on a still lesion-free leaf, beyond calendar time and experimental design. The signal sits mostly in yellowing and in change since the previous image. Physiologically, this may reflect chlorosis or senescence preceding visible necrotic lesions. We did not test that interpretation. The features may equally track leaf age or season, or sub-threshold lesion pixels inside the segmenter mask (Section 4.2).

**What they do not add.**
- They add little to ranking leaves imaged on the same day.
- The segmenter's own lesion-area output ranks better within day (0.633), but it is circular.
- On the 598 origins with zero segmenter lesion area, PR-AUC was 0.533 (R) and 0.439 (calendar), so any image signal there is weak.
- None of this is evidence of pre-symptomatic or pathogen-specific detection. The event is defined by a segmenter applied to visible RGB images, and no infection ground truth exists.

**Deep embedding.** The ImageNet ResNet embedding underperformed hand-crafted features because it encodes season and imaging conditions. This is a distribution-shift hazard (Koh et al., 2021) that grouped CV alone does not reveal.

**Quantum circuits.** The negative quantum result is consistent with theory: small angle-encoded circuits are trigonometric polynomials of their inputs (Schuld et al., 2021). Even a separable classical trigonometric head with the same per-input frequencies matched them within season. Where the signal is weak and mostly linear, extra nonlinear capacity is spent on noise. This agrees with benchmark studies that find classical baselines competitive (Bowles et al., 2024; Huang et al., 2021). Our results are limited to small, shallow, noise-free simulated circuits. They say nothing about other encodings, larger circuits or quantum hardware.

**Methodological lessons.**
1. Treating onset as an exact time at the detecting image roughly halved the estimated image effect. Interval censoring matters even with near-daily imaging.
2. Significance claims from repeated grouped CV are sensitive to how the overlap between training sets is handled (Nadeau & Bengio, 2003). We therefore emphasise effect sizes and intervals.
3. Two seasons from one site cannot establish generalisation. The large cross-season gains from a heading-date time scale show what is missing: a phenology covariate available at prediction time, such as a growth-stage forecast.

## 7. Limitations

- **Sites and seasons.** One site and two seasons. Cross-season results are a stress test with n = 2 environments; there is no external validation.
- **Ground truth.** No molecular or pathological ground truth. The event is the first lesion detected by an image segmenter and is not tied to a specific pathogen; its errors propagate into the labels.
- **Segmentation.** Small or early lesions may be missed, and false detections are possible (1 of 435 confirmable onsets was contradicted by the next image).
- **Event-time uncertainty.** Onset is interval-censored. Exact-time approximations change the conclusions (Section 5.3).
- **Generalisation.** Cross-season transfer failed in one direction. Within-season forward forecasting never beat the base rate. Heading-anchored improvements are oracle results.
- **Simulation, not hardware.** Quantum results come from noise-free classical simulation of 4–8-qubit, at most 2-layer circuits.
- **Size and selection.** 461 at-risk leaves; 568 leaves excluded because they were already symptomatic at first imaging; tagged-leaf sampling; 14 genotypes, several with two or fewer plots.
- **Inference.** Holm-corrected significance of the image effect does not hold under a fold-level corrected test. Penalty grids hit boundaries in some fits. The ±0.03-nat equivalence margin was pre-specified but has no external justification, and it decided the selection between R and DR.
- **Label instrument.** The RGB features use the segmenter's leaf mask, which includes sub-threshold lesion pixels (PLACL > 0 at 63% of lesion-free origins; pycnidia at 16%).
- **Censoring and coverage.** 456 of 460 scored leaves had an event, so censoring is negligible and the imaging window is short (intervals end between day 145.7 and 177.5).
- **Design coding.** In cross-season fits, genotypes absent from the training season are coded as the reference level (22 and 7 test leaves). Heading imputation used genotype means that include test plots.
- **Weather.** Weather was exploratory: a station about 10 km away and pseudo-replicated vectors. It was excluded from the final model.

## 8. Conclusion and future work

In field-grown wheat, hand-crafted colour features modestly improve within-season forecasts of the first visible lesion on symptom-free leaves. They do better than a deep embedding and better than simulated variational quantum circuits, which match classical trigonometric models at best. Forecasts do not transfer across seasons on a calendar time scale, and early-season training does not support forward forecasting.

Future work should:
- add phenology available at prediction time (growth-stage models, thermal time);
- add sites and seasons, for genuine external validation;
- add pathological ground truth, to separate disease from senescence;
- pre-register any quantum study against frequency-matched classical controls.

## Data and code availability

**Data.** Anderegg (2025), doi 10.3929/ethz-b-000739194, CC BY 4.0. Weather: MeteoSwiss Open Government Data, station Kloten (exploratory only; terms of use to be confirmed by the authors).

**Code and preserved outputs.** Repository branch `recovery/full-scientific-remediation`. **Not yet committed or archived.** A release identifier must be added before submission. Checksums for 8,479 output files and verification of 4,046 raw files are in `runs/recovery_v2/stageE/`.

## References (all verified 2026-12-13 against Crossref, DataCite, arXiv or publisher pages; see `paper/REFERENCES_VERIFIED_recovery_v2.md`)

1. Abbas, A., Sutter, D., Zoufal, C., Lucchi, A., Figalli, A., & Woerner, S. (2021). The power of quantum neural networks. *Nature Computational Science, 1*(6), 403–409. https://doi.org/10.1038/s43588-021-00084-1
2. Anderegg, J. (2025). *High-resolution leaf image sequences with geometric alignment for dynamic trait extraction* [Data set]. ETH Zurich. https://doi.org/10.3929/ethz-b-000739194
3. Anderegg, J., & McDonald, B. A. (2026). High-resolution leaf image sequences with geometric alignment for dynamic phenotyping of foliar diseases. *Scientific Data, 13*(1), 247. https://doi.org/10.1038/s41597-026-06567-y
4. Anderegg, J., Zenkl, R., Walter, A., Hund, A., & McDonald, B. A. (2023). Combining high-resolution imaging, deep learning, and dynamic modeling to separate disease and senescence in wheat canopies. *Plant Phenomics, 5*, 0053. https://doi.org/10.34133/plantphenomics.0053
5. Baltrušaitis, T., Ahuja, C., & Morency, L.-P. (2019). Multimodal machine learning: A survey and taxonomy. *IEEE Transactions on Pattern Analysis and Machine Intelligence, 41*(2), 423–443. https://doi.org/10.1109/TPAMI.2018.2798607
6. Bergholm, V., Izaac, J., et al. (2018). *PennyLane: Automatic differentiation of hybrid quantum-classical computations* (arXiv:1811.04968). https://doi.org/10.48550/arXiv.1811.04968
7. Biamonte, J., Wittek, P., Pancotti, N., Rebentrost, P., Wiebe, N., & Lloyd, S. (2017). Quantum machine learning. *Nature, 549*(7671), 195–202. https://doi.org/10.1038/nature23474
8. Bowles, J., Ahmed, S., & Schuld, M. (2024). *Better than classical? The subtle art of benchmarking quantum machine learning models* (arXiv:2403.07059). https://doi.org/10.48550/arXiv.2403.07059
9. Cerezo, M., Arrasmith, A., Babbush, R., Benjamin, S. C., Endo, S., Fujii, K., et al. (2021). Variational quantum algorithms. *Nature Reviews Physics, 3*(9), 625–644. https://doi.org/10.1038/s42254-021-00348-9
10. Collins, G. S., Reitsma, J. B., Altman, D. G., & Moons, K. G. M. (2015). Transparent reporting of a multivariable prediction model for individual prognosis or diagnosis (TRIPOD): The TRIPOD statement. *Annals of Internal Medicine, 162*(1), 55–63. https://doi.org/10.7326/M14-0697
11. Cox, D. R. (1972). Regression models and life-tables. *Journal of the Royal Statistical Society: Series B (Methodological), 34*(2), 187–202. https://doi.org/10.1111/j.2517-6161.1972.tb00899.x
12. Efron, B., & Tibshirani, R. J. (1993). *An introduction to the bootstrap*. Springer US / Chapman & Hall. https://doi.org/10.1007/978-1-4899-4541-9 *(publisher listing differs between records; authors to confirm edition)*
13. Field, C. A., & Welsh, A. H. (2007). Bootstrapping clustered data. *Journal of the Royal Statistical Society: Series B (Statistical Methodology), 69*(3), 369–390. https://doi.org/10.1111/j.1467-9868.2007.00593.x
14. Fones, H., & Gurr, S. (2015). The impact of Septoria tritici blotch disease on wheat: An EU perspective. *Fungal Genetics and Biology, 79*, 3–7. https://doi.org/10.1016/j.fgb.2015.04.004
15. Havlíček, V., Córcoles, A. D., Temme, K., Harrow, A. W., Kandala, A., Chow, J. M., & Gambetta, J. M. (2019). Supervised learning with quantum-enhanced feature spaces. *Nature, 567*(7747), 209–212. https://doi.org/10.1038/s41586-019-0980-2
16. He, K., Zhang, X., Ren, S., & Sun, J. (2016). Deep residual learning for image recognition. In *2016 IEEE Conference on Computer Vision and Pattern Recognition (CVPR)* (pp. 770–778). https://doi.org/10.1109/CVPR.2016.90
17. Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics, 6*(2), 65–70. https://www.jstor.org/stable/4615733
18. Huang, H.-Y., Broughton, M., Mohseni, M., Babbush, R., Boixo, S., Neven, H., & McClean, J. R. (2021). Power of data in quantum machine learning. *Nature Communications, 12*(1), 2631. https://doi.org/10.1038/s41467-021-22539-9
19. Karisto, P., Hund, A., Yu, K., Anderegg, J., Walter, A., Mascher, F., et al. (2018). Ranking quantitative resistance to Septoria tritici blotch in elite wheat cultivars using automated image analysis. *Phytopathology, 108*(5), 568–581. https://doi.org/10.1094/PHYTO-04-17-0163-R
20. Koh, P. W., Sagawa, S., Marklund, H., Xie, S. M., Zhang, M., Balsubramani, A., et al. (2021). WILDS: A benchmark of in-the-wild distribution shifts. *Proceedings of the 38th International Conference on Machine Learning*, PMLR 139, 5637–5664. https://proceedings.mlr.press/v139/koh21a.html
21. Lindsey, J. C., & Ryan, L. M. (1998). Methods for interval-censored data. *Statistics in Medicine, 17*(2), 219–238. https://doi.org/10.1002/(SICI)1097-0258(19980130)17:2<219::AID-SIM735>3.0.CO;2-O
22. Mahlein, A.-K. (2016). Plant disease detection by imaging sensors – Parallels and specific demands for precision agriculture and plant phenotyping. *Plant Disease, 100*(2), 241–251. https://doi.org/10.1094/PDIS-03-15-0340-FE
23. McClean, J. R., Boixo, S., Smelyanskiy, V. N., Babbush, R., & Neven, H. (2018). Barren plateaus in quantum neural network training landscapes. *Nature Communications, 9*(1), 4812. https://doi.org/10.1038/s41467-018-07090-4
24. Mohanty, S. P., Hughes, D. P., & Salathé, M. (2016). Using deep learning for image-based plant disease detection. *Frontiers in Plant Science, 7*, 1419. https://doi.org/10.3389/fpls.2016.01419
25. Nadeau, C., & Bengio, Y. (2003). Inference for the generalization error. *Machine Learning, 52*(3), 239–281. https://doi.org/10.1023/A:1024068626366
26. Paszke, A., Gross, S., Massa, F., Lerer, A., Bradbury, J., Chanan, G., et al. (2019). PyTorch: An imperative style, high-performance deep learning library. *Advances in Neural Information Processing Systems, 32*.
27. Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography, 40*(8), 913–929. https://doi.org/10.1111/ecog.02881
28. Royston, P., & Parmar, M. K. B. (2002). Flexible parametric proportional-hazards and proportional-odds models for censored survival data, with application to prognostic modelling and estimation of treatment effects. *Statistics in Medicine, 21*(15), 2175–2197. https://doi.org/10.1002/sim.1203
29. Savary, S., Willocquet, L., Pethybridge, S. J., Esker, P., McRoberts, N., & Nelson, A. (2019). The global burden of pathogens and pests on major food crops. *Nature Ecology & Evolution, 3*(3), 430–439. https://doi.org/10.1038/s41559-018-0793-y
30. Schuld, M., & Killoran, N. (2019). Quantum machine learning in feature Hilbert spaces. *Physical Review Letters, 122*(4), 040504. https://doi.org/10.1103/PhysRevLett.122.040504
31. Schuld, M., Sweke, R., & Meyer, J. J. (2021). Effect of data encoding on the expressive power of variational quantum-machine-learning models. *Physical Review A, 103*(3), 032430. https://doi.org/10.1103/PhysRevA.103.032430
32. Turnbull, B. W. (1976). The empirical distribution function with arbitrarily grouped, censored and truncated data. *Journal of the Royal Statistical Society: Series B (Methodological), 38*(3), 290–295. https://doi.org/10.1111/j.2517-6161.1976.tb01597.x
33. Van Calster, B., McLernon, D. J., van Smeden, M., Wynants, L., Steyerberg, E. W., & STRATOS Topic Group 'Evaluating diagnostic tests and prediction models'. (2019). Calibration: The Achilles heel of predictive analytics. *BMC Medicine, 17*(1), 230. https://doi.org/10.1186/s12916-019-1466-7
34. Vickers, A. J., & Elkin, E. B. (2006). Decision curve analysis: A novel method for evaluating prediction models. *Medical Decision Making, 26*(6), 565–574. https://doi.org/10.1177/0272989X06295361
35. Zenkl, R., McDonald, B. A., Walter, A., & Anderegg, J. (2025). Towards high throughput in-field detection and quantification of wheat foliar diseases using deep learning. *Computers and Electronics in Agriculture, 232*, 109854. https://doi.org/10.1016/j.compag.2024.109854
36. Zenkl, R., Timofte, R., Kirchgessner, N., Roth, L., Hund, A., Van Gool, L., et al. (2022). Outdoor plant segmentation with deep learning for high-throughput field phenotyping on a diverse wheat dataset. *Frontiers in Plant Science, 12*, 774068. https://doi.org/10.3389/fpls.2021.774068

*Supplementary material: `paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md`.*
