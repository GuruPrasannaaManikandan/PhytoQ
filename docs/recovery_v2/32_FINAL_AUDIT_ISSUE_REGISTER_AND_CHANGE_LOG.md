# 32 — Final Scientific Audit: Issue Register, Change Log and Validation

**Date:** 2026-12-13.

**Scope:** the IEEE manuscript (`paper/ieee_latex/main.tex`, identical to Overleaf `main.tex`) and the supplement.

**Constraints**
- No experiment, output, raw data, model bundle or checksum manifest was modified.
- Nothing was committed.

## 1. Issue register (written before any edit)

| # | Issue | Location | Authoritative source checked | Finding | Proposed correction | Supported? |
|---|---|---|---|---|---|---|
| A | Censoring accounting | §III-D; supplement S1 | `stageD/D1_event_censoring_audit.json`; leaf-level recomputation (`run_stageC_models` + `leaf_intervals`) | D1 records `right_censored_leaves: 5`, which counts every non-event leaf. Leaf level: 4 non-event leaves have 5–12 images (right-censored); 1 leaf (`ESWW0090129_8`) has a single image and no interval. Scored leaves = 460 = 456 events + 4 censored. Intervals = 2,018. | State 456 events, 4 right-censored, 1 single-image leaf, 460 scored. The supplement S1 rows double-counted (5 censored + 1 single-image), so split them. | **Yes** |
| B | "Pre-registered" | Contribution 5; §V-C; supplement | Docs 09 Part A, 11 Part A, 12 Part A ("written and frozen before any … computation"); doc 13 finding #11 ("Pre-registration is not verifiable: Part A sections and code are untracked"); doc 09 records preliminary data use before the plan | The plans were **project-internal written analysis plans**, not a formal registry entry | "pre-registered" → "pre-specified". Define "registered" once as "fixed in a written, project-internal analysis plan before fitting (not a public registry)". | **Yes** |
| C | R − cal CI 0.217 vs 0.215 | Table 3 vs abstract and Table 4 | `stageC_comparisons.csv` (primary #3: 0.147001, 0.073868–0.216891, `B_boot` 20,000); `g1_primary_family.csv` GP1 (0.1470, 0.0743–0.2148; requirement 1 B = 2,000, seed 20261211; doc 20 §3) | **Both are valid.** Same estimate and same plot-cluster bootstrap, but a different number of resamples: Stage C registered B = 20,000; G1 requirement 1 B = 2,000. Not a transcription error. All nine G1 contrasts and their classifications match Table 4. | Label B beside each interval: Table 4 note, the abstract, and one explanatory sentence in §V-B | **Yes** |
| D | Quantum implementation clarity | §II-E; §IV-D | `src/models/quantum_layers.py` (PennyLane `default.qubit`, backprop; θ 2 × 4 × 2 + scale/shift 8 = 24 per VQC); doc 08 (two VQCs per attention block = 48; 4 inert last-layer RZ per VQC = 8 of 48); `src/recovery_v2/quantum_surv.py`, `quantum_surv_b.py` (own PyTorch state-vector simulator, same gate sequence, inert RZ removed); `tests/recovery_v2/test_quantum_surv.py` (equal to PennyLane within 1e-12) | The manuscript did not distinguish the original model from the benchmark heads. Near-uniform attention is documented only in the superseded README, so it is **not** added. | Add 2 sentences distinguishing the original PennyLane module (not re-evaluated) from the PyTorch benchmark heads; clarify §II-E | **Yes** (except attention uniformity: not added) |
| E | Net benefit | §IV-F; §V-A | `stageC_binary_metrics.csv` (`nb_t0.2`–`nb_t0.6`); `run_stageC_analysis.py` l.105, 118: NB(model) − max(0, NB(act-on-all)); certain origins; no CI; doc 22 erratum ("0.079 → 0.082 without CI; no practical-value claim") | Computed and saved, but never reported | Report descriptively: H3, threshold 0.4: cal 0.079, R 0.082; R at H5 / H7: −0.008 / −0.027. No CI, no practical-value claim. State the definition in Methods. | **Yes** |
| F | Dataset, cohort, mask classes | §III | D1 JSON; leaf-level check; Supplement S0 | 1,029 / 568 / 461 / 2,023 / 81 verified; event definition verified in source (Issue M) | Fix A; call class 42 the "healthy-leaf label" | **Yes** |
| G | RGB findings | §V-B, Table 4 | `g1_primary_family.csv`, `g1_descriptive.csv`, `g1_decisions.json`, subsets, G4 (recomputed by `check_latex_against_g10.py`, 93/96 plus the 3 abstract-only, all present in the body) | All values match; conclusions correctly qualified | None (C adds the B label) | — |
| H | Forward chaining and heading | §IV-G, §V-E, §V-F, Tables 7–8 | `g3_forward_chaining.csv`, `g3_decision.json`, `g6_heading_vs_calendar.csv`, `g6_decision.json` | All values match; withdrawn Stage D analysis labelled; heading labelled retrospective | None | — |
| I | Event-threshold sensitivity | Table 6 | `g4_sensitivity.csv`, `g4_counts.json` | Matches; the text states that the cohort and timing change | None | — |
| J | Quantum results | §V-C, Fig. 3 | `stageB_comparisons_B20000.csv`; docs 09, 10, 20 | Matches. Post-hoc labelled; resolution defect stated; separable-control and unpenalised-scale caveats present. | Only B (terminology) and D | **Yes** |
| K | Figures | Figs. 1–5 | Source CSVs vs saved outputs (Fig. 2 = `stageC_comparisons` primary; Fig. 3 = `stageB_comparisons_B20000`; Fig. 4 = `D6_sensitivity`; Fig. 5 = `D5_reliability_bins`); all `equals() == True`; Fig. 1: 456 events (173 / 283) | Correct data and not from a withdrawn analysis. Stage D reliability and sensitivity outputs are valid; only D3 forward chaining was withdrawn. | None | — |
| L | Tables | Tables 1–8 | Recomputed by `check_latex_against_g10.py` | All match. Table 8 header readability fixed earlier. | Table 4 note (Issue C) | **Yes** |
| M | Event-processing-code citation | §III-B | Data descriptor [Anderegg & McDonald 2026] Code availability: "An updated version of the code is open-sourced at https://github.com/and-jonas/sympathique-wheat". GitHub API: public, no licence declared. `Processors/SymptomTracker.py` (master): size filters 500 px (l.177) and 1,000 px (l.232), `seg * leaf_mask` (l.235). | A traceable public source exists | Add a software reference (repository, with access date), cited with the data descriptor. References: 37 → 38. | **Yes** |
| N | MeteoSwiss terms | Data and Code Availability | MeteoSwiss Open Data terms of use (opendatadocs.meteoswiss.ch/general/terms-of-use): CC BY 4.0; attribution "Source: MeteoSwiss"; no implied endorsement | Published terms are identified. No separate permission is claimed. Weather data are not redistributed. | Replace "terms to be confirmed" with the published terms and their access date. Repository stays private; the release identifier stays pending. | **Yes** |
| O | IEEE presentation | Whole PDF | Doc 29 checklist; validation script | Template placeholders (logos, `\doi`, `\history`, footer) and author placeholders remain by design | No change; listed for the authors and faculty | — |

## 2. Change log

Applied to `paper/ieee_latex/main.tex` **and** to Overleaf `main.tex` through the editor's find-and-replace. The two files are identical: 66,402 characters, content hash 2801939482, checked in both after the final edit.

| # | Issue | Location | Change |
|---|---|---|---|
| 1 | A | §III-D | "456 … and 5 were right-censored; one leaf had a single image …" → "456 leaves reached the event and 5 did not: 4 were right-censored after two or more images, and 1 had a single image and contributes no likelihood interval. The scored cohort is therefore 460 leaves (456 events, 4 right-censored)." |
| 2 | B | Contribution 5 | "pre-registered" → "pre-specified" |
| 3 | B | §V-C | "291 pre-registered comparisons" → "291 pre-specified comparisons" |
| 4 | B | §IV-F | Added the definition: "registered" / "pre-specified" = fixed in a written, project-internal analysis plan before fitting; not a public registry |
| 5 | C | Table 4 note b | Added "($B = 2{,}000$)" |
| 6 | C | Abstract | "… 0.074 to 0.215" → "…, 2,000 resamples" (abstract 244 words) |
| 7 | C | §V-B | Added: GP1 interval (0.074, 0.215; B = 2,000) differs from Table 3 contrast 3 (0.074, 0.217; B = 20,000) only through the number of resamples |
| 8 | D | §II-E | "The simulations … legacy model …" → "The benchmark simulations used PyTorch; the original PhytoQ model used PennyLane" |
| 9 | D | §IV-D | Added: the original model (two 4-qubit PennyLane `default.qubit` circuits, 24 parameters each, 48 per block, 8 inert last-layer RZ angles; not re-evaluated); the benchmark heads reuse its gate sequence without the inert gates; own PyTorch simulator, matching PennyLane to 10⁻¹² in unit tests |
| 10 | E | §IV-F | Net-benefit definition (relative to the better of act-on-all / act-on-none; thresholds 0.2–0.6) |
| 11 | E | §V-A | Added: NB at threshold 0.4, H3: 0.079 (cal), 0.082 (R); R at H5 / H7: −0.008 / −0.027; no CI; descriptive; no practical-value claim |
| 12 | F | §III-C | "healthy leaf (42)" → "healthy-leaf label (42)" |
| 13 | M | §III-B; references | Cites the processing code [38] together with the data descriptor that identifies it. New [38]: "sympathique-wheat," GitHub repository (user and-jonas), accessed Dec. 13, 2026. **References: 37 → 38.** |
| 14 | N | Data and Code Availability | "terms … to be confirmed" → "not redistributed; MeteoSwiss publishes its open data under CC BY 4.0 with the attribution 'Source: MeteoSwiss' (terms accessed 13 Dec 2026)". Repository-private wording and the release placeholder are unchanged. |
| 15 | O | §IV-D | `\texttt{default.qubit}` → plain text. The typewriter font raised a new `T1/pcr` font warning under the template's font series. Warnings are back to the template baseline of 4. |
| 16 | A, B | Supplement S1, S10 | S1: "Right-censored 5" + "single image 1" (double count) → non-event 5 = 4 right-censored + 1 single-image; scored 460; a note on the D1 field. S10 heading "pre-registered protocols" → "pre-specified analysis plans", plus the definition. |

**Earlier in the same session** (doc 31 addendum): Table 8 header line breaks; "Test prevalence" column +8 pt.

**Not changed:**
- figures (all five verified against saved outputs; Issue K);
- tables other than the Table 4 note;
- any experimental output, raw data, checksum manifest or historical document;
- `paper/PHYTOQ_MANUSCRIPT_DRAFT.md` (the G10 record). Its "5 were censored" wording is superseded by entry 1 here.

**New verification code:** `check_latex_against_g10.py` now verifies the net-benefit values against `stageC_binary_metrics.csv` and the 10⁻¹² tolerance against the unit test.

## 3. Final validation

| Check | Result |
|---|---|
| Overleaf compile (pdfLaTeX, TeX Live 2026) | **12 pages; 0 errors; 4 warnings** (template baseline: 3 missing font shapes + substitution notice); overfull boxes only the template's own title-block and header ones |
| Overleaf PDF content (text layer of the newly compiled PDF) | All corrections present; "pre-registered" absent; 5 figures, 8 tables, equations (1)–(5), references to [38]; no "??" or "[?]" |
| Local validation (`validation_report.json`) | 12 pages; 0 errors; fonts all embedded; figures and tables in citation order; 38 references, none undefined or uncited, in citation order; 9/9 boundaries; abstract 244 words; template files unchanged |
| Numbers | Forward 93/96 (the 3 misses are G10 abstract-only CIs, present and passing in the body); reverse 0 unexplained (new values verified against their sources) |
| Figures | All 5 source CSVs equal to the saved outputs; plotted by `make_paper_figures_ieee.py`; vector, fonts embedded |

## 4. Unresolved items (need authors or faculty)

1. Author names, affiliations, emails, corresponding author, running-head surname, Acknowledgment.
2. Template metadata kept as supplied: TQE logos, `\doi{10.1109/TQE.2020.DOI}`, `\history{…}`, footer "VOLUME 4, 2016" (class-fixed). No DOI or date invented.
3. Code release: the repository is private; the public-release identifier is a marked placeholder. Code reference: `main` = `ac4dc84` (`870e287` is a superseded pre-amend commit).
4. The software reference [38] has no licence declared on GitHub. The citation is a pointer to code, not a reuse claim; the authors may prefer to cite a tagged release if the maintainers publish one.
5. Efron & Tibshirani 1993: cited as the DOI registrant lists it (Springer US). The record notes a Chapman & Hall imprint.
6. Faculty choices: Arabic versus Roman table numbering; the all-names reference rule (PennyLane lists 68 names); whether the 12 pages include the references.

## 5. Addendum — reference corrections [18] and [38] (2026-12-13)

**Scope:** only two `\bibitem` lines changed (diff: source lines 505 and 545). Local and Overleaf `main.tex` are identical (66,640 characters, hash 1569388332).

**[18]**
- Added: "[Online]. Available: https://doi.org/10.1002/%28SICI%291097-0258%2819980130%2917%3A2%3C219%3A%3AAID-SIM735%3E3.0.CO%3B2-O" (set with a line break for the column).
- The DOI identifier itself is unchanged.
- The URL was resolved: HTTP 302 to the Wiley article.

**[38]**
- New entry: "J. Anderegg, 'sympathique-wheat,' software repository, v2.0 (commit d580937d47a0083e177c0f9aa3effe22638ee139), GitHub, Jun. 2, 2025. Accessed: Dec. 13, 2026. [Online]. Available: https://github.com/and-jonas/sympathique-wheat".
- **Evidence for the version:**
  - `research/source_links/source_registry.md` and Phase 3 technical documentation v1.1 (§10, OP-09, reference 3) record that the code was inspected from a local clone at commit `d580937`.
  - GitHub API: that commit is `d580937d47a0083e177c0f9aa3effe22638ee139`, authored by Jonas Anderegg on 2025-06-02.
  - The tag `v2.0` points to the same commit, which is also the current master HEAD.
  - The account `and-jonas` has the profile name "Jonas Anderegg".
- **Evidence gap:**
  - The local clone is no longer on disk (it was gitignored).
  - Neither the ETH data record nor the data descriptor states which code version produced the published masks and counts.
  - v2.0 is therefore the version *inspected*, not a proven *production* version.

**Overleaf:** 12 pages; 0 errors; 4 template-baseline warnings. Bibliography [1]–[38] in sequence; §III-B still cites [38]; no unresolved citations.
