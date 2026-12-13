# 31 — LaTeX Build and Validation Record (IEEE model-paper template)

**Date:** 2026-12-13. **Status:** local build complete and validated; presented for approval.

**Not done yet**
- **Overleaf has not been modified**: transfer waits for your approval of the PDF (doc 28R, R1).
- Nothing is committed or pushed.

**Authority**
- Formatting: the Overleaf model paper and class files (doc 29), applied per the revised plan (doc 28R).
- Content: the G10 manuscript (`paper/PHYTOQ_MANUSCRIPT_DRAFT.md`) and its verified outputs (doc 30).

---

## 1. Deliverables (all untracked, in the working tree)

| Path | Content | SHA-256 (first 16) |
|---|---|---|
| `paper/ieee_latex/main.tex` | The paper: the sample's preamble and front-matter order; G10 content; 37 references | `1d8a430d79ba2b2d` |
| `paper/ieee_latex/main.pdf` | Compiled paper: **12 pages**, 576 × 782.93 bp | `2ae29b1717866a21` |
| `paper/ieee_latex/figures/*.pdf` | 5 vector figures (§3) | listed in §3 |
| `paper/ieee_latex/ieeeaccess.cls`, `IEEEtran.cls`, `logo.png`, `notaglinelogo.png`, `bullet.png` | Template files, **copied unchanged** (identical to the Overleaf project; checksums in `TEMPLATE_FILES_SHA256.txt`) | see file |
| `paper/ieee_latex/validation_report.json` | Full output of the validation script (§6) | — |
| `scripts/recovery_v2/make_paper_figures_ieee.py` | New figure script (reads the saved G10 source CSVs) | — |
| `scripts/recovery_v2/check_latex_against_g10.py` | New read-only validation script | — |

**Build**
- `pdflatex` three passes (MiKTeX).
- The local build of the untouched template reproduces Overleaf's output exactly (doc 29). **This document has not yet been compiled on Overleaf.**

## 2. Reference gaps resolved (doc 30, §9 / M1, M3, M5)

