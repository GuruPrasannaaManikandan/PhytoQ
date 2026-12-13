# 29 — IEEE Model Paper and LaTeX Template: Complete Analysis (Phase 1, analysis only)

**Date:** 2026-12-13.

**What was analysed:** the IEEE model paper and template in the Overleaf project you opened: "Preparation of Papers for IEEE Transactions on Quantum Engineering (March 2020)", id `6b1b90ccb0d4eb0066471322`.

**Authority used:** the template's own files (the `.tex` source, `ieeeaccess.cls`, `IEEEtran.cls`) and their compiled PDF. Where something is not defined by these files, it is marked **[CONFIRM]**: the faculty member or official IEEE instructions must confirm it. Nothing is assumed.

**Nothing was modified**
- No Overleaf file was edited, created, renamed or recompiled. Overleaf was read through the browser pane: the file list, the editor text, the existing compile log and the PDF viewer. `ieeeaccess.cls` and `IEEEtran.cls` were opened for viewing, and `tqe.tex` was re-opened afterwards.
- No template or class file was changed.
- No PhytoQ content was written into any template.
- No figure was regenerated.
- No Git change was made. This file is new and untracked.

**How the evidence was gathered**
- The template zip (`TQE_Template.zip`, from Downloads) was copied to a scratch folder outside the repository.
- It was compiled there with local MiKTeX `pdflatex`:
  - three passes, because cross-references need at least two;
  - one extra build printed the class's live dimensions to the log. That build used command-line `\typeout` only; no new file was written.
- Font sizes were read from the compiled PDF with `pypdf`.
- Pages were rendered to images and inspected.
- **The local PDF paginates identically to Overleaf's own compiled PDF and to IEEE's shipped `TQE.pdf`**: 8 pages; every page begins with the same text; page size 576 × 782.93 bp. The local build is therefore a faithful stand-in for the Overleaf output.

**Labels used for each requirement's source**
- **[TEX]**: the sample `tqe.tex`.
- **[CLS]**: `ieeeaccess.cls`.
- **[IEEETRAN]**: `IEEEtran.cls`.
- **[PDF]**: measured or observed in the compiled PDF.
- **[INSTR]**: an instruction written in the sample's text.
- **[CONFIRM]**: unresolved; needs confirmation.

---

## 1. Project file inventory

| File | Type | Role | How it relates to the others |
|---|---|---|---|
| `tqe.tex` | LaTeX source (Windows-1252 encoded, CRLF, 844 lines) | **Main compilation file.** It is the only file with `\documentclass` and `\begin{document}`. The model paper doubles as an instruction text. | Loads `ieeeaccess.cls`; includes `fig1.png` and `a1–a3.png` |
| `ieeeaccess.cls` | Class (949 lines) | Journal class: page geometry, fonts, colours, title block, abstract and index-term boxes, headings, captions, `\Figure` and `\Table`, running heads and footers, bibliography and biography formatting, the end mark `\EOD` | Loads `IEEEtran.cls` (`\LoadClass{IEEEtran}`) and the packages `ifpdf`, `xkeyval`, `color`, `spotcolor`; uses `logo.png`, `notaglinelogo.png` and `bullet.png` |
| `IEEEtran.cls` | Base class (V1.8b, 2015/08/26, 6,348 lines) | Standard IEEE journal machinery (counters, `\IEEEPARstart`, `\IEEEmembership`, biography internals, float parameters, list styles) | Loaded by `ieeeaccess.cls`; never loaded directly by `tqe.tex` |
| `logo.png` | Image | Header logo on the **first page** (`\headerlogo`; the class requests `Logo.png`). It shows the "IEEE Transactions on Quantum Engineering" logo [PDF]. | Used by `\ps@titlepage` |
| `notaglinelogo.png` | Image | Header logo on **all other pages** (`\headerlogoall`; the class requests `notaglineLogo.png`) | Used by `\ps@headings` |
| `bullet.png` | Image | Marker before ABSTRACT and INDEX TERMS, and the rotated end-of-document mark | Used by the `abstract` and `keywords` environments and `\EOD` |
| `fig1.png` | Image | Example figure (magnetisation curve) | `\Figure{fig1.png}` in `tqe.tex` |
| `a1.png`, `a2.png`, `a3.png` | Images | Example author photos (1 in × 1.25 in) | `IEEEbiography` optional argument |
| *(not in Overleaf)* `TQE.pdf` | PDF in the zip | IEEE's pre-compiled sample (2020-03-16; 8 pages) | Identical pagination to the Overleaf output |

**Absent from the project:**
- no `.sty` file;
- no `.bib` or `.bst` file (the sample uses a hand-written `thebibliography`);
- no README;
- no instruction file other than the text of `tqe.tex` itself.

**Compilation chain:** `tqe.tex` → `ieeeaccess.cls` → `IEEEtran.cls`, plus the packages loaded by `tqe.tex` (§5), plus the images.

## 2. Complete structure of the model paper (as found)

**Front matter, built in one full-width box by `\maketitle`**
- Publication history line (`\history`)
- Digital Object Identifier line (`\doi`)
- Title (`\title`)
- Authors with affiliation marks and IEEE membership (`\author`, `\authorrefmark`, `\IEEEmembership`)
- Affiliations 1–3 (`\address[n]`)
- Corresponding author (`\corresp`)
- Funding/support paragraph (`\tfootnote`)
- ABSTRACT (`abstract` environment)
- INDEX TERMS (`keywords` environment)

**Body**
- **I. Introduction** (`\label{sec:introduction}`; drop cap `\PARstart`; one footnote)
  - A. Abbreviations and Acronyms
  - B. Other Recommendations
  - C. Equations (equation (1))
  - D. LaTeX-Specific Advice
- **II. Units**
- **III. Some Common Mistakes** (Figure 1 is declared here and floats to page 4)
- **IV. Guidelines for Graphics Preparation and Submission** (`\label{sec:guidelines}`)
  - A. Types of Graphics
    - 1) Color/Grayscale figures
    - 2) Line Art figures
    - 3) Photos, Including Author Photos
    - 4) Tables (Table 1 is declared here)
  - B. Multipart figures
  - C. File Formats for Graphics (`\label{formats}`)
  - D. Sizing of Graphics
  - E. Resolution
  - F. Vector Art
  - G. Color Space
  - H. Accepted Fonts Within Figures
  - I. Using Labels Within Figures
    - 1) Figure Axis labels
    - 2) Subfigure Labels in Multipart Figures and Tables
  - J. File Naming
  - K. Referencing a Figure or Table Within Your Paper
  - L. Checking Your Figures: The IEEE Graphics Analyzer
  - M. Submitting Your Graphics
  - N. Color Processing/Printing in IEEE Journals
- **V. Conclusion**
- **Acknowledgment** (unnumbered, `\section*`)
- **References and Footnotes** (unnumbered, `\section*`)
  - A. References
  - B. Footnotes (one footnote)
- **VI. Submitting Your Paper for Review**
  - A. Final Stage Using ScholarOne Manuscripts
  - B. Copyright
- **VII. Publication Principles** (enumerated list 1)–5))
  - **VIII. IEEE Publishing Policy**: *placed inside VII's list because of a source defect, §11*
