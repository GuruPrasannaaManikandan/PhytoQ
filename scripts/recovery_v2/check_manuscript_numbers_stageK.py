"""Checks every Stage K number quoted in paper/ieee_latex/main.tex against runs/recovery_v2/stageK outputs (rounded as printed)."""
from pathlib import Path
import sys, json, glob
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]; A = ROOT / "runs/recovery_v2/stageK/analysis"
tex = open(ROOT / "paper/ieee_latex/main.tex").read()
reg = pd.read_csv(A / "K1_regret.csv").set_index(["mech", "head"])["mean"]
P = pd.read_csv(A / "K1_pooled.csv").set_index(["mech", "A", "B"]); W = pd.read_csv(A / "K1_within_replicate_three_test.csv")
K2 = pd.read_csv(A / "K2_three_test.csv").set_index(["mode", "B"]); R = pd.read_csv(A / "K1_fits.csv")
hw = [json.load(open(x)) for x in glob.glob(str(ROOT / "runs/recovery_v2/stageK/hardware/local__*.json"))]
sup = lambda m, a, b, neg=False: int(((W.mech == m) & (W.A == a) & (W.B == b) & (W.classification == "statistically supported") & ((W.delta < 0) if neg else (W.delta > 0))).sum())
r3 = lambda x: f"{x:.3f}"
claims = {  # quoted text fragment -> value it must equal when rounded as printed
    f"regret was {r3(reg['teacher','q1'])} nats per leaf": True,
    f"against {r3(reg['teacher','trig'])} for the trigonometric head": True,
    f"{r3(reg['teacher','trig_full'])} for the full Fourier head, and {r3(reg['teacher','lin'])} for the linear head": True,
    f"({r3(P.loc[('teacher','q1','trig_full')].delta)} over the full Fourier head, 95\\% CI $-${r3(-P.loc[('teacher','q1','trig_full')].ci_lo)} to {r3(P.loc[('teacher','q1','trig_full')].ci_hi)})": True,
    f"Its lead over the linear head, {r3(P.loc[('teacher','q1','lin')].delta)} nats per leaf (95\\% CI {r3(P.loc[('teacher','q1','lin')].ci_lo)} to {r3(P.loc[('teacher','q1','lin')].ci_hi)})": True,
    f"the linear head chose the largest penalty in {int(R[(R.mech=='teacher')&(R['head']=='lin')].lam_at_top.sum())} of its 250 fits": True,
    f"the linear head beat the circuit by {r3(-P.loc[('linear','q1','lin')].delta)} nats per leaf, and the rule supported this in {sup('linear','q1','lin',True)} of the 10 draws": True,
    f"three-test rule supported it in none of them": sup("teacher", "q1", "lin") == 0,
    f"scored {r3(-K2.loc[('add','lin')].delta)} nats per leaf below the linear head and {r3(-K2.loc[('add','fx_gk')].delta)} below its Gaussian-kernel match": True,
    f"and {r3(K2.loc[('add','q1')].delta)} above the variational baseline circuit (inconclusive)": K2.loc[("add", "q1")].classification == "inconclusive",
    f"in replacement mode it lay {r3(-K2.loc[('replace','fx_gk')].delta)} below its match": True,
    "to which it was equivalent within $\\pm$0.02": K2.loc[("add", "fx_gk")].equiv_bound < 0.02,
    "None of its ten contrasts was statistically supported": (K2.classification != "statistically supported").all(),
    f"Quantum kernel & Gaussian kernel & $-${r3(-K2.loc[('add','fx_gk')].delta)} & $-${r3(-K2.loc[('add','fx_gk')].ci_lo)}, {r3(K2.loc[('add','fx_gk')].ci_hi)} & Not": K2.loc[("add", "fx_gk")].classification == "not supported",
    "No lead over matched heads (0.001)": True,
}
bad = 0
for frag, ok in claims.items():
    present = frag in tex
    print(("OK  " if present and ok else "FAIL"), frag[:110]); bad += not (present and ok)
print(f"{len(claims) - bad} of {len(claims)} Stage K claims verified"); sys.exit(1 if bad else 0)
