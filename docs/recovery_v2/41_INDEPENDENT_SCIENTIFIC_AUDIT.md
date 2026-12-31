# 41 — Independent scientific audit of the PhytoQ results (2026-12-31)

Scope: the ten audit priorities, checked against the stored outputs rather than against the manuscript's own prose.
Nothing was changed: no manuscript file, no experiment, no stored result, no Overleaf edit. Every number below was
recomputed from `runs/recovery_v2/` with scripts kept outside the repository; `paper/ieee_latex/main.tex` is still
SHA-256 `12c6a65b…`.

**Verdict: the research is scientifically defensible. One internal inconsistency must be fixed before submission, three
wordings are imprecise, and four claims would be stronger with one extra sentence of evidence each. No result was found
to be wrong.**

---

## 1. Verified claims

### 1.1 Synthetic positive controls (priority 1)
Recomputed from `stageJ/analysis/synthetic_all.csv` (2,040 rows) with an independent paired-*t* implementation.
| Claim in the manuscript | Source value | Match |
|---|---|---|
| Circuit lead over the full Fourier head, 0.055 (95% CI 0.041–0.069) | 0.055008, CI 0.040586–0.069431 | exact to < 1e-9 |
| Rises to 0.060 with 1,000 leaves | 0.059672 | ✓ |
| Regrets 0.075 / 0.130 / 0.133 / 0.164 / 0.107 (circuit, full Fourier, trigonometric, linear, trainable-frequency) | 0.0751 / 0.1301 / 0.1335 / 0.1645 / 0.1065 | ✓ |
| Linear data: linear regret 0.008, circuit behind by 0.071 | 0.0079; −0.071154 | ✓ |
| With 150 leaves the lead vanishes (pre-stated hypothesis failed) | −0.002129, p = 0.86 | ✓, and reported as a failure |
| Design: 31 cells × 10 replicates, 2,040 fits | 31 cells, 10 reps each, 12 heads in 7 base cells and 5 in 24 factor cells | ✓ |

The regret is measured against the true generating model on held-out leaves, and the oracle is the generator itself, so
the positive control is a genuine reference rather than a self-comparison. Only 1 of 2,040 fits beat the oracle on
held-out data.

### 1.2 Monte Carlo calibration and power (priority 2)
Every one of the 22 entries of Table `tab:mc` matches `stageJ/mc/mc_operating_characteristics.csv` exactly: plot
bootstrap 0.048 / 0.300 and power 0.62 / 0.84 / 0.99 with coverage 0.69; two-way 0.022 / 0.037 and 0.27 / 0.57 / 0.91
with coverage 0.96; corrected *t* 0.018 / 0.205 and 0.51 / 0.79 / 0.98; the three-test rule 0.013 / 0.037 and
0.27 / 0.57 / 0.91. 400 data sets per condition, as the footnote states. Calibration holds: simulated plot-bootstrap SE
0.01236 against the real 0.01235, two-way 0.00536 against 0.00553. The minimum detectable effect at 80% power is 0.05
for the plot bootstrap and 0.08 for the rule, supporting "about 0.05 to 0.08 nats per leaf".

### 1.3 Fourier and entanglement (priority 3)
`stageH/fourier/fourier_summary.csv`: the median share of spectral variance in cross-input products is 0.582 (chain,
replacement) at the low end and 1.000 at the high end across the entangled circuits, and 1.5 × 10⁻³¹ without
entanglement. The manuscript's "58 to 100%, against exactly none without entanglement" is exact.

### 1.4 Classical surrogate, including partitioning (priority 4)
`stageJ/approx/q1_function_cpu.csv`, 50 refits (25 folds × 2 modes). Median held-out R² of the 624-feature Fourier
surrogate: 0.867 / 0.996 from 200 images, 0.980 / 1.000 from 400, 1.000 / 1.000 from 800 — the manuscript's
0.87 / 1.00, 0.98 / 1.00, 1.00 / 1.00. The separable trigonometric fit reaches 0.158 / 0.697 ("0.16 and 0.70").
Correlations with the classical heads are 0.047–0.248 additive and 0.554–0.695 replacement ("0.05 to 0.25" and
"0.55 to 0.70").

