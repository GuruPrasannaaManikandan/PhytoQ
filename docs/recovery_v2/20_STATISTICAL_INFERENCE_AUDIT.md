# 20 — Statistical Inference Audit (Stage G, G5 and G7)

**Status:** written 2026-12-13.

**Sources:**
- doc 16 (P3, P9.2, P10);
- docs 09, 10, 11, 12;
- `runs/recovery_v2/stageG/analysis/`, `verify_stageG.json`;
- `tests/recovery_v2/test_inference_g.py`.

No experiment was rerun for this document.

## 1. Dependence structure

| Unit | Count | Role |
|---|---|---|
| Leaves | 461 (460 contribute to the likelihood) | observation unit; repeated intervals per leaf |
| Plots | 81 (1–13 leaves each, median 6) | experimental unit for treatment and genotype; **resampling unit** |
| Blocks | 3 (2023) and 4 (2024) | too few to resample |
| Genotypes | 14 (1–10 plots each) | fixed design factor |
| Imaging dates with an at-risk origin | 45 | **crossed** dependence shared by all leaves imaged that day |
| Seasons | 2 | too few for inference; LOYO is descriptive |
| CV structure | 5 × 5 repeated grouped CV | overlapping training sets, so fold results are correlated |

## 2. Inference classes (registered vs post-hoc)

| Family | Class | Estimand | Uncertainty method | Correction | Status in the paper |
|---|---|---|---|---|---|
| Stage B quantum comparisons, B = 2,000 (291) | **registered, confirmatory** | Δ log-lik per leaf vs linear and trigonometric heads | plot-cluster bootstrap | Holm | All "inconclusive". Test-resolution defect: the Holm floor is 0.06 with B = 2,000 × 120 tests. |
| Stage B, B = 20,000 | **post-hoc sensitivity** (approved) | same | same, B = 20,000; registered values reproduced exactly | Holm | Grouped CV: 5 / 7 additive-mode circuits worse than the linear head, none better or equivalent. Must stay labelled post-hoc; it never replaces the registered result. |
| Stage C primary (13) | registered | Δ log-lik per leaf | plot bootstrap, B = 20,000 | Holm | Effect estimates valid. Significance **not robust**: under the Nadeau–Bengio corrected t (Stage D D4), no contrast survives Holm. |
| Stage C secondary (S1–S4) | registered secondary / descriptive | as above | plot bootstrap | Holm within family | Descriptive. S4 heading is an oracle analysis, confounded (doc 19 §4). |
| Stage D sensitivities | post-hoc robustness (pre-registered as sensitivity) | as above | plot bootstrap | none | Descriptive. Cross-season columns are not effect estimates (doc 12 Part D). Forward chaining withdrawn (doc 19 §1). |
| **Stage G primary GP1–GP9** | **pre-specified confirmatory** (doc 16 P3 / P4) | Δ log-lik per leaf (requirements 1 and 3); per interval (requirement 2) | three requirements (§3) | Holm per requirement | All nine **inconclusive** |
| Stage G G3 / G6 | pre-specified decision rules | BSS, ΔBS (G3); Δ log-lik (G6) | test-plot / plot bootstrap | — | G3 not established; G6 inconclusive |
| Stage G G4, subsets C1–C3, LOYO | descriptive / robustness | Δ log-lik | plot bootstrap | none | descriptive |

## 3. The Stage G three-part rule

