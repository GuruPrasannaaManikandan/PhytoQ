"""Append Section S21 (Stage J, post hoc; docs 39-40) to paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md, after S19-S20.

Run after make_supplementary_g10.py and make_supplementary_stageHI.py. Every table is rendered from runs/recovery_v2/stageJ/;
no number is typed by hand. Idempotent: an existing S21 is replaced.
"""
from pathlib import Path
import json, glob
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]; RV = ROOT / "runs/recovery_v2"; J = RV / "stageJ"
SUP = ROOT / "paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md"


def md(df, nd=3):
    df = df.copy()
    for c in df.columns:
        if pd.api.types.is_float_dtype(df[c]): df[c] = df[c].map(lambda v: "" if pd.isna(v) else f"{v:.{nd}f}")
    h = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns) + "\n"
    return h + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in df.values) + "\n"


def rd(p):
    p = Path(p); return pd.read_csv(p) if p.exists() else pd.DataFrame()


A = J / "analysis"
summ = rd(A / "synthetic_summary.csv"); J1 = rd(A / "J1_synthetic_contrasts.csv"); J5 = rd(A / "J5_shift_contrasts.csv")
SHs = rd(A / "synthetic_shifts_summary.csv"); J2 = rd(A / "J2_real_three_test.csv"); J3 = rd(A / "J3_real_three_test.csv"); J4 = rd(A / "J4_real_three_test.csv")
lev = rd(A / "real_head_levels.csv"); hyp = json.load(open(A / "J1_hypotheses.json")) if (A / "J1_hypotheses.json").exists() else {}
MC = rd(J / "mc/mc_operating_characteristics.csv"); VC = json.load(open(J / "mc/variance_components.json")); MDE = json.load(open(J / "mc/mc_mde.json"))
A1 = rd(J / "audit/A1_experiment2_B20000.csv"); A2 = rd(J / "audit/A2_twoway_equivalence.csv")
FD = rd(J / "expressivity/functional_dimension.csv"); FD0 = rd(J / "expressivity/functional_dimension_pilot400.csv"); GV = rd(J / "expressivity/gradient_variance_v2.csv")
FITS = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(str(J / "approx/fits_*.csv")))]) if glob.glob(str(J / "approx/fits_*.csv")) else pd.DataFrame()
QF = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(str(J / "approx/q1_function_*.csv")))]) if glob.glob(str(J / "approx/q1_function_*.csv")) else pd.DataFrame()
TR = rd(J / "transpile/transpile_resources.csv"); TRm = json.load(open(J / "transpile/transpile_meta.json")) if (J / "transpile/transpile_meta.json").exists() else {}

piv = summ.pivot_table(index="cell", columns="head", values="regret_mean") if len(summ) else pd.DataFrame()
fsum = FITS.groupby(["config", "mode"]).agg(gap=("gap", "median"), lbfgs_iter=("lbfgs_iter", "median"), jac_rank=("jac_rank", "median"),
                                             n_effective=("n_effective", "first"), theta_disp=("theta_disp", "median"), max_abs_diff=("abs_diff", "max")).reset_index() if len(FITS) else pd.DataFrame()
qsum = QF.drop(columns=["config", "fold"]).groupby("mode").median().T.reset_index().rename(columns={"index": "quantity"}) if len(QF) else pd.DataFrame()
T3 = ["A", "B", "mode", "delta", "ci_lo", "ci_hi", "equiv_bound", "L1_p_holm", "L2_p_holm", "L3_p_holm", "classification"]