**Leakage check, from the code** (`run_stageJ_approx.py` lines 112–126): the surrogate is fitted on a random subset of
*distinct training-fold images* and scored on the held-out fold, which is plot-grouped, so train and test are disjoint at
the plot level, not merely the image level. The regression target is the circuit's own output, not the survival
outcome, so no outcome information can leak. R² = 1.00 is therefore a function-approximation result, and the manuscript
says so ("reproduce the trained circuit itself, not merely its score"). The large negative R² values at 25–100 images
are the expected instability of a minimum-norm fit with fewer samples than features, and the figure plots each surrogate
only where samples exceed features.

### 1.5 Parameter-matched comparisons (priority 5)
`stageJ/analysis/J2_real_three_test.csv`: circuit minus 24-parameter Fourier head is +0.0097 (additive, not supported)
and +0.0210 (replacement); the head minus the full Fourier head is +0.0355 (inconclusive). The manuscript's +0.010 and
+0.035 are exact, and the conclusion drawn — that the circuit's edge over the full head is capacity, not circuit
structure — follows. See §3.2 for a nuance in the phrase "the circuit's parameter count".

### 1.6 Gradient variance (priority 6)
`stageJ/expressivity/gradient_variance_v2.csv`: at six layers the mean gradient variance falls from 2.947 at two qubits
to 0.00619 at ten, a factor of 476 ("nearly 500-fold"). The fraction of gradients below 10⁻³ peaks at 1.45% for L ≥ 2
(ten qubits, two layers), against 39.3% at a single layer, supporting "training was not stalled at the sizes used".

### 1.7 Execution-budget estimate (priority 7)
`stageJ/transpile/transpile_resources.csv` gives 4.9877 × 10⁹ executions per training run for the baseline, and the
formula in `run_stageJ_transpile.py` line 80 reproduces it exactly: 148.5 median L-BFGS evaluations × 1,600 inputs × 512
shots × (2 × 20 + 1) shifted circuits = 4,987,699,200. The median evaluation count is measured from instrumented fits,
not assumed. The manuscript's "about 5 × 10⁹" and its statement that these are "counts and estimates for a hypothetical
device, not measurements on one" are both accurate. Deeper circuits need 1.0–2.7 × 10¹⁰; only the baseline is quoted.

### 1.8 Finite shots, noise and compilation (priority 8)
| Claim | Source | Match |
|---|---|---|
| 512 shots within 0.001 nats of exact | −0.00061 (additive), Stage I sweep | ✓ |
| 128 shots −0.002 | −0.0021 | ✓ |
| Noise at test, depolarizing p₂ = 0.1, +0.020 | +0.0199 | ✓ |
| Baseline 8 CNOTs native, depth 28; 22 on a line; 17 on heavy hex, depth 46 | `transpile_resources.csv` rows for q1 | ✓ |
| Six layers 24 native, 57 heavy hex, depth 166; eight qubits 16 and 28 | q_L6, q_n8 rows | ✓ |
| Single measurement setting | `measurement_settings = 1` for every circuit | ✓ |

### 1.9 Manuscript, table and supplement cross-check (priority 9)
* **Table `tab:robust`** (robustness): all eight new rows and all four ablation rows match `J2`, `J3`, `J4` and `I1`
  deltas and classifications exactly (+0.045, −0.091, −0.034, +0.010, +0.035, −0.011, +0.021, +0.067; −0.004, +0.000,
  −0.010, −0.001).
* **Table `tab:arch`** (architectures): functional dimensions 17, 367, 414, 127, 2,401, 6,561, 14,818 and the CPU time
  8.7 ms all match `architecture_table.csv`; 14 architectures, every one "not supported"; Spearman ρ recomputed as
  −0.556 against the stated −0.56.
* **Experiment II audit**: `A1_experiment2_B20000.csv` confirms 0 classification changes at B = 20,000 and the
  colour-over-calendar CI 0.074–0.217 with Holm p 0.0024, as printed.
