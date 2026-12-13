"""F3 quality control: every key number in paper/PHYTOQ_MANUSCRIPT_DRAFT.md is recomputed from saved outputs and the
formatted value must appear verbatim in the manuscript text. Also checks that every DOI/URL in the reference list is in
the verified-reference record, and that every embedded figure exists. Writes runs/recovery_v2/stageF/f3_check.json."""
from pathlib import Path
import sys, json, re
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; RV = ROOT / "runs/recovery_v2"
MS = (ROOT / "paper/PHYTOQ_MANUSCRIPT_DRAFT.md").read_text(encoding="utf-8")
OUT = RV / "stageF"; OUT.mkdir(parents=True, exist_ok=True)
C = pd.read_csv(RV / "stageC/stageC_comparisons.csv"); BM = pd.read_csv(RV / "stageC/stageC_binary_metrics.csv")
SEL = pd.read_csv(RV / "stageC/stageC_selection.csv").set_index("covset")
D6 = pd.read_csv(RV / "stageD/D6_sensitivity.csv"); D4 = pd.read_csv(RV / "stageD/D4_bootstrap_unit.csv"); D3 = pd.read_csv(RV / "stageD/D3_forward_chaining.csv")
QB = pd.read_csv(RV / "stageB/sensitivity_B20000/stageB_comparisons_B20000.csv")
D1 = json.load(open(RV / "stageD/D1_event_censoring_audit.json"))
f3 = lambda x: f"{x:.3f}".replace("-", "−"); f2 = lambda x: f"{x:.2f}".replace("-", "−")
sg = lambda x, f=f3: ("+" if x > 0 else "") + f(x)
def comp(fam, con): return C[(C.family == fam) & (C.contrast == con)].iloc[0]
def bm(cs, prot="grouped_cv", k=3, col="pr_auc"): return BM[(BM.family == "main") & (BM.model == "B1_tv") & (BM.covset == cs) & (BM.protocol == prot) & (BM.horizon == k)][col].iloc[0]
checks = []
def chk(name, text): checks.append((name, text, text in MS))
r = comp("primary", "3 R-cal"); chk("R-cal delta/CI", f"{r.delta:.3f} nats per leaf (95% CI {r.ci_lo:.3f}–{r.ci_hi:.3f}; Holm p = {r.p_holm:.3f})")
for _, r in C[C.family == "primary"].iterrows():
    chk(f"table1 {r.contrast}", f"| {sg(r.delta)} |" if False else f"{sg(r.delta)}")
    chk(f"table1 CI {r.contrast}", f"{f3(r.ci_lo)}, {f3(r.ci_hi)}")
chk("E-R", f"({f3(comp('primary','5 E-R').delta)} nats per leaf; Holm p = {comp('primary','5 E-R').p_holm:.3f})")
chk("PR-AUC cal->R", f"from {bm('cal'):.3f} to {bm('R'):.3f}")
chk("ROC cal->R", f"from {bm('cal',col='roc_auc'):.3f} to {bm('R',col='roc_auc'):.3f}")
chk("within-day", f"{bm('cal',col='within_day_auc'):.3f} (cal) and {bm('R',col='within_day_auc'):.3f} (R); PLACL reached {bm('P',col='within_day_auc'):.3f}")
chk("BSS", f"BSS improved from {bm('cal',col='bss'):.3f} to {bm('R',col='bss'):.3f}")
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
chk("D4 min holm", f"smallest Holm p = {D4.nb_p_holm.min():.2f}"); chk("D4 agree", f"in {int(D4.unit_robust.sum())} of 13 cases")
q = QB[(QB.family == "primary") & (QB.protocol == "grouped_cv") & (QB.mode_A == "add") & (QB.B == "lin")]; wq = q[q.p_holm < 0.05]
chk("quantum worse n", f"{len(wq)} of {len(q)} four-PC circuits"); chk("quantum range", f"Δ = {f3(wq.delta.max())} to {f3(wq.delta.min())} nats per leaf")
chk("quantum holm range", f"Holm p = {wq.p_holm.min():.3f}–{wq.p_holm.max():.3f}")
qt = QB[(QB.family == "primary") & (QB.protocol == "grouped_cv") & (QB.mode_A == "add") & (QB.B == "trig")]
chk("trig equiv", f"shown for {int(qt.equiv_0p03.sum())} of {len(qt)}")
for prot, lab in (("loyo_2324", "2023 → 2024"), ("loyo_2423", "2024 → 2023")):
    r = comp(f"S1|{prot}", "3 R-cal"); chk(f"table2 {prot}", f"| {lab} | {r.n_leaves} | {f3(r.ll_B)} | {f3(r.ll_A)} | {sg(r.delta)} ({f3(r.ci_lo)}, {f3(r.ci_hi)})")
    chk(f"table2 bss {prot}", f"{f3(bm('cal',prot,col='bss'))} / {f3(bm('R',prot,col='bss'))}")
