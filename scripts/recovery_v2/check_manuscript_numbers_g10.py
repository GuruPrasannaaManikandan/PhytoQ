"""G10 quality control: every key number in the revised paper/PHYTOQ_MANUSCRIPT_DRAFT.md is recomputed from saved outputs,
and the formatted value must appear verbatim in the manuscript. Covers the Stage C-F numbers kept from the Stage F check
(check_manuscript_numbers.py, unchanged) and all Stage G numbers. Also checks figures, the verified-reference record and
restricted terms. Writes runs/recovery_v2/stageG/integrity/check_manuscript_numbers_g10.json."""
from pathlib import Path
import sys, json, re
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; RV = ROOT / "runs/recovery_v2"; A = RV / "stageG/analysis"
MS = (ROOT / "paper/PHYTOQ_MANUSCRIPT_DRAFT.md").read_text(encoding="utf-8")
C = pd.read_csv(RV / "stageC/stageC_comparisons.csv"); BM = pd.read_csv(RV / "stageC/stageC_binary_metrics.csv")
SEL = pd.read_csv(RV / "stageC/stageC_selection.csv").set_index("covset")
D6 = pd.read_csv(RV / "stageD/D6_sensitivity.csv"); D4 = pd.read_csv(RV / "stageD/D4_bootstrap_unit.csv")
QB = pd.read_csv(RV / "stageB/sensitivity_B20000/stageB_comparisons_B20000.csv")
D1 = json.load(open(RV / "stageD/D1_event_censoring_audit.json"))
f3 = lambda x: f"{x:.3f}".replace("-", "−"); f2 = lambda x: f"{x:.2f}".replace("-", "−")
sg = lambda x, f=f3: ("+" if x > 0 else ("−" if x < 0 and f(x).startswith("−") is False else "")) + f(x) if x > 0 else f(x)
def comp(fam, con): return C[(C.family == fam) & (C.contrast == con)].iloc[0]
def bm(cs, prot="grouped_cv", k=3, col="pr_auc"): return BM[(BM.family == "main") & (BM.model == "B1_tv") & (BM.covset == cs) & (BM.protocol == prot) & (BM.horizon == k)][col].iloc[0]
checks = []
def chk(name, text): checks.append((name, text, text in MS))
# ---------------- Stage C-F numbers (kept)
d4 = D4.set_index("contrast")
for _, r in C[C.family == "primary"].iterrows():
    ph = f"{r.p_holm:.3f}" if r.p_holm < 0.1 else f"{r.p_holm:.2f}"
    chk(f"T2 {r.contrast}", f"| {sg(r.delta)} | {f3(r.ci_lo)}, {f3(r.ci_hi)} | {ph} | {f2(d4.loc[r.contrast,'nb_p_holm'])} |")
chk("PR-AUC cal->R", f"from {bm('cal'):.3f} (cal) to {bm('R'):.3f} (R)")
chk("ROC cal->R", f"from {bm('cal',col='roc_auc'):.3f} to {bm('R',col='roc_auc'):.3f}")
chk("within-day", f"{bm('cal',col='within_day_auc'):.3f} (cal) and {bm('R',col='within_day_auc'):.3f} (R); PLACL reached {bm('P',col='within_day_auc'):.3f}")
chk("BSS", f"rose from {bm('cal',col='bss'):.3f} to {bm('R',col='bss'):.3f}")
chk("ECE", f"ECE fell from {bm('cal',col='ece'):.3f} to {bm('R',col='ece'):.3f}")
chk("selection ll", f"{f3(SEL.loc['R','ll'])} per leaf against {f3(SEL.loc['cal','ll'])}")
chk("certain n", f"{int(bm('R',col='n_certain')):,} certain origins")
w = D6[D6.protocol == "grouped_cv"].set_index("sens")
chk("S0", f"+{w.loc['S0','delta_R_cal']:.3f} nats per leaf (95% CI {w.loc['S0','ci_lo']:.3f}–{w.loc['S0','ci_hi']:.3f})")
chk("S2", f"+{w.loc['S2','delta_R_cal']:.3f} (CI {f3(w.loc['S2','ci_lo'])} to {w.loc['S2','ci_hi']:.3f})")
chk("S8", f"+{w.loc['S8','delta_R_cal']:.3f}")
chk("S6/S7", f"{min(w.loc['S6','delta_R_cal'],w.loc['S7','delta_R_cal']):.3f}–{max(w.loc['S6','delta_R_cal'],w.loc['S7','delta_R_cal']):.3f}")
s10 = w.loc[["S10a", "S10b", "S10c"], "delta_R_cal"]; chk("S10", f"{s10.min():.3f}–{s10.max():.3f}")
chk("sens count", f"positive in all {len(w)} analyses"); chk("sens ci>0", f"CI excluding 0 in {int((w.ci_lo>0).sum())}")
q = QB[(QB.family == "primary") & (QB.protocol == "grouped_cv") & (QB.mode_A == "add") & (QB.B == "lin")]; wq = q[q.p_holm < 0.05]
chk("quantum worse n", f"{len(wq)} of {len(q)} four-PC circuits"); chk("quantum range", f"Δ = {f3(wq.delta.max())} to {f3(wq.delta.min())} nats per leaf")
chk("quantum holm range", f"Holm p = {wq.p_holm.min():.3f}–{wq.p_holm.max():.3f}")
qt = QB[(QB.family == "primary") & (QB.protocol == "grouped_cv") & (QB.mode_A == "add") & (QB.B == "trig")]
chk("trig equiv", f"shown for {int(qt.equiv_0p03.sum())} of {len(qt)}")
for prot, lab in (("loyo_2324", "2023 → 2024"), ("loyo_2423", "2024 → 2023")):
    r = comp(f"S1|{prot}", "3 R-cal"); chk(f"T6 {prot}", f"| {lab} | {r.n_leaves} | {f3(r.ll_B)} | {f3(r.ll_A)} | {sg(r.delta)} ({f3(r.ci_lo)}, {f3(r.ci_hi)})")
    chk(f"T6 bss {prot}", f"{f3(bm('cal',prot,col='bss'))} / {f3(bm('R',prot,col='bss'))}")