| Item | Resolution | Source (fetched 2026-12-13) |
|---|---|---|
| Full author lists (template rule "use them all", R8) | Completed for all 7: Karisto (8), Zenkl 2022 (8), Roberts (14), Cerezo (11), Koh (23), Paszke (21), Bergholm (68) | Crossref API; PMLR page metadata; NeurIPS BibTeX; arXiv abstract page |
| Bowles et al. 2024 | arXiv shows **no journal reference**, so it is cited as the arXiv preprint | arXiv abstract page |
| Paszke et al. 2019 pages | The official NeurIPS record lists **no pages**, so it is cited with volume and URL | NeurIPS BibTeX |
| Efron & Tibshirani 1993 publisher | Cited as the DOI registrant records it: Boston, MA, USA: Springer US, 1993. *(The verified record's caveat about Chapman & Hall remains; authors may prefer the other imprint.)* | Crossref |
| Journal abbreviations | Crossref `short-container-title` with ISO 4 periods added (e.g., "Nat Commun" becomes "Nat. Commun."). Where Crossref gives none or only the full title, the **full title** is used (e.g., Fungal Genetics and Biology; J. R. Stat. Soc. B titles; Plant Disease). "Statist. Med." is used for both *Statistics in Medicine* entries. | Crossref |
| Months | Taken only from Crossref print or issue dates; omitted for online-only records. **Cox 1972 month omitted**: Crossref's 1972-01-01 looks like a placeholder for issue 2. | Crossref |
| Event-defining processing code (M2) | **Still uncited.** The G10 wording is kept ("published processing code", Supplementary §S0). No reference was invented. | — |
| MeteoSwiss terms (M4) | **Still unverified**; stated as such in the data statement | — |

**Format applied:**
- the template's §IX patterns;
- all author names;
- `DOI: ...` (the online-journal pattern);
- "Art. no." for article-numbered journals (sample [32]);
- bibliography order = order of first citation (verified).

## 3. Figures (R7)

| Paper figure | G10 figure | Width | File (SHA-256, first 16) |
|---|---|---|---|
| Fig. 1 Event timing | Fig. 1 | one column (3.29 in) | `fig_event_timing.pdf` (`0f109cfbfae1fb04`) |
| Fig. 2 Registered contrasts | Fig. 2 | one column | `fig_primary_contrasts.pdf` (`9fe99b040538bde3`) |
| Fig. 3 Quantum vs classical | Fig. 3 | page width (6.99 in) | `fig_quantum_vs_classical.pdf` (`efb30b5574f001f2`) |
| Fig. 4 Sensitivity | **Fig. 5** | one column | `fig_sensitivity.pdf` (`b4157e59d52c5c43`) |
| Fig. 5 Reliability | **Fig. 4** | page width | `fig_reliability_3day.pdf` (`921ea03bfdf49bba`) |

**Data**
- Read from the saved G10 source CSVs in `paper/figures_recovery_v2/`, unchanged.
- The Fig. 1 heading means come from the same Stage C metadata loader as the G10 script: 148.88 and 156.78, matching G10's 148.9 and 156.8.

**Presentation changes (template rules, doc 29 §3.11)**
- vector PDF at the final width;
- Arial 8 pt, fonts embedded;
- no titles inside the graphics (the text moved to captions or body);
- panel labels (a)–(c) in 8 pt Times below the panels;
- axis labels in words;
- the reliability legend moved above the panels.

**Wording.** The Fig. 4 row labels use the G10 "event" terminology instead of the legacy "onset" (e.g., "event dated at first counted image"), and "treatment 0FI1 only" became "main treatment only", the G10 §5.4 wording.

**Numbering.** Figures 4 and 5 are swapped relative to G10, so that numbering follows first citation (doc 30, I2).

## 4. Template-driven decisions made during the build

| # | Finding or decision | Basis |
|---|---|---|
| T1 | **Italics do not render in body text** with this class. `\emph` prints upright Times, because the class's invalid `\fontseries{n}` leaves no `T1/ptm/n/it` shape (the same warning as the sample). G10's run-in italic lead-ins would therefore be invisible. | Measured in the PDF (`NimbusRomNo9L-Regu` for `\emph` text); doc 29 §10 |
| T2 | The lead-ins were therefore restructured with constructs **demonstrated by the sample**: level-C `\subsubsection` headings ("1) …") in Methods F–G and Results A, B and E; the Limitations as an `itemize` list (as in the sample's §IX). Content unchanged. | Sample §IV-A and §IX |
| T3 | **Page-width figure captions are single-line in this class**: `\@makecaption` sets them in `tabular{l}`, so they cannot wrap. The template's wide figure has a one-line caption. The Fig. 3 and Fig. 5 captions were shortened to one line, and their remaining caption text (CI type, markers, bands, bins) moved into the body sentence that cites them. | `ieeeaccess.cls` caption code; sample p. 4 |
| T4 | Equation (1) is set with `align` (two lines, one number), because the single-line form overran the column by 36 pt | Template §I-D allows `align` |
| T5 | Tables: standard `table` / `table*` with captions above, `\hline`, and lettered notes. Narrow numeric cells put each CI on its own line (`\newline`). The Tables 6 and 7 of G10 are combined as one table with panels (a) and (b), all values kept. G10's validation-design table became one paragraph. | Sample table; doc 28R §B.6 |
| T6 | The only remaining overrun is the **template's own** 9.27 pt title-block box (the sample shows the same at its `\maketitle`) | Overleaf and local logs of the sample |

**Table numbering (G10 → LaTeX; the class prints "TABLE n")**

| G10 | LaTeX |
|---|---|
| 1 | 1 |
| Covariate sets (unnumbered) | 2 |
| 2 | 3 |
| 3 | 4 |
| 4 | 5 |
| 5 | 6 |
| 6 + 7 | 7 (a) / (b) |
| 8 | 8 |

## 5. Content conversion notes (no results changed)

- **Abstract:**
  - rewritten as one paragraph of **242 words** with no abbreviations, citations or equations;
  - contains the outcome definition, cohort, 60.8% / 80.1%, the 0.147 estimate (95% CI 0.074 to 0.215, not statistically supported), and the three diagnostic results;
  - also states forward forecasting not established, cross-season failure, heading (40.4%), and the quantum result.
  - Three G10 abstract CIs (R − R42 +0.009; C1 −0.000; ≥ 100-px +0.008) are reported in the body (§V-B) rather than the abstract, to meet the template's 250-word limit; their body checks pass (§6).
- **Bullets → prose; G10 structure and order kept.** Abbreviations are defined at first use in the body.
- **Data and code statement.** Updated only for changed facts (doc 25): branch `main`, commit `ac4dc84`, repository currently private, with a bracketed placeholder for the public release identifier.
- **Placeholders (marked `[...]`):**
  - author names and affiliations (`\author`, `\address`);
  - the running-head surname;
  - the Acknowledgment;
  - the release identifier.
  - Not used (author-supplied; omitted by default): `\corresp`, `\tfootnote`, biographies.
- **Index terms (proposed):** Cross-validation, image analysis, interval censoring, plant phenotyping, quantum machine learning, survival analysis (alphabetical).

## 6. Validation results (`scripts/recovery_v2/check_latex_against_g10.py` → `validation_report.json`)

| Check | Result |
|---|---|
| Compile | **0 errors**; no undefined references or citations; only the template's own 9.27 pt title-block overrun |
| Page count / size | **12 pages**; 576 × 782.93 bp (identical to the sample) |
| Template files | All 5 unchanged (SHA-256) |
| Preamble | Exactly the sample's packages (`cite`, `amsmath`, `amssymb`, `amsfonts`, `algorithmic`, `graphicx`, `textcomp`); no `hyperref`, `eqnarray`, font-size or spacing commands |
| Front matter | Abstract 242 words (150–250 ✓), one paragraph ✓, no abbreviations ✓, no citation or display maths ✓; index terms alphabetical ✓; both placed before `\maketitle` ✓; `\titlepgskip=-15pt` ✓; `\markboth` ✓; `\PARstart` ✓; `\EOD` last ✓ |
| Fonts | All fonts embedded (`pdffonts`) |
| Figures and tables | Numbered in order of first citation (figures 1–5, tables 1–8) ✓ |
| References | 37 `\bibitem`; 0 undefined; 0 uncited; bibliography in citation order ✓ |
| **Forward number check** (the 96 checks recomputed from saved outputs by the G10 script) | **93 / 96** found, in order, within one LaTeX row or paragraph. The 3 not found are the abstract-only CIs (§5); the same numbers pass in the body. |
| **Reverse number check** | **0** numbers in the LaTeX body are absent from G10, apart from 4 listed exceptions: 173 and 283 (event counts from G10's Fig. 1 panel titles); "0.05" (marker rule from the G10 figure texts); "10" (bins, from the G10 Fig. 4 caption) |
| Nine scientific boundaries | **All 9 present** |
| Restricted terms | All occurrences (pre-symptomatic 4, early-warning 2, quantum advantage 1, external validation 4, infection 6, forecast 8, lesion-free 1, onset 2) are negations, disclaimers or design descriptions, as in G10 (contexts in the JSON) |
| Visual | Every page inspected. The title block, headings (I. / A. / 1)), captions ("FIGURE n." / "TABLE n."), references (7.6 pt, hanging labels) and the end mark match the sample. Page 12's right column is free (room for biographies if required). |

## 7. Open items before Overleaf transfer or submission

| # | Item | Owner |
|---|---|---|
| 1 | Author names, affiliations, emails; corresponding author; funding; Acknowledgment; biographies and photos if required | Authors / faculty (doc 30, U1–U7) |
| 2 | Running-head surname and short title (proposed: "Colour Features and Time to Lesion Detection") | Authors |
| 3 | Code release identifier, or the decision to keep the repository private | Authors (U8) |
| 4 | Faculty answers: placeholders (`\history`, `\doi`, logos, footer); Arabic table numbering; the all-names reference rule (Bergholm lists 68 names); BibTeX; page-count definition | Faculty (doc 29 §15) |
| 5 | Uncited event-defining processing code; MeteoSwiss terms | Authors |
| 6 | Overleaf transfer route (R1): replace the sample in the project root, or create a new root file | You |
| 7 | Compile on Overleaf (TeX Live 2026) and re-run the §6 checks there | After transfer |