* **Experiment IV equivalence**: `A2_twoway_equivalence.csv` gives 2 of 7 equivalent at ±0.03 under the date-aware
  bootstrap, 6 of 7 under the plot bootstrap, and 6 of 7 at ±0.05 — as stated in Experiment IV and `tab:checks`
  (but not in the Conclusion; see §2.1).
* **Table `tab:mc`**: verified entry by entry (§1.2).
* No `(pending)`, `TODO` or placeholder text remains in the supplement; 22 supplementary sections are present.

---

## 2. Claims requiring correction

### 2.1 The Conclusion contradicts Experiment IV on equivalence — fix before submission
The Conclusion states: "Six circuits were equivalent to a trigonometric head with the same input frequencies". That is
the plot-bootstrap count. The paper's own audit replaced it: under the date-aware two-way bootstrap, which Experiment VI
shows is the interval that keeps its coverage on this design, **two of seven** are equivalent at ±0.03, and Experiment IV
and `tab:checks` both say so. As it stands the paper's closing summary quotes the number its own analysis superseded.
*Severity: important — an internal inconsistency a reviewer will find.*

### 2.2 "In none of the 22 other conditions did the circuit beat the full Fourier head"
Recomputed per cell: the circuit's mean held-out log-likelihood was **higher than the full Fourier head in 13 of the 22
non-teacher conditions**, and in one of those conditions (linear mechanism, 1,000 leaves) the paired *t* p-value is 0.041 before
Holm correction. Nothing was supported after correction, so the adjudication is right, but the sentence as written
implies no advantage anywhere. *Severity: moderate — a defensible claim stated more strongly than the data allow.*

### 2.3 "Between 88 and 103 of the 624 Fourier coefficients carried 90% of the spectral variance"
88 and 103 are the **medians of the two modes**. Across the 50 individual fits the count ranges from 40 to 173
(interquartile range 77–110). The sentence reads as a range over fits. *Severity: minor.*

### 2.4 "At most 1.4% of gradients were smaller than 10⁻³"
The maximum is 1.45%, which rounds to 1.5%. *Severity: minor, but it is a bound, so it should round upward.*

---

## 3. Claims requiring additional evidence

### 3.1 Regularisation boundary inside the positive control
In the headline teacher condition, the full Fourier comparator selected the **largest penalty in the grid in 2 of 10
replicates**, and in 5 of 10 at 150 leaves — the condition where the pre-stated hypothesis failed. The grid already
includes the extended values (up to 3,000). A comparator at the boundary may be under-regularised relative to its
optimum, so the +0.055 lead is plausibly an upper bound on the circuit's advantage. The paper notes grid-edge selection
in the Limitations for the colour analysis but not for the positive control. One clause in the supplement (the rate, and
the direction of the bias) would close this.