**Requirements**
1. **Plot-cluster bootstrap** of per-leaf Δ (each leaf's value is the mean over the 5 repeats); B = 2,000; seed 20261211.
2. **Two-way plot × imaging-date pigeonhole bootstrap** of per-interval Δ (mean over repeats).
   - Plots and dates are drawn independently with replacement; each interval's weight is w_plot × w_date.
   - B = 2,000.
   - Unique levels per resample: plots median 51; dates median 29 (range 21–35).
   - 0 unusable replicates.
   - All nine contrasts share identical draws.
3. **Nadeau–Bengio corrected resampled t** over the 25 fold-level Δ; variance × (1/25 + n_test / n_train); df 24.

**Multiplicity:** Holm over GP1–GP9, applied separately to each requirement's p-values. It is a correction, not a fourth test.

**Classification**
- *Supported:* all three requirements reject after Holm, with the same sign.
- *Inconclusive:* the requirements disagree.
- *Not supported:* none rejects.
- *Equivalent* (descriptive): the 90% requirement-1 CI lies inside ±0.03.

**Pigeonhole assumptions and limitations**
- additive crossed plot and date effects;
- plot × date interaction and within-leaf serial dependence are not modelled separately;
- 45 date levels make the date dimension coarse;
- its estimand (mean per interval) differs in scale from the per-leaf estimand, so it serves as a check on sign and uncertainty.
- *Reference:* Owen, A. B. (2007), "The pigeonhole bootstrap", *Annals of Applied Statistics* 1(2), 386–411. **This citation must be verified against the source before manuscript use** (doc 23 §6).

**Validation**
- Synthetic tests:
  - weights equal the product of the marginal multiplicities;
  - a plot-only statistic equals the plot bootstrap and a date-only statistic equals the date bootstrap, given the same draws;
  - under crossed effects the variance exceeds both one-way schemes.
- An independent re-implementation reproduces all nine requirement-2 CIs to 1e-16.

**Outcome for the nine contrasts**
- Requirement 1 rejects all nine (Holm p 0.009–0.022).
- Requirement 2 rejects none (Holm p 0.32; GP9 0.081).
- Requirement 3 rejects only GP9 (Holm p < 0.001; the others 0.076–0.101).

Every contrast is therefore **inconclusive**. The positive effect estimates (+0.07 to +0.23 nats per leaf) are estimates, **not statistically supported findings**.

**Overlap with Stage C:** GP1 (R − cal) and GP3 (DR − D) are the Stage C primary contrasts #3 and #4, refitted identically (doc 16 P10). Their Stage C "Holm p = 0.003" holds only under requirement 1. The other Stage C contrasts (for example E − R, P − cal) were not re-tested under requirement 2; they remain "plot bootstrap only; not robust under the corrected t".

## 4. Statistical significance vs practical value

- No image model has demonstrated practical forecasting value: G3 is not established and calibration fails (doc 19).
- Effect sizes within season (about 0.15 nats per leaf; fold-averaged PR-AUC at 3 days 0.724 → 0.781, doc 12) are modest.
- Binary skill scores in Stage C / D use the **evaluation-sample prevalence** as the BSS reference (`run_stageC_analysis.py`: `base = y.mean()`). That is a descriptive climatology reference, not a forecast available beforehand.
  - Differences between models on the same sample remain valid comparisons.
  - Absolute BSS values must be labelled this way in the paper.
  - G3 uses a training-only base rate instead.

## 5. Quantum interpretation (G7; no new experiment; the Stage B decision stands)

**Architecture:** 4 qubits, angle encoding of 4 PCs (mean explained variance 0.683 over grouped-CV training sets, `stageB_fit_summary.csv`), ≤ 2 layers.

**Function class**
- With re-uploading, the circuit output is a trigonometric polynomial in the inputs, with frequencies {0, ±1, ±2} per input.
- The full class has up to 5⁴ = 625 Fourier terms. The separable trigonometric control spans 16, so the control is not function-class matched (doc 13 E6 #13).

**Empirical equivalence (this data, these training choices)**
- No circuit differed from the trigonometric control (all CIs include 0; equivalence within ±0.03 for 6 / 7, post-hoc B = 20,000).
- Removing entanglement (Meyer–Wallach 0) or freezing θ changed nothing detectable.
- The fixed IQP and wide random circuits matched random Fourier features.

Mathematical representability (what the class *can* express) and empirical equivalence (what was learned here) are different statements. Only the second is claimed.

**Within-season inferiority to the linear head**
- 5 / 7 additive-mode circuits were worse (post-hoc).
- This is consistent with a weak, mostly linear signal plus a larger generalisation gap. In grouped CV, additive mode (`stageB_fit_summary.csv`, train NLL minus held-out log-lik per leaf), the circuits' gaps are 0.161–0.190 (q1 0.165) against 0.134 for the linear head; the trigonometric controls are 0.152 (trig) and 0.130 (trig8).
- Caveat: the linear head's scale parameter was unpenalised while circuit parameters were penalised (doc 13 E6 #23). The direction of this asymmetry favours the linear head, so the inferiority result is not a fully matched comparison.

**Cross-season (2024 → 2023):** 3 circuits better and 8 worse. Gains track the selected penalty (ρ = 0.95; ρ = −0.83 for 2023 → 2024), and a classical trigonometric head was best there. This is attributed to penalty selection.

**Claims**
- "No quantum advantage" remains the only claim.
- The registered B = 2,000 result ("inconclusive", with the resolution defect) and the post-hoc B = 20,000 sensitivity stay **separately labelled** (manuscript §5.2 does this).

## 6. Errors found in inference code during Stage G (fixed before reporting)

| Error | Fix |
|---|---|
| Corrected t initially grouped the LOYO "fixed" fits as a 26th fold | Restricted to the 25 grouped-CV folds, with an assertion |
| A pandas `axis` call | Fixed |
| G3 calibration fitter overshot (undamped Newton) | Replaced with bounded L-BFGS-B |
| Undefined slope / AUC for constant forecasts | Now reported as undefined |

Every fix was made before any decision was read and is recorded in doc 16 P10–P11, with code snapshots.

## 7. Citation verification and conservativeness of requirement 2 (appended 2026-12-13, before manuscript use)

**Citation verified:** Owen, A. B. (2007). The pigeonhole bootstrap. *The Annals of Applied Statistics*, 1(2), 386–411. https://doi.org/10.1214/07-AOAS122. Read from the publisher's electronic reprint (arXiv:0712.1111; the header gives the journal, volume, pages and DOI).

**§3.2 confirms the implementation:**
- rows are drawn IID uniformly R times and columns C times; "Rows and columns are sampled independently", with replacement;
- the resampled data set is every intersection, so observation (i, j) appears (row multiplicity × column multiplicity) times;
- N* is random, so the mean is the ratio Σ w_i w_j X_ij / Σ w_i w_j, as in `inference_g.py`.

**Known property (Owen 2007, §1 and §4):** under a crossed random-effects model, the pigeonhole variance is about ((ν_A + 2)σ_A² + (ν_B + 2)σ_B² + 3σ_E²)/N, against the true (ν_Aσ_A² + ν_Bσ_B² + σ_E²)/N. It is **mildly conservative**.

**Here:** ν_plot = 43.6 and ν_date = 113.5 (N = 2,018 intervals). The plot and date components are therefore inflated by about 5% and 2%, while the residual component is tripled.

Requirement-2 intervals may thus be somewhat wider than exact. This is a stated limitation. It does not change the pre-specified rule, and it is reported in the manuscript.