r = comp("S4|loyo_2423", "cal: heading - calendar (complete-case)"); chk("heading 24->23", f"+{r.delta:.2f} nats per leaf** (CI {r.ci_lo:.2f}–{r.ci_hi:.2f}")
chk("heading 23->24", f"+{comp('S4|loyo_2324','cal: heading - calendar (complete-case)').delta:.2f}")
chk("A1 vs B1", f"by {-comp('S1|loyo_2423','13 cal B1-A1').delta:.2f} nats per leaf (cal)")
bss = D3[[c for c in D3.columns if c.startswith("bss_")]].values; chk("fc bss range", f"BSS ranged from {f2(np.nanmax(bss))} to {f2(np.nanmin(bss))}")
chk("fc no positive", "No model achieved positive Brier skill") if (bss < 0).all() else checks.append(("fc no positive", "", False))
chk("cohort", f"{D1['excluded_positive_at_first_image']} already carried"); chk("cohort2", f"Of {D1['leaves_total_in_raw']:,} imaged leaves")
ow = D1["onset_window_days"]; chk("onset window", f"median width {ow['median']:.2f} days (IQR {ow['q25']:.2f}–{ow['q75']:.2f}; maximum {ow['max']:.2f})")
amb = D1["ambiguous_labels"]; chk("ambiguous", f"{amb['3']}, {amb['5']} and {amb['7']} origins")
pers = D1["onset_persistence"]; chk("persistence", f"persisted in the next image for {pers['confirmed']} leaves and was contradicted for {pers['transient']}")
# figures and references
figs = re.findall(r"\]\((figures_recovery_v2/[^)]+)\)", MS); fig_ok = {f: (ROOT / "paper" / f).exists() for f in figs}
V = (ROOT / "paper/REFERENCES_VERIFIED_recovery_v2.md").read_text(encoding="utf-8")
refsec = MS.split("## References")[1].split("*Supplementary")[0]
ids = re.findall(r"https://(?:doi\.org/|www\.jstor\.org/stable/|proceedings\.mlr\.press/)(\S+)", refsec)
ref_ok = {i: (i in V) for i in ids}
nrefs = len(re.findall(r"^\d+\. ", refsec, flags=re.M)); unverified_nodoi = [l[:60] for l in refsec.splitlines() if re.match(r"^\d+\. ", l) and "https://" not in l]
for l in unverified_nodoi: ref_ok[l] = l.split(",")[0].split(". ", 1)[1] in V
banned = {t: len(re.findall(t, MS, flags=re.I)) for t in ["pre-symptomatic", "quantum advantage", "external validation", "infection", "IoT"]}
res = dict(numbers_checked=len(checks), numbers_failed=[(n, t) for n, t, ok in checks if not ok], figures=fig_ok, references=nrefs,
           references_failed=[k for k, v in ref_ok.items() if not v], terminology_occurrences=banned)
json.dump(res, open(OUT / "f3_check.json", "w"), indent=1, ensure_ascii=False); print(json.dumps(res, indent=1, ensure_ascii=False))
sys.exit(1 if res["numbers_failed"] or res["references_failed"] or not all(fig_ok.values()) else 0)
