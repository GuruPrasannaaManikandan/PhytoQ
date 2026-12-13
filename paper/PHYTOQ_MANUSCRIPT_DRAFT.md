# What do colour features add to time-to-lesion-detection models? An interval-censored survival analysis of field wheat leaf image sequences, with simulated quantum and classical comparisons

**Status: REVISED DRAFT (G10, 2026-12-13) for author review — not submitted, not peer-reviewed.**
- Revised from the Stage F draft (archived unchanged at `paper/archive_preG10/PHYTOQ_MANUSCRIPT_DRAFT_stageF.md`) to incorporate the Stage G evidence (`docs/recovery_v2/16`–`23`).
- Every number is drawn from saved outputs and checked by `scripts/recovery_v2/check_manuscript_numbers_g10.py`.
- Supersedes all earlier drafts in `paper/` and `docs/phase5/paper/`, which contain withdrawn claims (pre-symptomatic detection, quantum benefit, external validation, forward forecasting).

**Title.** Selected by the authors on 2026-12-13 after reviewing the G10 revision. The Stage F title options are withdrawn: they described the outcome as the "first visible lesion" and the task as "forecasting", and Stage G does not support either.

---

## Abstract

**Background.** Image sequences of field-grown leaves invite the question of how soon an automated lesion detector will first count a lesion on a leaf. Answering it honestly requires an explicit time-to-event model, interval-censored event times, validation that respects clustered field designs, and a clear account of what the detector's event means.

**Data.** We used a public dataset of geometrically aligned leaf image sequences of field-grown wheat (ETH Zurich; one site, two seasons).
- The outcome is the **first segmenter-counted lesion object (size- and area-gated)**: the first image in which the dataset's processing pipeline counts a lesion component of at least 1,000 pixels inside the marked leaf area.
- From 1,029 imaged leaves we kept 461 with no counted lesion object at their first image: 456 reached the event and 5 were censored. They provide 2,023 prediction origins from 81 plots.
- "No counted object" does not mean "undamaged": 60.8% of origins already contained lesion-class pixels and 80.1% contained some detected damage class.

**Methods.**
- We fitted interval-censored, delayed-entry survival models with a calendar-time spline baseline and time-varying covariates: design factors; 29 hand-crafted RGB colour features (whole leaf, and computed from pixels labelled healthy only); a ResNet-18 embedding; and the segmenter's existing damage measures.
- We compared simulated four-qubit variational circuits with matched classical heads.
- Internal validation used plot-grouped 5 × 5 cross-validation.
- A contrast was called statistically supported only if a plot-cluster bootstrap, a two-way plot × imaging-date bootstrap and a corrected resampled t-test all rejected after Holm correction.
- We also evaluated within-season forward chaining with training-only baselines, a heading-date time scale at common smoothing, and alternative event definitions.

**Results.**
- **Colour features.** Adding hand-crafted RGB features to the calendar baseline gave an estimated within-season gain of 0.147 nats per leaf in held-out log-likelihood (plot-bootstrap 95% CI 0.074–0.215). The gain was not statistically supported: the date-aware bootstrap and the corrected t-test did not reject after Holm correction. All nine pre-specified image contrasts were inconclusive.
- **What the gain reflects.**
  - The estimate was unchanged when pixels labelled as damage were excluded (difference +0.009; 90% CI −0.008 to 0.024).
  - It was indistinguishable from zero on origins without lesion-class pixels (−0.000 per interval; 95% CI −0.022 to 0.022).
  - It disappeared when the event was redefined at an earlier 100-pixel lesion threshold (+0.008; 95% CI −0.066 to 0.073).
- **Forward chaining.** With penalties, baselines and calibration estimated from training data only, forward forecasting within a season was not established at any evaluable cutoff, and calibration failed out of time.
- **Heading-date time scale.** It improved cross-season fit only under flexible calendar baselines. Heading had not yet occurred at 40.4% of origins.
- **Quantum circuits.** No simulated circuit beat its matched classical control.

**Conclusions.**
- Within a season, colour features are associated with how soon the detector counts a lesion object. The pattern is most consistent with tracking the progression of damage already present at the origin, not with early warning.
- The association is not statistically supported once crossed dependence and cross-validation overlap are accounted for.
- Forward forecasting, cross-season transfer and quantum benefit were not achieved.

---

## 1. Introduction

Foliar diseases of wheat, such as Septoria tritici blotch, cause substantial yield losses (Fones & Gurr, 2015; Savary et al., 2019). Imaging-based phenotyping can quantify symptoms at scale (Mahlein, 2016; Karisto et al., 2018), and deep learning now detects and segments foliar lesions in field images (Mohanty et al., 2016; Zenkl et al., 2025).

Image sequences of tagged leaves make it possible to ask **when** an automated detector will first count a lesion on a leaf. Answering this requires:
- an explicit time-to-event formulation;
- handling of the fact that the event is observed only between imaging dates;
- validation that respects the clustered, seasonal structure of field trials (Roberts et al., 2017);
- a precise statement of what the detector's event is, and of what the leaves already show before it.

Quantum machine learning has been proposed for small-data problems (Biamonte et al., 2017; Havlíček et al., 2019; Schuld & Killoran, 2019). Careful benchmarks show that claimed advantages often disappear against well-tuned classical baselines (Bowles et al., 2024).

This study began as a "hybrid quantum multimodal framework for pre-symptomatic disease prediction". Audits of that work found:
- label and leakage problems;
- unsupported pre-symptomatic and quantum-benefit claims;
- a cross-season evaluation that had been described as external validation;
- a forward-forecasting evaluation that used the test-set prevalence as its reference.

We report the remediated study. Its contributions are:
1. **Target.** A precisely defined event: the first segmenter-counted lesion object (size- and area-gated) on a tagged leaf with no counted object at its first image. We characterise the damage already present at prediction origins and make no claim about infection, pathogen identity or first symptoms.
2. **Model.** An interval-censored, delayed-entry survival model with a calendar-spline baseline and time-varying covariates, evaluated by held-out log-likelihood, calibration and discrimination.
3. **What the image signal reflects.** Pre-specified tests of whether colour features add information beyond season, design and existing detected damage, and of whether the signal survives exclusion of damage pixels and alternative event definitions.
4. **Inference.** A pre-specified three-part rule that accounts for plot clustering, crossed imaging-date dependence and cross-validation overlap.
5. **Quantum comparison.** A pre-registered comparison of simulated variational circuits against input-matched and frequency-matched classical controls.
6. **Temporal and cross-season evaluation.** Forward chaining with training-only baselines and a constant-hazard tail; a heading-date time scale compared at common smoothing. Negative results are reported in full.