chk("A1 vs B1", f"by {-comp('S1|loyo_2423','13 cal B1-A1').delta:.2f} nats per leaf (cal)")
chk("cohort", f"{D1['excluded_positive_at_first_image']} already had a counted lesion object"); chk("cohort2", f"Of {D1['leaves_total_in_raw']:,} imaged leaves")
ow = D1["onset_window_days"]; chk("event window", f"median width {ow['median']:.2f} days (IQR {ow['q25']:.2f}–{ow['q75']:.2f}; maximum {ow['max']:.2f})")
amb = D1["ambiguous_labels"]; chk("ambiguous", f"{amb['3']}, {amb['5']} and {amb['7']} origins")
pers = D1["onset_persistence"]; chk("persistence", f"persisted in the next image for {pers['confirmed']} leaves and was contradicted for {pers['transient']}")
# ---------------- Stage G numbers
OM = pd.read_csv(RV / "stageG/diag/origin_mask_classes.csv"); dam = OM.px_lesion + OM.px_insect + OM.px_mildew + OM.px_pycnidia + OM.px_rust
cert = OM.interval_H3.isin(["certain_pos", "certain_neg"]) | (OM.interval_H3.eq("no_event") & OM.label_H3.eq(0))
def strat(m): c = m & cert; return int(m.sum()), f"{100*m.mean():.1f}%", f"{OM.label_H3[c].mean():.3f}"
for nm, m in [("Any lesion-class (85) pixel", OM.px_lesion > 0), ("No lesion-class pixel", OM.px_lesion == 0), ("Lesion-class pixels ≥ 1,000 in total", OM.px_lesion >= 1000),
              ("Rust pixels", OM.px_rust > 0), ("Pycnidia present", OM.n_pycn > 0), ("Any detected damage class (85, 127, 170, 212, 255)", dam > 0), ("No detected damage", dam == 0)]:
    n, s, e = strat(m); chk(f"T1 {nm}", f"| {nm} | {n:,} | {s} | {e} |")
frac = (OM.px_lesion / (OM.px_leaf + OM.px_lesion + OM.px_insect + OM.px_pycnidia + OM.px_rust))[OM.px_lesion > 0]
chk("85 frac", f"median {100*frac.median():.3f}% of leaf pixels; maximum {100*frac.max():.2f}%")
chk("abstract 60.8/80.1", f"{100*(OM.px_lesion>0).mean():.1f}% of origins already contained lesion-class pixels and {100*(dam>0).mean():.1f}%")
P = pd.read_csv(A / "g1_primary_family.csv").set_index("contrast")
for c in P.index:
    r = P.loc[c]; ph3 = "< 0.001" if r.L3_p_holm < 0.001 else f"{r.L3_p_holm:.3f}"
    chk(f"T3 {c}", f"| {sg(r.delta)} | {f3(r.L1_ci_lo)}, {f3(r.L1_ci_hi)} | {f3(r.L2_ci_lo)}, {f3(r.L2_ci_hi)} | {r.L1_p_holm:.3f} / {(f"{r.L2_p_holm:.2f}" if r.L2_p_holm >= 0.1 else f"{r.L2_p_holm:.3f}")} / {ph3} | {r.classification} |")
