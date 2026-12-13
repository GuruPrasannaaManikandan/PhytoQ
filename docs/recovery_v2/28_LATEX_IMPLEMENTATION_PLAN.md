# 28 — LaTeX Implementation Plan (IEEE template provided in Overleaf)

**Date:** 2026-12-13. **Status:** plan for approval. Nothing has been written to Overleaf, the manuscript or Git.

**Objective (as instructed)**
- Typeset the verified G10 manuscript (`paper/PHYTOQ_MANUSCRIPT_DRAFT.md`) in the IEEE template provided in the Overleaf project.
- Use the template's sample as the formatting authority.
- Make no change to results or claims.
- Stay within 12 pages.
- Validate the compiled PDF.

**Out of scope:** venue and publication-process questions (handled by the faculty member).

---

## 1. The exact template (from doc 27 §1–§3)

| Item | Value |
|---|---|
| Overleaf project | `6b1b90ccb0d4eb0066471322` ("Preparation of Papers for IEEE Transactions on Quantum Engineering (March 2020)") |
| Entry point | `tqe.tex` → `\documentclass{ieeeaccess}` → `\LoadClass{IEEEtran}` (V1.8b) |
| Class files | `ieeeaccess.cls` (949 lines), `IEEEtran.cls` (6,348 lines). Identical to `TQE_Template.zip`. **Used unmodified.** |
| Assets | `logo.png`, `notaglinelogo.png` (headers), `bullet.png` (`\EOD`), `a1–a3.png` and `fig1.png` (examples, to be replaced) |
| Packages in the sample | `cite`, `amsmath`, `amssymb`, `amsfonts`, `algorithmic`, `graphicx`, `textcomp` |
| Page / text block | 203.2 × 276.2 mm (576 × 782.93 pt); two columns of 85.29 mm, gap 6.95 mm; text height 672 pt |
| Compiler | pdfLaTeX. Overleaf uses TeX Live 2026. **A local MiKTeX build of the untouched template reproduces Overleaf exactly**: 8 pages, same page size, same single error (`0x97` byte, line 537), same font-substitution warnings. |

## 2. Template conventions to follow, and how each is applied

| Element | Template authority (sample or class) | Application in PhytoQ |
|---|---|---|
| Preamble | The sample's package list, `\BibTeX` definition | Kept as is. **No extra packages are planned.** If one becomes unavoidable, it will be named and justified in the build record. |
| History / DOI | `\history{Date of publication xxxx 00, 0000, ...}`, `\doi{10.1109/TQE.2020.DOI}` | Placeholders kept verbatim; the publisher fills them (Q5) |
| Title | `\title{}` in sentence/title case; no formulas; no "(Invited)" | The author-selected G10 title, unchanged |
| Authors | `\author{\uppercase{First A. Author}\authorrefmark{1}, \IEEEmembership{...}}`; `\address[n]{}`; `\corresp{}`; `\tfootnote{}` (funding) | Filled from the author details you supply (Q1); otherwise marked placeholders |
| Running heads | `\markboth{Author \headeretal: short title}{...}` | First author's surname + `\headeretal` + a short title |
| Abstract | `abstract` environment. Template rules: **150–250 words**, one paragraph, self-contained, **no abbreviations, footnotes, references, displayed equations or tables**; 3–4 keyword phrases | Rewritten from the 470-word structured G10 abstract to ≤ 250 words, keeping every boundary statement (§5) |
| Index terms | `keywords` environment, **alphabetical**, comma-separated | Proposed: *Image analysis, interval censoring, plant phenotyping, quantum machine learning, survival analysis* (your approval) |
| Title page | `\titlepgskip=-15pt` then `\maketitle` | As in the sample |
| Headings | `\section` (level A, Roman numeral, uppercase), `\subsection` (B), `\subsubsection` (C), `\paragraph` (D); `\label{sec:...}` | §3 hierarchy; no deeper than level C |
| First paragraph | `\PARstart{T}{his}` drop cap | Used in the Introduction |
| Equations | `equation` / `align`, numbered, `\eqref{}`; no `eqnarray`; punctuated; symbols defined; "(1)", not "Eq. (1)" | The five G10 display equations become (1)–(5) |
| Figures | `\Figure[t!](topskip=0pt, botskip=0pt, midskip=0pt)[opts]{file}{caption\label{}}`; caption below; no caption or border inside the image; "Fig." in text | Every figure uses `\Figure`. **Class detail:** it picks `figure` only if the image is *narrower* than `\columnwidth`, so column figures use `[width=0.98\columnwidth]` and page-width figures `[width=\textwidth]`. |
| Figure graphics rules | Colour ≥ 300 dpi, line art ≥ 600 dpi or vector (EPS/PDF); fonts Times / Helvetica / Arial, embedded; labels 8–10 pt; axis labels in words with units; subfigure labels (a), (b) centred below in 8 pt | Figures regenerated to comply (§6, decision Q2) |
| Tables | Sample form: `table` (or `table*`), `\caption` **above**, then `\label`, then `tabular`; `\hline`; vertical lines optional; table notes as `\multicolumn` rows with superscript letters; "Table" never abbreviated | All tables in this form |
| Table numbering | The class prints `TABLE 1` (Arabic); the sample text says Roman | **The class is followed** (not modified). Recorded as an inherent template inconsistency. |
| Citations | `\cite{}` (the `cite` package): numeric, on the line, inside punctuation; "[3]", not "Ref. [3]" | Every APA in-text citation converted; numbered in order of first citation |
| Bibliography | The sample uses a hand-written `thebibliography` in IEEE style (initials before surname; abbreviated journal titles; vol., no., pp., month, year; DOI) | **`thebibliography` exactly as in the sample**, generated only from `paper/REFERENCES_VERIFIED_recovery_v2.md`. No `.bst` is introduced. |
| Footnotes | To be avoided except the first-page footnote | None used |
| Acknowledgment | `\section*{Acknowledgment}` (singular, American spelling), after any appendix | Content from you (Q4) |
| Biographies | `IEEEbiography[{\includegraphics[width=1in,height=1.25in,clip,keepaspectratio]{photo}}]{Name}`; or the `IEEEbiographynophoto` environment | From the author details (Q1); otherwise placeholders |
| End mark | `\EOD` after the last biography; **required**, or the class raises an error | Included |
| Writing conventions (sample text) | Define abbreviations at first use, even if defined in the abstract; serial comma; no contractions; "data" plural; zero before decimals; ranges "7–9"; "whereas" for contrast; SI units; first person allowed | Applied in the prose conversion |

