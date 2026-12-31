"""Integrated per-architecture table (Stages B-J, POST HOC): architecture -> expressivity -> trainability -> generalisation ->
utility -> cost. Every entry is read from saved outputs; the LaTeX rows are generated, not typed.

Columns: available integer frequencies (theory), functional dimension (Stage J; '>= x' if a lower bound), gradient variance at
random initialisation (Stage J v2, same n and L; Stage I value for n, L outside the v2 grid), median distance travelled by theta,
median train - held-out gap (Stage J refits), held-out Delta vs the matched trigonometric head in additive mode (Stages H-J
contrasts), CNOTs native / heavy-hex and heavy-hex depth (qiskit, Stage J), CPU ms per forward + backward on 1,600 inputs
(Stage I benchmark, where measured).
Outputs: runs/recovery_v2/stageJ/analysis/architecture_table.csv and architecture_table_rows.tex.
"""
from pathlib import Path
import glob
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; RV = ROOT / "runs/recovery_v2"; OUT = RV / "stageJ/analysis"; OUT.mkdir(parents=True, exist_ok=True)

ARCH = [("q4_none", "No entanglement", 4, 2), ("q2_L1", "Single layer", 4, 1), ("q3_noreup", "No re-uploading", 4, 2), ("q4_chain", "Chain", 4, 2),
        ("q1", "Baseline (ring)", 4, 2), ("q_all", "All pairs", 4, 2), ("q_zz", "ZZ readout", 4, 2), ("q_L3", "Three layers", 4, 3),
        ("q1_L4", "Four layers", 4, 4), ("q_L6", "Six layers", 4, 6), ("q_n2", "Two qubits", 2, 2), ("q1_n6", "Six qubits", 6, 2),
        ("q_n8", "Eight qubits", 8, 2), ("q_tf", "Trainable frequencies", 4, 2)]
FD = pd.read_csv(RV / "stageJ/expressivity/functional_dimension.csv").set_index("config")
GV = pd.read_csv(RV / "stageJ/expressivity/gradient_variance_v2.csv") if (RV / "stageJ/expressivity/gradient_variance_v2.csv").exists() else pd.DataFrame()
TR = pd.read_csv(RV / "stageJ/transpile/transpile_resources.csv")
FITS = pd.concat([pd.read_csv(f) for f in glob.glob(str(RV / "stageJ/approx/fits_*.csv"))]) if glob.glob(str(RV / "stageJ/approx/fits_*.csv")) else pd.DataFrame()
SC = pd.read_csv(RV / "stageI/resources/sim_cost_cpu_cuda.csv")
# Delta vs matched trig head, additive mode, from the stored contrast families
D = {}
F1 = pd.read_csv(RV / "stageH/analysis/F1_experiment4_three_test.csv"); F1 = F1[(F1.mode_A == "add") & (F1.B == "trig")]
D.update({r.A: (r.delta, r.classification) for r in F1.itertuples()})
F2 = pd.read_csv(RV / "stageH/analysis/F2_robustness_three_test.csv")
for a, b in (("q1_L4", "trig"), ("q1_n6", "trig6")):
    r = F2[(F2.A == a) & (F2.B == b) & (F2.mode_A == "add")].iloc[0]; D[a] = (r.delta, r.classification)
I2 = pd.read_csv(RV / "stageI/analysis/I2_three_test.csv")
for a, b in (("q_L3", "trig"), ("q_L6", "trig"), ("q_all", "trig"), ("q_n2", "trig2"), ("q_n8", "trig8")):
    r = I2[(I2.A == a) & (I2.B == b) & (I2["mode"] == "add")].iloc[0]; D[a] = (r.delta, r.classification)
if (RV / "stageJ/analysis/J3_real_three_test.csv").exists():
    J3 = pd.read_csv(RV / "stageJ/analysis/J3_real_three_test.csv"); r = J3[(J3.A == "q_tf") & (J3.B == "trig") & (J3["mode"] == "add")].iloc[0]; D["q_tf"] = (r.delta, r.classification)
rows = []
for c, name, n, L in ARCH:
    f = FD.loc[c]; fd = f"{'>= ' if bool(f.get('lower_bound', f.get('saturated', False))) else ''}{int(f.func_dim)}"
    RING = {"q1", "q2_L1", "q1_L4", "q_L6", "q_n2", "q1_n6", "q_n8", "q_tf"}          # the gradient study covers ring re-uploading circuits only
    gv = GV[(GV.n == n) & (GV.L == L) & (GV.tf == (c == "q_tf"))].var_mean if (len(GV) and c in RING) else []
    fits = FITS[(FITS.config == c) & (FITS["mode"] == "add")] if len(FITS) else pd.DataFrame()
    t = TR[TR.circuit == c].set_index("coupling")
    sc = SC[(SC.kind == "sv") & (SC.n == n) & (SC.L == L) & (SC.device == "cpu")] if c in RING - {"q_tf"} else SC.iloc[0:0]
    d, cl = D.get(c, (np.nan, ""))
    rows.append(dict(circuit=c, name=name, n=n, L=L, theory_freqs=int(f.theory_freqs), func_dim=fd, grad_var=float(gv.iloc[0]) if len(gv) else np.nan,
                     theta_disp=float(fits.theta_disp.median()) if len(fits) else np.nan, gap=float(fits.gap.median()) if len(fits) else np.nan,
                     jac_rank=float(fits.jac_rank.median()) if len(fits) else np.nan, delta_vs_trig=d, classification=cl,
                     cx_native=int(t.loc["all_to_all", "tr_n_2q"]), cx_heavyhex=int(t.loc["heavy_hex", "tr_n_2q"]), depth_heavyhex=int(t.loc["heavy_hex", "tr_depth"]),
                     cpu_ms=float(sc.sec_median.iloc[0] * 1000) if len(sc) else np.nan))
T = pd.DataFrame(rows); T.to_csv(OUT / "architecture_table.csv", index=False)


def f3(v, nd=3):
    return "---" if pd.isna(v) else (f"$-${abs(v):.{nd}f}" if v < 0 else f"$+${v:.{nd}f}" if nd == 3 else f"{v:.{nd}f}")


tex = []
for r in T.itertuples():
    gv = "---" if pd.isna(r.grad_var) else f"{r.grad_var:.2g}"
    fdv = r.func_dim.replace(">= ", ""); fds = ("$\\geq$" if r.func_dim.startswith(">=") else "") + f"{int(fdv):,}"
    tex.append(f"{r.name} & {r.theory_freqs:,} & {fds} & {gv} & {'---' if pd.isna(r.gap) else f'{r.gap:.2f}'} & "
               f"{f3(r.delta_vs_trig)} & {r.cx_native} / {r.cx_heavyhex} & {'---' if pd.isna(r.cpu_ms) else f'{r.cpu_ms:.1f}'}\\\\")
(OUT / "architecture_table_rows.tex").write_text("\n".join(tex) + "\n"); print(T.to_string()); print("\n".join(tex))
# descriptive rank correlations across architectures (no inference)
from scipy.stats import spearmanr
num = T.assign(fdn=T.func_dim.str.replace(">= ", "").astype(float))
for x in ("fdn", "grad_var", "gap", "theta_disp"):
    ok = num[[x, "delta_vs_trig"]].dropna()
    if len(ok) >= 5: print("spearman", x, "vs delta_vs_trig:", round(spearmanr(ok[x], ok.delta_vs_trig).correlation, 3), "n =", len(ok))