## 2. Related work

**Wheat disease phenotyping.**
- Septoria tritici blotch is a major disease of European wheat (Fones & Gurr, 2015). Pathogens and pests cause large global yield losses (Savary et al., 2019).
- Automated image analysis of leaves has ranked cultivar resistance to Septoria tritici blotch (Karisto et al., 2018).
- High-resolution canopy imaging combined with deep learning and dynamic modelling separates disease from senescence (Anderegg et al., 2023).
- Deep segmentation detects and quantifies lesions and pycnidia in the field (Zenkl et al., 2022, 2025).
- The image sequences come from the dataset of Anderegg & McDonald (2026); the data record is Anderegg (2025).
- Imaging-sensor approaches to disease detection are reviewed by Mahlein (2016).

**Image-based plant disease modelling.** Convolutional networks classify disease from leaf images with high accuracy under laboratory conditions (Mohanty et al., 2016). That success does not transfer automatically to field conditions or to time-to-event questions. We use an ImageNet-pretrained ResNet-18 (He et al., 2016) as the deep-embedding baseline.

**Survival modelling with interval censoring.**
- Interval-censored data arise whenever an event is detected only at inspection times (Turnbull, 1976; Lindsey & Ryan, 1998).
- Proportional-hazards regression (Cox, 1972) and flexible parametric spline baselines (Royston & Parmar, 2002) underlie our model.
- We follow prediction-model reporting guidance (Collins et al., 2015) and treat calibration as a primary property (Van Calster et al., 2019). Clinical usefulness is summarised by net benefit (Vickers & Elkin, 2006).

**Multimodal learning, generalisation and inference.**
- Multimodal fusion is surveyed by Baltrušaitis et al. (2019).
- Distribution shift between environments is a central failure mode of applied machine learning (Koh et al., 2021).
- With clustered and temporally structured data, cross-validation must block on the dependence structure (Roberts et al., 2017).
- Repeated cross-validation needs corrected variance estimates (Nadeau & Bengio, 2003).
- Bootstrap inference with clustered data should resample clusters (Field & Welsh, 2007; Efron & Tibshirani, 1993). For crossed factors, rows and columns can be resampled independently (Owen, 2007).
- Multiple comparisons are controlled with Holm's procedure (Holm, 1979).

**Quantum machine learning and feature maps.**
- Variational circuits and quantum kernels embed data in Hilbert space (Havlíček et al., 2019; Schuld & Killoran, 2019; Cerezo et al., 2021).
- Angle-encoded circuits compute truncated Fourier series of their inputs (Schuld et al., 2021). This motivates our frequency-matched trigonometric control.
- Trainability can be limited by barren plateaus (McClean et al., 2018). Effective dimension has been proposed as a capacity measure (Abbas et al., 2021).
- Classical models trained on data can match quantum models on many tasks (Huang et al., 2021). Systematic benchmarks find that classical baselines frequently match or outperform small quantum models (Bowles et al., 2024).
- The simulations used PyTorch (Paszke et al., 2019); the legacy model used PennyLane (Bergholm et al., 2018).

## 3. Dataset

**Source.** High-resolution leaf image sequences with geometric alignment (Anderegg, 2025; Anderegg & McDonald, 2026; CC BY 4.0).
- Tagged wheat leaves in field plots were photographed repeatedly over two seasons, 2023 and 2024, at one ETH Zurich site.
- The images come with aligned segmentation masks and per-image lesion counts, lesion area (PLACL) and pycnidia, plus plot-level design (genotype, treatment, block) and heading dates.

**Event.** The event is the **first segmenter-counted lesion object (size- and area-gated)**.
- The dataset's processing code counts a lesion when a connected component of the lesion class (mask value 85) survives the pipeline's size filters (components below 1,000 pixels after watershed and morphological cleaning are discarded) and lies inside the white-ink marker polygon that delimits the tagged leaf area.
- We determined this from the published processing code (Supplementary §S0).
- The event is therefore a threshold crossing of an automated detector. It is not infection onset, pathogen detection or the first biological symptom.

**Mask classes.** The aligned masks label each pixel as background (0), healthy leaf (42), lesion (85), insect damage (127), powdery mildew (170), pycnidia (212) or rust (255).
- The class meanings were verified against the published leaf tables for all 2,023 origins: healthy and insect-damage areas match exactly; total leaf area equals the sum of the leaf classes; PLACL equals (lesion + pycnidia) / (healthy + lesion + pycnidia).
- No powdery-mildew pixels occur.

**Cohort** (Supplementary Table S1):
- Of 1,029 imaged leaves, 568 already had a counted lesion object at their first image and were excluded.
- The remaining **461 leaves** (175 in 2023, 286 in 2024; 81 plots; 14 genotypes; 4 treatments) contribute **2,023 prediction origins**: images before the event.
- **456 leaves** reached the event; **5** were right-censored.
- One leaf had a single image and contributes no likelihood interval.

**Damage already present at the origins (Table 1).** A prediction origin has no *counted* lesion object, but it is usually not free of detected damage.

**Table 1.** Detected damage at the 2,023 prediction origins, from the aligned masks. "3-day event" is the share of certain-label origins at which the event occurred within 3 days.

| Damage at the origin image | Origins | Share | 3-day event (certain origins) |
|---|---|---|---|
| Any lesion-class (85) pixel | 1,229 | 60.8% | 0.626 |
| No lesion-class pixel | 794 | 39.2% | 0.297 |
| Lesion-class pixels ≥ 1,000 in total | 269 | 13.3% | 0.849 |
| Rust pixels | 1,171 | 57.9% | 0.664 |
| Pycnidia present | 319 | 15.8% | 0.786 |
| Any detected damage class (85, 127, 170, 212, 255) | 1,620 | 80.1% | 0.593 |
| No detected damage | 403 | 19.9% | 0.130 |