**Template defects that are not ours to fix** (left untouched and recorded in the build record):
- the Formata/Giovanni font maps are missing, so fonts are substituted;
- `\fontseries{n}` warnings;
- logo filename case (`Logo.png` versus `logo.png`), which Overleaf resolves;
- the declared `lineno` option does nothing.

## 3. Paper structure in the template's heading hierarchy

The G10 order and content are preserved. Sections are merged only where the G10 numbering has no IEEE equivalent.

| Level A section | Level B subsections | From G10 |
|---|---|---|
| — Title block, Abstract, Index Terms | — | Title, Abstract |
| I. Introduction | (contributions as an enumerated list, as G10) | §1 |
| II. Related Work | A. Wheat disease phenotyping; B. Image-based plant disease modelling; C. Survival modelling with interval censoring; D. Multimodal learning, generalisation and inference; E. Quantum machine learning and feature maps | §2 |
| III. Dataset | A. Source; B. Event definition; C. Mask classes; D. Cohort; E. Damage present at the origins (Table 1); F. Event time; G. Labels for discrimination metrics | §3 |
| IV. Methods | A. Survival model (eqs. (1)–(5)); B. Covariate sets (table); C. Healthy-pixel features; D. Simulated quantum heads; E. Validation design; F. Statistics; G. Forward chaining, heading time and event definitions | §4.1–4.7 |
| V. Results | A. Covariate comparison; B. What the image signal reflects; C. Simulated quantum circuits; D. Robustness of the estimate; E. Cross-season transfer and heading-relative time; F. Forward chaining within a season | §5.1–5.6 (G10 order kept) |
| VI. Discussion | A. What the colour features capture; B. What the results do not show; C. Inference; D. Time; E. Deep embedding; F. Quantum circuits; G. Methodological lessons | §6 |
| VII. Limitations | (prose paragraphs; every G10 item kept) | §7 |
| VIII. Conclusion and Future Work | — | §8 |
| — Data and Code Availability (`\section*`) | — | G10 "Data and code availability", **updated only for facts that changed**: the branch `recovery/full-scientific-remediation` is retired and the work is on `main` (doc 25). Wording to be approved (Q4). |
| — Acknowledgment (`\section*`) | — | new (Q4) |
| — References | — | 37 references |
| — Biographies, `\EOD` | — | new (Q1) |

## 4. Fitting into 12 pages

