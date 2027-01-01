"""Writes supplement section S22 (Stage K, POST HOC) from runs/recovery_v2/stageK/analysis and .../hardware outputs.
Usage: python make_supplementary_stageK.py > S22.md (inserted into paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md above the S22 marker)."""
from pathlib import Path
import json, glob
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]; A = ROOT / "runs/recovery_v2/stageK/analysis"; HW = ROOT / "runs/recovery_v2/stageK/hardware"
NAMES = {"lin": "linear", "trig": "trigonometric", "trig_full": "full Fourier", "fx_gk": "Gaussian kernel", "q1": "baseline circuit",
         "fx_qk": "quantum kernel"}
f = lambda x, d=3: f"{x:+.{d}f}" if pd.notna(x) else "—"
p = lambda x: "< 0.001" if x < 0.001 else f"{x:.3f}"
out = ["## S22. Stage K: additions prompted by external review (**post hoc**)", "",
       "Rules and hypotheses: `docs/recovery_v2/44_STAGE_K_PLAN.md`, written before any Stage K result. Code: "
       "`scripts/recovery_v2/run_stageK_semisynth.py`, `run_stageK_qkernel.py`, `run_stageK_hardware.py`, `run_stageK_analysis.py`.", ""]
# ---------------------------------------------------------------- K1
if (A / "K1_pooled.csv").exists():
    reg = pd.read_csv(A / "K1_regret.csv"); P = pd.read_csv(A / "K1_pooled.csv"); D = pd.read_csv(A / "K1_detection.csv")
    W = pd.read_csv(A / "K1_within_replicate_three_test.csv"); R = pd.read_csv(A / "K1_fits.csv")
    out += ["### S22.1 Semi-synthetic positive control on the real design (K1)", "",
            "The 460 real leaves, their plots, imaging dates, interval rows, time-varying color features and the real 5 × 5 plot-grouped "
            "fold map are kept; only the outcome is simulated, from a known risk of the first four color principal components (signal SD "
            "0.75; expected censored fraction 0.30). *Teacher*: a random baseline circuit (the Stage J teacher), inside the circuit's "
            "function class. *Linear*: a linear risk, the negative check. 10 replicates per mechanism (outcome draws only); replacement "
            f"mode, no design covariates, fold-fitted PCA; penalty grid 1–3,000 by inner plot-grouped 5-fold CV. {len(R):,} tasks; "
            f"mean censored fraction {R[R.mech == 'teacher'].cens_frac_all.mean():.3f} (teacher) and {R[R.mech == 'linear'].cens_frac_all.mean():.3f} (linear); penalty at the top of the grid in "
            f"{int(R.lam_at_top.sum())} of {len(R):,} fits.", "",
            "**Table S22.1.** Regret against the true model (nats per leaf; mean and 95% t-interval over the 10 replicates).", "",
            "| Mechanism | Head | Regret | 95% CI |", "|---|---|---|---|"]
    for _, r in reg.sort_values(["mech", "mean"]).iterrows():
        out.append(f"| {r.mech} | {NAMES.get(r['head'], r['head'])} | {r['mean']:.3f} | {r['mean'] - r.ci_half:.3f}, {r['mean'] + r.ci_half:.3f} |")
    out += ["", "**Table S22.2.** Pooled contrasts (A − B, held-out log-likelihood per leaf; paired t over the 10 replicates; Holm over "
            "the five contrasts).", "", "| Mechanism | A | B | Delta | 95% CI | Holm p | Result |", "|---|---|---|---|---|---|---|"]
    for _, r in P.iterrows():
        out.append(f"| {r.mech} | {NAMES[r.A]} | {NAMES[r.B]} | {f(r.delta)} | {r.ci_lo:.3f}, {r.ci_hi:.3f} | {p(r.p_holm)} | {r.result} |")
    out += ["", "**Table S22.3.** Within each replicate, the manuscript's three-test rule (plot bootstrap, plot × date bootstrap, "
            "corrected resampled t over the 25 folds; B = 20,000; Holm over that replicate's contrasts): number of replicates (of 10) in "
            "which each test rejected, and in which A's or B's advantage was statistically supported.", "",
            "| Mechanism | A | B | Mean Delta | Plot bootstrap rejects | Plot × date rejects | Corrected t rejects | A supported | B supported |",
            "|---|---|---|---|---|---|---|---|---|"]
    W["supported_B"] = (W.classification == "statistically supported") & (W.delta < 0); SB = W.groupby(["mech", "A", "B"]).supported_B.sum()
    for _, r in D.iterrows():
        out.append(f"| {r.mech} | {NAMES[r.A]} | {NAMES[r.B]} | {f(r.mean_delta)} | {r.L1_reject} | {r.L2_reject} | {r.L3_reject} | {r.supported_A} | {int(SB.loc[(r.mech, r.A, r.B)])} |")
    out += ["", "Pre-stated hypotheses (doc 44): K1-H1 (the circuit beats the full Fourier head on teacher outcomes) **not supported**; "
            "K1-H2 (the three-test rule supports that advantage in some draws) **not supported**, 0 of 10; K1-H3 (no draw supports the "
            "circuit over the linear head on linear outcomes) **holds**. Descriptive check: separable trigonometric terms explain 60% of the "
            "teacher's variance on the real inputs and 56% on standard Gaussian inputs (least squares of the teacher on the 16 per-input "
            "harmonics, 2,023 origins), so the teacher is no easier to approximate on the real inputs; the gap to Experiment VI (Section "
            "S21) reflects the information in the real design, with few intervals per leaf and held-out folds of about 92 leaves. The "
            "linear head selected the top penalty in 72 of 250 teacher fits and 52 of 250 linear fits.", ""]
