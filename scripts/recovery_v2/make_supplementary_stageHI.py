"""Append Section S19 (Stages H and I, post hoc; docs 35 and 38) to paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md.

Run after make_supplementary_g10.py (which rewrites S0-S18 from the Stage C-G outputs). Every table is rendered directly from
runs/recovery_v2/stageH/analysis, stageH/fourier, stageI/analysis, stageI/fourier and stageI/resources; no number is typed by
hand. Idempotent: an existing S19 is replaced.
"""
from pathlib import Path
import json, glob
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]; RV = ROOT / "runs/recovery_v2"
HA, IA = RV / "stageH/analysis", RV / "stageI/analysis"
SUP = ROOT / "paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md"


def md(df, nd=3):
    df = df.copy()
    for c in df.columns:
        if pd.api.types.is_float_dtype(df[c]): df[c] = df[c].map(lambda v: "" if pd.isna(v) else f"{v:.{nd}f}")
    h = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns) + "\n"
    return h + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in df.values) + "\n"


T3 = ["A", "B", "mode", "delta", "ci_lo", "ci_hi", "equiv_bound", "L1_p_holm", "L2_p_holm", "L3_p_holm", "classification"]
hs = json.load(open(HA / "stageH_summary.json")); rep = hs["reproduction"]
RB = pd.read_csv(HA / "reproduction_by_head.csv")
F1 = pd.read_csv(HA / "F1_experiment4_three_test.csv").rename(columns={"mode_A": "mode"})
F1r = pd.read_csv(HA / "F1_refit_only_sensitivity.csv").rename(columns={"mode_A": "mode"})
F2 = pd.read_csv(HA / "F2_robustness_three_test.csv").rename(columns={"mode_A": "mode"})
MGH = pd.read_csv(HA / "margin_sensitivity.csv"); SHH = pd.read_csv(HA / "shots.csv"); SELH = pd.read_csv(HA / "full_selection.csv")
FH = pd.read_csv(RV / "stageH/fourier/fourier_summary.csv")
fam = {n: pd.read_csv(IA / f"{n}_three_test.csv") for n in ("I1", "I1x", "I2", "I6")}
MGI = pd.read_csv(IA / "margin_sensitivity_I.csv"); PREC = pd.read_csv(IA / "precision_I.csv"); HSI = pd.read_csv(IA / "head_summary.csv")
SW = pd.read_csv(IA / "noise_shot_sweep.csv"); SST = pd.read_csv(IA / "seed_stability.csv"); DG = pd.read_csv(IA / "q1_theta_diagnostics_summary.csv")
GV = pd.read_csv(IA / "gradient_variance.csv")
FI = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(str(RV / "stageI/fourier/fourier_per_fit_*.csv")))])
FIs = FI.groupby(["config", "mode"]).agg(n=("n", "first"), L=("L", "first"), interaction_share=("interaction_share", "median"),
                                          additive_R2_heldout=("additive_r2_heldout", "median"), f_sd_heldout=("f_sd_heldout", "median"),
                                          max_order=("max_order", "max")).reset_index()
# former Table 5 (Experiment I), rebuilt from the Stage C / Stage D outputs it was typeset from
LBL = ["Design over calendar", "Layout over calendar", "Color over calendar", "Color over design", "Embedding instead of color",
       "Lesion area over calendar", "Color over lesion area", "Layout over design and color", "Embedding over design, layout, and color",
       "Separate instead of shared penalty, design and color", "Separate instead of shared penalty, calendar",
       "Smooth instead of constant baseline, design and color", "Smooth instead of constant baseline, calendar"]
C5 = pd.read_csv(RV / "stageC/stageC_comparisons.csv"); C5 = C5[C5.family == "primary"].reset_index(drop=True)
D5 = pd.read_csv(RV / "stageD/D4_bootstrap_unit.csv").reset_index(drop=True)
assert list(C5.contrast) == list(D5.contrast) and len(C5) == 13
T5 = pd.DataFrame({"Contrast": LBL, "Delta (nats/leaf)": C5.delta, "95% CI lo": C5.ci_lo, "95% CI hi": C5.ci_hi,
                   "Holm p, plot bootstrap": C5.p_holm, "Holm p, corrected t": D5.nb_p_holm, "code": C5.contrast})
RC = sorted(glob.glob(str(RV / "stageI/resources/sim_cost_*.csv"))); SC = pd.read_csv(RC[-1]) if RC else pd.DataFrame()
CR = pd.read_csv(RV / "stageI/resources/circuit_resources.csv") if (RV / "stageI/resources/circuit_resources.csv").exists() else pd.DataFrame()