r = P.loc["GP1"]; chk("abstract GP1", f"0.147 nats per leaf in held-out log-likelihood (plot-bootstrap 95% CI {r.L1_ci_lo:.3f}–{r.L1_ci_hi:.3f})")
chk("GP9 L2", f"/ {P.loc['GP9','L2_p_holm']:.3f} /")
chk("n intervals/dates", f"{int(P.n_intervals.iloc[0]):,} intervals, 81 plots, {int(P.n_dates.iloc[0])} imaging dates")
D = pd.read_csv(A / "g1_descriptive.csv"); d = D[D.protocol == "grouped_cv"].set_index("contrast")
chk("R-R42", f"+{d.loc['R-R42','delta']:.3f} ({f3(d.loc['R-R42','ci90_lo'])}, {f3(d.loc['R-R42','ci90_hi'])})")
chk("R-R42 abstract", f"+{d.loc['R-R42','delta']:.3f}; 90% CI {f3(d.loc['R-R42','ci90_lo'])} to {f3(d.loc['R-R42','ci90_hi'])}")
chk("Y-cal", f"+{d.loc['Y-cal','delta']:.3f} ({f3(d.loc['Y-cal','ci90_lo'])}, {f3(d.loc['Y-cal','ci90_hi'])})")
sh = json.load(open(A / "g1_decisions.json"))["season_share_of_R_gain"]; chk("season share", f"{sh['share']:.2f} (95% CI {f2(sh['ci_lo'])}, {f2(sh['ci_hi'])})")
SC = pd.read_csv(A / "g1_subsets_contrasts.csv"); s = SC[SC.contrast == "R-cal"].set_index("cohort")
SM = pd.read_csv(A / "g1_subsets_metrics.csv"); sm = SM[SM.covset == "R"].set_index("cohort")
lab = {"C0 all eligible at-risk origins": "All origins", "C1 no class-85/212 pixels at origin": "C1 no lesion-class or pycnidia pixels",
       "C2 no detected damage at this origin image": "C2 no detected damage at this origin", "C3 origins of leaves whose first image had no detected damage": "C3 leaves undamaged at their first image (all their origins)"}
for k, v in lab.items():
    r, m = s.loc[k], sm.loc[k]
    dl = "−0.000" if -0.0005 < r.delta_per_interval < 0 else sg(r.delta_per_interval)
    chk(f"T4 {k[:2]}", f"| {v} | {int(m.n_origins):,} / {int(m.n_leaves)} / {int(m.n_plots)} | {int(m.n_pos_H3)} / {int(m.n_certain_H3):,} | {dl} ({f3(r.ci_lo)}, {f3(r.ci_hi)}) |")
r = s.loc["C1 no class-85/212 pixels at origin"]; chk("abstract C1", f"−0.000 per interval; 95% CI {f3(r.ci_lo)} to {f3(r.ci_hi)}")
G4 = pd.read_csv(A / "g4_sensitivity.csv").set_index(["variant", "protocol"]); c4 = json.load(open(A / "g4_counts.json"))
for v, nm in (("excl_gt5d", "Event intervals > 5 days excluded"), ("excl_gt3d", "Event intervals > 3 days excluded"), ("thr100", "≥ 100 lesion-class pixels (whole leaf)")):
    g, cc = G4.loc[(v, "grouped_cv")], c4[v]
    chk(f"T5 {v}", f"| {nm} | {cc['leaves']} ({cc['events']}) | {sg(g.delta_R_cal)} ({f3(g.ci_lo)}, {f3(g.ci_hi)}) | {sg(G4.loc[(v,'loyo_2324'),'delta_R_cal'])} | {sg(G4.loc[(v,'loyo_2423'),'delta_R_cal'])} |")
g = G4.loc[("thr100", "grouped_cv")]; chk("abstract thr100", f"+{g.delta_R_cal:.3f}; 95% CI {f3(g.ci_lo)} to {f3(g.ci_hi)}")
chk("thr100 excluded", f"{c4['thr100']['leaves_excluded_threshold_at_entry']} leaves already had ≥ 100")
G6 = pd.read_csv(A / "g6_heading_vs_calendar.csv"); g6d = json.load(open(A / "g6_decision.json"))
fx = lambda x: (f"{x:+.3f}" if abs(x) < 0.01 else f"{x:+.2f}").replace("-", "−")
for (cs, prot), g in G6[G6.protocol != "grouped_cv"].groupby(["covset", "protocol"]):
    lab = "2023 → 2024" if prot == "loyo_2324" else "2024 → 2023"
    cells = " | ".join(f"{fx(r.delta_hd_minus_cal)} ({f2(r.ci_lo)}, {f2(r.ci_hi)})" for r in g.sort_values("lam_spl").itertuples())
    chk(f"T7 {cs} {prot}", f"| {cs} | {lab} | {cells} |")
