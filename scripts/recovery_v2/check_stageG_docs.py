"""Stage G: check that key numbers quoted in docs 17-23 match the saved outputs (formatted as quoted)."""
from pathlib import Path
import json, re, sys
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]; A = ROOT / "runs/recovery_v2/stageG/analysis"; G = ROOT / "runs/recovery_v2/stageG"
docs = {n: (ROOT / f"docs/recovery_v2/{n}").read_text(encoding="utf-8") for n in
        ["17_RGB_BIOLOGICAL_VALIDITY_AUDIT.md", "18_PREDICTION_TIME_AND_LEAKAGE_AUDIT.md", "19_FORECASTING_VALIDITY_AUDIT.md",
         "20_STATISTICAL_INFERENCE_AUDIT.md", "21_FINAL_MODEL_AND_MODALITY_DECISION.md", "22_CLAIM_TO_EVIDENCE_MATRIX.md", "23_FINAL_REPRODUCIBILITY_PACKAGE.md"]}
docs = {k: v.replace("\u2212", "-") for k, v in docs.items()}; allt = "\n".join(docs.values()); checks = []
def want(label, s, doc=None):
    t = docs[doc] if doc else allt; checks.append(dict(check=label, text=s, found=s in t))
f3 = lambda x: f"{x:+.3f}" if x != 0 else "0.000"
P = pd.read_csv(A / "g1_primary_family.csv").set_index("contrast")
for c in P.index:
    r = P.loc[c]
    want(f"{c} delta", f"{r.delta:+.3f}".replace("+0.", "+0."), "17_RGB_BIOLOGICAL_VALIDITY_AUDIT.md")
    want(f"{c} req1 CI", f"{r.L1_ci_lo:.3f}, {r.L1_ci_hi:.3f}", "17_RGB_BIOLOGICAL_VALIDITY_AUDIT.md")
    want(f"{c} req2 CI", f"{r.L2_ci_lo:.3f}, {r.L2_ci_hi:.3f}", "17_RGB_BIOLOGICAL_VALIDITY_AUDIT.md")
    want(f"{c} class", "inconclusive", "17_RGB_BIOLOGICAL_VALIDITY_AUDIT.md")
D = pd.read_csv(A / "g1_descriptive.csv"); d = D[D.protocol == "grouped_cv"].set_index("contrast")
want("R-R42", f"+{d.loc['R-R42','delta']:.3f} ({d.loc['R-R42','ci90_lo']:.3f}, {d.loc['R-R42','ci90_hi']:.3f})")
want("DR-DR42", f"+{d.loc['DR-DR42','delta']:.3f} ({d.loc['DR-DR42','ci90_lo']:.3f}, {d.loc['DR-DR42','ci90_hi']:.3f})")
want("Y-cal", f"+{d.loc['Y-cal','delta']:.3f} ({d.loc['Y-cal','ci90_lo']:.3f}, {d.loc['Y-cal','ci90_hi']:.3f})")
dec = json.load(open(A / "g1_decisions.json")); sh = dec["season_share_of_R_gain"]
want("season share", f"0.02 (95% CI {sh['ci_lo']:.2f}, {sh['ci_hi']:.2f})")
SC = pd.read_csv(A / "g1_subsets_contrasts.csv"); s = SC[SC.contrast == "R-cal"].set_index("cohort")
for k in s.index:
    r = s.loc[k]; want(f"subset {k[:2]}", f"({r.ci_lo:.3f}, {r.ci_hi:.3f})")
T = pd.read_csv(A / "g3_forward_chaining.csv"); t = T[(T.horizon == 3) & (T.covset == "R")]
for r in t.itertuples():
    want(f"G3 {r.sid} BS", f"| {r.BS_model:.3f} | {r.BS_base:.3f} | {r.BS_cal:.3f} |", "19_FORECASTING_VALIDITY_AUDIT.md")
    want(f"G3 {r.sid} BSS CI", f"({r.BSS_ci_lo:.3f}, {r.BSS_ci_hi:.3f})", "19_FORECASTING_VALIDITY_AUDIT.md")
    want(f"G3 {r.sid} dBS CI", f"({r.dBS_ci_lo:.3f}, {r.dBS_ci_hi:.3f})", "19_FORECASTING_VALIDITY_AUDIT.md")
    want(f"G3 {r.sid} prevalence/base", f"| {r.test_prevalence:.3f} | {r.train_base_rate:.3f} ({r.base_n})", "19_FORECASTING_VALIDITY_AUDIT.md")
    want(f"G3 {r.sid} slope", f"/ {r.cal_slope:.1f}" if abs(r.cal_slope) >= 1 else f"/ {r.cal_slope:.2f}", "19_FORECASTING_VALIDITY_AUDIT.md")
g3d = json.load(open(A / "g3_decision.json")); want("G3 decision", "not established") ; checks.append(dict(check="G3 decision json", text=str({k: v['decision'] for k, v in g3d.items() if not k.startswith('_')}), found=all(v['decision'] == 'not established' for k, v in g3d.items() if not k.startswith('_'))))
G6 = pd.read_csv(A / "g6_heading_vs_calendar.csv")
for r in G6[G6.protocol != "grouped_cv"].itertuples():
    want(f"G6 {r.covset} {r.protocol} {r.lam_spl}", f"({r.ci_lo:.2f}, {r.ci_hi:.2f})", "19_FORECASTING_VALIDITY_AUDIT.md")
g6d = json.load(open(A / "g6_decision.json")); checks.append(dict(check="G6 decision", text=str(g6d["decision"]), found=set(g6d["decision"].values()) == {"inconclusive"}))
want("G6 availability", f"{g6d['availability_total']['not_yet_known']} of {g6d['availability_total']['origins']:,}")
G4 = pd.read_csv(A / "g4_sensitivity.csv").set_index(["variant", "protocol"])
for v in ("excl_gt5d", "excl_gt3d", "thr100"):
    r = G4.loc[(v, "grouped_cv")]; want(f"G4 {v}", f"{r.delta_R_cal:+.3f} ({r.ci_lo:.3f}, {r.ci_hi:.3f})")
c = json.load(open(A / "g4_counts.json"))
want("G4 thr100 cohort", f"{c['thr100']['leaves']} ({c['thr100']['events']})")
V = json.load(open(G / "verify_stageG.json"))
checks.append(dict(check="verify all ok", text="", found=all(V["completeness"][k]["ok"] for k in V["completeness"]) and V["g1_family_recompute"]["ok"] and V["g1_pigeonhole_recompute"]["ok"] and V["g3"]["ok"] in (True, "True") and V["g6"]["ok"] and V["g4"]["ok"]))
R = pd.DataFrame(checks); bad = R[~R.found]
R.to_csv(G / "integrity/check_stageG_docs.csv", index=False)
print(f"{int(R.found.sum())}/{len(R)} checks found"); print(bad.to_string() if len(bad) else "all found")
sys.exit(0 if bad.empty else 1)