Lesion-class pixels are a small share of the leaf where present (median 0.011% of leaf pixels; maximum 0.27%).

**Event time.**
- The event lies in the interval (L, R] between the last image without a counted object and the first image with one: median width 1.02 days (IQR 0.89–1.81; maximum 9.91).
- The first counted object persisted in the next image for 434 leaves and was contradicted for 1. For 21 leaves the event image was the last image.
- Events occurred later in 2024 than in 2023: median interval midpoint day of year 159.0 vs 151.6 (Fig. 1). Mean heading was also later (156.8 vs 148.9).

**Labels for discrimination metrics.**
- For horizon k ∈ {3, 5, 7} days, an origin is a certain positive if R ≤ t₀ + k, and a certain negative if L ≥ t₀ + k or the leaf is censored after t₀ + k.
- Otherwise it is ambiguous: 372, 240 and 160 origins for k = 3, 5, 7.
- Ambiguous origins are excluded from the primary binary metrics; bounds with ambiguous = 0 and ambiguous = 1 are reported.

![Figure 1](figures_recovery_v2/fig1_onset_timing_by_season.png)
*Figure 1. Timing of the first segmenter-counted lesion object (midpoint of the event interval) by season, with the mean plot heading date (dashed). Leaves with a counted object at their first image are excluded.*

## 4. Methods

### 4.1 Survival model

For leaf *i* with consecutive image times $t_{i0} < t_{i1} < \dots$, each interval $(a_{ij}, b_{ij}]$ carries the covariates $x_{ij}$ observed at its start $a_{ij}$ (a prediction origin). The hazard on the calendar time scale *u* (fractional day of year) is

$$h_i(u) = \exp\{s(u) + x_{ij}^\top\beta\}, \qquad s(u) = \sum_{m} b_m B_m(u), \quad u \in (a_{ij}, b_{ij}],$$

with a cubic B-spline baseline $s$ (6 knots over day of year 140–190). The cumulative hazard over an interval is

$$\Lambda_{ij} = e^{x_{ij}^\top\beta}\int_{a_{ij}}^{b_{ij}} e^{s(u)}\,du .$$

It is integrated exactly on a 0.05-day grid (model **B1_tv**). In the variant **A1_tv**, the baseline is held constant within each interval. Each interval contributes

$$\ell_{ij} = -\Lambda_{ij}\,(1-y_{ij}) + y_{ij}\log\{1-e^{-\Lambda_{ij}}\},$$

where $y_{ij}=1$ only for the interval in which the event occurred. Leaves enter the risk set at their first image (delayed entry). Censored leaves contribute only $y=0$ intervals.

The penalised objective is

$$-\sum_{ij}\ell_{ij} + \lambda_{\mathrm{cov}}\lVert\beta\rVert^2 + \lambda_{\mathrm{spl}}\lVert\Delta^2 b\rVert^2,$$

with the pair (λ_cov, λ_spl) chosen from a 9 × 6 grid by inner plot-grouped 5-fold cross-validation on training plots only.

The predicted risk of the event within *k* days of an origin $t_0$ is

$$\hat r_k(t_0) = 1-\exp\{-\textstyle\int_{t_0}^{t_0+k} h(u)\,du\}.$$

### 4.2 Covariate sets

| Code | Content |
|---|---|
| cal | Calendar baseline only |
| Y | Calendar + year |
| D | Year, treatment and genotype (design) |
| X | Year, block and leaf tag (layout) |
| **R** | 29 hand-crafted RGB features at the origin: channel means and SDs, excess-green mean, SD and 10th percentile, VARI, NGRDI, yellowness mean and 90th percentile, foreground fraction; their changes since the previous origin; and a history indicator. Computed over all leaf pixels, including damage-class pixels. |
| **R42** | The same 29 features computed only from pixels labelled healthy (class 42) whose resampling footprint contains no damage-class pixel (§4.3) |
| E | 16 principal components of an ImageNet ResNet-18 embedding; PCA fitted within each training fold |
| P | Segmenter PLACL. **Circular**: it comes from the instrument that defines the event. |
| Dmg | Existing detected damage at the origin: log1p area fractions of lesion, insect damage, pycnidia and rust pixels, plus pycnidia present. **Circular by design**: used only as a control. |

Combinations are concatenations (for example DR = D + R; DDmgR = D + Dmg + R).

**Excluded as leakage** (Supplementary Table S3):
- per-leaf sequence length and number of images before the event;
- any quantity derived from L, R or the label;
- heading date as a prediction-time covariate, because it is unknown at 40.4% of origins (688 of 1,704 with a heading date).

### 4.3 Healthy-pixel features

The historical RGB features use the masked image resized to 96 × 384 pixels with bilinear interpolation. A naive class-42 selection on a nearest-neighbour-resized mask would still include resized pixels whose colour mixes in neighbouring damage. It would also change the leaf edge relative to the image foreground.

We therefore kept the historical canvas and statistics and changed only which pixels enter the statistics:
1. The damage-class indicator was dilated by 8 pixels at full resolution, to cover JPEG block bleed.
2. It was then resized onto the canvas with the same geometry and bilinear filter.
3. Every canvas pixel with a positive value (that is, any damage within its resampling footprint) was excluded. No pixel values were altered.

**Checks**
- The features of the 403 origins without detected damage equal the historical features exactly.
- The excluded share of canvas foreground was a median of 0.34% (maximum 38.7%).
- Under the nearest-neighbour labelling, a median of 0.18% of class-42 canvas pixels had damage colour mixed in by the resize; all are excluded by this rule.
- R42 describes pixels the segmenter labels healthy, away from damage. It does not establish healthy tissue.

### 4.4 Simulated quantum heads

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

The trig head is separable across inputs: it lacks the cross-frequency terms a circuit can represent. It is therefore matched in frequency content per input, not in function class. The linear head's output scale was not penalised, while the circuit parameters were. Circuit unitarity, gradients and the reduction to classical trigonometric polynomials are unit-tested.

