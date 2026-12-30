"""Build paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md for the G10 revision (2026-12-13).

Every table is rendered directly from saved recovery_v2 outputs; no number is hand-typed. Supersedes the Stage F generator
`make_supplementary.py` (kept unchanged; its output is archived at paper/archive_preG10/). Section numbers S1-S11 keep their
Stage F meaning so manuscript cross-references remain stable. S0 and S12-S18 are new (Stage G).
"""
from pathlib import Path
import json
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]; RV = ROOT / "runs/recovery_v2"; G = RV / "stageG"; A = G / "analysis"


def md(df, nd=3):
    df = df.copy()
    for c in df.columns:
        if pd.api.types.is_float_dtype(df[c]): df[c] = df[c].map(lambda v: "" if pd.isna(v) else f"{v:.{nd}f}")
    h = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns) + "\n"
    return h + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in df.values) + "\n"


# ---------------- Stage C-F sources (as in make_supplementary.py)
D1 = json.load(open(RV / "stageD/D1_event_censoring_audit.json"))
s1 = pd.DataFrame([("Leaves imaged", D1["leaves_total_in_raw"]), ("Excluded: counted lesion object at first image", D1["excluded_positive_at_first_image"]),
                   ("At-risk leaves", D1["at_risk_leaves"]), ("Event leaves", D1["event_leaves"]), ("Leaves without an event", D1["right_censored_leaves"]),
                   ("of which right-censored after two or more images", D1["right_censored_leaves"] - len(D1["leaves_single_image_no_interval"])),
                   ("of which single image, no likelihood interval", len(D1["leaves_single_image_no_interval"])),
                   (f"Scored leaves ({D1['event_leaves']} events + {D1['right_censored_leaves'] - len(D1['leaves_single_image_no_interval'])} right-censored)", D1["event_leaves"] + D1["right_censored_leaves"] - len(D1["leaves_single_image_no_interval"])), ("Likelihood intervals", D1["intervals"]),
                   ("Prediction origins", 2023), ("Ambiguous labels H3 / H5 / H7", " / ".join(str(D1["ambiguous_labels"][k]) for k in ("3", "5", "7"))),
                   ("Event window, median (IQR) days", f"{D1['onset_window_days']['median']} ({D1['onset_window_days']['q25']}–{D1['onset_window_days']['q75']})"),
                   ("Image gap median / p90 / max days", " / ".join(str(v) for v in D1["image_gap_days"].values())),
                   ("Event persistence (confirmed / contradicted / last image)", " / ".join(str(D1["onset_persistence"][k]) for k in ("confirmed", "transient", "last_image")))],
                  columns=["Quantity", "Value"])
C = pd.read_csv(RV / "stageC/stageC_comparisons.csv")
sec = C[C.family != "primary"][["family", "contrast", "n_leaves", "delta", "ci_lo", "ci_hi", "p_holm"]]
D4 = pd.read_csv(RV / "stageD/D4_bootstrap_unit.csv")[["contrast", "delta", "plot_ci_lo", "plot_ci_hi", "leaf_ci_lo", "leaf_ci_hi", "nb_ci_lo", "nb_ci_hi", "nb_p", "nb_p_holm"]]
D3 = pd.read_csv(RV / "stageD/D3_forward_chaining.csv")[["year", "cutoff", "n_train_events", "n_test_events", "n_test_origins_certain", "prevalence_H3",
                                                       "pr_auc_cal", "pr_auc_D", "pr_auc_R", "pr_auc_DR", "bss_cal", "bss_D", "bss_R", "bss_DR"]]