txt = f"""
## S19. Robustness of the quantum benchmark (Stages H and I; **post hoc**)

Everything in this section is post hoc relative to the Stage B plan. The analysis rules were written before the outcomes were
seen (docs 35 and 38, with addenda A1 and A2 recorded before the affected results existed). Simulation only: no quantum
hardware was used. Contrast tests follow the Experiment II three-test rule: L1 plot-cluster bootstrap per leaf, L2 two-way
plot × imaging-date bootstrap per interval, L3 corrected resampled t over the 25 folds; B = 20,000; Holm per requirement
within a family; *supported* = all three reject with the same sign. Equivalence bound = max |90% L1 CI limit|.

### S19.1 Reproduction of Stage B on the analysis machine

The {rep['n']} Stage B outer fits were refitted at their stored penalty and seed on a second machine (Linux, Python 3.12;
Stage B: Windows, Python 3.13). Median |Δ test log-likelihood| = {rep['median_abs_diff']:.1e}; {rep['n_le_1e9']} of {rep['n']} agree within
1e-9; {rep['n_gt_1e6']} differ by more than 1e-6 (by head: {rep['n_gt_1e6_by_head']}); maximum {rep['max_abs_diff']:.3f} nats. The differences come
from floating-point rounding, which L-BFGS amplifies on flat optima, above all for the rank-deficient linear head (rank 5 of
12). The pre-fixed exactness assertion (|Δ| < 1e-9, doc 35) therefore failed and was replaced by this report (deviation
H-D1). L1 and L3 below use the stored Stage B per-leaf values, so the published deltas are reproduced exactly; L2 uses the
refits. A refit-only version shifts the 28 deltas by at most {hs['F1_refit_max_abs_delta_shift']:.4f} nats and changes
{hs['F1_classification_changes']} classification(s).

{md(RB, 8)}
### S19.2 Experiment IV contrasts under the three-test rule (family F1)

{md(F1[T3], 4)}
Refit-only sensitivity (all three tests from the refits):

{md(F1r[T3 + ['classification_primary']], 4)}
### S19.3 Equivalence margin: sensitivity and precision

Number of the seven four-input circuits equivalent to each control at margins ±0.01 … ±0.05 (stored Stage B B = 20,000
contrasts), with the range of equivalence bounds:

{md(MGH, 3)}
Stage I families: number of contrasts with equivalence bound below each margin, and the half-width of the 95% plot-bootstrap
CI (the smallest difference the design resolves):

{md(MGI, 3)}
{md(PREC, 4)}
### S19.4 Function-class-matched classical controls (family I1; I1x with the extended penalty grid, addendum A1)

trig_full = all 624 nonconstant products of {{1, cos a, sin a, cos 2a, sin 2a}} over the four encoded angles (every four-input
circuit output lies in their span; checked to 1e-14); trig_pair = products of at most two inputs (112); fx_rff200 = 200 random
Fourier features of a unit-bandwidth Gaussian kernel; mlp16 = 16 tanh hidden units.

{md(fam['I1'][T3], 4)}
{md(fam['I1x'][T3], 4)}
### S19.5 Architecture: width, depth and entanglement topology (families F2 and I2)

{md(F2[F2.part.isin(['depth', 'width'])][['part'] + T3], 4)}
{md(fam['I2'][T3], 4)}
Head summary (main fold map): mean held-out log-likelihood per leaf, modal selected penalty, number of the 25 fits at the top
of the grid, effective parameters, median seconds per task, device:

{md(HSI, 4)}
Stage H full-protocol selection:

{md(SELH, 3)}
### S19.6 Noise and finite measurement

Training under local depolarizing noise (p1, p2) = (0.001, 0.01) "lo" and (0.005, 0.05) "hi", penalty fixed at the stored q1
value of the fold, best of three seeds (family F2, noise):

{md(F2[F2.part == 'noise'][T3], 4)}
Evaluation of the exactly trained q1 under noise and finite shots (descriptive; Δ = mean held-out log-likelihood per leaf
minus exact readout; 95% plot-bootstrap CI; draw_sd = SD over 10 shot draws):

{md(SW, 5)}
Stage H shots (S = 100, 1,000, 10,000; 10 draws):

{md(SHH, 5)}
### S19.7 Penalty asymmetry (family F2, asym): linear head with its input scale fixed at 1

{md(F2[F2.part == 'asym'][T3], 4)}
### S19.8 Fourier analysis of the trained circuits

Interaction share = share of spectral variance in terms with two or more nonzero frequency components (uniform measure on the
angle torus); additive R² = R² of the trained circuit contribution on held-out inputs regressed on per-input harmonics plus a
constant. Stage H (25 folds × 2 modes per circuit; refits reproduce the stored fits):

{md(FH, 4)}
Stage I widths and depths (medians over 25 folds):

{md(FIs, 4)}
### S19.9 Optimisation: seed stability, circuit-parameter diagnostics and gradient variance

Ten seeds per fit (q1, trig, lin at the stored Stage B penalty; trig_full at its selected penalty). best10_minus_best3 = change
in held-out log-likelihood when the lowest training objective of 10 seeds is kept instead of 3:

{md(SST, 5)}
q1: median distance travelled by the circuit angles during training and gradient norms of the training objective (θ only, and
all parameters at initialisation):

{md(DG, 5)}
Variance of ∂(training objective)/∂θ over 200 random initialisations θ ~ U(−π, π), fold r0f0, additive mode, λ = 10:

{md(GV[['config', 'n', 'L', 'var_mean', 'var_first_RY', 'sec']], 8)}
### S19.10 Alternative fold map (family I6)

A second 5 × 5 plot-grouped fold map (permutation seeds SEED + 100 + r), full protocol. It is not an independent cohort.

{md(fam['I6'][T3], 4)}
### S19.11 Classical-simulation cost

Forward plus backward pass for 1,600 inputs (median wall time, peak memory), state vector (sv) and density matrix (dm), one CPU
thread and GPU (float64). These are costs of simulating the circuits on classical hardware, not quantum-hardware run times.

{md(SC, 4) if len(SC) else '(not run)'}
Analytic resources per circuit (gates, CNOTs, depth bound; circuit executions per prediction for shot precision ε, S = 1/ε²):

{md(CR, 0) if len(CR) else '(not run)'}
### S19.12 Deviations (Stages H and I)

| ID | Deviation |
|---|---|
| H-D1 | Exact reproduction of Stage B (|Δ| < 1e-9) failed on the analysis machine; replaced by the report in S19.1; L1/L3 of F1 use the stored Stage B per-leaf values. |
| H-D2 | The Stage H runner was edited while the Stage H full run was in progress (an optional extended or reduced penalty grid for Stage I heads, two extra diagnostic fields). The code path of every Stage H head is unchanged. |
| H-D3 | GPU execution (float64) for density-matrix fits and q_n8. GPU and CPU agree to 2e-7 (q1) and 6.5e-8 (noisy q1), the order of CPU-to-CPU platform differences. On the GPU, single-qubit gates are applied in an elementwise form (agreement 1e-15). Each task records its device. |
| I-A1 | trig_full / trig_pair selected λ at the top of the Stage B grid in the first smoke task; extended-grid sensitivity heads (Stage B grid plus 1,000, 3,000, 10,000) added; primary analysis unchanged. |
| I-A2 | New Stage I circuits use a fused simulator (agreement 4.3e-14, values and gradients); q_n8 selects λ from {{10, 30, 100}} (compute budget). |

## S20. Tables and figures moved from the main text

**Covariate contrasts of Experiment I** (Table 5 of the earlier version). Grouped cross-validation, 460 leaves, 81 plots;
difference in held-out log-likelihood per leaf; plot-cluster bootstrap with 20,000 resamples; Holm over the 13 contrasts.

{md(T5, 3)}
**Fig. S1. One leaf before its first counted lesion object** (Fig. 1 of the earlier version). (a) Aligned images and segmentation
masks; the circle marks the largest lesion-class patch in the last image before the event. (b) Size of the largest connected
lesion-class patch in each image. The dashed line shows the size filter, and the shaded band is the interval that contains the
event. (c) Close-ups of the circled patch. For 31 May, the later of two images is shown. The 1 June image, in which the object
was counted, was not part of the downloaded data. Images from J. Anderegg, ETH Zurich (2025), doi:10.3929/ethz-b-000739194,
CC BY 4.0.

![Fig. S1. One leaf before its first counted lesion object.](ieee_latex/figures/fig_leaf_sequence.pdf){{width=95%}}

**Forward forecasting** (Table 8 of the earlier version): see S5a, which holds every value of that table.

**Reliability plots.**

Reliability of the predicted 3-day risk in 10 equal-count bins: (a) within a season; (b) trained on 2023 and tested on 2024;
(c) trained on 2024 and tested on 2023. The dashed line marks perfect calibration. (Fig. 4 of the earlier version; moved to the
supplement to make room for Experiment V. Transfer numbers are in the table "Transfer Between Seasons" of the article.)

![Reliability of the predicted 3-day risk.](ieee_latex/figures/fig_reliability_3day.pdf){{width=95%}}
"""
s = SUP.read_text(encoding="utf-8")
if "\n## S19." in s: s = s[: s.index("\n## S19.")]
SUP.write_text(s.rstrip("\n") + "\n" + txt, encoding="utf-8"); print("S19 written", len(txt.splitlines()), "lines")