### 4.5 Validation design

| Protocol | What it is | Name used here |
|---|---|---|
| Grouped CV | Plot-grouped 5-fold CV, repeated 5 times; each leaf's held-out log-likelihood averaged over repeats | **Internal validation** |
| LOYO | Train on one season, test on the other | **Cross-season stress test**, not external validation |
| Forward chaining | See §4.7 | **Temporal evaluation** |

No external cohort exists.

### 4.6 Statistics

**Primary metric:** held-out log-likelihood per leaf (nats). Contrasts are paired differences between models on identical leaves and folds.

**Registered Stage C family (13 contrasts; Table 2).**
- Plot-cluster bootstrap (B = 20,000) with Holm correction, as registered.
- Also reported, as a sensitivity of inference: the Nadeau–Bengio corrected resampled t-test on the 25 fold-level differences (Nadeau & Bengio, 2003), Holm-corrected.

**Pre-specified image-signal family (9 contrasts; Table 3).** A contrast is **statistically supported** only if all three requirements reject after Holm correction over the nine contrasts, with the same sign:
1. a plot-cluster bootstrap of per-leaf differences (B = 2,000);
2. a two-way bootstrap that resamples plots and imaging dates independently with replacement and weights each interval by the product of its plot and date multiplicities (the pigeonhole bootstrap; Owen, 2007) (B = 2,000; per-interval differences);
3. the corrected resampled t-test.

The result is *inconclusive* if the requirements disagree. Equivalence is descriptive: the 90% plot-bootstrap CI lies inside ±0.03 nats.

The two-way bootstrap accounts for the 45 imaging dates shared by all leaves imaged on the same day. It is mildly conservative (Owen, 2007): with ν = 43.6 (plots) and 113.5 (dates), its plot and date variance components are inflated by about 5% and 2%, and its residual component is tripled.

**Secondary analyses (descriptive).** Distinct origin subsets, each evaluated with the same fitted models:
- C1: no lesion-class or pycnidia pixels at the origin;
- C2: no detected damage at the origin image;
- C3: all origins of leaves whose first image had no detected damage.

**Binary metrics** at 3, 5 and 7 days on certain origins:
- discrimination: PR-AUC, ROC-AUC, and within-day ROC-AUC (ranking among origins imaged on the same day);
- calibration: Brier skill score (BSS), calibration intercept and slope, ECE;
- net benefit.

In internal and cross-season validation, the BSS reference is the event prevalence of the evaluation sample. That is a descriptive climatology, not a forecast available in advance. Forward chaining uses a training-only reference (§4.7).

**Final-model selection rule (registered):** the covariate set with the best grouped-CV log-likelihood, or the simplest set within 0.03 nats of the best (90% CI). Deviations are listed in Supplementary §S5.

### 4.7 Forward chaining, heading time and event definitions (pre-specified)

**Forward chaining**
- **Split:** within each season, plots were split 50/50.
- **Training data:** intervals of training plots that end by a cutoff (day of year 154, 157 or 160).
- **Penalties:** selected by inner cross-validation inside that training window.
- **Constant-hazard tail:** beyond the last training time, the baseline hazard was held at its last fitted value instead of extrapolating the spline.
- **Test set:** test-plot origins at or after the cutoff.
- **Baselines (training data only):**
  - (i) the training base rate of the 3-day label, using labels resolvable from images up to the cutoff;
  - (ii) the calendar-only model;
  - (iii) for 2024, the calendar model fitted on all of 2023.
- **Decision rule:** forecasting was called supported only if, at ≥ 2 evaluable cutoffs (≥ 10 training events) in each season, all of the following held:
  - BSS against (i) > 0 with a test-plot-bootstrap CI above 0;
  - Brier improvement over (ii) > 0 with a CI above 0;
  - calibration slope between 0.5 and 2.

**Heading time.** Calendar time and heading-relative time were compared at three common smoothing penalties (λ_spl = 0.01, 1, 100), on the 378 leaves with a recorded heading date. Heading-relative time is retrospective, because heading is future information at 40.4% of origins.

**Event definitions (sensitivity only).** These were evaluated with fixed penalties:
- excluding leaves whose event interval exceeds 5 or 3 days;
- an alternative event, the first image with ≥ 100 lesion-class pixels on the whole leaf (origin masks). This construct lacks the detector's component-size and marker-area gates, and it changes the cohort as well as the event time.

## 5. Results

### 5.1 Covariate comparison (internal validation, registered family)

**Table 2.** Registered primary contrasts; grouped CV; B1_tv; 460 leaves, 456 events, 81 plots, 25 outer folds. Δ is held-out log-likelihood per leaf (nats), first model minus second. "Plot bootstrap" is the registered analysis (B = 20,000; 95% CI; Holm p). The last column is the corrected resampled t-test (Holm p).

| # | Contrast | Δ | Plot bootstrap 95% CI | Holm p (plot bootstrap) | Holm p (corrected t) |
|---|---|---|---|---|---|
| 1 | D − cal | +0.035 | −0.016, 0.076 | 1.00 | 1.00 |
| 2 | X − cal | +0.003 | −0.020, 0.020 | 1.00 | 1.00 |
| 3 | R − cal | +0.147 | 0.074, 0.217 | 0.003 | 0.12 |
| 4 | DR − D | +0.108 | 0.039, 0.177 | 0.030 | 0.30 |
| 5 | E − R | −0.089 | −0.144, −0.032 | 0.025 | 0.23 |
| 6 | P − cal | +0.150 | 0.010, 0.241 | 0.31 | 0.12 |
| 7 | RP − P | +0.112 | 0.043, 0.181 | 0.025 | 0.23 |
| 8 | DXR − DR | −0.004 | −0.021, 0.013 | 1.00 | 1.00 |
| 9 | DXRE − DXR | −0.008 | −0.052, 0.032 | 1.00 | 1.00 |
| 10 | DR decoupled − coupled penalty | −0.010 | −0.021, −0.001 | 0.23 | 1.00 |
| 11 | cal decoupled − coupled | +0.002 | −0.013, 0.017 | 1.00 | 1.00 |
| 12 | DR B1 − A1 | +0.012 | −0.008, 0.031 | 1.00 | 1.00 |
| 13 | cal B1 − A1 | +0.026 | −0.013, 0.064 | 1.00 | 1.00 |