txt = f"""
## S21. Stage J: positive controls, statistical operating characteristics, mechanism and resources (**post hoc**)

Plan and pre-registered rules: doc 39 (written before any Stage J code ran; addendum A1: replicates 6 -> 10 after a timing
pilot). Execution log, decisions and deviations: doc 40. Simulation only; no quantum hardware.

### S21.1 Synthetic survival generator
h(u | x) = h0(u) exp{{f(x)}}, H0(u) = ((u - 135)/20)^3 on calendar days 140-190; x ~ N(0, (1 - rho) I + rho 11'), p = 4;
delayed entry e ~ U(140, 165); event drawn given survival to e; daily inspections for at most 20 days; random or
covariate-dependent dropout calibrated to a target censoring fraction; f rescaled to SD = SNR. Mechanisms: linear, additive
nonlinear, sparse / dense pairwise, sparse / dense higher order, circuit teacher (a random baseline circuit). Base: N = 460,
SNR 0.75, 30% censoring, rho = 0; one factor varied at a time (N 150 / 1,000; SNR 0.3 / 1.5; censoring 5% / 60%;
covariate-dependent censoring; rho = 0.6) for linear, sparse pairwise and teacher. 10 replicates, 2,000 test leaves.
Uniform tuning for every head: lambda in {{1, 3, ..., 3000}} by inner 3-fold CV, 3 outer seeds; trees by the same CV over their
grids. Reported: regret = oracle minus model held-out log-likelihood per leaf (lower is better).

Mean regret by cell and head:

{md(piv.reset_index(), 4) if len(piv) else '(pending)'}
Per-cell detail (mean, 95% t half-width, C-index, oracle C-index, lambda at the grid top, generalisation gap):

{md(summ, 4) if len(summ) else '(pending)'}
### S21.2 Synthetic contrasts (family J1; paired over replicates; Holm over the family)

{md(J1[["cell", "A", "B", "n", "delta", "ci_lo", "ci_hi", "p", "p_holm", "result", "equivalent_0p03"]], 4) if len(J1) else '(pending)'}
Pre-registered hypotheses (doc 39): {json.dumps(hyp.get('hypotheses', {}), default=str)}

### S21.3 Synthetic shift tests (family J5)

{md(SHs, 4) if len(SHs) else '(pending)'}
{md(J5[["mech", "shift", "A", "B", "n", "delta", "ci_lo", "ci_hi", "p_holm", "result"]], 4) if len(J5) else '(pending)'}
### S21.4 Operating characteristics of the three-test rule (Monte Carlo on the real design)

Variance components (calibrated so that the simulated plot-bootstrap and two-way bootstrap standard errors equal those of the
real baseline-circuit minus linear-head contrast): {json.dumps({k: (round(v, 7) if isinstance(v, float) else v) for k, v in VC.items()})}.
400 data sets per condition, B = 1,000 per test; rejection rates at effect 0 are type I errors, otherwise power; coverage of
the 95% intervals:

{md(MC, 3) if len(MC) else '(pending)'}
Minimum detectable effect at 80% power (nats per leaf, grid 0.01-0.08): {json.dumps(MDE.get('mde_80', {}))}

### S21.5 Numerical audit
A1. Experiment II repeated with 20,000 resamples (planned: 2,000):

{md(A1, 4) if len(A1) else '(pending)'}
A2. Date-aware equivalence bounds for Experiment IV (two-way bootstrap of per-interval Delta, rescaled per leaf):

{md(A2, 4) if len(A2) else '(pending)'}
### S21.6 Further heads and baselines on the real data (three-test rule; families J2, J3, J4)

{md(pd.concat([J2, J3, J4])[T3], 4) if len(J2) else '(pending)'}
Mean held-out log-likelihood per leaf, by head and mode:

{md(lev, 4) if len(lev) else '(pending)'}
### S21.7 What the trained circuit computes (real data, 25 folds x 2 modes)
Correlation of the circuit contribution with each control on held-out inputs, distillation R^2 of the trained circuit by
classical Fourier features from n training inputs, and Fourier sparsity (coefficients for 90% / 99% of spectral variance);
medians by mode:

{md(qsum, 4) if len(qsum) else '(pending)'}
Per-architecture optimisation and generalisation (median over 50 refits; max_abs_diff = largest difference from the recorded
fit, must be < 1e-9):

{md(fsum, 4) if len(fsum) else '(pending)'}
### S21.8 Expressivity and gradients
Functional dimension (rank of sampled output functions; lower_bound = rank reached the sample size):

{md(FD, 3) if len(FD) else '(pending)'}
First pass with 400 sampled thetas (kept for provenance; sample-limited for L >= 3):

{md(FD0, 3) if len(FD0) else '(pending)'}
Gradient variance at random initialisation (theta ~ U(-pi, pi), 200 draws):

{md(GV, 6) if len(GV) else '(pending)'}
### S21.9 Compiled circuits (software only)
qiskit {TRm.get('qiskit', '')}, basis {TRm.get('basis', '')}, optimization level {TRm.get('optimization_level', '')}, seed {TRm.get('seed_transpiler', '')}; couplings:
{TRm.get('coupling', '')}. Shots S = {TRm.get('S', '')} ({TRm.get('shots_rule', '')}). Executions per training run assume parameter-shift
gradients and {TRm.get('n_inputs', '')} distinct training inputs; they are counts, not measured run times.

{md(TR, 0) if len(TR) else '(pending)'}
### S21.10 External data feasibility
* ETH Zurich leaf image sequences (Anderegg and McDonald 2026; ETH research collection): the data set used here; no second,
  independent release with the same tagged-leaf structure was found.
* SYMPATHIQUE and the lesion-growth studies (Plant Methods 2024; bioRxiv 2025): same research programme; no separate public
  image release was found.
* Karisto, Dora and Mikaberidze, Zenodo 4997704 (doi 10.5061/dryad.k0n0676, CC0): greenhouse, daily per-leaf lesion counts,
  no images or colour features. A first-lesion day could be derived, but the benchmark's heads take image components as input,
  so the data cannot validate the quantum-versus-classical comparison. Not used.
Conclusion: no compatible independent data set exists; the synthetic shift tests (S21.3) are controlled generalisation, not
external validation.

### S21.11 Reproduction
```
python scripts/recovery_v2/run_stageJ_synthetic.py --jobs 20            # J1/J5 synthetic matrix (+ --heads gbm,rf)
python scripts/recovery_v2/run_stageJ_real.py --jobs 8                  # trig_rp24, q_tf on the real folds (PHYTOQ_DEVICE=cuda)
python scripts/recovery_v2/run_stageJ_trees.py 20                       # gradient-boosting and random-forest baselines
python scripts/recovery_v2/run_stageJ_mc.py 4                           # Monte Carlo operating characteristics
python scripts/recovery_v2/run_stageJ_audit.py                          # numerical audit A1, A2
python scripts/recovery_v2/run_stageJ_approx.py 20                      # function-level approximability (GPU fits on cuda)
python scripts/recovery_v2/run_stageJ_expressivity.py funcdim 5 ; ... gradvar 6
.venv-qiskit/bin/python scripts/recovery_v2/run_stageJ_transpile.py      # compiled resources
python scripts/recovery_v2/run_stageJ_analysis.py ; python scripts/recovery_v2/make_stageJ_figures.py
```
"""
s = SUP.read_text(encoding="utf-8")
if "\n## S21." in s: s = s[: s.index("\n## S21.")]
SUP.write_text(s.rstrip("\n") + "\n" + txt, encoding="utf-8"); print("S21 written", len(txt.splitlines()), "lines")