# ---------------------------------------------------------------- K2
if (A / "K2_three_test.csv").exists():
    K2 = pd.read_csv(A / "K2_three_test.csv"); lv = pd.read_csv(A / "K2_head_levels.csv")
    out += ["### S22.2 Quantum-kernel baseline on the real benchmark (K2)", "",
            "*Quantum kernel*: the fidelity kernel |⟨ψ(z)|ψ(z′)⟩|² of the fixed two-repetition IQP state of Experiment IV on angles "
            "π tanh(z), represented by Nyström features on 300 fixed landmarks drawn once from N(0, I₄). A 4-qubit fidelity kernel has rank "
            "at most 256, so the 256 retained features reproduce it exactly (maximum error 4 × 10⁻¹⁵). *Gaussian kernel*: the same "
            "construction on the same landmarks (bandwidth = median landmark distance; 255 features). Protocol: the Stage H/J full protocol "
            "(Stage B penalty grid, nested plot-grouped selection, three outer seeds, 5 × 5 grouped CV, both modes). Selected penalty: median "
            "10, never at the grid boundary.", "",
            "**Table S22.4.** Quantum kernel against the other heads under the three-test rule (Holm within the family of 10).", "",
            "| Mode | B | Delta (A − B) | 95% CI | 90% bound | Holm p plot | Holm p plot × date | Holm p corrected t | Result |",
            "|---|---|---|---|---|---|---|---|---|"]
    for _, r in K2.iterrows():
        out.append(f"| {r['mode']} | {NAMES[r.B]} | {f(r.delta)} | {r.ci_lo:.3f}, {r.ci_hi:.3f} | {r.equiv_bound:.3f} | {p(r.L1_p_holm)} | "
                   f"{p(r.L2_p_holm)} | {p(r.L3_p_holm)} | {r.classification} |")
    out += ["", "Held-out log-likelihood per leaf: " + "; ".join(f"{NAMES.get(r['head'], r['head'])} ({r['mode']}) {r.ll_per_leaf:.4f}"
                                                              for _, r in lv.sort_values(["mode", "ll_per_leaf"], ascending=[True, False]).iterrows()) + ".", ""]
# ---------------------------------------------------------------- K3
rows = [json.load(open(x)) for x in sorted(glob.glob(str(HW / "*__r*.json")))]
if rows:
    H = pd.DataFrame(rows)
    out += ["### S22.3 Sampling the compiled circuit (K3)", "",
            "The baseline circuit (additive mode) was refitted on each fold of the first repeat at its stored penalty and seed (reproducing the "
            "stored held-out log-likelihood to within 4 × 10⁻⁷), rebuilt in Qiskit (equal to the PyTorch simulator to within 10⁻¹⁵ on every "
            "held-out input), and sampled with 512 shots per input in one measurement setting; the estimated ⟨Z_q⟩ replaced the exact "
            "expectations in the trained survival model.", "",
            "| Backend | Fold | Intervals | Leaves | Exact ll/leaf | Sampled ll/leaf | Delta | mean abs error of ⟨Z⟩ | slope of ⟨Z⟩ |",
            "|---|---|---|---|---|---|---|---|---|"]
    for _, r in H.iterrows():
        out.append(f"| {r.backend} | {r.fold} | {r.n_intervals} | {r.n_leaves} | {r.ll_exact_per_leaf:.4f} | {r.ll_sampled_per_leaf:.4f} | "
                   f"{f(r.delta_per_leaf, 4)} | {r.z_mae:.4f} | {r.z_shrink:.3f} |")
    for b, g in H.groupby("backend"):
        d = (g.ll_sampled_per_leaf * g.n_leaves).sum() / g.n_leaves.sum() - (g.ll_exact_per_leaf * g.n_leaves).sum() / g.n_leaves.sum()
        out.append(f"\nPooled over the {int(g.n_leaves.sum())} leaves, backend {b}: sampled minus exact {d:+.4f} nats per leaf.")
    if set(H.backend) == {"local"}:
        out += ["", "*Backend `local` is Qiskit's exact-state sampler (finite shots only, no device noise): the dry run of the device job. "
                "No quantum-hardware result is reported here.*"]
    out += [""]
print("\n".join(out))