- Under the registered plot bootstrap, contrasts 3, 4, 5 and 7 had Holm p < 0.05.
- Under the corrected t-test, no contrast had Holm p < 0.05.
- The directions are consistent. Statistical significance depends on how dependence is handled; §5.2 applies the stricter pre-specified rule to the image contrasts.

**Selection.** Under the registered rule, the selected model is **R** (calendar + hand-crafted RGB, B1_tv).
- Log-likelihood −2.215 per leaf against −2.362 for calendar only; R beat the calendar model in 92% of outer folds.
- We interpret it as a retrospective, within-season description of time to the event, not as a forecasting or early-warning model (§5.2–5.6).

**Design.** Design (D) and layout (X) covariates added nothing detectable.

**Deep embedding.** The ResNet embedding was worse than the hand-crafted features under the plot bootstrap, but not under the corrected test. A within-fold diagnostic showed that it is strongly associated with season (standardised difference between years 0.94).

**Feature groups.** Added to D, the yellowness (+0.085) and change-since-previous-image (+0.067) groups carried most of the within-season estimate (plot-bootstrap Holm p = 0.010 and 0.032).

**Discrimination and calibration** (3-day horizon, 1,636 certain origins, prevalence 0.50):
- PR-AUC rose from 0.724 (cal) to 0.781 (R). The lower bound with ambiguous = 0 is about 0.13–0.15 lower for both.
- ROC-AUC rose from 0.728 to 0.787.
- Within-day ROC-AUC was 0.467 (cal) and 0.553 (R); PLACL reached 0.633.
- BSS relative to the evaluation-sample prevalence rose from 0.127 to 0.206; calibration slope moved from 0.93 to 1.04; ECE fell from 0.118 to 0.072.
- Calibration intercepts stayed positive (R: +0.34, +0.65, +0.83 at 3, 5, 7 days), so risk was systematically under-predicted. The certain-label subset excludes ambiguous origins by an outcome-dependent rule, which can bias calibration.

![Figure 2](figures_recovery_v2/fig2_primary_contrasts.png)
*Figure 2. Registered primary contrasts (grouped CV; plot-cluster bootstrap 95% CI). Blue squares: Holm-adjusted p < 0.05 under the plot bootstrap only. None of these contrasts reaches Holm p < 0.05 under the corrected resampled t-test (Table 2). Grey band: ±0.03-nat equivalence margin.*

### 5.2 What the image signal reflects (pre-specified family)

**Table 3.** Image contrasts, grouped CV, 460 leaves, 2,018 intervals, 81 plots, 45 imaging dates. Δ is per leaf.
- Requirement 1: plot-cluster bootstrap 95% CI.
- Requirement 2: plot × date bootstrap 95% CI, on the per-interval scale.
- Holm p for requirements 1 / 2 / 3.

| | Contrast | Δ | Req. 1 CI | Req. 2 CI (per interval) | Holm p, req. 1 / 2 / 3 | Result |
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

The refitted R − cal and DR − D reproduce the registered Stage C fits exactly.

**Rule outcome**
- Every estimate was positive.
- Requirement 1 rejected all nine contrasts; requirement 2 rejected none; requirement 3 rejected only GP9.
- **No contrast was statistically supported.** The image estimates are estimates, not established effects.

**Descriptive contrasts** (90% plot-bootstrap CI):
- Whole-leaf vs healthy-pixel features (R − R42): +0.009 (−0.008, 0.024), equivalent within ±0.03. Excluding damage-labelled pixels did not change the estimate.
- Year vs calendar (Y − cal): +0.010 (−0.013, 0.028), equivalent. The share of the R − cal estimate attributable to season identity was 0.02 (95% CI −0.14, 0.15).
- Existing detected damage (Dmg) gave the largest single estimate (GP9), but it is circular with the event instrument.

**Table 4.** Distinct origin subsets (secondary, descriptive). Survival metric: held-out interval log-likelihood per interval, R − cal, 95% plot-bootstrap CI. 3-day counts are certain origins.

| Subset | Origins / leaves / plots | 3-day events / certain origins | R − cal per interval (95% CI) |
|---|---|---|---|
| All origins | 2,023 / 461 / 81 | 817 / 1,636 | +0.034 (0.017, 0.049) |
| C1 no lesion-class or pycnidia pixels | 755 / 268 / 60 | 170 / 598 | −0.000 (−0.022, 0.022) |
| C2 no detected damage at this origin | 403 / 231 / 55 | 43 / 330 | +0.012 (−0.015, 0.044) |
| C3 leaves undamaged at their first image (all their origins) | 1,110 / 212 / 55 | 384 / 897 | +0.028 (0.009, 0.045) |

- C2 is not pathogen-free or infection-free: latent infection and detector false negatives are unmeasured.
- The subsets are smaller than the full cohort, so a null estimate there is not proof of absence.

**Event definition (Table 5; sensitivity; fixed penalties).**

**Table 5.** R − cal per leaf (95% plot-bootstrap CI) under alternative event definitions. The primary row uses the same fixed penalties.

| Variant | Leaves (events) | Within season | 2023 → 2024 | 2024 → 2023 |
|---|---|---|---|---|
| Primary (≥ 1,000-px object; all intervals) | 460 (456) | +0.151 (0.078, 0.221) | +0.574 | +0.643 |
| Event intervals > 5 days excluded | 396 (392) | +0.256 (0.170, 0.338) | +0.846 | +1.961 |
| Event intervals > 3 days excluded | 389 (385) | +0.288 (0.206, 0.361) | +1.008 | +2.171 |
| ≥ 100 lesion-class pixels (whole leaf) | 286 (284) | +0.008 (−0.066, 0.073) | −0.761 | −0.138 |

- Cross-season columns use penalties chosen on data that include the target season; read them descriptively.
- **≥ 100-pixel variant:**
  - 174 leaves already had ≥ 100 lesion-class pixels at their first image and drop out;
  - the event moved earlier for 200 leaves (median 2.19 days) and was unchanged for 82;
  - 2 leaves censored in the primary analysis became events.