### 3.2 What "the circuit's parameter count" means
Supplement S21 records the effective counts: baseline circuit 24, parameter-matched Fourier head **32**. The head is
matched on the 24 projection directions and additionally carries the 8 encoding scale and shift parameters that the
circuit's 24 already include. The mismatch favours the classical head, so it is conservative for the paper's negative
conclusion, but the Methods sentence asserts an exact match. One clause ("24 projection directions, matching the
circuit's 24 trainable and readout parameters; both heads also carry the 8 encoding parameters") would make it exact.

### 3.3 Precision of the Monte Carlo study
400 simulations give a Monte Carlo standard error of about 0.023 on a rejection rate of 0.30, and the study uses
B = 1,000 bootstrap resamples internally against 20,000 in the real analysis. The qualitative conclusions are safe at
that precision, but the footnote should say so in passing, since the study is now load-bearing for the power claim.

### 3.4 The 1,600-input figure
`n_inputs = 1600` is a round stand-in for one training fold of distinct images (the scored design has 2,018 intervals
over 460 leaves) and is used for both the CPU timing and the execution estimate. It is declared in the `tab:arch`
footnote and the text keeps "about", so no change is required; it is listed here because the execution estimate
inherits it.

---

## 4. Remaining limitations (all already disclosed)
* One site, two seasons, and no external validation. The search for an independent wheat cohort is now closed with a
  negative result (docs 11 and 12), which strengthens the disclosure but does not remove the limitation.
* Everything is simulation; no hardware was used, and the paper says so.
* All of Stages H–J are post hoc, and labelled as such throughout.
* The positive control's teacher shares the circuit's architecture, so it is a best case, as the text states.
* The design cannot resolve differences much below 0.05 nats per leaf, against a ±0.03 equivalence margin.
* Cross-machine reproduction deviation H-D1: refits on this machine reproduce the stored records to < 1e-9 except for
  the linear head (median 1e-3, maximum 0.052); the sensitivity analysis shifted no classification.
* One test fails for want of the derived leaf images, which are not on this machine.

## 5. Publication blockers
| Blocker | Who can clear it |
|---|---|
| Conclusion/Experiment IV inconsistency (§2.1) | one-clause edit |
| Acknowledgment and funding text, still a placeholder comment in `main.tex` line 621 | authors |
| ORCID iDs, corresponding-author e-mail, AI-use disclosure, co-author approval, biography confirmation | authors |
| `paper/ieee_latex/main.pdf` in the repository is an older build than Overleaf | rebuild before submission |
| No release asset holding the Stage H–J outputs that the supplement cites | maintainer decision |

Nothing else blocks submission. The statistical framework, the positive controls and the resource analysis are in order.

## 6. Recommended minimal manuscript changes
Five edits, none touching a result:
1. **Conclusion:** "Six circuits were equivalent to a trigonometric head" → "Two circuits were equivalent to a
   trigonometric head with the same input frequencies under date-aware intervals, six under the plot bootstrap".
2. **Experiment VI:** "In none of the 22 other conditions did the circuit beat the full Fourier head" → "In none of the
   22 other conditions was a circuit advantage over the full Fourier head supported".
3. **Experiment VII:** "Between 88 and 103 of the 624 Fourier coefficients" → "A median of 88 of the 624 Fourier
   coefficients in additive and 103 in replacement mode".
4. **Experiment VII:** "at most 1.4%" → "at most 1.5%".
5. **Methods (parameter-matched head) and Supplement S21:** the clause in §3.2, and the boundary rate in §3.1.

## 7. Positioning and novelty for IEEE TQE (priority 10)
**What is strong.** A pre-registered, frequency-matched benchmark on real field data, with a decision rule whose level
and power are established by simulation on the actual design, a positive control that demonstrates sensitivity, a
classical surrogate that reproduces the trained circuit, an ablation grid over entanglement, width, depth, noise and
shots, compiled gate counts and an execution budget, and a reusable eleven-point checklist (`tab:checks`). That
combination is unusual: most comparable papers report a favourable comparison without establishing that the test
could have detected the opposite.

**What reviewers will press.** The scientific result is negative on a single cohort, which the calibrated power
analysis explains but cannot repair; everything is simulated, so there is no device contribution of the kind TQE
usually carries; every extension beyond Stage G is post hoc; and the positive control shares the circuit's architecture,
so it bounds sensitivity rather than demonstrating generality. The novelty is methodological — a protocol and a
negative benchmark — rather than an advance in quantum engineering.

**Assessment.** Defensible for TQE as a methodology and benchmarking contribution, and stronger than it was before
Stages H–J, provided the Conclusion inconsistency is fixed and the paper keeps making its negative framing explicit.
The honest risk remains that a reviewer judges a simulation-only negative result on one data set to be a better fit for
a data-science or applied-phenomics venue than for TQE. Submitting to IEEE Access first, as planned, is consistent with
that risk.

## 8. Reproduction
All checks re-read `runs/recovery_v2/{stageH,stageI,stageJ}` and `paper/`; no stored output was rewritten. The audit
scripts were kept in the session scratchpad deliberately, so that this audit cannot alter the artefacts it inspects;
each check in §1 names the file and column it used, and the statistics (paired *t*, Holm, Spearman) were recomputed with
`scipy` rather than reused from the analysis scripts.