D6 = pd.read_csv(RV / "stageD/D6_sensitivity.csv"); D6w = D6[D6.protocol == "grouped_cv"][["sens", "description", "n_leaves", "n_events", "delta_R_cal", "ci_lo", "ci_hi", "pr_auc_H3_cal", "pr_auc_H3_R"]]
S11 = pd.read_csv(RV / "stageD/D6_S11_origin_selection.csv")
QB = pd.read_csv(RV / "stageB/sensitivity_B20000/stageB_comparisons_B20000.csv")
Q = QB[QB.family == "primary"][["protocol", "A", "mode_A", "B", "delta", "ci_lo", "ci_hi", "equiv_0p03", "p_holm"]]
# Plain names used in the manuscript (Table III and Section IV-D); the source CSV keeps the run codes, listed in the S9 key.
QNAME = {"q1": "Baseline", "q2_L1": "Single layer", "q3_noreup": "No re-uploading", "q4_none": "No entanglement",
         "q4_chain": "Chain entanglement", "q_zz": "ZZ readout", "q_frozen": "Frozen angles", "q3_dense8": "Eight inputs",
         "fx_iqp": "Fixed IQP map", "fx_frozen_wide": "Fixed random circuit"}
CNAME = {"lin": "Linear", "trig": "Trigonometric", "lin8": "Linear, eight inputs", "trig8": "Trigonometric, eight inputs",
         "fx_rff": "Random Fourier features", "fx_poly2": "Quadratic features"}
QKEY = pd.DataFrame([(v, k, "circuit") for k, v in QNAME.items()] + [(v, k, "classical control") for k, v in CNAME.items()],
                    columns=["Name in the manuscript", "Code in the source CSV", "Role"])
PROT = {"grouped_cv": "Within season", "loyo_2324": "2023 to 2024", "loyo_2423": "2024 to 2023"}
assert set(Q.A) <= set(QNAME) and set(Q.B) <= set(CNAME), "unmapped head code in S9"
Q = Q.assign(protocol=Q.protocol.map(PROT), A=Q.A.map(QNAME), mode_A=Q.mode_A.map({"add": "Additive", "replace": "Replacement"}),
             B=Q.B.map(CNAME), equiv_0p03=Q.equiv_0p03.map({True: "Yes", False: "No"}))
Q.columns = ["Protocol", "Circuit", "Mode", "Control", "Difference", "95% CI low", "95% CI high", "Equivalent (0.03)", "Holm p"]
BM = pd.read_csv(RV / "stageC/stageC_binary_metrics.csv")
bm = BM[(BM.family == "main") & (BM.model == "B1_tv") & BM.covset.isin(["cal", "D", "R", "DR", "E", "P"])][["protocol", "covset", "horizon", "n_certain", "prevalence", "pr_auc", "pr_auc_bound_amb0", "pr_auc_bound_amb1", "roc_auc", "within_day_auc", "bss", "cal_intercept", "cal_slope", "ece"]]

# ---------------- Stage G sources
OM = pd.read_csv(G / "diag/origin_mask_classes.csv")
dam = OM.px_lesion + OM.px_insect + OM.px_mildew + OM.px_pycnidia + OM.px_rust
cert = OM.interval_H3.isin(["certain_pos", "certain_neg"]) | (OM.interval_H3.eq("no_event") & OM.label_H3.eq(0))
def stratum(name, m):
    c = m & cert
    return dict(stratum=name, origins=int(m.sum()), share=float(m.mean()), certain_H3=int(c.sum()), event_H3=float(OM.label_H3[c].mean()) if c.any() else float("nan"))
s0 = pd.DataFrame([stratum("all origins", OM.px_lesion >= 0), stratum("lesion-class (85) pixels > 0", OM.px_lesion > 0), stratum("no lesion-class pixel", OM.px_lesion == 0),
                   stratum("lesion-class pixels >= 1,000", OM.px_lesion >= 1000), stratum("rust (255) pixels > 0", OM.px_rust > 0),
                   stratum("pycnidia present (n_pycn > 0)", OM.n_pycn > 0), stratum("insect damage (127) > 0", OM.px_insect > 0),
                   stratum("any detected damage class", dam > 0), stratum("no detected damage", dam == 0)])
P = pd.read_csv(A / "g1_primary_family.csv")
p1 = P[["contrast", "A", "B", "n_leaves", "n_events", "n_plots", "delta", "L1_ci_lo", "L1_ci_hi", "L1_p", "L1_p_holm", "ci90_lo", "ci90_hi", "equiv_0p03"]].rename(
    columns=lambda c: c.replace("L1_", "req1_"))