**Summary of §5.2**
- The estimate did not depend on damage pixels themselves, and year identity explained little of it.
- It was not distinguishable from zero on origins without lesion-class pixels.
- It vanished when the event was moved to an earlier lesion threshold, and grew when imprecisely timed events were removed.

### 5.3 Simulated quantum circuits (negative result)

**Scale.** The quantum comparison had 1,014 model fits and 291 pre-registered comparisons, all independently recomputed.

**Registered analysis (B = 2,000).** A test-resolution defect (minimum attainable Holm p) left every circuit formally "inconclusive".

**Post-hoc sensitivity analysis (B = 20,000; same test and seed; Fig. 3).**
- Within season, **5 of 7 four-PC circuits in additive mode were worse than the linear head**: Δ = −0.032 to −0.045 nats per leaf, Holm p = 0.020–0.048.
- **No circuit was better than or equivalent to the linear head.** Because the linear head's scale was unpenalised, this comparison is not fully matched.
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

### 5.4 Robustness of the estimate

**Sensitivity analyses** (pre-specified; Fig. 5; Supplementary Table S6). With fixed penalties, the within-season R − cal estimate was:
- +0.151 nats per leaf (95% CI 0.078–0.221) at baseline;
- **positive in all 13 analyses**, with a plot-bootstrap CI excluding 0 in 12;
- 0.152 after excluding the one contradicted event;
- 0.166 in the main treatment only;
- 0.130 with genotype in both models;
- 0.137–0.174 under 4 or 10 spline knots;
- 0.133 with half the images removed;
- 0.146–0.156 under three alternative fold seeds.

Two analyses changed the picture:
- **Event dated at the first counted image** (an exact-time approximation): the estimate fell to +0.067 (CI −0.007 to 0.139). Interval-censored handling is therefore material.
- **Origin-level RGB only** (no change features): +0.093.

**Ranking vs probability.**
- Within season, R improved discrimination (ΔROC-AUC +0.05 to +0.06 across horizons) and BSS relative to the evaluation-sample prevalence (+0.07 to +0.11).
- Its within-day ranking gain was smaller (+0.03 to +0.09).
- Part of the log-likelihood estimate therefore reflects timing, not ranking of leaves imaged on the same day.

![Figure 5](figures_recovery_v2/fig5_sensitivity_RGB_gain.png)
*Figure 5. Within-season estimate of calendar + RGB over calendar only, under pre-specified sensitivity analyses (fixed penalties; 95% plot bootstrap CI).*

### 5.5 Cross-season transfer and heading-relative time (negative / inconclusive)

**Table 6.** Cross-season stress test (B1_tv, selected penalties). Log-likelihood per leaf; 3-day metrics on certain origins; BSS relative to the test-season prevalence. Each direction is a single training fit, and the bootstrap resamples test plots only, so the intervals ignore training and season variability. Read them descriptively.

| Direction | Leaves | ll cal | ll R | Δ R − cal (95% CI) | BSS cal / R | Calibration slope R |
|---|---|---|---|---|---|---|
| 2023 → 2024 | 285 | −2.703 | −2.430 | +0.273 (0.184, 0.355) | −0.039 / 0.134 | 3.27 |
| 2024 → 2023 | 175 | −3.975 | −3.950 | +0.025 (−0.082, 0.134) | −0.429 / −0.446 | 0.26 |

**Train 2024 → test 2023.**
- Every model had negative BSS.
- Calibration intercepts of +2.4 to +2.7 mean that event risk in 2023 was badly under-predicted.
- The constant-within-interval model A1 beat B1 by 0.98 nats per leaf (cal), so the flexible calendar baseline transferred worst.

**Train 2023 → test 2024.**
- The calendar-only model was anti-ranked (ROC-AUC 0.43).
- R corrected part of this but was under-dispersed (slope 3.3).

**Heading-relative time at common smoothing (Table 7).** Replacing calendar time with time relative to plot heading is retrospective, because heading had not yet occurred at 688 of 1,704 origins (40.4%).

**Table 7.** Heading − calendar time, Δ log-likelihood per leaf (95% plot-bootstrap CI), 378 leaves with a heading date, at three common spline penalties.

| Model | Direction | λ_spl = 0.01 | λ_spl = 1 | λ_spl = 100 |
|---|---|---|---|---|
| cal | 2023 → 2024 | +0.37 (0.22, 0.49) | +0.14 (0.06, 0.21) | +0.05 (0.00, 0.10) |
| cal | 2024 → 2023 | +1.43 (0.98, 1.93) | +0.43 (0.17, 0.67) | +0.08 (−0.18, 0.29) |
| DR | 2023 → 2024 | +0.38 (0.14, 0.61) | +0.07 (−0.06, 0.21) | +0.005 (−0.08, 0.10) |
| DR | 2024 → 2023 | +1.32 (0.90, 1.74) | +0.36 (0.10, 0.61) | −0.02 (−0.31, 0.23) |

- The cross-season improvement was large only with a very flexible calendar baseline and largely disappeared with heavy smoothing.
- Within season it was not measurable at any penalty (+0.013 to +0.041; all CIs include 0).
- By the pre-specified rule the result is **inconclusive**: it does not establish a phenological offset between seasons.

### 5.6 Forward chaining within a season (not established)

**Table 8.** Forward chaining for R, 3-day horizon, identical test origins for every comparison.
- BS: Brier score.
- BSS: skill against the training-only base rate, with a test-plot bootstrap 95% CI.
- ΔBS: calendar-model Brier minus R Brier (positive = R better), with 95% CI.

