# 28R — Doc 28 Review Against Doc 29, and Revised LaTeX Implementation Plan

**Date:** 2026-12-13. **Status:** for approval. No LaTeX was written and Overleaf was not modified.

**Relation to the other documents**
- Doc 28 is left unchanged as the historical record.
- This document **supersedes doc 28** as the implementation plan.
- The formatting authority is the IEEE model paper in the Overleaf project, as analysed in **doc 29**.

---

## Part A — Review of doc 28 against doc 29

**Types:** **INC** inconsistency · **OUT** outdated assumption (mostly venue-specific rules from doc 27, which are out of scope now) · **MISS** missing requirement · **ERR** incorrect interpretation.

| # | Doc 28 location | Doc 28 says | Doc 29 finding (template authority) | Type | Correction in this plan |
|---|---|---|---|---|---|
| A1 | §1 "Entry point"; §8 step 3(a) | Add a new `main.tex` and set it as the main document, leaving `tqe.tex` in place | The template's single entry point is `tqe.tex` (doc 29 §1). Two root documents in one project would leave an obsolete root compiling beside ours. Which file becomes the paper is not defined by the template. | MISS | Decision R1 (§B.10). Default: our paper becomes the project's only root file; the sample `tqe.tex` is kept as reference only after you choose how |
| A2 | §1 "Assets" | `a1–a3.png`, `fig1.png` "to be replaced" | They are sample assets. They are not replaced; our files are added alongside them. Only `logo.png`, `notaglinelogo.png` and `bullet.png` are required by the class (doc 29 §10). | ERR | Sample assets untouched |
| A3 | §2 "History / DOI"; Q5 | Keep placeholders; Q5 also keeps "the TQE running-header text" | The running-head **text** is author-supplied through `\markboth` (doc 29 §3.4). The TQE-specific fixed parts are the **logos**, the **`\doi` placeholder** and the **footer "VOLUME 4, 2016"**, which is hard-coded in the class. | ERR | The running head is our `\markboth`; the logos, `\doi`, `\history` and the footer stay as the template prints them (pending doc 29 Q1) |
| A4 | §2 Abstract; §5.4 | "≤ 250 words" in §5; "150–250" in §2 | The template requires **150–250 words** (a lower bound too), one paragraph, **and 3–4 keyword phrases inside the abstract** (doc 29 §3.5) | INC / MISS | Target 200–250 words; the keyword phrases are checked |
| A5 | §2 Abstract | — | The abstract and index terms must come **before `\maketitle`**, or they are silently lost (doc 29 §3.5, §11 #2) | MISS | Added to the build rules and the validation |
| A6 | §2 Index terms | 5 proposed terms (count taken from IEEE Access / Author Center, doc 27) | The template gives **no count** for index terms; it requires alphabetical order and commas. Its source list (the `keywords@ieee.org` email) is a 2020 instruction (doc 29 §3.6, Q6). | OUT | Alphabetical, comma-separated; the count and vocabulary are confirmed with the faculty |
| A7 | §2 Authors | `\author{\uppercase{...}...}` | The uppercase is applied in the source per author. The sample has a brace slip ("JR."). `\corresp` and `\tfootnote` leave fixed spacing (2 mm / 7 mm) even when empty (doc 29 §3.3). | MISS | One `\uppercase{}` per author; decide whether `\corresp` and `\tfootnote` are used (doc 29 Q4) |
| A8 | §2 Title page | `\titlepgskip=-15pt` "as in the sample" | Correct, but whether it is a fixed value is unresolved (doc 29 Q7) | — | Keep −15 pt unless the faculty says otherwise |
| A9 | §2 Headings | Levels A–D listed | Correct. Also: headings are **uppercased by `\uppercase`**, so no commands, maths or citations in headings (doc 29 §11 #11). Numbering continues after starred sections. | MISS | Plain-text headings only |
| A10 | §2 Figures | `\Figure` with `[width=0.98\columnwidth]` | Correct. Also: `figure*` floats appear at the earliest on the **next page** (sample Fig. 1, p. 3 → p. 4); declare each figure after its first mention, and floats are numbered in source order (doc 29 §3.11, §6). | MISS | Placement rule added |
| A11 | §2 Figure graphics | Fonts Times / Helvetica / Arial | The template list is **Times New Roman, Helvetica, Arial, Cambria, Symbol, embedded**; axis labels in words with units; subfigure labels **(a), (b), (c) centred below in 8 pt Times**; no borders (doc 29 §3.11) | MISS | Figure specification in §B.5 |
| A12 | — | (not mentioned) | Figure file naming (surname + number) is an instruction of the template, apparently for final submission (doc 29 Q10) | MISS | Decision R6 |
| A13 | §2 Tables | Standard `table`; class numbering followed | Correct. Also: the table body prints in **8 pt Times** in the standard environment, whereas the `\Table` macro would print 7 pt sans (not demonstrated). Page-width tables (`table*`) are not demonstrated. The sample table overruns its column by 14.3 pt, so it is not a sizing model (doc 29 §3.12). | MISS | Standard `table` / `table*`; every table checked for overfull boxes |
| A14 | §2 Citations | Numeric; order of first citation | Correct. Also: ranges are written `\cite{a}--\cite{c}` in the sample; the `cite` package is loaded; "Reference [n]" only at the start of a sentence (doc 29 §3.14) | MISS | Added |
| A15 | §7 References | "all authors up to six, otherwise first author + et al." | This is the IEEE Reference Guide rule (doc 27), **not the template's**. The template text says "Use them all; use et al. only if names are not given", yet its example [34] uses "S. Azodolmolky *et al.*" (doc 29 §3.15, Q5). | ERR | Default: follow the template's written rule (all names). This needs the **full author lists**, which the verified record does not hold for 7 references (doc 30 §9). Confirm with the faculty. |
| A16 | §7 References | "DOI" (form unspecified) | The sample uses three DOI forms. The online-journal pattern in §IX is "..., DOI: 10.xxxx/..., [Online]" (doc 29 §3.15). | MISS | Default: the online-journal pattern (`DOI: ...`), consistently; confirm (doc 29 Q5) |
| A17 | §7 References | Journal abbreviations from ISO 4 / LTWA | The template requires abbreviated titles but gives no list | — | Kept: authoritative source or full title, logged |
| A18 | §2 Bibliography | `thebibliography`, no `.bst` | Matches the sample; whether BibTeX is permitted is unresolved (doc 29 Q5) | — | Hand-written `thebibliography` (the sample route) |
| A19 | §2 Footnotes | "avoided except the first-page footnote" | The first-page footnote in the sample is only for virtual special issues; footnotes are discouraged (doc 29 §3.16). The `\tfootnote` funding note is not a footnote. | ERR (minor) | No footnotes |
| A20 | §2 Acknowledgment; §3 | Acknowledgment; doc 27's AI-disclosure requirement was implied | The template requires only the singular American-spelled heading, placed after any appendices. AI disclosure is not a template rule. | OUT | Acknowledgment content is the authors' (R3) |
| A21 | §2 Biographies; Q1 | Biographies with placeholders | The template says authors "**may** include" biographies (doc 29 §3.18, Q3). Doc 27's "required for all authors" came from IEEE Access and is out of scope. | OUT | Decision R2: include only if the faculty requires; otherwise none. Photos 1 × 1.25 in. |
| A22 | §3 | Unnumbered "Data and Code Availability" section | The template demonstrates `\section*` (Acknowledgment, References and Footnotes) but **no data-availability section** | MISS | Decision R4: placement or format to confirm; default: an unnumbered `\section*` before the Acknowledgment (template-consistent form) |
| A23 | §3 order | Conclusion → Data → Acknowledgment → References → Biographies | Template order: body → Conclusion → **Appendices (if any, before the Acknowledgment)** → Acknowledgment → References → Biographies → `\EOD` (doc 29 §2) | MISS | Appendices: none planned |
| A24 | §4 budget | Doc 27 §8 budget: references 1.1 page; biographies 0.4 page assumed required; IEEE Access considerations | Measured on the template: **≈ 890–920 words per full text page** (sample pp. 2 and 5); 34 sample references occupy ≈ 0.75 page; 3 biographies with photos ≈ 0.5 page (doc 29 §14) | OUT | Budget recomputed (§B.8) |
| A25 | §4 | "Never reduce font sizes..." | Consistent with doc 29 | — | Kept |
| A26 | §8.1 | Compile "pdflatex ×2" | Correct (at least 2 passes). Also: **UTF-8** sources (the sample's 0x97 error); no `hyperref` (loaded only under `jtehm`); all three required images present (doc 29 §10–11) | MISS | Added to the build rules |
| A27 | §9 Validation | Front matter "funding footnote" | `\tfootnote` is a title-box note, not a footnote | ERR (wording) | Corrected |
| A28 | §9 Validation | — | Missing checks: abstract and keywords before `\maketitle`; the abstract's lower bound and keyword phrases; `\markboth` present; `\EOD` last; no unclosed list before a `\section` (sample defect, doc 29 §11 #9); headings free of commands; one-column figures < `\columnwidth`; footer and logo placeholders unchanged; `\PARstart` present | MISS | Added (§B.9) |
| A29 | §9 "Record" | Validation record numbered doc 29 | Doc 29 is now the template analysis | INC | The record becomes **doc 31** |
| A30 | §2 Writing conventions | Listed | Complete per doc 29 checklist, except: one space after periods; "7 to 9" or "7–9" (not "7~9"); units SI; "Fig." even at the start of a sentence | MISS (minor) | Full list in §B.7 |
| A31 | Q6 Spelling | Keep British spelling | The template prescribes American conventions in places (the "Acknowledgment" spelling; punctuation inside quotation marks "in American English") but does not mandate American spelling in general | — | Decision R5: British spelling (G10, title "colour") with the template's explicit American items |
| A32 | §2 Algorithms | — | `algorithmic` is loaded but not demonstrated | — | Not needed (G10 has no algorithms) |
| A33 | §1 "Packages" | No extra packages | Correct; any addition must be confirmed (doc 29 Q11) | — | Kept |
| A34 | §6 Figures | Regenerate as vector PDFs | Consistent. Note: regeneration is a Phase 2+ task requiring approval; it was excluded from the analysis phases. | — | Kept as decision R7 |
| A35 | General | Line numbers not mentioned | The `lineno` option is inert (doc 29 Q8) | MISS | No line numbers unless the faculty asks |

**Summary of the review**
- **35 items:**
  - 4 incorrect interpretations (A2, A3, A15, A19), plus 1 wording error (A27);
  - 4 outdated, venue-derived assumptions (A6, A20, A21, A24);
  - 2 inconsistencies (A4, which also omits a requirement, and A29);
  - 16 missing requirements (A1, A5, A7, A9–A14, A16, A22, A23, A26, A28, A30, A35);
  - 8 items that are consistent or neutral (A8, A17, A18, A25, A31–A34).
- **No scientific-content item in doc 28 conflicts with doc 29.** All findings concern formatting, workflow or doc-27 carry-overs.

---

## Part B — Revised implementation plan (follows the IEEE model paper exactly)

### B.1 Authority and scope

- **Formatting authority:** `tqe.tex` and `ieeeaccess.cls` / `IEEEtran.cls` in the Overleaf project, as analysed in doc 29.
- **Content authority:** the G10 manuscript, the supplement and docs 17–23 (inventoried in doc 30).
- **Out of scope:** venue, fees and submission process (handled by the faculty member).

### B.2 Files

- Class files and the three required images, copied **unchanged** (checksums recorded).
- One root `.tex` file, preamble identical to the sample's:
  - `\documentclass{ieeeaccess}` with no options;
  - `cite`, `amsmath`, `amssymb`, `amsfonts`, `algorithmic`, `graphicx`, `textcomp`.
- UTF-8 encoding. No other packages.
- Figure files in the same project.

### B.3 Front matter (exact sample order, doc 29 §13)

1. `\history{...}` and `\doi{10.1109/TQE.2020.DOI}`, verbatim (R1).
2. `\title{What do colour features add to time-to-lesion-detection models? An interval-censored survival analysis of field wheat leaf image sequences, with simulated quantum and classical comparisons}`: the author-selected title, unchanged.
3. `\author{...}`: one `\uppercase{}` per author, plus `\authorrefmark{n}` and `\IEEEmembership{}` where applicable; `\address[n]{... (email: ...)}`.
4. `\tfootnote{...}` and `\corresp{...}`, only if R3 says so.
5. `\markboth{⟨Surname⟩ \headeretal: ⟨Short title⟩}{same}`.
6. `abstract`:
   - 200–250 words, one paragraph;
   - no abbreviations, citations, footnotes, displayed equations or tables;
   - contains 3–4 keyword phrases;
   - written from the G10 abstract with every boundary statement (doc 30 §5).
7. `keywords`: alphabetical, comma-separated.
8. `\titlepgskip=-15pt` then `\maketitle`.

### B.4 Body structure (template heading levels; G10 content and order)

| Level A | Level B (C only where G10 has a third level) | G10 source |
|---|---|---|
| I. Introduction (`\PARstart` on the first word; `\label{sec:introduction}`) | contributions as an enumerated list (closed before the next heading) | §1 |
| II. Related Work | A–E (the five G10 topics) | §2 |
| III. Dataset | A. Source; B. Event; C. Mask classes; D. Cohort; E. Damage at the origins; F. Event time; G. Labels for discrimination metrics | §3 |
| IV. Methods | A. Survival model; B. Covariate sets; C. Healthy-pixel features; D. Simulated quantum heads; E. Validation design; F. Statistics; G. Forward chaining, heading time and event definitions | §4 |
| V. Results | A–F, in G10 order | §5 |
| VI. Discussion | A–G (G10 paragraph groups) | §6 |
| VII. Limitations | — | §7 |
| VIII. Conclusion and Future Work | — | §8 |
| `\section*{Data and Code Availability}` (R4) | — | G10 data statement, updated only for changed facts (doc 30 §11) |
| `\section*{Acknowledgment}` | — | authors (R3) |
| `thebibliography` | — | 37 references |
| Biographies (R2), then `\EOD` | — | authors |

### B.5 Figures (doc 29 §3.11, §6)

- Use `\Figure[t!](topskip=0pt, botskip=0pt, midskip=0pt)[width=...]{file}{caption\label{}}`:
  - one-column width `0.98\columnwidth` (graphics prepared at 3.5 in);
  - page width `\textwidth` (graphics prepared at 7.16 in).
- **Graphics (R7):**
  - vector PDF from the existing source CSVs, with no data change;
  - fonts Helvetica/Arial or Times, embedded; labels 8–10 pt;
  - axis labels in words with units; no titles, captions or borders inside the graphic;
  - panel labels (a), (b), (c) centred below in 8 pt Times;
  - RGB colour that remains legible in greyscale.
- Declare each figure after its first mention. Numbering follows citation order: G10's Fig. 5 becomes Fig. 4, and Fig. 4 becomes Fig. 5.
- Captions: the G10 captions, plus the inference caveats now drawn inside the images (doc 30 §7).
- Text references: "Fig. \ref{}".

### B.6 Tables (doc 29 §3.12)

- Standard `table` / `table*`, in the sample's order: `\caption` first, `\label` after it, then `tabular` with `\hline`.
- Vertical rules optional.
- Notes as `\multicolumn` rows with superscript letters.
- The body in the class default (8 pt Times); no font-size commands.
- Fit to the column or page width (no overfull box).
- The class prints "TABLE 1" (Arabic) (doc 29 Q2).
- The G10 tables:
  - covariate sets;
  - Tables 1–8. **Default:** Tables 6 and 7 combined as one table with two panels and all values; the validation-design table as one sentence.

### B.7 Text conventions (doc 29 §12)

- Define abbreviations at first use in the body, even if defined in the abstract.
- "Fig." always; "Table" never abbreviated.
- Equations "(1)"; "Equation (1)" only at the start of a sentence; `\eqref`.
- Serial comma; no contractions; "data" plural; zero before decimals; ranges "7–9"; SI units; one space after periods.
- Footnotes: none. Headings: plain text.
- Spelling per R5.

### B.8 Page budget (recomputed on the template)

**Measured densities on the template:**
- ≈ 900 words per full text page;
- references ≈ 1,800 words per page at 7.6 pt;
- biographies with photos ≈ 0.17 page each.

| Part | Pages |
|---|---|
| Title block (3-line title, authors, affiliations, 250-word abstract, index terms) | 0.55 |
| Body prose ≈ 6,300 words (G10 length) | 7.0 |
| Equations (5) | 0.2 |
| Tables (covariate sets, 1–5, 6+7, 8) | 1.7 |
| Figures (5) | 1.3 |
| References (37; ≈ 1,200–1,400 words with full author lists) | 0.75 |
| Data statement and acknowledgment | 0.1 |
| Biographies (if required; n authors × 0.17) | 0–0.5 |
| **Total** | **≈ 11.6–12.1** |

**Contingency** (each step needs your OK at the time):
1. Move Fig. 2 to the supplement (it duplicates Table 2).
2. Condense prose (bullets → prose already saves space).
3. Reduce the reliability figure's height.

**Never:** fonts, margins, spacing or class changes.

### B.9 Validation (the PDF is compared against doc 29)

| Area | Checks |
|---|---|
| Build | pdfLaTeX, ≥ 2 passes; 0 errors; no undefined references or citations; only template-inherent warnings (doc 29 §10); no overfull boxes in our content |
| Geometry | 576 × 782.93 bp; two columns; no size, spacing or font commands in our source; class files' checksums unchanged |
| Front matter | Order as in §B.3; abstract 150–250 words with keyword phrases, no abbreviations, citations or equations; index terms alphabetical; both before `\maketitle`; `\markboth` set; `\titlepgskip` as in the sample |
| Structure | Heading levels and numbering as in the sample; plain-text headings; lists closed before headings; Acknowledgment singular; `\EOD` last |
| Figures and tables | `\Figure` used; one-column < `\columnwidth`; captions below figures and above tables; numbered in citation order; embedded fonts (`pdffonts`); ≥ 300/600 dpi or vector |
| References | Every `\bibitem` cited, every `\cite` defined; sample patterns; author-list and DOI rule as confirmed |
| Content | Number check against G10 (all 96 verified numbers present; no number absent from G10); restricted-term report; nine boundaries (doc 30 §5); claim classes (doc 22) |
| Visual | Page images compared with the sample's title block, headings, captions, references and biographies |
| Count | ≤ 12 pages |
| Record | Doc 31 (build and validation record) |

### B.10 Decisions (consolidated from doc 29 §15 and this review; default if no answer)

| # | Decision | Default |
|---|---|---|
| R1 | Front-matter placeholders (`\history`, `\doi`, logos, footer); which file is the project root | Keep the placeholders. Root: replace the sample's content only with your explicit go-ahead at transfer time. |
| R2 | Biographies and photos | None unless the faculty requires them |
| R3 | `\corresp`, `\tfootnote` (funding) and Acknowledgment content | Author-supplied; omitted if not provided |
| R4 | A data and code statement as `\section*` | Yes, before the Acknowledgment |
| R5 | Spelling | British (G10), with the template's American-specific items |
| R6 | Figure file naming (surname + number) | Descriptive names now; rename at final submission if required |
| R7 | Regenerate figures as vector PDFs | Yes (new script; old script and PNGs untouched) |
| R8 | Reference author lists (all names versus *et al.*) and DOI form | All names (the template's text) and `DOI:`, after the full author lists are verified |
| R9 | Table numbering | The class output ("TABLE 1") |
| R10 | Do the 12 pages include references (and biographies)? | Yes (conservative) |

### B.11 Steps (each waits for your approval of the previous phase)

1. Material inventory: doc 30 (this phase).
2. Resolve the reference gaps: full author lists and the open items (doc 30 §9). Verification only; no new references.
3. Regenerate the figures (R7).
4. Write the LaTeX (front matter → body → tables → bibliography) locally.
5. Compile, fit and validate (§B.9); write doc 31; present the PDF.
6. Transfer to Overleaf only after you approve the PDF (R1).