The budget is doc 27 §8: about 6,000 words of prose plus a ≤ 250-word abstract, 4–5 figures and 8 tables (references and biographies counted inside the 12 pages).

**How G10 is reduced without removing results**
- Bulleted Markdown becomes compact prose.
- The validation-design table becomes one sentence (its three names are kept).
- Tables 6 and 7 (cross-season and heading) are set as one table with two panels, with every value kept.

**Figure 2 (registered contrasts)**
- It plots the same 13 contrasts as Table 2.
- **Default:** keep it in the paper.
- **First fallback if the build exceeds 12 pages:** move it to the supplement, where it remains available, and keep Table 2 in the paper.

**Further fallbacks (each needs your OK at the time)**
1. Set the reliability figure (Fig. 4) at reduced height.
2. Move Table 2 rows 10–13 (penalty and baseline-variant contrasts, all non-significant) to the supplement, with one sentence in the text stating them.

**Never:** reduce font sizes, margins or spacing, or modify the class.

**Supplement:** not typeset in this phase. It remains `paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md` and is cited as "Supplementary Material". A typeset supplement can follow as a separate task.

## 5. Content-preservation controls

1. **Numbers:**
   - Every number in the `.tex` is checked against G10 by a new verification script, `scripts/recovery_v2/check_latex_against_g10.py` (read-only).
   - It extracts numbers from the `.tex` and matches each to the G10 manuscript.
   - The 96 numbers already verified against the outputs by `check_manuscript_numbers_g10.py` must all be present.
2. **Claims:** each paragraph is converted from its G10 source without adding claims. Restricted terms are scanned and reported in context. These include pre-symptomatic, early warning, forecast, onset, infection, quantum advantage, external validation, significant and lesion-free.
3. **Boundaries:** the nine scientific boundaries (doc 27 §11) are checked one by one in the abstract, Results, Discussion, Limitations and Conclusion.
4. **Abstract:** the condensation keeps:
   - the outcome definition;
   - the cohort sizes;
   - 0.147 (95% CI 0.074–0.215), not statistically supported;
   - R ≈ R42;
   - the null result in origins without lesion-class pixels;
   - the null result under the ≥ 100-pixel event;
   - forward chaining not established;
   - heading unavailable at 40.4% of origins;
   - no circuit better than its matched classical control.

   The abbreviations (RGB, CI and others) are spelled out, as the template requires.

## 6. Figures

| Paper figure | Source (G10) | Width | Required change for template compliance |
|---|---|---|---|
| Fig. 1 Event timing by season | `fig1_onset_timing_by_season` | column | Remove the in-image panel titles (move them to the caption); Times or Helvetica fonts |
| Fig. 2 Registered contrasts | `fig2_primary_contrasts` | column | The in-image title (inference caveat) moves to the caption |
| Fig. 3 Quantum versus classical | `fig3_quantum_vs_classical` | page | `suptitle` to the caption; panel labels (a) and (b) below the panels |
| Fig. 4 Reliability | `fig4_reliability_H3` | page | Panel labels (a)–(c); currently 279 dpi at page width |
| Fig. 5 Sensitivity | `fig5_sensitivity_RGB_gain` | column | Title to the caption |

**Problem:** the existing PNGs (200 dpi, titles drawn inside the images) do not meet the template's graphics rules.

**Plan (decision Q2)**
- Write a new figure script, `scripts/recovery_v2/make_paper_figures_ieee.py`, that reads the **same source CSVs** in `paper/figures_recovery_v2/`.
- It reproduces the same plots with the same data and encodings.
- Output: **vector PDF** at the final size, with the template's fonts and panel labels.
- No titles inside the images.
- The existing generator and PNGs stay unchanged.

**Citation order:** G10 cites Fig. 5 (§5.4) before Fig. 4 (§5.6). The template's citation-order numbering will renumber them, with captions unchanged.

## 7. References

- **Source:** the 37 references cited in G10. Each `\bibitem` is built from the verified record in the sample's IEEE format:
  - initials before surnames;
  - all authors up to six, otherwise the first author plus *et al.*;
  - title in quotation marks, sentence case;
  - abbreviated journal title in italics;
  - vol., no., pp., month, year;
  - DOI.