- **IX. Reference Examples** (bulleted list with nested enumerations)

**End matter**
- **REFERENCES** (`thebibliography`, [1]–[34])
- Biographies (3 × `IEEEbiography` with photos)
- `\EOD`

**Typical order for a research paper.** Sections VI–IX after the Acknowledgment are **instructional content**, not part of a research paper's structure. The order the sample actually demonstrates for a paper is:

> front matter → numbered body sections → Conclusion → (Appendices, "if needed, appear before the acknowledgment" [INSTR]) → Acknowledgment → References → Biographies → `\EOD`.

## 3. Section-by-section analysis

For each element: **purpose** · **appearance in the PDF** · **command** · **rules** · **status** (mandatory / optional / demonstrated) · **restrictions**.

### 3.1 Publication history and DOI

| Aspect | Analysis |
|---|---|
| Purpose | Journal metadata line: publication and current-version dates, and the article DOI |
| PDF (p. 1) | Top-left of the title block. History in 7 pt sans ("Date of publication xxxx 00, 0000, ..."); below it, "Digital Object Identifier 10.1109/TQE.2020.DOI" in 6 pt italic Times [PDF: 6.97 / 5.98 pt] |
| Command | `\history{...}`, `\doi{...}` before `\maketitle`; the class prints the "Digital Object Identifier" prefix itself [CLS `\@maketitle`] |
| Rules | Placeholders only. The sample gives no instruction to fill them. |
| Status | The commands are part of the class title block. `\doi` must be defined, because `\@maketitle` prints `\@doi` with no empty default. Their **content** is a publisher placeholder. **[CONFIRM]** whether to keep the placeholders. |
| Restrictions | `\history` is suppressed only under the `accesseditors` option (not used) |

### 3.2 Title