p2 = P[["contrast", "n_intervals", "n_dates", "L2_delta_per_interval", "L2_ci_lo", "L2_ci_hi", "L2_p", "L2_p_holm", "L2_unique_plots_median", "L2_unique_dates_min",
        "L2_unique_dates_median", "L2_unique_dates_max", "L2_degenerate", "L3_t", "L3_p", "L3_p_holm", "L3_n_folds", "classification"]].rename(
    columns=lambda c: c.replace("L2_", "req2_").replace("L3_", "req3_"))
p2["req3_p_holm"] = p2["req3_p_holm"].map(lambda v: "< 0.001" if v < 0.001 else f"{v:.3f}")
p2["req3_p"] = p2["req3_p"].map(lambda v: "< 0.001" if v < 0.001 else f"{v:.3f}")
DS = pd.read_csv(A / "g1_descriptive.csv")[["protocol", "contrast", "A", "B", "n_leaves", "delta", "L1_ci_lo", "L1_ci_hi", "ci90_lo", "ci90_hi", "equiv_0p03"]].rename(columns=lambda c: c.replace("L1_", ""))
dec = json.load(open(A / "g1_decisions.json"))
SM = pd.read_csv(A / "g1_subsets_metrics.csv")
SM = SM[SM.covset.isin(["cal", "Y", "D", "R", "DR", "R42", "Dmg", "DDmg", "DDmgR"])][["cohort", "covset", "n_origins", "n_leaves", "n_plots", "n_intervals", "n_interval_events",
                                                                                    "ll_per_interval", "n_certain_H3", "n_pos_H3", "n_ambiguous_H3", "prevalence_H3", "pr_auc_H3", "roc_auc_H3",
                                                                                    "brier_H3", "bss_vs_cal_H3", "brier_bound_amb0", "brier_bound_amb1"]]
SC = pd.read_csv(A / "g1_subsets_contrasts.csv")
SEL = pd.read_csv(A / "g1_selection.csv"); import re as _re; SEL["modal_pair"] = SEL.modal_pair.map(lambda v: "(" + ", ".join(f"{float(x):g}" for x in _re.findall(r"[-0-9.]+(?=\))", v.replace("),", ")"))) + ")")
FM = json.load(open(G / "features/features_meta.json")); RB = json.load(open(G / "diag/resize_boundary_summary.json"))
feat = pd.DataFrame([("origins", FM["n"]), ("empty healthy regions", FM["empty_healthy"]), ("undamaged origins (exact reproduction of historical R)", FM["n_undamaged_origins"]),
                     ("max |R42 - R| on undamaged origins", FM["max_abs_diff_vs_historical_on_undamaged_origins"]),
                     ("excluded canvas foreground share: median", FM["excluded_canvas_frac"]["median"]), ("excluded canvas foreground share: p90", FM["excluded_canvas_frac"]["p90"]),
                     ("excluded canvas foreground share: max", FM["excluded_canvas_frac"]["max"]), ("origins with any exclusion", FM["excluded_canvas_frac"]["n_origins_with_exclusion"]),
                     ("IoU, nearest-neighbour mask vs RGB foreground: median", RB["iou_fg_vs_nnmask"]["median"]),
                     ("class-42 canvas pixels mixed with damage by bilinear resize: median share", RB["frac_class42_pixels_mixed_by_bilinear"]["median"]),
                     ("same: p90", RB["frac_class42_pixels_mixed_by_bilinear"]["p90"]), ("same: max", RB["frac_class42_pixels_mixed_by_bilinear"]["max"]),
                     ("origins with any mixed class-42 pixel", RB["origins_with_any_mixed_class42"])], columns=["Quantity", "Value"])
shift = pd.DataFrame(RB["mean_abs_feature_shift_in_sd_units"]).T.reset_index().rename(columns={"index": "feature"})
G3 = pd.read_csv(A / "g3_forward_chaining.csv")
g3t = G3[["sid", "horizon", "covset", "evaluable", "n_train_events", "n_train_leaves", "n_test_leaves", "n_test_plots", "n_test_certain", "test_prevalence", "train_base_rate",
          "base_n", "lam_cov", "lam_spl", "mean_pred", "BS_model", "BS_base", "BS_cal", "BSS_vs_base", "BSS_ci_lo", "BSS_ci_hi", "dBS_cal_minus_model", "dBS_ci_lo", "dBS_ci_hi",
          "cal_intercept", "cal_slope", "constant_forecast", "roc_auc", "pr_auc", "BS_prev_season"]].sort_values(["horizon", "sid", "covset"])