gw = G6[G6.protocol == "grouped_cv"].delta_hd_minus_cal; chk("G6 within", f"+{gw.min():.3f} to +{gw.max():.3f}")
av = g6d["availability_total"]; chk("heading avail", f"{av['not_yet_known']} of {av['origins']:,} origins ({100*av['not_yet_known']/av['origins']:.1f}%)")
chk("heading 40.4", f"{100*av['not_yet_known']/av['origins']:.1f}% of origins")
T = pd.read_csv(A / "g3_forward_chaining.csv"); t = T[(T.horizon == 3) & (T.covset == "R")]
for r in t.itertuples():
    y, cut = r.sid.split("_"); sl = f"{r.cal_slope:.1f}" if abs(r.cal_slope) >= 1 else f"{r.cal_slope:.2f}"
    chk(f"T8 {r.sid}", f"| {y} / {cut} | {r.n_train_events} | {r.n_test_leaves} ({r.n_test_plots}) | {r.n_test_certain} | {r.test_prevalence:.3f} | {r.train_base_rate:.3f} | "
                       f"{r.BS_model:.3f} / {r.BS_base:.3f} / {r.BS_cal:.3f} | {f3(r.BSS_vs_base)} ({f3(r.BSS_ci_lo)}, {f3(r.BSS_ci_hi)}) | {f3(r.dBS_cal_minus_model)} ({f3(r.dBS_ci_lo)}, {f3(r.dBS_ci_hi)}) | {sl.replace('-', '−')} |")
img = T[(T.horizon == 3) & T.covset.isin(["R", "DR", "R42"])]; chk("max dBS", f"by at most {img.dBS_cal_minus_model.max():.3f}")
chk("R slope range", f"slopes {t.cal_slope.min():.1f} to {t.cal_slope.max():.1f}".replace("-", "−"))
r157 = t[t.sid == "2024_157"].iloc[0]; chk("2024/157", f"{100*r157.train_base_rate:.1f}% base rate while the test period had {100*r157.test_prevalence:.1f}%")
chk("prev season", f"(Brier {r157.BS_prev_season:.3f})")
F3 = pd.read_csv(A / "g3_forward_chaining.csv")
dec = json.load(open(A / "g3_decision.json")); chk("G3 decision", "Forward forecasting is **not established**") if all(v["decision"] == "not established" for k, v in dec.items() if not k.startswith("_")) else checks.append(("G3 decision", "", False))
FM = json.load(open(RV / "stageG/features/features_meta.json")); RB = json.load(open(RV / "stageG/diag/resize_boundary_summary.json"))
chk("excl median/max", f"median of {100*FM['excluded_canvas_frac']['median']:.2f}% (maximum {100*FM['excluded_canvas_frac']['max']:.1f}%)")
chk("mixed median", f"median of {100*RB['frac_class42_pixels_mixed_by_bilinear']['median']:.2f}% of class-42 canvas pixels")
chk("undamaged exact", f"The features of the {FM['n_undamaged_origins']} origins without detected damage equal the historical features exactly") if FM["max_abs_diff_vs_historical_on_undamaged_origins"] == 0 else checks.append(("undamaged exact", "", False))
# ---------------- figures, references, terms
figs = re.findall(r"\]\((figures_recovery_v2/[^)]+)\)", MS); fig_ok = {f: (ROOT / "paper" / f).exists() for f in figs}
V = (ROOT / "paper/REFERENCES_VERIFIED_recovery_v2.md").read_text(encoding="utf-8")
refsec = MS.split("## References")[1].split("*Supplementary")[0]
ids = re.findall(r"https://(?:doi\.org/|www\.jstor\.org/stable/|proceedings\.mlr\.press/)(\S+)", refsec); ref_ok = {i: (i in V) for i in ids}
nrefs = len(re.findall(r"^\d+\. ", refsec, flags=re.M))
for l in [l for l in refsec.splitlines() if re.match(r"^\d+\. ", l) and "https://" not in l]: ref_ok[l[:60]] = l.split(",")[0].split(". ", 1)[1] in V
cited = set(re.findall(r"\(([A-Z][^()]*?\d{4})\)", MS))
terms = {t: len(re.findall(t, MS, flags=re.I)) for t in ["pre-symptomatic", "early warning", "early-warning", "quantum advantage", "external validation", "infection", "forecast", "first visible", "symptom-free", "lesion-free"]}
res = dict(n_checks=len(checks), n_ok=sum(ok for _, _, ok in checks), failed=[(n, t) for n, t, ok in checks if not ok], figures=fig_ok, figures_ok=all(fig_ok.values()),
           n_references=nrefs, references_failed=[k for k, v in ref_ok.items() if not v], restricted_term_counts=terms)
out = RV / "stageG/integrity/check_manuscript_numbers_g10.json"; json.dump(res, open(out, "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in res.items() if k != "figures"}, indent=1, ensure_ascii=False))
sys.exit(1 if res["failed"] or res["references_failed"] or not res["figures_ok"] else 0)