| Aspect | Analysis |
|---|---|
| Purpose | Article title |
| PDF (p. 1) | 22 pt bold sans, blue (`accessblue`), ragged right, full page width of the title box (152.83 mm). Three lines in the sample [PDF 21.92 pt]. |
| Command | `\title{...}` (the class's own redefinition; it stores `\@title`) |
| Rules [INSTR, abstract text] | Upper- and lowercase, **not all capitals**; avoid long formulas with subscripts (short formulas such as "Nd–Fe–B" are acceptable); do not write "(Invited)"; no abbreviations unless unavoidable ("IEEE" in this title is the example) [INSTR §I-A] |
| Status | Mandatory |
| Restrictions | The class does not uppercase the title; capitalisation is the author's |

### 3.3 Authors, affiliations, correspondence, funding note

| Aspect | Analysis |
|---|---|
| Purpose | Author list with affiliation marks and IEEE grades; affiliations; corresponding author; sponsor note |
| PDF (p. 1) | Authors in 9.9 pt bold sans, **uppercase**, superscript numerals, membership in parentheses: "FIRST A. AUTHOR¹, (Fellow, IEEE), SECOND B. AUTHOR², AND THIRD C. AUTHOR, JR.³, (Member, IEEE)". Affiliations 6.6 pt Times, each starting with a superscript number. "Corresponding author: ..." 7.7 pt. Funding paragraph 7.7 pt. All inside the title box, above the abstract. |
| Commands | `\author{\uppercase{First A. Author}\authorrefmark{1}, \IEEEmembership{Fellow, IEEE}, ...}`; `\address[1]{...}`, `\address[2]{...}` (any number; the class loops over a counter); `\corresp{...}`; `\tfootnote{...}` |
| Rules [INSTR] | "Full names of authors are preferred ... but are not required. Put a space between authors' initials." Emails appear inside `\address` as "(email: ...)". The funding paragraph follows the pattern "This work was supported in part by ...". |
| Status | Authors and addresses mandatory. `\corresp` and `\tfootnote` are used in the sample. Both have empty defaults, so if omitted they print no text, but their fixed spacing (2 mm and 7 mm) remains in the title box [CLS `\@maketitle`]. **[CONFIRM]** whether a funding note and corresponding author are required. |
| Restrictions | Uppercasing is done by `\uppercase` **in the source**, not by the class. `\tfootnote` is not a real footnote: it prints inside the title box [PDF]. Note the sample's own brace slip: `Third C. Author, Jr}.\authorrefmark{3}` prints "JR.³". |

### 3.4 Running heads and footers

| Aspect | Analysis |
|---|---|
| Purpose | Page identification |
| PDF | **Page 1:** the logo at top right; footer "VOLUME 4, 2016" left, page number right. **Odd pages 3, 5, 7:** running head left ("Author *et al.*: Preparation of Papers for IEEE Transactions on Quantum Engineering", 7 pt sans), logo right, a rule below; footer "VOLUME 4, 2016" left, page number right. **Even pages 2, 4, 6, 8:** logo left, running head right; page number left, "VOLUME 4, 2016" right. |
| Commands | `\markboth{left}{right}` (redefined by the class to store `\leftmark` and `\rightmark`); `\headeretal` gives the italic "et al." |
| Rules | The sample's form: `\markboth{Author \headeretal: Short Title}{Author \headeretal: Short Title}` |
| Status | `\markboth` content is author-supplied (the class's default is empty). The logos and footers are automatic. |
| Restrictions | The footer year is **hard-coded "2016"** in the class (`VOLUME\ \thevol, 2016`). `\year{}` does not change it in this branch. The volume defaults to `\thevol` = 4. **[CONFIRM]** that these placeholders stay (they cannot be changed without editing the class, which is not allowed). |

### 3.5 Abstract

| Aspect | Analysis |
|---|---|
| Purpose | Self-contained summary |
| PDF (p. 1) | A boxed paragraph across the title width, introduced by a three-dot marker (`bullet.png`) and "ABSTRACT" in 10 pt blue bold sans, then 10/12 pt Times text [PDF 9.96 pt] |
| Command | `\begin{abstract} ... \end{abstract}`, placed **before** `\maketitle` [TEX] |
| Rules [INSTR, in the abstract itself] | "must be self-contained, without abbreviations, footnotes, or references"; "**between 150–250 words**"; "written as one paragraph"; "should not contain displayed mathematical equations or tabular material"; "should include three or four different keywords or phrases"; avoid over-repetition; grammatically correct |
| Status | Mandatory |
| Restrictions | The environment only stores its content in a box (`\setbox99`); `\maketitle` prints it. **If the abstract is placed after `\maketitle`, it will not appear** (by code reading of `\@maketitle`; not tested). The width is fixed to the title box. |

### 3.6 Index terms

| Aspect | Analysis |
|---|---|
| Purpose | Keywords |
| PDF (p. 1) | Below the abstract, with the same marker; "INDEX TERMS" in blue bold sans, then text |
| Command | `\begin{keywords} ... \end{keywords}` (the class also accepts `IEEEkeywords`), before `\maketitle` |
| Rules [INSTR] | "Enter key words or phrases in alphabetical order, separated by commas." The suggestion to email `keywords@ieee.org` or visit an ieee.org list is a 2020 instruction. **[CONFIRM]** whether to use the current IEEE Thesaurus instead. |
| Status | Mandatory |
| Restrictions | Same storage behaviour as the abstract (box 88) |

### 3.7 `\titlepgskip` and `\maketitle`

| Aspect | Analysis |
|---|---|
| Purpose | Build the title page |
| How it works [CLS] | `\maketitle` runs `\twocolumn[ \thispagestyle{titlepage} \@maketitle ...]`: it typesets the full-width title box, then starts the two-column body. `\fixSkip` rounds the box height to a multiple of the 12 pt baseline so that the columns stay on grid, then adds `\titlepgskip` (default 0 pt). |
| Sample usage | `\titlepgskip=-15pt` before `\maketitle`: it pulls the columns 15 pt closer to the title box |
| Status | `\maketitle` is mandatory. `\titlepgskip=-15pt` is used in the sample; whether it is a fixed value or a tuning knob is not stated. **[CONFIRM]**; the default is to keep the sample value. |

### 3.8 Introduction and the drop cap

| Aspect | Analysis |
|---|---|
| PDF (p. 1) | "I. INTRODUCTION" heading; the first word begins with a 2-line drop cap "T" in 22 pt bold sans, then "HIS" in small capitals [PDF] |
| Command | `\section{Introduction}` `\label{sec:introduction}` then `\PARstart{T}{his} document ...` (the class aliases `\PARstart` to IEEEtran's `\IEEEPARstart`) |
| Status | The drop cap is demonstrated in the first paragraph of the paper. IEEE convention, but not stated as mandatory. **[CONFIRM]**; the default is to follow the sample. |

### 3.9 Section and subsection hierarchy

| Level | Command | Numbering [IEEETRAN + PDF] | Style [CLS + PDF] | Example (page) |
|---|---|---|---|---|
| A | `\section{}` | Roman numeral and period: "I." | 9 pt bold sans, **uppercase**, blue | "I. INTRODUCTION" (p. 1) |
| B | `\subsection{}` | Capital letter and period: "A." | 9 pt bold-slanted sans, **uppercase**, dark grey | "A. ABBREVIATIONS AND ACRONYMS" (p. 1) |
| C | `\subsubsection{}` | Arabic numeral and parenthesis: "1)" | 9 pt regular sans, case as typed | "1) Color/Grayscale figures" (p. 3) |
| D | `\paragraph{}` | Lowercase letter and colon: "a:" | 9 pt slanted sans | not demonstrated |
| Unnumbered | `\section*{}` | none | as level A | "ACKNOWLEDGMENT", "REFERENCES AND FOOTNOTES" (p. 5) |

**Notes**
- Section numbering continues after unnumbered sections (VI follows the starred sections on p. 6).
- Headings are uppercased by `\uppercase`. Commands in titles must survive uppercasing; `\LaTeX` did ("LATEX-SPECIFIC ADVICE", p. 2).
- Spacing before headings is −1 pc (12 pt) ± 1 pt; heading text is ragged right [CLS `\restoreSection`].
- Appendices: `\appendix` (single, "APPENDIX") or `\appendices` (then "APPENDIX A", "APPENDIX B"). Defined by the class but not demonstrated.

### 3.10 Equations

| Aspect | Analysis |
|---|---|
| PDF (p. 2) | One display equation, centred, with "(1)" flush right; 6.75 pt (+4 −2) space above and below [measured `\abovedisplayskip`/`\belowdisplayskip`] |
| Command | `\begin{equation}E=mc^2.\label{eq}\end{equation}`; referenced with `\eqref{eq}` → "(1)" |
| Rules [INSTR §I-C, I-D] | Number consecutively in parentheses, flush right; the solidus, `exp` or exponents may be used for compactness; parentheses to avoid ambiguous denominators; **punctuate equations** that are part of a sentence; define symbols before or immediately after; italicise variables; write "(1)", not "Eq. (1)", except "Equation (1)" at the start of a sentence; use `\eqref` (soft) references; **no `eqnarray`** (use `align` or `IEEEeqnarray`); `subequations` advances the counter; no `\nonumber` inside `array`; a `\label` must come after the counter it refers to |
| Status | Optional: use as needed |
| Packages | `amsmath`, `amssymb`, `amsfonts` loaded [TEX] |

### 3.11 Figures

| Aspect | Analysis |
|---|---|
| PDF | Fig. 1 is declared on p. 3's source (§III) and **appears at the top of p. 4, spanning both columns**. Caption below: "FIGURE 1." in 7 pt bold blue sans, then the caption text in 7 pt sans, ragged right [PDF 6.97 pt]. |
| Command | `\Figure[t!](topskip=0pt, botskip=0pt, midskip=0pt){fig1.png}{Caption text.\label{fig1}}`. Full syntax [CLS]: `\Figure[⟨placement⟩](⟨topskip, midskip, botskip⟩)[⟨\includegraphics options⟩]{⟨file⟩}{⟨caption incl. \label⟩}` |
| How width is chosen [CLS] | The macro measures the image (after the `\includegraphics` options). It uses a single-column `figure` only if the width is **strictly less than** `\columnwidth` (242.67 pt); otherwise it uses a full-width `figure*`. The sample's `fig1.png` is 249.33 pt wide at its natural size, so it became a two-column figure. **To get a one-column figure, the options must make it narrower than the column, e.g. `[width=0.98\columnwidth]`.** |
| Rules [INSTR §IV] | Caption **below** the figure; no caption or text box inside the graphic; no border around the figure; "Fig." in text, even at the start of a sentence; sizes one column 3.5 in / 88 mm or page width 7.16 in / 181 mm, maximum depth 8.5 in; colour and greyscale ≥ 300 dpi, line art ≥ 600 dpi; formats PS, EPS, TIFF, PDF, PNG, MPS; fonts Times New Roman, Helvetica, Arial, Cambria or Symbol, embedded; axis labels in words with units in parentheses, not ratios ("Temperature (K)"); labels about 8–10 pt; multipart figures combined, with (a), (b), (c) centred below each part in 8 pt Times; RGB or CMYK colour; colour is free but should survive greyscale printing |
| File naming [INSTR §IV-J] | First 5 letters of the author's surname + sequence number (e.g., `ander1.tif`); tables `ander.t1.tif`; photos by surname. **[CONFIRM]**: this reads as a final-submission rule. |
| Status | Optional (as content requires); the rules apply whenever figures are used |
| Restrictions | Floats are placed top-first: default `tbp`; the sample uses `t!`. `figure*` can only appear on a page *after* its declaration [PDF p. 3 → p. 4]. |

### 3.12 Tables

| Aspect | Analysis |
|---|---|
| PDF (p. 3) | Table 1 at the top of the right column. Caption **above**: "TABLE 1." in 7 pt bold blue sans + "Units for Magnetic Properties" in 7 pt sans, ragged left. Body in **8 pt Times** [PDF 7.97 pt] with vertical rules and `\hline`. Two notes as full-width `\multicolumn` rows; the second starts with superscript "a". |
| Command (sample) | Standard environment: `\begin{table}` `\caption{...}` `\label{table}` `\setlength{\tabcolsep}{3pt}` `\begin{tabular}{|p{25pt}|p{75pt}|p{115pt}|}` ... `\end{tabular}` `\label{tab1}` `\end{table}` |
| Class alternative | `\Table[⟨pos⟩](⟨topskip, botskip, width, resize, arraystretch⟩){⟨caption⟩}{⟨body⟩}`: defined in the class (sets the body in 7 pt sans, can resize, chooses `table` or `table*` by width), but **not used in the sample** |
| Rules [INSTR] | Caption (title) above the table; "Table" is never abbreviated; "Vertical lines are optional in tables" [TEX table note]; use letters for table footnotes [INSTR §Footnotes]; statements that caption the whole table need no footnote letter |
| Numbering conflict | The instruction text says "Tables should be numbered with Roman Numerals" [INSTR §IV-K]. The class prints **Arabic** ("TABLE 1") in this branch; Roman numerals only with the `jtehm` option [CLS]. **[CONFIRM]**; the default is the class output, because the class may not be modified. |
| Restrictions | The sample table is 14.3 pt wider than the column (an overfull box in the log), i.e. the sample itself slightly overruns. Tables should be sized to fit. |

### 3.13 Algorithms

`\usepackage{algorithmic}` is loaded [TEX], **but no algorithm is demonstrated**. No float environment for algorithms (`algorithm`) is loaded, and no style is shown.

**[CONFIRM]** before using algorithms. If needed, `algorithmic` inside a figure or table may be the template-consistent route, but the sample gives no guidance.

### 3.14 In-text citations

| Aspect | Analysis |
|---|---|
| PDF | "[3]", "[1], [2]", "[3]–[5]", "[10]–[13]" (pp. 5–7). Numbers on the line, in brackets, inside the punctuation. |
| Command | `\cite{b3}`; `\cite{b1,b2}`; a range is written as `\cite{b3}--\cite{b5}` in the sample. The `cite` package compresses and sorts; with `\cite{b1,b2}` it gives "[1], [2]". |
| Rules [INSTR §References] | "References need not be cited in text. When they are, they appear on the line, in square brackets, inside the punctuation"; each reference in its own brackets; give page numbers for book sections; do not write "Ref." or "reference" except at the start of a sentence ("Reference [3] shows ..."); no automatic endnotes |
| Status | As needed |

### 3.15 Reference list

| Aspect | Analysis |
|---|---|
| PDF (pp. 7–8) | "REFERENCES" heading (level-A style, unnumbered); entries in **7.6 pt Times** [PDF 7.58 pt], numbers "[n]" flush left in a hanging column, no extra space between items |
| Command | `\begin{thebibliography}{00}` `\bibitem{b1} ...` `\end{thebibliography}`. The class redefines `thebibliography` (font `\referencefont` 7.61/9 pt; labels `[n]`; `\sloppy`; club and widow penalties) [CLS]. |
| Implementation in the sample | **Hand-written** `\bibitem` entries. No `.bib` or `.bst` in the project. The text says: "If you use BibTeX ... you must send the .bib files" [INSTR §I-D]. **[CONFIRM]** whether BibTeX is acceptable; the sample route is manual `thebibliography`. |
| Format rules [INSTR §References + §IX] | Given names as initials before the surname; list all authors (use *et al.* "only if names are not given"); commas around Jr., Sr., III; abbreviate conference and journal titles; IEEE Transactions with issue, pages, volume, year and month; only the first word of a paper title capitalised (plus proper nouns), except books; one reference per number (do not combine); URL at the end if any; DOI as shown; translated works with the English citation first |
| Patterns shown [TEX §IX] | Book chapter, book, periodical, report, handbook, online book, online journal, online conference paper, online report, legislative and electronic documents, online patent, published proceedings, unpublished conference paper, patent, M.S. thesis and Ph.D. dissertation, private communication, unpublished, to be published, standards, article numbers, *et al.* example |
| Restrictions | Inconsistent DOI notation inside the sample: "DOI 10.1109/...", "DOI. 10.1109.XXX...", "DOI: ...". **[CONFIRM]** a single DOI style; the default is to follow the periodical pattern "..., Abbrev. Month, year, DOI. 10.1109.XXX.123456." as written in §IX. |

### 3.16 Footnotes

- **PDF:** superscript numbers; set at the bottom of the column where they are cited, 8 pt (pp. 1 and 5).
- **Command:** `\footnote{...}`.
- **Rules [INSTR]:**
  - number footnotes separately in superscript;
  - "It is recommended that footnotes be avoided", except the virtual-special-issue footnote on the first page;
  - never put footnotes in the reference list;
  - use letters for table footnotes.
- **Status:** optional; discouraged.

### 3.17 Acknowledgment

| Aspect | Analysis |
|---|---|
| PDF (p. 5) | "ACKNOWLEDGMENT", unnumbered level-A heading, followed by text |
| Command | `\section*{Acknowledgment}` |
| Rules [INSTR] | American spelling "acknowledgment" (no "e" after "g"); singular heading even for many acknowledgments; write "F. A. Author thanks ...", not "One of us (S.B.A.) would like to thank ..."; sponsor and financial support usually go here; **appendices, if any, come before it** |
| Status | Demonstrated; content as applicable. **[CONFIRM]** whether funding goes in `\tfootnote`, the Acknowledgment, or both (the sample shows both places). |

### 3.18 Author biographies

| Aspect | Analysis |
|---|---|
| PDF (p. 8) | After the references. Each biography: a 1 × 1.25 in photo at the left, with text wrapping in a hanging indent. Name in **uppercase 8 pt sans**, membership history in parentheses, then 8 pt Times text [PDF 7.97 pt]. A biography moves to the next column if there is not enough space for the photo (`\@IEEEtranneedspace`). |
| Command | `\begin{IEEEbiography}[{\includegraphics[width=1in,height=1.25in,clip,keepaspectratio]{a1.png}}]{First A. Author} ... \end{IEEEbiography}`. Without a photo: `IEEEbiographynophoto`. With an empty optional argument, a framed "PLACE PHOTO HERE" box is printed [CLS]. |
| Rules [INSTR, in the first biography] | "all authors may include biographies"; membership history (M'76–SM'81–F'87); first paragraph: place and/or date of birth, education (degree, field, institution, city, state, country, year); second paragraph: uses the person's pronoun, work experience, current job with location, at most three books or articles, research interests; third paragraph: title and surname (Dr., Prof., Mr., Ms.), other society memberships, awards and IEEE service; a good-quality professional photograph |
| Status | **Optional per the sample text** ("may include"; "often not included in conference-related papers"). **[CONFIRM]** with the faculty member whether biographies and photos are required. |
| Restrictions | Photo exactly 1 × 1.25 in [INSTR §IV-D]; photos ≥ 300 dpi |

### 3.19 End of document

| Aspect | Analysis |
|---|---|
| PDF (p. 8) | A small rotated marker at the end of the last biography, flush right |
| Command | `\EOD` before `\end{document}` |
| Rules [CLS] | **Mandatory.** Without it the build stops at the end with `ClassError{ieeeaccess}: You have not used the command \EOD ...` ("Please put the macro \EOD in the end of the last para (end of last biography or end of last reference)"). |
| Status | Mandatory |

## 4. Layout and typography specifications

| Property | Value | Source |
|---|---|---|
| Paper size | **203.2 × 276.2 mm** (8.0 × 10.875 in; 578.16 × 785.87 TeX pt; 576 × 782.93 PDF bp). The class's `a4paper` option sets it, and that option is in its defaults. | [CLS] + measured + [PDF] |
| Text block | 177.53 × 237.07 mm (505.12 × 672 pt) | [CLS] + measured |
| Margins | Inner and outer (left) 12.76 mm (`\oddsidemargin` = `\evensidemargin` = 12.76 mm − 1 in); right ≈ 12.9 mm (computed); top of text ≈ 20.2 mm (1 in + `\topmargin` −52.93 pt + `\headheight` 12 pt + `\headsep` 26.03 pt); bottom ≈ 19.9 mm (computed); `\footskip` 25.81 pt | [CLS] values; right, top and bottom computed from measured values |
| Columns | 2 (`twocolumn` default) | [CLS] |
| Column width / gap | 85.29 mm (242.67 pt) / 6.95 mm (19.77 pt) | [CLS] + measured |
| Body font | Times (`ptm`; rendered as URW Nimbus Roman substitute) 10 pt on a **12 pt baseline** | [CLS `\bodyfont`] + [PDF 9.96 pt] |
| Lines per column | 56 (672 ÷ 12) | computed |
| Paragraphs | Indent 10 pt (1 em); `\parskip` 0 pt (+0.9, −0.45); `\flushbottom` | measured + [CLS] |
| Title | Sans bold 22/25.4 pt, blue | [CLS] + [PDF 21.92] |
| Authors / membership | Sans bold 9.9/12 pt | [CLS] + [PDF 9.86] |
| Affiliations | Times 6.6/8 pt | [CLS] + [PDF 6.58] |
| Corresponding author / funding note | Times 7.7/9.24 pt | [CLS] + [PDF 7.67] |
| History / DOI line | Sans 7 pt / italic Times 6 pt | [CLS] + [PDF 6.97 / 5.98] |
| Abstract and index-term heads | Sans bold 10 pt, blue; text Times 10/12 pt | [CLS] + [PDF 9.96] |
| Headings A / B / C / D | Sans 9/12 pt: bold uppercase blue / bold-slanted uppercase grey / regular / slanted | [CLS] + [PDF 8.97] |
| Captions | Label ("FIGURE n." / "TABLE n.") sans bold 7 pt blue; text sans 7/8.4 pt | [CLS] + [PDF 6.97] |
| Table body (standard `table`) | Times 8 pt | [PDF 7.97] |
| Table body (`\Table` macro) | Sans 7/8.4 pt | [CLS] (not demonstrated) |
| Footnotes | Times 8 pt | [PDF 7.97] |
| References | Times 7.61/9 pt | [CLS] + [PDF 7.58] |
| Biographies | Name sans 8 pt uppercase; text Times 8/9.6 pt | [CLS] + [PDF 7.97] |
| Running head / footer | Sans 7 pt (head); footer: volume 6 pt, page number 7 pt | [CLS] + [PDF 6.97 / 5.98] |
| Page numbering | Arabic (`\pagenumbering{arabic}`), in the footer at the outer edge | [CLS] + [PDF] |
| Colour | `accessblue` = PANTONE 3015 C spot colour (`spotcolor` package) for the title, level-A headings and caption labels; grey (80% black) for level-B headings | [CLS] |
| Equations | Centred; number in parentheses flush right; display skips 6.75 pt (+4 −2) | [PDF] + measured |
| Floats | `topnumber` 2, `dbltopnumber` 4, `totalnumber` 4; `topfraction` 0.9; `textfraction` 0.1; `floatpagefraction` 0.8; `floatsep` / `intextsep` 10.2 pt; `textfloatsep` 18.6 pt | measured (IEEEtran values) |
| Default `\tabcolsep` | 6 pt (the sample table sets 3 pt locally) | measured + [TEX] |

**Never change any of these values to fit content** (instruction honoured: no recommendation in this report alters the layout).

## 5. LaTeX implementation explained

| Element | Purpose in the model paper |
|---|---|
| `\documentclass{ieeeaccess}` | Loads the journal class with its defaults: `a4paper` (redefined to 203.2 × 276.2 mm), `10pt`, `twocolumn`, `twoside`, `lineno`, `journal`. **No options are passed in the sample.** |
| `\usepackage{cite}` | Sorts and compresses numeric citations and formats the brackets |
| `\usepackage{amsmath,amssymb,amsfonts}` | Display maths (`equation`, `align`, `\eqref`) and symbols |
| `\usepackage{algorithmic}` | Loaded, not demonstrated |
| `\usepackage{graphicx}` | `\includegraphics` (used by `\Figure`, biographies, logos) |
| `\usepackage{textcomp}` | Text symbols (e.g., `\textonehalf` in §II) |
| `\def\BibTeX{...}` | Typesets the BibTeX logo in the instructions; not needed for a paper |
| Class-loaded packages | `ifpdf`, `xkeyval` (key–value options for `\Figure` and `\Table`), `color`, `spotcolor`; `pdfmapfile` lines for IEEE's fonts (missing outside IEEE: warnings only) |
| Front-matter macros | `\history`, `\doi`, `\title`, `\author`, `\authorrefmark`, `\IEEEmembership`, `\address[n]`, `\corresp`, `\tfootnote`, `\markboth`, `\headeretal`, `abstract`, `keywords`/`IEEEkeywords`, `\titlepgskip`, `\maketitle` |
| Other class macros, not used in the sample | `\vol{}`, `\year{}` (not reflected in the footer, §3.4), `\pubid{}`, `\artnum{}`, `\headname{}`; options `accesseditors`, `editorial`, `jtehm`, `draftversion` |
| Sectioning | `\section`, `\subsection`, `\subsubsection`, `\paragraph`; starred forms; `\appendix` / `\appendices` |
| `\PARstart{T}{his}` | Drop cap (IEEEtran `\IEEEPARstart`) |
| Figures and tables | `\Figure` (class macro), the standard `table` environment, `\Table` (class macro, not demonstrated) |
| Citations and bibliography | `\cite` (with the `cite` package) and the class-styled `thebibliography` |
| End matter | `\section*{Acknowledgment}`; `IEEEbiography` / `IEEEbiographynophoto`; **`\EOD`** |
| Redefinitions to know about [CLS] | `\textit` and `\textbf` are redefined as simple macros (`\def\textit#1{{\it #1}}`), and `\bf` and `\rm` at the beginning of the document. **`hyperref` is loaded only under the `jtehm` option**, so links in the sample are underlined text, not hyperlinks. |

**Compiler.** pdfLaTeX: the class uses `\pdfmapfile` under `\ifpdf` and the `spotcolor` package for pdfTeX. Overleaf's project compiler is pdfLaTeX (TeX Live 2026). XeLaTeX and LuaLaTeX were not tested. **[CONFIRM]** pdfLaTeX as the only supported engine (the class implies it).

## 6. Figure conventions (summary for implementation)

1. Use `\Figure[t!](topskip=0pt, botskip=0pt, midskip=0pt)[⟨width⟩]{⟨file⟩}{⟨caption⟩\label{fig:x}}`, as in the sample.
2. **One column:** `[width=0.98\columnwidth]`, or any width strictly below 242.67 pt.
   **Page width:** `[width=\textwidth]`.
3. Put the caption in the macro's last argument, with `\label` inside it after the text.
4. Refer to figures as "Fig. \ref{fig:x}".
5. Prepare the graphics themselves to §3.11: resolution, fonts, axis labels, no internal titles or borders, subfigure labels (a), (b).
6. Number figures in citation order. LaTeX numbers floats in source order, so declare each figure after its first mention.

## 7. Equation conventions

- `equation` for single equations; `align` (amsmath) or `IEEEeqnarray` for multi-line; never `eqnarray`.
- Number every displayed equation that is referred to; refer to it with `\eqref{}`.
- Punctuate: a comma or period inside the display when the equation ends a clause, as in `E=mc^2.`
- Define symbols next to the equation; italic variables, upright units.
- In text: "(1)"; "Equation (1)" only at the start of a sentence.

## 8. Citation and reference conventions

- Numeric `[n]` in order of first citation (`thebibliography` order = numbering order).
- `\cite{a,b}` for several; ranges as `\cite{a}--\cite{c}` (sample form).
- Bibliography entries follow the §IX patterns of the sample (§3.15). The periodical pattern is:
  `J. K. Author, ``Name of paper,'' \emph{Abbrev. Title of Periodical}, vol. x, no. x, pp. xxx--xxx, Abbrev. Month, year, DOI. 10.1109.XXX.123456.`
- **Open points (§12):** whether BibTeX is allowed; the exact *et al.* rule (the sample says to use it only if names are not given, yet shows `S. Azodolmolky et al.` as an example); the DOI punctuation.

## 9. Mandatory versus optional elements

| Element | Status | Source |
|---|---|---|
| `\documentclass{ieeeaccess}` and the unmodified class files | Mandatory | [TEX]/[CLS] |
| `\title`, `\author`, `\address` | Mandatory | [CLS `\@maketitle`] |
| `\doi` | Required by the class (printed unconditionally); its content is a placeholder [CONFIRM] | [CLS] |
| `\history` | Printed if defined (empty default); its content is a placeholder [CONFIRM] | [CLS] |
| `\corresp`, `\tfootnote` | Optional (empty defaults); shown in the sample [CONFIRM] | [CLS]/[TEX] |
| `\markboth` | Running-head text; shown in the sample (needed for meaningful headers) | [TEX] |
| `abstract` (150–250 words), `keywords` | Mandatory, and placed before `\maketitle` | [INSTR]/[CLS] |
| `\titlepgskip=-15pt` | Shown in the sample [CONFIRM] | [TEX] |
| `\maketitle` | Mandatory | [CLS] |
| `\PARstart` drop cap | Shown in the sample (IEEE convention) | [TEX] |
| Numbered body sections | Required in substance; titles are the author's | [TEX] |
| Conclusion | "A conclusion section is not required" | [INSTR §V] |
| Appendices | Optional ("if needed"), before the Acknowledgment | [INSTR] |
| Acknowledgment | Optional; content as applicable | [INSTR] |
| References | Required when works are cited | [INSTR] |
| Biographies (with photos) | "May include" [CONFIRM] | [INSTR] |
| Footnotes | Discouraged | [INSTR] |
| `\EOD` | **Mandatory** (otherwise a build error) | [CLS] |
| Instructional sections (Units, Common Mistakes, Graphics guidelines, Submitting, Copyright, Publication Principles, Publishing Policy, Reference Examples) | **Example or instruction content only.** Not to be reproduced; their rules apply. | [TEX] |

## 10. Compilation instructions

1. **Engine:** pdfLaTeX (Overleaf: Menu → Compiler → pdfLaTeX, the project's current setting).
2. **Passes:** at least **two**. With one pass, every `\eqref`, `\ref` and `\cite` prints "(??)" or "[?]". This was observed in a single-pass local build. Overleaf's automatic compile runs the necessary passes. With BibTeX (if allowed): pdflatex → bibtex → pdflatex ×2.
3. **Files that must be in the same folder:**
   - `ieeeaccess.cls` and `IEEEtran.cls`;
   - `logo.png`, `notaglinelogo.png` and `bullet.png` (required by the class on every build);
   - all figure and photo files.
4. **Encoding:** keep sources **UTF-8**. The sample's own `tqe.tex` is Windows-1252, and its byte `0x97` (line 537) causes `LaTeX Error: Unicode character (U+0097)` on Overleaf. Overleaf still produces the PDF after this non-fatal error.
5. **Expected harmless warnings (template-inherent):**
   - `cannot open font map file t1-times.map / t1-formata.map / t1-giovannistd.map`;
   - `Font shape 'T1/ptm/n/n' undefined` and similar;
   - "Some font shapes were not available, defaults substituted";
   - an overfull box of about 505 pt in the running header or footer;
   - the logo filename case: Overleaf resolves `Logo.png` → `logo.png` (observed in the log), but a case-sensitive local TeX may fail.

## 11. Common errors and restrictions

| # | Error or restriction | Cause | Avoidance | Basis |
|---|---|---|---|---|
| 1 | `ClassError{ieeeaccess}: You have not used the command \EOD` | Missing `\EOD` | `\EOD` at the end of the last biography or last reference | [CLS] |
| 2 | Abstract or index terms missing from the PDF | Environments placed after `\maketitle` (they only fill boxes) | Keep them before `\maketitle`, as in the sample | [CLS] (code reading) |
| 3 | A figure unexpectedly spans both columns | `\Figure` image width ≥ `\columnwidth` | `[width=0.98\columnwidth]` for one-column figures | [CLS] + [PDF p. 4] |
| 4 | "(??)" or "[?]" | Single compile pass | Compile twice | [PDF] observed |
| 5 | Unicode or invalid-byte error | Non-UTF-8 characters (e.g., `0x97`) | UTF-8 source; use LaTeX dashes (`--`, `---`) | [Overleaf log] |
| 6 | Wrong cross-reference number | `\label` before `\caption`, or the same label used twice | Label after the caption; unique labels | [INSTR §I-D] |
| 7 | Uneven spacing around relations | `eqnarray` | `align` / `IEEEeqnarray` | [INSTR] |
| 8 | Skipped equation numbers | `subequations` | Use deliberately | [INSTR] |
| 9 | A section swallowed into a list (indented section) | Unclosed `enumerate` (sample defect: §VIII inside VII's list, p. 6) | Close lists before `\section` | [TEX lines 565–597] + [PDF p. 6] |
| 10 | Overfull table | Fixed column widths too wide (the sample table is +14.3 pt) | Fit tables to `\columnwidth` or use `table*` | [Overleaf log] |
| 11 | Commands breaking in headings | Headings are uppercased by `\uppercase` | Keep headings plain text | [CLS] (code reading) |
| 12 | Unexpected behaviour of `\textit` / `\textbf` in captions or headings | Redefined as non-robust macros | Test any such use; avoid in moving arguments | [CLS] (code reading; not tested) |
| 13 | Hyperlinks absent; possible conflicts | `hyperref` is loaded only under `jtehm` | Do not add `hyperref` unless confirmed | [CLS] [CONFIRM] |
| 14 | Changing fonts, margins or spacing to fit length | — | **Not permitted**: fit by editing content only | instruction |
| 15 | The `lineno` option does nothing | Declared but never implemented | If line numbers are required for review, ask | [CLS] [CONFIRM] |
| 16 | Footer shows "2016" | Hard-coded in the class | Leave it (the class may not be modified) | [CLS] [CONFIRM] |

## 12. Complete compliance checklist

**Source and build**

- [ ] `\documentclass{ieeeaccess}` with no options (as in the sample) [TEX]
- [ ] `ieeeaccess.cls`, `IEEEtran.cls`, `logo.png`, `notaglinelogo.png` and `bullet.png` present and **unmodified** [CLS]
- [ ] Preamble packages as in the sample; any addition must be justified and confirmed [TEX] [CONFIRM]
- [ ] pdfLaTeX; at least 2 passes; 0 errors; only the §10 template-inherent warnings [CLS]/[PDF]
- [ ] UTF-8 source [Overleaf log]

**Title, authors, abstract and index terms**

- [ ] Title in mixed case; no "(Invited)"; no long formulas; abbreviations only if unavoidable [INSTR]
- [ ] Authors uppercased with `\uppercase{}`; `\authorrefmark`; `\IEEEmembership` where applicable; spaces between initials [TEX]/[INSTR]
- [ ] `\address[n]` per affiliation, with email as in the sample; `\corresp`; `\tfootnote` (funding) [TEX] [CONFIRM content]
- [ ] `\markboth{Surname \headeretal: Short Title}{...}` [TEX]
- [ ] `\history` and `\doi` placeholders kept [TEX] [CONFIRM]
- [ ] Abstract: 150–250 words; one paragraph; self-contained; no abbreviations, footnotes, references, displayed equations or tables; contains 3–4 keyword phrases; placed before `\maketitle` [INSTR]/[CLS]
- [ ] Index terms: alphabetical, comma-separated; before `\maketitle` [INSTR]
- [ ] `\titlepgskip=-15pt` then `\maketitle` [TEX] [CONFIRM]

**Body**

- [ ] `\PARstart` in the first paragraph of the Introduction [TEX]
- [ ] Heading hierarchy A–C (D if needed); no commands that break under `\uppercase` [CLS]
- [ ] Abbreviations defined at first use in the text, even if defined in the abstract [INSTR]
- [ ] Writing conventions [INSTR]: one space after periods; zero before decimals; ranges "7 to 9" or "7–9" (not "7~9"); SI units; serial comma; no contractions; "data" plural; "Fig." abbreviated, "Table" not

**Equations, figures and tables**

- [ ] Equations: `equation` / `align`, numbered; `\eqref`; punctuated; symbols defined; no `eqnarray` [INSTR]
- [ ] Figures: `\Figure`; caption below; one column < `\columnwidth`; graphics ≥ 300 dpi (colour) or ≥ 600 dpi (line art), or vector; embedded fonts (Times, Helvetica, Arial, Cambria, Symbol); labels 8–10 pt; no titles or borders inside images; subfigure labels (a), (b), (c) [INSTR]/[CLS]
- [ ] Tables: caption above; table notes lettered; fit the column or page; numbering as the class prints [INSTR]/[CLS] [CONFIRM Roman versus Arabic]

**References, end matter**

- [ ] Citations "[n]" on the line, inside punctuation; "Reference [n]" only at the start of a sentence [INSTR]
- [ ] `thebibliography` entries in the §IX patterns; initials first; abbreviated journal titles; vol., no., pp., month, year; DOI; one reference per number [INSTR] [CONFIRM *et al.* and DOI style; BibTeX allowed?]
- [ ] Footnotes avoided [INSTR]
- [ ] Appendices (if any) before the Acknowledgment; `\section*{Acknowledgment}` with American spelling [INSTR]
- [ ] Biographies with 1 × 1.25 in photos, or none [INSTR] [CONFIRM]
- [ ] `\EOD` at the very end [CLS]

**Compiled PDF**

- [ ] Page size 576 × 782.93 bp; two columns
- [ ] No overfull content boxes
- [ ] Figures and tables numbered in citation order
- [ ] Page count within the agreed maximum (12 pages) [project]

## 13. Practical LaTeX reference (from the sample, adapted only where marked)

**Preamble and front matter** (verbatim structure of `tqe.tex`; placeholder text replaced by `⟨...⟩`):

```latex
\documentclass{ieeeaccess}
\usepackage{cite}
\usepackage{amsmath,amssymb,amsfonts}
\usepackage{algorithmic}
\usepackage{graphicx}
\usepackage{textcomp}
\begin{document}
\history{Date of publication xxxx 00, 0000, date of current version xxxx 00, 0000.}
\doi{10.1109/TQE.2020.DOI}

\title{⟨Title in Mixed Case⟩}
\author{\uppercase{⟨First A. Author⟩}\authorrefmark{1}, \IEEEmembership{⟨Member, IEEE⟩},
\uppercase{⟨Second B. Author⟩}\authorrefmark{2}, and \uppercase{⟨Third C. Author⟩}\authorrefmark{1}}
\address[1]{⟨Department, Institution, City, Postcode Country⟩ (email: ⟨...⟩)}
\address[2]{⟨...⟩}
\tfootnote{This work was supported in part by ⟨sponsor⟩ under Grant ⟨number⟩.}

\markboth
{⟨Surname⟩ \headeretal: ⟨Short Title⟩}
{⟨Surname⟩ \headeretal: ⟨Short Title⟩}

\corresp{Corresponding author: ⟨Name⟩ (email: ⟨...⟩).}

\begin{abstract}
⟨One paragraph, 150--250 words, no abbreviations, citations, footnotes or displayed equations.⟩
\end{abstract}

\begin{keywords}
⟨Alphabetical keyword one, keyword two, keyword three⟩
\end{keywords}

\titlepgskip=-15pt

\maketitle
```

*Adaptation:* the sample wraps the second and third authors in one `\uppercase{...}` and places "Jr." outside the braces. Separate `\uppercase{}` per author, as shown, gives the same output style without the brace slip.

**Introduction with the drop cap and a cross-reference label:**

```latex
\section{Introduction}
\label{sec:introduction}
\PARstart{T}{his} paper ...
```

**Headings:**

```latex
\section{Methods}            % II. METHODS
\subsection{Survival Model}  % A. SURVIVAL MODEL
\subsubsection{Penalties}    % 1) Penalties
```

**Equation:**

```latex
The hazard is
\begin{equation}
h_i(u)=\exp\{s(u)+x_{ij}^{\top}\beta\},\label{eq:hazard}
\end{equation}
where ... As shown in \eqref{eq:hazard}, ...
```

**One-column and page-width figures** (the sample macro; the width option is the adaptation):

```latex
\Figure[t!](topskip=0pt, botskip=0pt, midskip=0pt)[width=0.98\columnwidth]{⟨file⟩}
{⟨Caption sentence. Explanation of significance.⟩\label{fig:x}}

\Figure[t!](topskip=0pt, botskip=0pt, midskip=0pt)[width=\textwidth]{⟨file⟩}
{⟨Caption.⟩\label{fig:y}}
% In text: ... as shown in Fig.~\ref{fig:x}.
```

**Table** (the sample's form):

```latex
\begin{table}
\caption{⟨Table Title⟩}
\label{tab:x}
\setlength{\tabcolsep}{3pt}
\begin{tabular}{|p{25pt}|p{75pt}|p{115pt}|}
\hline
⟨Head 1⟩ & ⟨Head 2⟩ & ⟨Head 3$^{\mathrm{a}}$⟩\\
\hline
⟨...⟩ & ⟨...⟩ & ⟨...⟩\\
\hline
\multicolumn{3}{p{251pt}}{$^{\mathrm{a}}$⟨Table note.⟩}\\
\end{tabular}
\end{table}
```

For a page-width table, use `table*` with the same inner structure (not demonstrated in the sample; standard LaTeX). Vertical rules are optional [TEX note].

**Citations and bibliography:**

```latex
... as reported in \cite{b3}, and elsewhere \cite{b1,b2}; see \cite{b3}--\cite{b5}.

\begin{thebibliography}{00}
\bibitem{b14} J. S. Turner, ``New directions in communications,'' \emph{IEEE J. Sel. Areas Commun}., vol. 13, no. 1, pp. 11-23, Jan. 1995, DOI 10.1109.XXX.123456.
\bibitem{b2} W.-K. Chen, \emph{Linear Networks and Systems.} Belmont, CA, USA: Wadsworth, 1993, pp. 123--135.
\end{thebibliography}
```

**End matter:**

```latex
\section{Conclusion}
...
\section*{Acknowledgment}
⟨F. A. Author thanks ...⟩

\begin{thebibliography}{00} ... \end{thebibliography}

\begin{IEEEbiography}[{\includegraphics[width=1in,height=1.25in,clip,keepaspectratio]{⟨photo⟩}}]{⟨First A. Author⟩}
⟨Biography text.⟩
\end{IEEEbiography}

\EOD

\end{document}
```

## 14. Page-by-page visual observations (compiled model paper, 8 pages)

| Page | Content distribution | Notes |
|---|---|---|
| **1** | Header: logo at top right (no running head on the title page). The **title block spans the full width** and fills about the upper 60%: history and DOI lines, a 3-line blue title, authors, three affiliations, corresponding author, funding paragraph, then the ABSTRACT box and INDEX TERMS box, each with the dot marker. Below: two columns. Left: "I. INTRODUCTION" with the drop cap "T". Right: the intro continues, then "A. ABBREVIATIONS AND ACRONYMS". Footnote 1 at the bottom of the right column. Footer: "VOLUME 4, 2016" left, "1" right. | The body text starts on a 12 pt grid below the box (`\fixSkip`) |
| **2** | Even page: logo left, running head right, rule. Left column: B. Other Recommendations; **C. Equations with equation (1)**, centred with the number flush right; D. LaTeX-Specific Advice. Right column: the D continuation, **II. UNITS**, **III. SOME COMMON MISTAKES**. Footer: "2" left, volume right. | Sections run on without page breaks; level-A headings begin mid-column |
| **3** | Odd page: running head left, logo right. Left column: III continued; **IV. GUIDELINES FOR GRAPHICS ...**; A. Types of Graphics with level-C items 1)–4); B; C. Right column: **TABLE 1 at the top of the column** (caption above, ruled grid, 8 pt Times, lettered note rows), then C continued, D. Sizing, E. Resolution. | The table floats to the column top (`tbp`) |
| **4** | **FIGURE 1 spans both columns at the top** of the page, with its caption below at full width. Below it, two columns: F. Vector Art, G. Color Space, H. Accepted Fonts, I. Using Labels (level C 1) and 2)), J. File Naming. | Fig. 1 was declared in the source of §III (p. 3) and deferred to the next page top, as LaTeX does for `figure*` |
| **5** | Left column: K–N, **V. CONCLUSION**. Right column: the appendix note, **ACKNOWLEDGMENT** (unnumbered), **REFERENCES AND FOOTNOTES** (unnumbered) with A. References and B. Footnotes; footnote 2 at the bottom of the right column. | Unnumbered sections use the level-A style without a numeral |
| **6** | Left column: footnote text continued; **VI. SUBMITTING YOUR PAPER FOR REVIEW** (A, B); **VII. PUBLICATION PRINCIPLES** with list 1)–4). Right column: item 5); **VIII. IEEE PUBLISHING POLICY indented inside the list** (the source defect); **IX. REFERENCE EXAMPLES** as a bulleted list. | Numbering continues (VI) after the starred sections |
| **7** | Left column: reference-format examples (bullets with nested 1), 2) lists). Right column: the examples end, then **REFERENCES** begins mid-column: [1]–[17] in 7.6 pt with hanging bracketed numbers. | References are much denser than body text (about 2–4 lines per entry) |
| **8** | Left column: references [18]–[34], then the **first biography** with its photo at the left and hanging text (name uppercase). Right column: the second biography (photo top-left), the third biography, then the **`\EOD` mark** at the end of the last line. | The last page is **not column-balanced** (the left column is full, the right column ends partway); biographies move to the next column when the photo does not fit |