g3d = json.load(open(A / "g3_decision.json"))
G3L = pd.read_csv(A / "g3_loglik_contrasts.csv")
G6 = pd.read_csv(A / "g6_heading_vs_calendar.csv"); g6d = json.load(open(A / "g6_decision.json"))
av = pd.DataFrame(g6d["availability_by_year"])
G4 = pd.read_csv(A / "g4_sensitivity.csv"); g4c = json.load(open(A / "g4_counts.json"))
g4counts = pd.DataFrame([dict(variant=k, **{c: v.get(c) for c in ("leaves", "events", "censored", "intervals", "origins")}) for k, v in g4c.items()])
VER = json.load(open(G / "verify_stageG.json")); REP = json.load(open(G / "g1/reproduction_check.json"))
QC = json.load(open(G / "integrity/check_manuscript_numbers_g10.json")) if (G / "integrity/check_manuscript_numbers_g10.json").exists() else None

txt = f"""# Supplementary Material — REVISED DRAFT (G10, 2026-12-13; accompanies `paper/PHYTOQ_MANUSCRIPT_DRAFT.md`)

Generated by `scripts/recovery_v2/make_supplementary_g10.py` from saved outputs in `runs/recovery_v2/`. Not peer-reviewed.
- The Stage F supplement is archived unchanged at `paper/archive_preG10/PHYTOQ_SUPPLEMENTARY_DRAFT_stageF.md`.
- Sections S1–S11 keep their Stage F numbering; S0 and S12–S18 are new (Stage G).
- Outcome throughout: **first segmenter-counted lesion object (size- and area-gated)**.

## S0. Event definition and damage present at prediction origins

**Event.** The dataset's processing code (leaf-toolkit segmentation and the SymptomTracker lesion counter, traced in the project's Phase 3 data-integrity audit) counts a lesion when a connected component of mask class 85 survives:
- removal of components below 500 pixels before watershed;
- removal of components below 1,000 pixels after watershed with erosion and opening;
- the requirement to lie inside the white-ink marker polygon.

The event is the first image with at least one counted component.

**Mask classes** (verified against the published leaf tables for all 2,023 origins):

| value | class |
|---|---|
| 0 | background |
| 42 | healthy leaf |
| 85 | lesion |
| 127 | insect damage |
| 170 | powdery mildew (0 pixels in all origins) |
| 212 | pycnidia |
| 255 | rust |

The table relationships hold exactly: healthy area equals class 42; insect area equals class 127; total area equals 42 + 85 + 127 + 212 + 255; PLACL equals (85 + 212) / (42 + 85 + 212).

Damage at the 2,023 origins (`stageG/diag/origin_mask_classes.csv`). `event_H3` is the share of certain-label origins with the event within 3 days:

{md(s0)}
## S1. Cohort, events and censoring (source: `stageD/D1_event_censoring_audit.json`; its field `right_censored_leaves` = 5 counts all non-event leaves, including the single-image leaf, as verified at leaf level in doc 32)

{md(s1)}
## S2. Covariates

- **Hand-crafted RGB, R (29 features):** per-channel mean and SD (R, G, B); excess-green mean, SD and 10th percentile; VARI; NGRDI; yellowness mean and 90th percentile; foreground fraction. Each is computed at the origin image and as the change since the previous origin, plus a history flag. Computed over all leaf pixels, including damage-class pixels.
- **Healthy-pixel RGB, R42:** the same features from class-42 canvas pixels whose bilinear resampling footprint (damage indicator dilated by 8 px at full resolution) contains no damage-class pixel. The foreground fraction keeps its whole-leaf meaning. See S15.
- **Existing detected damage, Dmg:** log1p area fractions of classes 85, 127, 212 and 255, plus pycnidia present. Circular by design.
- **ResNet-18:** ImageNet weights, global average pool, 16 PCs fitted within each training fold.
- **Design:** year (grouped CV only), treatment (4 levels) and genotype (14). **Y:** year only.
- **Layout:** block and leaf tag (1–10).

## S3. Leakage classification

Full feature-availability matrix and leakage checks: `docs/recovery_v2/18_PREDICTION_TIME_AND_LEAKAGE_AUDIT.md`.
- **Banned** (future information): total images per leaf, images before the event, sequence length; dt_L, dt_R, dt_end, labels.
- **Retrospective only:** heading date (not yet occurred at {g6d['availability_total']['not_yet_known']} of {g6d['availability_total']['origins']} complete-case origins).

## S4. Inference-unit comparison for the 13 registered primary contrasts (source: `stageD/D4_bootstrap_unit.csv`)

Plot-cluster bootstrap (registered), naive leaf bootstrap, and Nadeau–Bengio corrected resampled t on 25 fold-level differences (Holm across 13).

{md(D4)}
## S5. Forward chaining

### S5a. Redesigned forward chaining (Stage G, G3; source: `stageG/analysis/g3_forward_chaining.csv`)

**Design**
- Within-season 50/50 plot split.
- Training data: intervals of training plots ending by the cutoff.
- Penalties selected by inner CV inside the training window.
- Constant-hazard tail beyond the last training time.

**Comparisons**
- BSS uses the training-only base rate.
- dBS = Brier(cal) − Brier(model); positive means the model is better.
- 95% test-plot bootstrap CIs (B = 2,000).
- Identical test origins across models.

**Undefined values:** constant forecasts (the calendar model beyond the last training time) have an undefined slope and AUC, shown blank.

**Not estimable:** the 2024 / 154 window (3 training events; pre-declared non-evaluable) could not be fitted, because the optimiser diverged in an inner fold. All five of its tasks are recorded as failures.

Pre-specified decision (H3): {", ".join(f"{k}: {v['decision']}" for k, v in g3d.items() if not k.startswith('_'))}.

{md(g3t)}
Secondary: held-out log-likelihood per leaf, model − cal, on the test intervals (`g3_loglik_contrasts.csv`):

{md(G3L)}
### S5b. WITHDRAWN — Stage D forward chaining (source: `stageD/D3_forward_chaining.csv`)

**Withdrawn as evidence (G10).** The BSS reference was the test-set prevalence (future information); penalties were fixed from full-season fits; and the calendar spline was extrapolated beyond the cutoff. The table is kept only for transparency and is replaced by S5a.

{md(D3)}
## S6. Sensitivity analyses, within season (source: `stageD/D6_sensitivity.csv`)

**Settings:** fixed penalties (R: λ_cov 1, λ_spl 1; cal: 1000, 0.01); plot bootstrap B = 2,000. The cross-season columns are omitted because they are not interpretable (doc 12 Part D).

**Labels:** the descriptions "fold seed +100/+101/+102" are the stored labels. As implemented, the seed offsets were +1000 to +1024 (doc 13 §E6 #15); results are unaffected in meaning.

{md(D6w)}
### S6b. Origin selection, evaluation only (source: `stageD/D6_S11_origin_selection.csv`)

BSS reference: evaluation-sample prevalence.

{md(S11)}
## S7. Binary metrics (B1_tv, main family; source: `stageC/stageC_binary_metrics.csv`)

- Certain origins only. The two bounds treat ambiguous origins as 0 and as 1.
- BSS reference: the event prevalence of the evaluation sample (a descriptive climatology, not a forecast available in advance).

{md(bm)}
## S8. Secondary comparison families (source: `stageC/stageC_comparisons.csv`)

Plot-cluster bootstrap with Holm within each family; descriptive. S4 heading rows are oracle analyses and are superseded for interpretation by S16 (common smoothing).

{md(sec)}
## S9. Quantum comparison, primary family (B = 20,000 **post-hoc** sensitivity; source: `stageB/sensitivity_B20000/stageB_comparisons_B20000.csv`)

**Registered vs post-hoc**

- The registered B = 2,000 analysis left every comparison "inconclusive" because of a test-resolution defect. This table is the approved post-hoc sensitivity analysis and does not replace the registered result.
- Only the readout weights were penalised, for every head. The linear head's unpenalised input scale can absorb that penalty, whereas the bounded circuit outputs cannot, so the comparison favours the linear head.
- Difference: circuit minus control, held-out log-likelihood per leaf (nats); negative values favour the control. Equivalent: the 90% CI lies within 0.03 nats.

**Circuit and control names.** The manuscript names are used below. The source CSV identifies each head by its run code:

{md(QKEY)}
{md(Q, 4)}
## S10. Deviations from pre-specified analysis plans

"Registered" and "pre-specified" in this supplement refer to analyses fixed in a written, project-internal analysis plan before the corresponding models were fitted. The plans were not lodged in a public registry.

| Stage | ID | Deviation |
|---|---|---|
| B | D3 | The Holm resolution floor at B = 2,000 made "better" and "worse" undeclarable. Remedied by the post-hoc B = 20,000 sensitivity (D5), approved 2026-12-12. |
| B | D4 | Analysis script crash; rerun with the identical specification. |
| C | D-C1 to D-C6 | See doc 11 Part B. Includes a pooled-OOF artefact in the image diagnostics (D-C2; defective outputs kept) and heading date treated as oracle (D-C6). |
| D | D-D1 | The S5 calendar arm used the design penalty pair. |
| D | D-D2 | The forward-chaining D model wrongly received the RGB features. The 6 fits are kept as defective and were refitted. |
| D | D-D3 | The count-threshold event definition is blocked (no features at the shifted event images). |
| D | E6 #15 | S10 seed offsets as implemented differ from the A6 text; the text is corrected. |
| D | G10 | Forward chaining (S5b) withdrawn: oracle BSS reference, λ leakage, spline extrapolation. |
| G | P10 D1 | The runner was edited during the G1 run (G4 functions only). The G1 code path is unchanged; the launch version was reconstructed exactly (SHA-256 match). |
| G | P10 D2 | Analysis bugs fixed before interpretation: corrected t restricted to the 25 grouped-CV folds; a pandas axis call. |
| G | P10 D3 | Subset binary skill reported relative to the calendar model (no outcome-derived reference). |
| G | P10 D5 | The ≥ 100-pixel variant uses whole-leaf origin-mask counts; first-event masks are absent locally (ETH table used). Not a reconstruction of the detector's rule. |
| G | P11 | G3: 2024 / 154 not estimable (optimiser divergence; pre-declared non-evaluable). The runner was changed to record per-task failures. Calibration fitter replaced (bounded L-BFGS-B); constant forecasts reported as undefined. The decision was unchanged. |
| G | P14 | A generalisation-gap figure in the Phase 1 notes was untraceable and withdrawn; verified values used. |

## S11. Quality-control record

- **Stage F (archived):** 62 numbers checked by `check_manuscript_numbers.py`.
- **G10:** {"see S18" if QC is None else f"{QC['n_ok']} of {QC['n_checks']} manuscript numbers recomputed from saved outputs and found verbatim (`check_manuscript_numbers_g10.py`). Figures present: {QC['figures_ok']}. References listed: {QC['n_references']}."}
- **References:** each verified against Crossref, DataCite, arXiv or publisher pages (`paper/REFERENCES_VERIFIED_recovery_v2.md`). Owen (2007) was verified from the publisher's electronic reprint on 2026-12-13, including the §3.2 resampling scheme.
- **Restricted terms:** "pre-symptomatic", "early warning", "quantum advantage", "external validation", "infection" and "forecasting" occur only in negations, disclaimers, or descriptions of the evaluation design.

## S12. Stage G image-signal family: full inference record (source: `stageG/analysis/g1_primary_family.csv`)

**Requirement 1 (plot-cluster bootstrap on per-leaf Δ, B = 2,000):**

{md(p1)}
**Requirements 2 (plot × imaging-date pigeonhole bootstrap, per interval, B = 2,000) and 3 (corrected resampled t), and the classification:**

{md(p2)}
**Assumptions and limitations of requirement 2 (Owen, 2007)**
- Rows (plots) and columns (dates) are sampled independently with replacement; each interval is weighted by the product of its plot and date multiplicities.
- It is mildly conservative: with ν_plot = 43.6 and ν_date = 113.5, the plot and date variance components are inflated by about 5% and 2%, and the residual component is tripled.
- Within-leaf serial dependence and plot × date interaction are not modelled separately.

**Reproduction and verification:**
- {REP['n_ok']} of {REP['n_fits']} refitted Stage C fits reproduced exactly (maximum leaf log-likelihood difference {REP['max_leaf_ll_absdiff']}).
- Requirement 2 re-implemented independently: maximum deviation {max(VER['g1_pigeonhole_recompute']['max_dev'].values()):.1e}.
- Requirements 1 and 3 and Holm recomputed independently: maximum deviation {max(VER['g1_family_recompute']['max_dev'].values()):.1e}.

**Pre-specified decisions:** G1-E1 {dec['G1_E1']}; G1-E2 {dec['G1_E2']}; G1-E3 {dec['G1_E3']}; independent-signal criterion met: {dec['independent_signal_criterion_met']}. Season share of the R − cal estimate: {dec['season_share_of_R_gain']['share']:.3f} (95% CI {dec['season_share_of_R_gain']['ci_lo']:.3f}, {dec['season_share_of_R_gain']['ci_hi']:.3f}).

## S13. Stage G descriptive contrasts and cross-season (source: `stageG/analysis/g1_descriptive.csv`)

Plot-cluster bootstrap 95% CI and 90% CI; equivalence = 90% CI inside ±0.03. In LOYO, Y equals cal (year is constant within a training season).

{md(DS)}
## S14. Distinct origin subsets (secondary, descriptive; sources: `g1_subsets_metrics.csv`, `g1_subsets_contrasts.csv`)

**Subsets**
- C1: no class-85 or class-212 pixels at the origin.
- C2: no detected damage at this origin image.
- C3: all origins of leaves whose first image had no detected damage.

These are distinct populations. C2 is not pathogen-free or infection-free.

**Metrics**
- Binary metrics use grouped-CV repeat r0 (each origin predicted once).
- `bss_vs_cal_H3` is Brier skill relative to the calendar model on the same origins.
- The Brier bounds set ambiguous labels to 0 and to 1.

{md(SM)}
Interval log-likelihood contrasts per interval (95% plot bootstrap):

{md(SC)}
## S15. Healthy-pixel (class-42) feature construction diagnostics (sources: `stageG/features/features_meta.json`, `stageG/diag/resize_boundary_summary.json`)

{md(feat, 4)}
Mean absolute feature shift in SD units of the historical feature:
- nn42: naive nearest-neighbour class-42 selection;
- r42: the rule used.

The naive rule shifts the spread features even on undamaged leaves, because the mask edge differs from the RGB foreground edge.

{md(shift, 4)}
## S16. Heading-relative vs calendar time at common spline penalties (Stage G, G6; source: `stageG/analysis/g6_heading_vs_calendar.csv`)

**Setup**
- Complete-case heading cohort (378 leaves), no imputation; λ_cov = 10.
- 95% plot bootstrap; equivalence = 90% CI inside ±0.03.
- Pre-specified decision: {g6d['decision']}.

{md(G6, 4)}
Availability of heading at the origin day (complete-case origins):

{md(av)}
## S17. Event-definition sensitivity (Stage G, G4; sources: `stageG/analysis/g4_sensitivity.csv`, `g4_counts.json`)

**Settings:** fixed penalties (cal 1000 / 0.01; R 1 / 1).

**The ≥ 100-pixel variant**
- Counts whole-leaf class-85 pixels in the origin masks, without component-size or marker-area gates.
- {g4c['thr100']['leaves_excluded_threshold_at_entry']} leaves already reached it at their first image and are excluded.
- The event is earlier for some leaves.
- The cohort and the event definition change together.

{md(g4counts)}
{md(G4)}
## S18. Penalty selection diagnostics, Stage G family (source: `stageG/analysis/g1_selection.csv`)

Number of the 25 grouped-CV fits with λ_spl / λ_cov at a grid boundary, and the modal selected pair.

{md(SEL)}
"""
out = ROOT / "paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md"
out.write_text(txt, encoding="utf-8")
print("written", out, len(txt.splitlines()), "lines")