| Season / cutoff | Training events | Test leaves (plots) | Certain test origins | Test prevalence | Training base rate | BS R / base / cal | BSS (95% CI) | ΔBS (95% CI) | Calibration slope |
|---|---|---|---|---|---|---|---|---|---|
| 2023 / 154 | 57 | 21 (11) | 54 | 0.630 | 0.402 | 0.263 / 0.285 / 0.264 | 0.079 (−0.342, 0.697) | 0.002 (0.001, 0.004) | 11.1 |
| 2023 / 157 | 61 | 18 (11) | 48 | 0.667 | 0.372 | 0.264 / 0.309 / 0.265 | 0.147 (0.070, 0.256) | 0.001 (−0.006, 0.005) | 7.0 |
| 2023 / 160 | 74 | 12 (8) | 37 | 0.703 | 0.377 | 0.214 / 0.315 / 0.234 | 0.319 (−0.176, 0.844) | 0.019 (−0.018, 0.044) | 4.7 |
| 2024 / 154 | 3 | — | — | — | — | not estimable | — | — | — |
| 2024 / 157 | 28 | 100 (25) | 240 | 0.846 | 0.029 | 0.776 / 0.797 / 0.781 | 0.027 (0.027, 0.028) | 0.006 (0.005, 0.006) | −8.7 |
| 2024 / 160 | 84 | 55 (22) | 107 | 0.841 | 0.438 | 0.140 / 0.296 / 0.139 | 0.527 (0.224, 0.780) | −0.001 (−0.038, 0.035) | 0.26 |

- **No evaluable cutoff met all criteria**, in either season, for R, for DR or for R42. Forward forecasting is **not established**.
- Skill over the base rate came from calendar timing: the calendar-only model had almost the same BSS, and image models improved its Brier score by at most 0.019.
- Calibration failed at every cutoff (R: slopes −8.7 to 11.1).
- At 2024 / 157, the training window saw a 2.9% base rate while the test period had 84.6%, and every model predicted about 4%. The calendar model fitted on 2023 did far better there (Brier 0.244).
- The 2024 / 154 window (3 training events) was declared non-evaluable in advance and could not be fitted (optimiser divergence).
- Test windows are small (12–21 leaves in 2023).
- An earlier forward-chaining analysis that compared against the test-set prevalence, and extrapolated the calendar spline, is withdrawn (Supplementary §S5).

![Figure 4](figures_recovery_v2/fig4_reliability_H3.png)
*Figure 4. Reliability of predicted 3-day event risk (10 equal-count bins, certain origins), within season (grouped CV) and in each cross-season direction.*

## 6. Discussion

**What the colour features capture.**
- Within a season, the hand-crafted colour features were associated with how soon the detector counted a lesion object: an estimated 0.15 nats per leaf, with PR-AUC 0.724 → 0.781.
- Four results locate this association in damage already present at the origin rather than in an independent early signal:
  1. Most origins already carried detected damage: lesion-class pixels at 60.8%, rust at 57.9%. The event rate within 3 days rose from 0.130 on undamaged origins to 0.849 where lesion-class pixels already summed to at least 1,000.
  2. Removing damage-labelled pixels from the feature computation left the estimate unchanged. The colour information is therefore not in the damage pixels themselves, but it may describe the leaf around existing damage: chlorosis, senescence, rust or lesion growth.
  3. On origins without lesion-class pixels, the estimate was indistinguishable from zero.
  4. Moving the event to an earlier 100-pixel threshold removed the estimate, while excluding imprecisely timed events increased it.
- Together, these results are most consistent with colour tracking the progression of existing damage towards the detector's object threshold.
- None of the contrasts was statistically supported, so this is an interpretation of estimates, not an established mechanism. The data cannot separate chlorosis, senescence, rust and lesion growth.

**What the results do not show.**
- They are not evidence of pre-symptomatic, early-warning or pathogen-specific detection.
- The event is defined by a segmenter applied to visible RGB images, and no infection or pathogen ground truth exists.

**Inference.**
- The registered plot bootstrap rejected for the main image contrasts.
- Requirements that account for imaging dates shared across leaves, and for the overlap between cross-validation training sets, did not.
- With 81 plots and 45 shared imaging dates, the date dimension is a material source of dependence. The two-way bootstrap is mildly conservative (Owen, 2007), but the corrected t-test, which does not share that property, also failed to reject.
- We therefore report effect estimates with intervals and do not claim statistical superiority.

**Time.**
- Forward chaining with training-only selection showed that early-season data could not forecast later events: base rates and calendar hazards shifted strongly within a season.
- Across seasons, a heading-relative time scale helped only when the calendar baseline was very flexible. A phenological offset therefore remains a hypothesis that needs prediction-time phenology (growth-stage models, thermal time) and more seasons.

**Deep embedding.** The ImageNet ResNet embedding encoded season and imaging conditions. This is a distribution-shift hazard (Koh et al., 2021) that grouped CV alone does not reveal.

**Quantum circuits.**
- The negative quantum result is consistent with theory: small angle-encoded circuits are trigonometric polynomials of their inputs (Schuld et al., 2021). Even a separable classical trigonometric head with the same per-input frequencies matched them within season.
- This agrees with benchmark studies that find classical baselines competitive (Bowles et al., 2024; Huang et al., 2021).
- Our results are limited to small, shallow, noise-free simulated circuits.

**Methodological lessons.**
1. Treating the event as an exact time at the detecting image roughly halved the estimated image effect. Interval censoring matters even with near-daily imaging.
2. "Lesion-free" origins defined by a detector's counting threshold can carry substantial detected damage. Characterising it is necessary before interpreting image features as predictive.
3. Shared imaging dates induce crossed dependence that plot-level resampling ignores.
4. Forward-forecasting evaluations must use training-only baselines and must not extrapolate flexible time effects.

## 7. Limitations

- **Sites and seasons.** One site and two seasons. Cross-season results are a stress test with n = 2 environments; there is no external validation.
- **Ground truth and event.** There is no molecular or pathological ground truth. The event is a detector threshold crossing (component size and marked-area gates) and is not tied to a specific pathogen. Detector errors propagate into the labels.
- **Damage at origins.** 80.1% of origins carried detected damage. Mask classes are automated labels; class 42 ("healthy") does not establish healthy tissue.
- **Segmentation.** Small or early lesions may be missed, and false detections are possible (1 of 435 confirmable events was contradicted by the next image).
- **Event-time uncertainty.** The event is interval-censored. Exact-time approximations change the conclusions (§5.4).
- **Alternative event construct.** The 100-pixel variant counts whole-leaf lesion-class pixels without the detector's gates, and it changes the cohort. Masks of first-event images were not available in the downloaded data, so their lesion areas were taken from the published tables.
- **Generalisation and time.** Cross-season transfer failed in one direction. Forward forecasting was not established; one forward-chaining window could not be fitted; test windows were small. Heading-relative results are retrospective.
- **Inference.**
  - No image contrast met the three-part rule.
  - The two-way bootstrap is mildly conservative.
  - Penalty grids hit boundaries in some fits.
  - The ±0.03-nat equivalence margin was pre-specified but has no external justification; it decided the selection between R and DR.
  - BSS in internal and cross-season validation uses the evaluation-sample prevalence as its reference.