## 15. Unresolved questions for the faculty member or official IEEE instructions

1. **Front-matter placeholders.** Keep `\history{...}`, `\doi{10.1109/TQE.2020.DOI}`, the TQE logos and the footer "VOLUME 4, 2016" exactly as in the template? They cannot be changed without editing the class.
2. **Table numbering.** The instruction text says Roman numerals; the class prints Arabic "TABLE 1". Follow the class output?
3. **Biographies and photos.** Required for our paper ("may include" in the sample)?
4. **Corresponding author and funding note.** Required (`\corresp`, `\tfootnote`)? Should funding appear in `\tfootnote`, the Acknowledgment, or both?
5. **References.** Is BibTeX acceptable (the sample is hand-written)? Which *et al.* rule (the sample text and example differ)? Which DOI notation (the sample is inconsistent)?
6. **Index terms source.** The 2020 keyword list and email, or the current IEEE Thesaurus?
7. **`\titlepgskip=-15pt`.** A fixed template value?
8. **Line numbers.** The `lineno` option is inert. Are line numbers needed for review?
9. **Page limit counting.** Do the 12 pages include the references and biographies?
10. **File naming** (surname + number for figures and photos). Applies to our submission now, or only at final submission?
11. **Additional packages.** Is any package beyond the sample's list acceptable (none is proposed now)?
12. **Algorithms.** `algorithmic` is loaded but not demonstrated. If needed, what presentation is expected?

---

*Related records:*
- **doc 27:** venue and requirements audit (written earlier).
- **doc 28:** implementation plan draft (written earlier, before this analysis). It is unchanged by this phase. It should be re-checked against this document before Phase 2.
- **Doc 29 (this document)** is the formatting reference for all subsequent work.