- **Journal abbreviations:** each will be taken from an authoritative abbreviation list (ISO 4 / LTWA or the journal's own abbreviation) and logged. Any abbreviation that cannot be confirmed is written in full rather than guessed.
- **Carried forward as open items from doc 27 §10; no new reference will be invented:**
  - Bowles 2024: arXiv versus a possible published version;
  - Efron & Tibshirani: publisher;
  - Paszke 2019: pages;
  - the event-defining processing code: no verified citation yet, so the G10 wording is kept without a new reference;
  - the MeteoSwiss source.

## 8. Build and transfer workflow

1. **Local build:**
   - Folder: `paper/ieee_latex/` in the working tree. Untracked; **no commit or push**.
   - Contents:
     - `main.tex`, preserving the sample's preamble and front-matter order;
     - copies of the Overleaf `.cls` files and logos;
     - `figures/`.
   - Compile: local MiKTeX `pdflatex` ×2, which has parity with Overleaf as shown in §1.
2. **Validation** (§9) on the local PDF.
3. **Overleaf** (only after you approve the validated PDF and choose a transfer route, Q3):
   - **(a)** I add the new files to the open Overleaf project in the browser pane (new `.tex` and figure files; the main document set to the new file), leaving the template files in place;
   - **or (b)** I give you a zip, and you upload it to Overleaf yourself.
4. **Final check:** recompile on Overleaf and repeat the §9 checks on Overleaf's PDF.

## 9. Validation of the compiled PDF

| Check | Pass condition |
|---|---|
| Compile | 0 LaTeX errors; no undefined references or citations; no overfull box over 1 pt in our content; only the template-inherent font warnings |
| Page geometry | Page size 576 × 782.93 pt; two columns; class fonts and sizes unchanged (no `\fontsize`, `\small` or spacing hacks in our source) |
| Page count | **≤ 12 pages**, including references and biographies |
| Front matter | Title, authors, addresses, corresponding-author line, funding footnote, abstract (word count 150–250, one paragraph, no abbreviations, citations or equations), alphabetical index terms |
| Structure | Level A–C headings only; section order as in §3; Acknowledgment singular; `\EOD` present |
| Figures | All via `\Figure`; captions below; "Fig." cross-references resolve; numbered in citation order; vector or ≥ 300/600 dpi; fonts embedded (`pdffonts`) |
| Tables | Captions above; numbered in citation order; notes lettered; no table wider than its column or page |
| Equations | Numbered (1)–(5); referenced with `\eqref` |
| Citations / references | Every `\bibitem` cited and every `\cite` defined; IEEE format; 37 entries matching the verified record |
| Content | `check_latex_against_g10.py` passes (all 96 verified numbers present; no number absent from G10); restricted-term report; nine-boundary checklist |
| Visual comparison | Side-by-side page images of our PDF against the template sample (`TQE.pdf` / Overleaf output): title block, headings, captions, references and biographies match the sample's appearance |
| Record | `docs/recovery_v2/29_LATEX_BUILD_AND_VALIDATION_RECORD.md` with all results |

## 10. Steps

| # | Step | Output |
|---|---|---|
| 1 | Create `paper/ieee_latex/` with the template files copied unchanged; record checksums | Template baseline |
| 2 | Regenerate figures as vector PDFs (if Q2 approved) | `paper/ieee_latex/figures/*.pdf` |
| 3 | Write the front matter and abstract; then Sections I–VIII; tables; equations | `main.tex` |
| 4 | Write `thebibliography` from the verified record | References |
| 5 | Compile locally; fix layout within the template rules; measure pages; apply the §4 fallbacks only with your OK | PDF |
| 6 | Run all §9 checks; write doc 29 | Validation record |
| 7 | Present the PDF to you for approval | — |
| 8 | Transfer to Overleaf by the chosen route; recompile and re-check there | Overleaf project |

## 11. Decisions needed before starting

| # | Decision | Default if you agree |
|---|---|---|
| Q1 | Author names, IEEE membership grades, affiliations and emails, corresponding author, funding text, biographies and photos | Marked placeholders until supplied |
| Q2 | Regenerate the five figures as template-compliant vector PDFs from the existing data (new script; the old script and PNGs untouched) | Yes |
| Q3 | Overleaf route: (a) I add the files in the browser pane, or (b) you upload a zip | (a), after you approve the PDF |
| Q4 | Acknowledgment text and the update of the data and code statement (facts in §3) | Placeholder acknowledgment; data statement updated only for the retired branch |
| Q5 | Keep the template's `\history` and `\doi` placeholders and the TQE running-header text untouched | Yes, keep untouched |
| Q6 | Spelling: keep the G10 British spelling (the title uses "colour"), applying only the template's punctuation conventions | Yes |
| Q7 | Index terms in §2 | As proposed |