- **Simulation, not hardware.** Quantum results come from noise-free classical simulation of 4–8-qubit, at most 2-layer circuits. The linear control's scale was unpenalised.
- **Size and selection.** 461 at-risk leaves; 568 leaves excluded because they already had a counted object at first imaging; tagged-leaf sampling; 14 genotypes, several with two or fewer plots.
- **Censoring and coverage.** 456 of 460 scored leaves had an event, so censoring is negligible and the imaging window is short (intervals end between day 145.7 and 177.5).
- **Design coding.** In cross-season and forward-chaining fits, genotypes absent from training are coded as the reference level (22 and 7 test leaves in the cross-season fits). Heading imputation in an earlier sensitivity analysis used genotype means that include test plots. The heading comparison here used only leaves with a recorded heading date.
- **Weather.** Weather was exploratory: a station about 10 km away and pseudo-replicated vectors. It was excluded from the final model.

## 8. Conclusion and future work

**Conclusions**
- In field-grown wheat, hand-crafted colour features computed at a prediction origin were associated, within a season, with the time until an automated detector counted a lesion object (estimate +0.15 nats per leaf).
- The association was not statistically supported once imaging-date dependence and cross-validation overlap were accounted for. It was not distinguishable from zero on origins without lesion-class pixels, and it disappeared under an earlier lesion threshold. It is best read as tracking the progression of damage already present.
- Forward forecasting within a season was not established, cross-season transfer failed, a heading-relative time scale helped only under flexible baselines, and simulated variational circuits gave no benefit over matched classical models.

**Future work should:**
- add phenology available at prediction time (growth-stage models, thermal time);
- add sites and seasons, for genuine external validation;
- add pathological ground truth and lesion-level tracking, to separate disease progression from senescence and to define events before the detector's object threshold;
- pre-register any quantum study against frequency-matched classical controls.

## Data and code availability

**Data.** Anderegg (2025), doi 10.3929/ethz-b-000739194, CC BY 4.0. Weather: MeteoSwiss Open Government Data, station Kloten (exploratory only; terms of use to be confirmed by the authors).

**Code and preserved outputs.**
- Repository branch `recovery/full-scientific-remediation`. **Not yet committed or archived**; a release identifier must be added before submission.
- Checksums of outputs and code: `runs/recovery_v2/stageE/` and `runs/recovery_v2/stageG/integrity/`.
- Reproduction steps: `docs/recovery_v2/13` and `23`.
- Environment: `requirements-recovery_v2.txt`.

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
26. Owen, A. B. (2007). The pigeonhole bootstrap. *The Annals of Applied Statistics, 1*(2), 386–411. https://doi.org/10.1214/07-AOAS122
27. Paszke, A., Gross, S., Massa, F., Lerer, A., Bradbury, J., Chanan, G., et al. (2019). PyTorch: An imperative style, high-performance deep learning library. *Advances in Neural Information Processing Systems, 32*.
28. Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography, 40*(8), 913–929. https://doi.org/10.1111/ecog.02881
29. Royston, P., & Parmar, M. K. B. (2002). Flexible parametric proportional-hazards and proportional-odds models for censored survival data, with application to prognostic modelling and estimation of treatment effects. *Statistics in Medicine, 21*(15), 2175–2197. https://doi.org/10.1002/sim.1203
30. Savary, S., Willocquet, L., Pethybridge, S. J., Esker, P., McRoberts, N., & Nelson, A. (2019). The global burden of pathogens and pests on major food crops. *Nature Ecology & Evolution, 3*(3), 430–439. https://doi.org/10.1038/s41559-018-0793-y
31. Schuld, M., & Killoran, N. (2019). Quantum machine learning in feature Hilbert spaces. *Physical Review Letters, 122*(4), 040504. https://doi.org/10.1103/PhysRevLett.122.040504
32. Schuld, M., Sweke, R., & Meyer, J. J. (2021). Effect of data encoding on the expressive power of variational quantum-machine-learning models. *Physical Review A, 103*(3), 032430. https://doi.org/10.1103/PhysRevA.103.032430
33. Turnbull, B. W. (1976). The empirical distribution function with arbitrarily grouped, censored and truncated data. *Journal of the Royal Statistical Society: Series B (Methodological), 38*(3), 290–295. https://doi.org/10.1111/j.2517-6161.1976.tb01597.x
34. Van Calster, B., McLernon, D. J., van Smeden, M., Wynants, L., Steyerberg, E. W., & STRATOS Topic Group 'Evaluating diagnostic tests and prediction models'. (2019). Calibration: The Achilles heel of predictive analytics. *BMC Medicine, 17*(1), 230. https://doi.org/10.1186/s12916-019-1466-7
35. Vickers, A. J., & Elkin, E. B. (2006). Decision curve analysis: A novel method for evaluating prediction models. *Medical Decision Making, 26*(6), 565–574. https://doi.org/10.1177/0272989X06295361
36. Zenkl, R., McDonald, B. A., Walter, A., & Anderegg, J. (2025). Towards high throughput in-field detection and quantification of wheat foliar diseases using deep learning. *Computers and Electronics in Agriculture, 232*, 109854. https://doi.org/10.1016/j.compag.2024.109854
37. Zenkl, R., Timofte, R., Kirchgessner, N., Roth, L., Hund, A., Van Gool, L., et al. (2022). Outdoor plant segmentation with deep learning for high-throughput field phenotyping on a diverse wheat dataset. *Frontiers in Plant Science, 12*, 774068. https://doi.org/10.3389/fpls.2021.774068

*Supplementary material: `paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md`.*
