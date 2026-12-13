# 27 — IEEE Template and Publication Requirements Audit (Phase 1: analysis only)

**Date:** 2026-12-13. **Status:** analysis for approval. No LaTeX was written.

**Nothing was changed:**
- no manuscript, supplement, template, Overleaf file or Git state was changed;
- nothing was committed or pushed;
- this file is the only new file, and it is untracked.

**Inputs**
- **Overleaf project:** read in the built-in browser pane. Read-only actions only: the entity list, the editor contents, and the existing compile log. Three files were opened for viewing only. No recompile, no edit.
- **Downloaded template:** `C:\Users\<user>\Downloads\TQE_Template.zip`, extracted to a scratch folder. The original is untouched.
- **Authoritative research material:** GitHub `main` at `ac4dc84` (local `main` equals `origin/main`, checked with `git ls-remote`).
- **Official IEEE pages:** read on 2026-12-13 (section 4).

**Labels used in this report**
- **[OFFICIAL]**: stated on an official IEEE page, with its URL given.
- **[TEMPLATE]**: read from the template source or class.
- **[UNVERIFIED]**: not confirmed from an official source.
- **[ESTIMATE]**: a planning estimate, not a measurement.

---

## 1. Overleaf project inventory

| Item | Value |
|---|---|
| Project | "Preparation of Papers for IEEE Transactions on Quantum Engineering (March 2020)", id `6b1b90ccb0d4eb0066471322` |
| Compiler / TeX | pdfLaTeX, TeX Live 2026 (`pdfTeX 3.141592653-2.6-1.40.29`), from the existing compile log |
| Main entry point | `tqe.tex`, the only `.tex` file (it holds `\documentclass` and `\begin{document}`) |
| Last compile | `output.pdf`, 8 pages, 497,887 bytes; **1 error, 5 font warnings**, plus over- and underfull boxes (see below) |
| PhytoQ content | **None.** The project is the unmodified template. There is no `.bib`, no PhytoQ figure and no supporting `.tex` file. `TQE.pdf` from the zip was not uploaded. |

**Files** (from `/project/<id>/entities`):

| File | Type | Purpose | Identical to the downloaded zip? |
|---|---|---|---|
| `tqe.tex` | doc | Template body and author instructions (example content only) | **Yes**: 45,313 chars, 844 lines, same content hash |
| `ieeeaccess.cls` | doc | Journal class: layout, fonts, title block, `\Figure` and `\Table`, `\EOD`, headers | **Yes**: 42,891 chars, 949 lines, same hash |
| `IEEEtran.cls` | doc | Base class (V1.8b, 2015/08/26), loaded by `ieeeaccess.cls` | **Yes**: 281,957 chars, 6,348 lines, same hash |
| `logo.png`, `notaglinelogo.png` | image | Running-header logos (`\headerlogo`, `\headerlogoall`) | `logo.png` has the same git blob hash. The others were checked by dimensions in the log. |
| `bullet.png` | image | End-of-document mark (`\EOD`) | dimensions match |
| `a1.png`, `a2.png`, `a3.png` | image | Example author photos (biographies) | dimensions match |
| `fig1.png` | image | Example figure | dimensions match |

**Compile log findings (existing log, not re-run)**
- `! LaTeX Error: Unicode character (U+0097)` at `tqe.tex` line 537. The zip file is Windows-1252, and byte `0x97` (an em dash) is read as a C1 control character. It occurs only in example text that will be replaced.
- `pdfTeX warning: cannot open font map file` for `t1-times.map`, `t1-formata.map` and `t1-giovannistd.map`. IEEE's proprietary production fonts (Formata, Giovanni) are absent, so substitutes are used: Nimbus Sans / Helvetica for sans, URW Times for roman.
- `Font shape 'T1/ptm/n/n' undefined` (and `phv`, `TS1`, italic). The class uses `\fontseries{n}`, which is not a valid series, so LaTeX substitutes the defaults. This is harmless, but **the compiled PDF is not a faithful typeset proof**: the IEEE production fonts differ.
- `Overfull \hbox (505.12pt too wide) ... while \output is active`: the running header or footer.
- Logo filenames: the class requests `Logo.png` and `notaglineLogo.png`, but the files are `logo.png` and `notaglinelogo.png`. Overleaf resolved them (the log shows `<./logo.png>`). A case-sensitive local TeX installation may not.

## 2. Downloaded template inventory (`TQE_Template.zip`, files dated 2020-03-19)

| File | Size | Purpose |
|---|---|---|
| `tqe.tex` | 46,156 B | Template and instructions, `\documentclass{ieeeaccess}`, TQE title and DOI placeholders |
| `ieeeaccess.cls` | 43,839 B | IEEE Access-family class; no TQE-specific option |
| `IEEEtran.cls` | 281,957 B | Base class V1.8b |
| `TQE.pdf` | 486,718 B | Pre-compiled example: 8 pages; page size 576 × 782.93 pt (203.2 × 276.2 mm); compiled 2020-03-16; Nimbus fonts embedded |
| `fig1.png`, `a1–a3.png`, `bullet.png`, `logo.png`, `notaglinelogo.png` | — | Example assets (all 7 images listed in §1) |

*Also in Downloads, not part of the template:* `paperieee1.pdf`. It is a published third-party paper (IEEE Transactions on Systems, Man, and Cybernetics: Systems, 2013–2015) and is unrelated to PhytoQ. It is useful only as a visual example of IEEEtran journal layout.

## 3. Template and class analysis [TEMPLATE]

| # | Question | Finding (source) |
|---|---|---|
| 1 | Class used | `\documentclass{ieeeaccess}` (`tqe.tex`:1). `ieeeaccess.cls` does `\LoadClass{IEEEtran}`. |
| 2 | Which IEEE format | **The IEEE Access class family, relabelled for TQE (2020).** Only `tqe.tex` text, the `\doi{10.1109/TQE...}` placeholder and the title mention TQE. The class has options for IEEE Access and JTEHM (`jtehm`), and none for TQE. |
| 3 | Class differences | `IEEEtran.cls`: the generic IEEE Transactions class (Times, 10 pt, two-column; Roman section numerals; "Fig."; `TABLE I`). `ieeeaccess.cls`: overrides page geometry, fonts (sans headings, Times body), the coloured title block with `\history`, `\doi`, `\address`, `\corresp`, `\tfootnote`, abstract and index-term boxes, `\Figure` and `\Table` macros, `FIGURE n` / `TABLE n` labels, logo headers, a mandatory `\EOD`, and biography formatting. |
| 4 | Appropriate template | It depends on the venue (§6). For IEEE Access, IEEE requires the **current IEEE Access template**, not this 2020 TQE copy (§4.2). |
| 5 | Document options | Defaults `\ExecuteOptions{a4paper,10pt,twocolumn,twoside,lineno,journal}`. Options: `a4paper`, `lineno`/`nolineno`, `twoside`, `jtehm`, `accesseditors`, `editorial`, `draftversion`. **`lineno` is declared but never used** (no line-numbering code), so it has no effect. |
| 6 | Page size, margins | The class's `a4paper` option sets **203.2 × 276.2 mm** (8 × 10.875 in), confirmed by `TQE.pdf`. Odd and even side margins 12.76 mm; `\headsep` = 0.25 in + 2.8 mm. |
| 7 | Columns | `\textwidth` 177.53 mm; `\columnwidth` 85.29 mm; `\columnsep` 6.95 mm; `\textheight` 672 pt. |
| 8 | Fonts and sizes | Body Times 10/12 pt; title sans bold 22/25.4 pt; authors 9.9 pt; addresses 6.6 pt; abstract 10 pt; section headings sans 9 pt (level A bold uppercase blue, B slanted uppercase, C regular, D slanted); captions sans 7 pt; table body sans 7 pt; references Times 7.61 pt; biographies 8 pt. |
| 9 | Title and authors | `\title{}` in sentence/title case (not all capitals, no "(Invited)"); `\author{}` with `\authorrefmark`, `\IEEEmembership`; `\address[n]{}`; `\corresp{}`; `\tfootnote{}` for funding; `\markboth{}` for running heads. |
| 10 | Abstract and keywords | `abstract` environment ("ABSTRACT" label). Template text: 150–250 words, one paragraph, self-contained, no abbreviations, footnotes, references, displayed equations or tables. `keywords` (or `IEEEkeywords`) environment, "INDEX TERMS", alphabetical, comma-separated. |
| 11 | Headings | `\section` → level A (Roman numeral, uppercase, blue); `\subsection` → B; `\subsubsection` → C; `\paragraph` → D. `\appendices` and `\appendix` supported. `\PARstart` drop cap. |
| 12 | Figures and tables | `\Figure[pos](topskip,midskip,botskip)[includegraphics opts]{file}{caption}`: chooses `figure` or `figure*` automatically by image width. `\Table` is similar. Captions below figures, titles above tables. Class numbering is `TABLE 1` (Arabic) and `FIGURE 1`, but `tqe.tex` says tables use Roman numerals (a conflict, §12). Graphics guidance: one column 3.5 in (88 mm), page width 7.16 in (181 mm), maximum depth 8.5 in; colour and greyscale ≥ 300 dpi; line art ≥ 600 dpi; fonts embedded; no borders; captions not inside the image. |
| 13 | Equations | Numbered consecutively with `\eqref`; `align` or `IEEEeqnarray`, not `eqnarray`; punctuate equations; define symbols. |
| 14 | Citations | `\usepackage{cite}`, numeric `[n]` in order of citation; bibliography as `thebibliography` in IEEE reference style (no `.bst` is shipped; `IEEEtran.bst` is the standard companion). |
| 15 | Other sections | Acknowledgment (singular, unnumbered) after any appendices; IEEE biographies with 1 × 1.25 in photos (`IEEEbiography`); a mandatory `\EOD` at the end, otherwise the build fails with `\ClassError{ieeeaccess}` (class line 926). |

**Mandatory versus example content in `tqe.tex`**
- **Mandatory (enforced by the class):** `\EOD`; the front-matter macros used by `\maketitle`.
- **Conventions:** "Fig." in text; acknowledgment spelling; equation style.
- **Example only:** everything else, including the units and "common mistakes" sections, the magnetics table, and the reference examples.

**Structural defect in the example:** `\section{IEEE Publishing Policy}` sits inside an `enumerate` that closes at line 597. It is irrelevant once the example text is replaced.

**Outdated instructions in `tqe.tex`:**
- ScholarOne (TQE now uses the IEEE Author Portal);
- `keywords@ieee.org` (IEEE now points to the IEEE Thesaurus);
- `graphicsqc.ieee.org`.

## 4. Official IEEE publication requirements (accessed 2026-12-13)

### 4.1 IEEE Transactions on Quantum Engineering (TQE)

| Item | Finding | Source |
|---|---|---|
| Scope | Engineering applications of quantum phenomena: quantum computation, information, communication, software, hardware, devices, metrology. Subject areas: Quantum Information, Software, Computing (including algorithms, NISQ), Sensing and Metrology, Networking and Communications, Physical Implementations, Enabling Technologies. QML is **not named**. | [OFFICIAL] https://tqe.ieee.org/ ; https://tqe.ieee.org/subject-areas/ |
| Article types | Regular, review, tutorial. Reviews and tutorials by EiC invitation only. | [OFFICIAL] subject-areas |
| Page limit | "no page limit" | [OFFICIAL] https://tqe.ieee.org/submission-process/ |
| References counted / overlength | Not stated; no overlength charge stated | [OFFICIAL] (absence) |
| Abstract limit / keywords / reference style / supplementary policy | Not stated on TQE pages. The IEEE Author Center general rule applies (§4.4). The template says 150–250 words. | [UNVERIFIED for TQE specifically] |
| Template | Links to the general IEEE template page (the Template Selector); no TQE-specific template is named | [OFFICIAL] submission-process |
| OA / APC | Gold OA. APC **US$1,995 effective 1 Jan 2024** on the TQE page. IEEE-wide fully-OA APC is **$2,160 (2026)** "with exceptions; see journal instructions". **The two figures conflict.** | [OFFICIAL] submission-process; https://open.ieee.org/for-authors/article-processing-charges/ |
| Licence | Not stated on TQE pages (the template says CC BY) | [UNVERIFIED] |
| Submission | IEEE Author Portal `https://ieee.atyponrex.com/journal/tqe-ieee`; final files via `authorgateway.ieee.org` | [OFFICIAL] |
| Review | Single-blind; at least 2 reviewers; plagiarism screening | [OFFICIAL] https://tqe.ieee.org/faq/ |

### 4.2 IEEE Access

| Item | Finding | Source |
|---|---|---|
| Scope | All IEEE fields of interest; emphasises multidisciplinary and applications-oriented articles and explicitly includes negative results. Criteria: original, technically correct, clearly presented; statistics "to a high technical standard"; conclusions supported by the data. | [OFFICIAL] https://ieeeaccess.ieee.org/about/ ; https://ieeeaccess.ieee.org/authors/preparing-your-article/ |
| Article types | Research Article, Applied Research, **Negative Result**, Methods, Theory, Survey, Topical Review, Tutorial and others. "If unsure, select Research Article." | [OFFICIAL] https://ieeeaccess.ieee.org/authors/submission-guidelines/ |
| Page limit | **No page limit**; under 20 pages strongly recommended. Over 20 pages may be returned. One FAQ version excludes supplementary material and appendices from the 20-page count, but the page repeats the FAQ with different wording (an internal inconsistency). Whether references or biographies count: **not stated**. | [OFFICIAL] submission-guidelines |
| Overlength | "no over-length article charge" | [OFFICIAL] https://ieeeaccess.ieee.org/about/article-processing-charges/ |
| APC | **$2,160 per article**, plus local taxes; member discounts 5% or 20% (not combinable); effective date not stated | [OFFICIAL] APC page |
| Abstract | Single paragraph; no numbered equations; no numbered reference citations. Word limit not stated on IEEE Access pages; the Author Center says up to 250 words (§4.4). | [OFFICIAL] https://ieeeaccess.ieee.org/authors/post-acceptance-guide/ |
| Keywords | 3 to 10 manuscript keywords selected at submission | [OFFICIAL] submission-guidelines |
| Template | **The IEEE Access template is required.** A Word or LaTeX source **and** a matching PDF are required at submission; files at most 40 MB. Current LaTeX: `https://ieeeaccess.ieee.org/wp-content/uploads/2026/05/ACCESS_latex_template_20260513-1-1.zip` (not downloaded; class name inside not verified). | [OFFICIAL] submission-guidelines; preparing-your-article |
| Biographies | **Required for all authors at submission**, below the references. Photos are included in the final files when provided. | [OFFICIAL] submission-guidelines; post-acceptance-guide |
| Graphical abstract | Required in the final files: 660 × 295 px, JPG, < 45 KB, caption ≤ 60 words | [OFFICIAL] post-acceptance-guide |
| Supplementary material | Allowed; posted on IEEE Xplore under "media". Code Ocean and IEEE DataPort are options. Video ≤ 100 MB. A code-reproducibility pilot is optional. | [OFFICIAL] preparing-your-article; https://ieeeaccess.ieee.org/authors/reproducibility/ |
| Declarations | Public, populated ORCID for the submitting author. **AI-generated content must be disclosed in the Acknowledgment**, naming the system and the sections. Grammar checked (poor grammar leads to immediate rejection). References must be checked for retractions. | [OFFICIAL] submission-guidelines |
| Licence / review | CC BY or CC BY-NC-ND; binary accept/reject; review anonymity not stated | [OFFICIAL] post-acceptance-guide; about |
| Submission checklist | The 2026 checklist PDF exists, but its text could not be extracted; the in-page checklist was used | [OFFICIAL, partially read] |

### 4.3 IEEE Transactions on AgriFood Electronics (TAFE), the closest domain venue checked

| Item | Finding | Source |
|---|---|---|
| Scope | AgriFood with a **circuits-and-systems angle**: "submissions without a demonstrated synergy" with CAS are out of scope. Plant-disease imaging and ML are not named. | [OFFICIAL, society site] https://ieee-cas.org/publication/ieee-transactions-agrifood-electronics ; https://ieee-cas.org/tafe-manuscript-submission-guide |
| Page limit | Regular articles 8 pages; reviews 12 pages. Overlength $200 per page from page 9. The FAQ estimate counts all pages including references. | [OFFICIAL, society site] https://ieee-cas.org/guidelines-authors |
| Other | Abstract 100–250 words; at least 5 keywords; hybrid OA ($2,645); ORCID; single-blind | same |

No other IEEE venue was investigated (for example JSTARS or computational-intelligence titles). **[Not investigated]**

### 4.4 IEEE-wide author guidance used for formatting

| Item | Finding | Source |
|---|---|---|
| Abstract | Single paragraph, **up to 250 words**, self-contained, without abbreviations, footnotes, references or equations | [OFFICIAL] https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-journal-article/create-the-text-of-your-article/structure-your-article/ |
| Keywords | 3–5 keywords in the article; standardised (IEEE Thesaurus) | same page |
| Graphics | Raster colour or greyscale > 300 dpi; line art > 600 dpi; vector PS, EPS or PDF preferred; 3.5 in (one column) or 7.16 in (two columns) | [OFFICIAL] https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-journal-article/create-graphics-for-your-article/resolution-and-size/ |
| Supplementary | Separate labelled files. Datasets and code as `.zip` or `.tar.gz` with a README. Video ≤ 100 MB. | [OFFICIAL] https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-journal-article/prepare-supplementary-materials/ |
| References | List all authors up to six; with more than six, the first author plus "et al." Dataset and online-source formats are defined; DOIs included when provided. | [OFFICIAL] IEEE Reference Guide, linked from https://journals.ieeeauthorcenter.ieee.org/your-role-in-article-production/ieee-editorial-style-manual/ |
| AI disclosure | Disclose in the Acknowledgment, naming the system and the sections; editing-only use is recommended to disclose | [OFFICIAL] https://journals.ieeeauthorcenter.ieee.org/become-an-ieee-journal-author/publishing-ethics/guidelines-and-policies/submission-and-peer-review-policies/ |
| Templates | Use the IEEE Template Selector; neither TQE nor IEEE Access is listed on the generic page | [OFFICIAL] https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-journal-article/authoring-tools-and-templates/tools-for-ieee-authors/ieee-article-templates/ |

## 5. Venue comparison

| Criterion | TQE | IEEE Access | TAFE |
|---|---|---|---|
| Fit of the main contribution (interval-censored survival methodology; what image colour features add; outcome-related confounding by detected damage; rigorous inference) | **Poor.** Not quantum engineering. | **Good.** Multidisciplinary, applied, statistics-heavy work | **Poor.** No circuits-and-systems angle |
| Fit of the quantum component | In scope topically, but here it is a **secondary, negative, noise-free simulation** of 4–8 qubits. Reviewers would expect a quantum-engineering contribution. | Acceptable as a pre-registered comparison; negative results explicitly welcome | Out of scope |
| 12-page plan | No limit, so it fits | No limit (< 20 recommended), so it fits | 8-page limit; 12 pages means 4 overlength pages ($800) |
| Template on hand | The 2020 TQE package (ieeeaccess family) | The same class family, but the **current 2026 IEEE Access template is required** | IEEEtran (via the Template Selector) |
| Cost | $1,995 (TQE page) or $2,160 (IEEE-wide 2026): conflicting | $2,160 | Optional OA $2,645 |
| Negative-result framing | Not addressed | Explicitly accepted ("Negative Result" type; "including negative results" in scope) | Not addressed |

## 6. Recommended target venue

**Recommendation: IEEE Access, article type "Research Article".** This is the user's decision.

**Why**
1. The scientific contribution is methodological and empirical:
   - a precisely defined detector-threshold event;
   - an interval-censored, delayed-entry survival formulation;
   - a pre-specified investigation showing that the colour-feature estimate tracks damage already present;
   - a three-part inference rule;
   - temporal and cross-season evaluations with negative or inconclusive results.

   This matches IEEE Access's multidisciplinary, applications-oriented scope and its explicit acceptance of negative results.
2. The quantum component is a secondary, negative, simulation-only comparison (doc 22 claim 19, "Not supported; no quantum advantage"). Submitting to TQE would rest the paper on its weakest and least central component. It would also invite the inference that the work claims quantum relevance, which the evidence does not support.
3. IEEE Access has no page limit and no overlength charge, so the self-imposed 12-page limit is a quality constraint, not a billing one.
4. The template family (`ieeeaccess.cls`) is already familiar, but the **current IEEE Access template must replace the 2020 TQE copy** (§12, R1).

**Not recommended: "Negative Result".** That type is defined as a null result that "does not support a hypothesis". The paper also reports a positive (though inconclusive) estimate, a supported methodological finding (doc 22 #16) and a selected retrospective model, so "Research Article" describes it more accurately.

**Alternative if the authors insist on TQE**, as a regular paper:
- the quantum material would have to be expanded and lead the paper;
- that would distort the evidence hierarchy;
- it would need new experiments, which are outside this phase.

**Not advised.**

## 7. Proposed paper structure (IEEE Access, Research Article)

The emphasis order follows the evidence and the selected title:
1. what colour features add, and the outcome-related confounding by existing damage;
2. the interval-censored methodology that makes the question answerable;
3. the quantum–classical comparison, as a pre-registered secondary analysis.

**Quantum placement:** quantum work is a **subsection of Methods** (design) **and of Results** (outcome), not a top-level section.

| # | Section (IEEE level A) | Contents | Merges from the G10 manuscript |
|---|---|---|---|
| — | Title, authors, affiliations, `\corresp`, `\tfootnote` (funding) | Author-selected title (§12, R9) | Title block |
| — | Abstract (≤ 250 words, one paragraph, no abbreviations or citations) | Problem → data → outcome definition → methods → key estimates with CIs → negative findings → conclusion, preserving all boundaries in §11 | Abstract (currently ~470 words in structured bullets; must be rewritten) |
| — | Index Terms (5; alphabetical) | Proposed: *image analysis; interval censoring; plant phenotyping; quantum machine learning; survival analysis*. 3–10 to be selected in the submission system. | — |
| I | Introduction | Problem; why time-to-event; why detector-defined events need characterising; the remediated-study context (brief, factual); contributions (merged from 6 to 4–5) | §1 |
| II | Related Work | Four short paragraphs: wheat disease imaging; interval-censored survival and prediction-model reporting; clustered and crossed inference; QML function classes and benchmarking | §2 |
| III | Data, Cohort and Outcome Definition | A. Dataset and mask classes; B. **Outcome definition** (the first segmenter-counted lesion object, size- and area-gated: ≥ 1,000-px class-85 component inside the marker polygon; not infection onset); C. Cohort and censoring; D. **Damage already present at origins** (Table 1); E. Event intervals and horizon labels | §3 |
| IV | Methods | A. **Interval-censored delayed-entry survival model** (equations (1)–(5)); B. Covariate sets and leakage exclusions (compact table; heading excluded because unknown at 40.4% of origins); C. Healthy-pixel (class-42) features; D. **Simulated quantum heads and matched classical controls**, including the separable-trig and unpenalised-linear caveats; E. Validation protocols (prose; "internal validation", "cross-season stress test", "temporal evaluation"); F. **Statistical inference**: the registered family and the three-part rule; G. Forward chaining, heading time and event definitions (pre-specified) | §4.1–4.7 |
| V | Results | A. Covariate comparison and model selection (Table 2); B. **What the colour signal reflects** (Tables 3–5); C. Robustness and the effect of interval censoring (figure); D. Forward chaining (Table 8, "not established"); E. Cross-season transfer and heading-relative time (merged table; "inconclusive"); F. Simulated quantum circuits (figure; "no advantage") | §5.1–5.6, reordered so that the image-signal results come before time and quantum |
| VI | Discussion | What colour features capture (the four results); what the results do not show; inference; time; deep embedding; quantum; methodological lessons | §6 |
| VII | Limitations and Threats to Validity | Kept substantially whole, as compact prose | §7 |
| VIII | Conclusion | Conclusions plus future work | §8 |
| — | Data and Code Availability (unnumbered) | Dataset DOI and licence; **public archived code release with DOI** (to be created; §12); supplement pointer | "Data and code availability" (outdated text, §12) |
| — | Acknowledgment | Funding (if not in `\tfootnote`); **AI-use disclosure** (mandatory if applicable) | new |
| — | References | IEEE numeric style, order of first citation | Reference list (APA → IEEE) |
| — | Biographies (+ photos) | **Required for all authors** | new |
| — | `\EOD` | Class requirement | — |

## 8. Strict 12-page allocation [ESTIMATE]

**Basis for the estimate**
- **Text capacity:** the class gives 56 lines per column (672 pt ÷ 12 pt) in an 85.29 mm column at Times 10 pt, about 9–10 words per line. That is roughly 1,000–1,100 words per full text page. **Planning rate: 900 words per text page**, allowing for headings, equations and paragraph breaks.
- **What the 12 pages include:** references, biographies, acknowledgment and the data statement, as a conservative rule. IEEE Access does not state whether these count, and the limit is the authors' own.
- **What they exclude:** supplementary material. IEEE Access posts it separately, and one version of its FAQ excludes it from the length count.
- **Measured inputs:**
  - G10 manuscript prose, excluding the abstract and references: **≈ 6,300 words**;
  - abstract: ≈ 470 words of content;
  - tables: 8 (≈ 1,400 words of cells);
  - figures: 5;
  - references: 37.
- **Calibration:** **a test compile is required to calibrate this estimate** (Phase 2, step 7). Fonts on Overleaf are substitutes (§1), but the page geometry is exact.

| Section | Pages | Words (prose) | Figures | Tables | Essential content | Can be shortened | To supplement |
|---|---|---|---|---|---|---|---|
| Title block, abstract, index terms | 0.55 | ≤ 250 (abstract) | — | — | Outcome name; 0.147 (0.074–0.215) not supported; R ≈ R42; C1 null; ≥ 100-px null; forward chaining not established; heading 40.4%; no quantum benefit | Structured bullets → one paragraph | — |
| I Introduction | 0.55 | 450 | — | — | Problem; detector-defined event; contributions | Audit history to 2 sentences | Detailed remediation history (docs 00–23 are cited as the repository record) |
| II Related Work | 0.45 | 400 | — | — | Survival or interval-censoring basis; clustered and crossed inference; QML function class; benchmarking | Per-topic bullet lists → prose | — |
| III Data, cohort, outcome | 1.00 | 650 | Fig. 1 (column) | Table 1 (column) | Exact event definition; mask classes; cohort 1,029 → 461 / 456 / 5; 2,023 origins; 81 plots; damage at origins 60.8% / 80.1%; interval widths; ambiguous counts | Mask-class verification details | §S0 and §S1 detail |
| IV Methods | 2.20 | 1,700 | — | Covariate table (column) | Equations; penalties; R, R42, Dmg definitions; leakage exclusions; healthy-pixel rule; circuit specification and controls with caveats; three-part rule and ν values; forward-chaining decision rule; heading and event-definition designs | Validation table → prose; minor implementation detail | Healthy-pixel diagnostics (S15); penalty grids (S18); leakage table (S3) |
| V-A Covariate comparison | 0.85 | 400 | — | Table 2 (page width, 13 rows) | Both inference columns; selection of R with retrospective scope; ResNet "plot bootstrap only"; binary metrics with the BSS reference labelled; positive calibration intercepts | Feature-group details | Binary metrics (S7); secondary families (S8) |
| V-B What the colour signal reflects | 1.15 | 450 | — | Table 3 (page width); Table 4 (column); Table 5 (column) | Three-part rule outcome (all inconclusive); R − R42 equivalent; season share 0.02; C1 −0.000; ≥ 100-px +0.008 | — | Full inference record (S12); descriptive (S13); subset metrics (S14); G4 counts (S17) |
| V-C Robustness and interval censoring | 0.45 | 200 | Sensitivity figure (column) | — | 13 analyses; exact-time approximation +0.067 (supported methodological finding); origin-only RGB +0.093; ranking versus timing | — | Table S6 |
| V-D Forward chaining | 0.70 | 250 | — | Table 8 (page width; column set reduced) | "Not established" at every evaluable cutoff; calibration failure; 2024/157 base-rate shift; 2024/154 non-estimable; small windows; Stage D analysis withdrawn | Repeated caveats | Full G3 tables (S5a); withdrawn S5b |
| V-E Cross-season and heading | 0.60 | 250 | Reliability figure (page width, short) | Tables 6 + 7 merged (column or page width) | Both LOYO directions; under-prediction; heading helps only under a flexible baseline; 40.4% unavailable; inconclusive | — | S13, S16 |
| V-F Quantum versus classical | 0.55 | 220 | Quantum figure (column after regeneration, or page width short) | — | Registered (inconclusive, resolution defect) versus post-hoc labelled; 5/7 worse than linear (unmatched caveat); equal to trig; no advantage; cross-season penalty confound | — | Full 291-comparison record (S9) |
| VI Discussion | 0.65 | 550 | — | — | The four results; non-claims; inference; time; quantum theory link; lessons | Merge "Deep embedding" into the lessons | — |
| VII Limitations and threats | 0.45 | 400 | — | — | All items in G10 §7 (sites and seasons, ground truth, damage at origins, segmentation, interval uncertainty, alternative construct, generalisation, inference, simulation only, size, censoring, design coding, weather) | Compress wording only, no item removed | — |
| VIII Conclusion | 0.20 | 160 | — | — | Conclusions plus future work | — | — |
| Data/code, acknowledgment (+ AI disclosure) | 0.15 | 120 | — | — | DOI of dataset; code release DOI; licences | — | — |
| References (≈ 37–40 at 7.61 pt) | 1.10 | — | — | — | All cited works | — | — |
| Biographies (n authors, with photos) | 0.40 | ~80 per author | — | — | Required by IEEE Access | — | — |
| **Total** | **12.0** | **≈ 6,000** prose + 250 abstract | **4** | **8** | | | |

**Implications**
- The prose target is **≈ 6,000 words**, about 5% below G10's ≈ 6,300.
- The reduction comes from **converting bullet lists to prose**, not from removing results.
- **Contingency:** if the test compile overruns, the order of moves is:
  1. move the reliability figure to the supplement (keep its text and Table 6);
  2. shorten Table 2 by moving contrasts 10–13 (penalty coupling and baseline variants) to the supplement, keeping a sentence that reports them;
  3. tighten Related Work.

  **Never:** reduce font size or margins, remove negative findings, or remove limitations.
- **Abstract:** the G10 abstract must shrink from ≈ 470 to ≤ 250 words, become one paragraph, and spell out abbreviations (RGB, ResNet, PR-AUC) or avoid them. The boundary statements in §11 are the non-negotiable content.

## 9. Figure and table placement plan

**Existing figures** (`paper/figures_recovery_v2/`; PNG at 200 dpi; generator `scripts/recovery_v2/make_paper_figures_g10.py`; source CSVs present)

| Figure | Purpose / result | Essential? | Placement | IEEE compatibility now |
|---|---|---|---|---|
| Fig 1, event timing by season | Cohort timing; later events in 2024; heading means | Yes (dataset, cross-season context) | **Main, column width** | 1280 px → 366 dpi at 3.5 in. OK for colour, below 600 dpi for line art. Embedded title text should move to the caption. |
| Fig 2, primary contrasts | The same information as Table 2 | No (redundant with Table 2, which carries both inference columns) | **Supplement** | Embedded multi-line title states the inference caveat; it must become caption text |
| Fig 3, quantum versus classical | The negative quantum result against linear and trig controls | Yes (quantum claim) | **Main** | 1800 px → 251 dpi at page width 7.16 in (**below 300**); 514 dpi at column width. Embedded `suptitle` must move to the caption. |
| Fig 4, reliability at H3 | Within-season under-prediction; cross-season miscalibration | Yes, moderately (calibration claim #15) | **Main, page width** (first candidate to move if over budget) | 2000 px → 279 dpi at 7.16 in (**below 300**). 3-panel 10 × 3.5 in aspect suits page width. |
| Fig 5, sensitivity of the RGB estimate | 13 analyses; the interval-censoring effect | Yes (the only "Supported" claim, #16) | **Main, column width** | 366 dpi at 3.5 in; embedded title to the caption |

**Required for every figure (Phase 2):**
- regenerate as **vector PDF** at the final size (3.5 or 7.16 in), using the existing generator and the same CSVs, with no change to the data;
- move titles and annotations into captions;
- use a Helvetica or Arial or Times family with fonts embedded;
- label axes in words with units;
- keep text at 8–10 pt.

**Numbering:** the G10 text cites Figure 5 (§5.4) before Figure 4 (§5.6). IEEE numbers figures in order of first citation, so the figures must be renumbered.

**Tables**

| Table (G10) | Purpose | Essential? | Placement | Format note |
|---|---|---|---|---|
| Covariate sets (§4.2) | Defines cal, Y, D, X, R, R42, E, P, Dmg; marks P and Dmg as circular | Yes | Main, column width, condensed | — |
| Validation design (§4.5) | Names the protocols | No (prose suffices) | Converted to prose | — |
| 1: Damage at origins | Shows that "no counted object" ≠ undamaged | Yes | Main, column | — |
| 2: Registered 13 contrasts | Both inference columns | Yes | Main, page width | Rows 10–13 are the contingency move |
| 3: Image family, three-part rule | Central inference result (all inconclusive) | Yes | Main, page width | Abbreviate column heads; define them in the caption |
| 4: Origin subsets C1–C3 | C1 null | Yes | Main, column | — |
| 5: Event definitions | ≥ 100-px null; wide-interval exclusion | Yes | Main, column | Mark the cross-season columns as descriptive |
| 6: Cross-season | LOYO both directions | Yes | Main, **merged with 7** | — |
| 7: Heading versus calendar | Smoothing dependence | Yes | Main, merged with 6 | — |
| 8: Forward chaining | "Not established" | Yes | Main, page width; drop "BS base / cal" detail to the supplement if needed | — |
| Supplement S0–S18 | Full records | — | Supplement PDF | Markdown → PDF; see the wording note in §12 |

**Table rules:**
- titles above tables;
- footnote letters for table notes;
- no vertical rules needed;
- the class prints `TABLE 1` (Arabic) by default, whereas `tqe.tex` text says Roman numerals. Follow the class and the current IEEE Access template (§12, C3).

## 10. Citation and reference audit

**Status of the record** (`paper/REFERENCES_VERIFIED_recovery_v2.md`; 38 entries)
- The G10 manuscript cites **37 of them**, all present in the record (96/96 number check, 37/37 references; doc 25 §6).
- **Pedregosa et al. (2011)** (record #33) is verified but **not cited** in G10. Cite it only if scikit-learn is used and named in Methods; otherwise omit it.
- `paper/REFERENCES.bib` is **superseded** (pre-recovery, listed in `paper/SUPERSEDED.md`) and must not be used. A new `.bib` must be generated from the verified record.

**Claims each reference supports**

| Role | References (G10 numbering) |
|---|---|
| Dataset and segmentation pipeline | Anderegg 2025 dataset [2]; Anderegg & McDonald 2026 [3]; Zenkl 2022 [37]; Zenkl 2025 [36]; Anderegg 2023 [4]; Karisto 2018 [19] |
| Disease importance and imaging context | Fones & Gurr 2015 [14]; Savary 2019 [30]; Mahlein 2016 [22]; Mohanty 2016 [24] |
| Interval-censored survival | Turnbull 1976 [33]; Lindsey & Ryan 1998 [21]; Cox 1972 [11]; Royston & Parmar 2002 [29] |
| Prediction-model evaluation | Collins 2015 (TRIPOD) [10]; Van Calster 2019 [34]; Vickers & Elkin 2006 [35] |
| Validation and inference (methodology core) | Roberts 2017 [28]; Nadeau & Bengio 2003 [25]; Field & Welsh 2007 [13]; Efron & Tibshirani 1993 [12]; **Owen 2007 [26]** (the two-way bootstrap); Holm 1979 [17] |
| Generalisation / representation | Koh 2021 (WILDS) [20]; He 2016 (ResNet) [16]; Baltrušaitis 2019 [5] |
| Quantum architecture and interpretation | Schuld, Sweke & Meyer 2021 [32] (Fourier-series basis for the trig control); Havlíček 2019 [15]; Schuld & Killoran 2019 [31]; Cerezo 2021 [9]; McClean 2018 [23]; Abbas 2021 [1]; Biamonte 2017 [7]; Huang 2021 [18]; Bowles 2024 [8] |
| Software | Paszke 2019 (PyTorch) [27]; Bergholm 2018 (PennyLane) [6] |

**Format conversion**
- IEEE Access uses IEEE numeric style: `[n]`, numbered in order of first citation.
- The G10 text is APA author–year, so every in-text citation must be converted.
- Author lists: all names up to six; more than six names → first author plus "et al." (IEEE Reference Guide).
  - Affected: Karisto, Zenkl 2022, Roberts, Cerezo, Koh, Paszke, Havlíček (7 authors) and Huang (7 authors).
  - "Bergholm, Izaac, et al." becomes "V. Bergholm *et al.*".
- The abstract must contain no citations.

**Items that need checking before submission (not resolved here; nothing invented)**

| Reference | Issue | Status |
|---|---|---|
| Bowles, Ahmed & Schuld 2024 | Cited as an arXiv preprint. The IEEE guide prefers the published version if one exists. | **Requires checking** for a peer-reviewed version |
| Efron & Tibshirani 1993 | Publisher conflict (Crossref "Springer US" versus Chapman & Hall; CRC record dated 1994) | **Requires author confirmation** |
| Holm 1979 | Confirmed from secondary sources only (JSTOR blocked); no DOI | Verified (secondary); a primary check is recommended |
| Paszke et al. 2019 | NeurIPS pages not in the metadata | Verified without pages; IEEE format needs the proceedings form; **pages unverified** |
| Cox 1972 | Pages 187–202 (Crossref) versus the 187–220 often cited (with discussion) | Use 187–202 as verified |
| Zenkl et al. 2022 | Published 2022-01-04 in vol. 12 (the 2021 volume) | Verified; use vol. 12, 2022 |
| Van Calster et al. 2019 | Group author (STRATOS) | Verified; format the group author per IEEE |
| Koh et al. 2021, Pedregosa 2011, Paszke 2019, Holm 1979 | No DOI | Acceptable (cite the URL or proceedings) |
| Anderegg 2025 (dataset) versus Anderegg & McDonald 2026 (paper) | Different titles and DOIs; **not duplicates** | Cite both: the dataset in IEEE dataset format |
| **Missing citation:** the dataset's processing code (leaf-toolkit segmentation and the SymptomTracker counter) that defines the event (G10 §3; Supplement S0) | The source code is named, but no citation or URL is in the reference list | **Must be identified and verified** before Phase 2 cites it |
| **Missing citation:** MeteoSwiss Open Government Data (station Kloten) | Named in Data availability ("terms of use to be confirmed"); weather is exploratory and excluded | Cite in IEEE dataset or online format, or drop the mention; **terms unverified** |
| Retraction check | Required by the IEEE Access checklist | **Not yet done** |

## 11. Main paper versus supplementary allocation

**Scientific boundaries (from the task, doc 21 §5 and doc 22)**

Each boundary must appear in the main paper (the abstract, Results and Limitations, as marked):

| Boundary | Where |
|---|---|
| Outcome = first segmenter-counted lesion object (size- and area-gated) | Abstract, §III-B, title context |
| Not molecularly confirmed infection onset | §III-B, Limitations |
| Not pre-symptomatic detection | §VI, Limitations |
| RGB not established as independent early-warning information | Abstract, §V-B, §VI |
| Reliable forecasting not demonstrated | Abstract, §V-D, §VIII |
| Heading improvement inconclusive; heading unavailable at 40.4% of origins | Abstract, §IV-B, §V-E |
| No quantum advantage in the evaluated experiments | Abstract, §V-F, §VIII |
| Cross-season generalisation not established | Abstract, §V-E, §VIII |
| R is a retrospective model, not a validated forecasting system | §V-A, §VI, §VIII |

**Main paper:** all items in §8's "Essential content" column.

**Supplement (IEEE Access "media", converted from `PHYTOQ_SUPPLEMENTARY_DRAFT.md`):**
- S0–S18;
- the redundant Fig 2;
- full binary metrics;
- the secondary comparison families;
- the full quantum comparison set;
- deviations (S10);
- the QC record (S11);
- the withdrawn Stage D forward-chaining table (S5b), kept labelled WITHDRAWN.

**Supplement clean-up needed before conversion (wording only; no result changes):**
- Repository source paths such as `stageG/analysis/...` should be replaced by a pointer to the archived release.
- Legacy row labels such as "onset dated at right end R" (Table S6) use "onset". The main text's outcome terminology ("event") should be applied consistently, so that "onset" cannot be read as infection onset.

## 12. Risks, conflicts and unresolved questions

| # | Type | Item | Proposed resolution |
|---|---|---|---|
| C1 | Template versus venue | The downloaded package is the **2020 TQE variant of the IEEE Access class**. IEEE Access requires its **current template** (2026-05 zip), which has not been downloaded or compared. | Phase 2: download the official IEEE Access LaTeX zip (needs your permission) and diff it against `ieeeaccess.cls`; build on the current one. |
| C2 | Template text versus official | `tqe.tex` cites ScholarOne, `keywords@ieee.org`, CC BY and graphicsqc. Current pages say: Author Portal (TQE); IEEE Thesaurus; licence not stated (TQE) or CC BY or CC BY-NC-ND (Access). | Follow the official pages |
| C3 | Within the template | Table numerals: Roman (`tqe.tex` text) versus Arabic `TABLE 1` (class) | Follow the current IEEE Access template output |
| C4 | Official sources | TQE APC $1,995 (TQE page, 2024) versus $2,160 IEEE-wide 2026 | Moot if IEEE Access is chosen ($2,160); otherwise ask TQE |
| C5 | Official sources | IEEE Access 20-page FAQ appears twice with different wording | Moot at 12 pages |
| C6 | Abstract | Abstract limit: the template says 150–250 words; the Author Center says ≤ 250; IEEE Access pages give no number | Write ≤ 250 words |
| C7 | Keywords | Author Center 3–5 in the article; IEEE Access 3–10 in the system | 5 in the article; the same plus up to 10 in the system |
| R1 | Fonts | The Overleaf compile substitutes fonts (missing IEEE font maps; invalid `\fontseries{n}`). Page counts on Overleaf are therefore approximate. | Accept; IEEE re-typesets. Measure page length on the current IEEE Access template. |
| R2 | Figures | Two figures are below 300 dpi at page width; all are raster with embedded titles | Regenerate as vector PDFs from the existing CSVs (no data change) |
| R3 | Data statement | G10 "Data and code availability" names the retired branch `recovery/full-scientific-remediation` and says "not yet committed". The work is now on `main` (`ac4dc84`), and **the repository is private** (doc 25). | Before submission: a public release with an archival DOI (for example Zenodo) and the README; update the statement. Your decision. |
| R4 | Declarations | Biographies are required for all authors; the author list, affiliations, ORCID and funding are not in the repository | Authors to supply |
| R5 | AI disclosure | IEEE requires disclosure of AI-generated content (system and sections) in the Acknowledgment. The repository's drafts and analyses were prepared with AI assistance. | Authors to word the disclosure |
| R6 | Style | G10 is bullet-heavy Markdown, and IEEE Access screens grammar strictly | Convert to prose paragraphs with no change of meaning; use the IEEE grammar checker |
| R7 | Title | The selected title (27 words, a question) is long but not prohibited by any official page read; it contains no abbreviations or formulas. | Keep (author decision recorded in G10 summary) |
| R8 | Weather terms | MeteoSwiss terms of use unconfirmed | Confirm, or remove the mention |
| R9 | Number fidelity | Conversion to LaTeX could alter numbers | Extend `check_manuscript_numbers_g10.py` to read the `.tex` output before any submission |
| R10 | Overleaf | The Overleaf project is the TQE template; writing PhytoQ into it would mix venues | Create a new Overleaf project from the current IEEE Access template, or replace the files in this one, only with your approval |
| Q1 | Open | Target venue: IEEE Access (recommended) or TQE? | Your decision |
| Q2 | Open | Article type: Research Article (recommended)? | Your decision |
| Q3 | Open | Authors, affiliations, corresponding author, ORCIDs, funding, biographies and photos | Authors |
| Q4 | Open | Licence (CC BY or CC BY-NC-ND) and APC payment | Authors |
| Q5 | Open | Public code release and archival deposit of `runs/recovery_v2/` (353 MB) | Your decision |

## 13. Implementation plan for Phase 2 (after approval)

1. **Decisions:** confirm Q1–Q5.
2. **Template:**
   - with your permission, download the official IEEE Access LaTeX template (2026-05 zip) and record its file list and checksums;
   - diff its class against the 2020 `ieeeaccess.cls`;
   - with your approval, set up the Overleaf project (a new project, or files replaced in this one);
   - leave the `.cls` files unmodified.
3. **Bibliography:**
   - generate `phytoq.bib` from `REFERENCES_VERIFIED_recovery_v2.md` only (37 cited entries);
   - resolve the §10 checks: Bowles, Efron, processing-code citation, MeteoSwiss, retraction check;
   - use IEEE numeric style.
4. **Text:** convert G10 section by section into the §7 structure:
   - rewrite the abstract (≤ 250 words);
   - convert bullets to prose;
   - keep every number verbatim;
   - keep the §11 boundaries;
   - no new analysis.
5. **Figures:**
   - add a figure-export option to `make_paper_figures_g10.py` (or a sibling script): vector PDF, final sizes, titles moved to captions, the same CSVs;
   - renumber the figures in citation order;
   - move Fig 2 to the supplement.
6. **Tables:**
   - typeset Tables 1–8, merging 6 + 7, with the covariate table condensed;
   - captions carry the inference labels: "plot bootstrap", "evaluation-sample prevalence", "post-hoc".
7. **Test compile and calibration:**
   - measure pages against the §8 budget;
   - apply the contingency order in §8 only if needed.
8. **Supplement:**
   - convert S0–S18 to an IEEE-styled supplementary PDF;
   - apply the terminology and path clean-up (wording only).
9. **Verification:**
   - number check on the `.tex`;
   - claim audit against doc 22;
   - boundary checklist (§11);
   - restricted-terms scan;
   - figure dpi and font check.
10. **Report:** write doc 28 (the implementation record). No commit or push without your instruction.

## 14. Mandatory submission checklist (IEEE Access; [OFFICIAL] unless marked)

- [ ] Current IEEE Access template used; LaTeX source **and** matching PDF; each file ≤ 40 MB (submission-guidelines)
- [ ] Abstract: one paragraph, ≤ 250 words (Author Center); no numbered citations or equations (Access post-acceptance guide); no abbreviations (Author Center)
- [ ] 3–10 keywords selected at submission (Access); 3–5 index terms in the article (Author Center)
- [ ] Biographies for **all** authors below the references (Access); photos for the final files
- [ ] Submitting author has a public, populated ORCID (Access)
- [ ] All authors listed in both source and PDF (Access)
- [ ] AI-generated content disclosed in the Acknowledgment, naming the system and the sections (Access; Author Center)
- [ ] Grammar checked (Access: poor grammar is rejected)
- [ ] References checked, including for retractions (Access); IEEE reference style, with six-author "et al." rule (IEEE Reference Guide)
- [ ] Abbreviations defined at first use (Access)
- [ ] Figures ≥ 300 dpi (colour) or ≥ 600 dpi (line art), or vector, fonts embedded, 3.5 or 7.16 in wide (Author Center)
- [ ] Supplementary material as separate labelled files; code and data with a README (Author Center; Access "media")
- [ ] No "Lena" image (Access, trivially satisfied)
- [ ] No duplicate submission (Access)
- [ ] Graphical abstract 660 × 295 px JPG, < 45 KB, caption ≤ 60 words, at the final-files stage (Access)
- [ ] APC $2,160 (+ tax) and licence choice (CC BY or CC BY-NC-ND) at acceptance (Access)
- [ ] `\EOD` at the end of the last biography [TEMPLATE, class-enforced]
- [ ] Self-imposed: ≤ 12 pages, including references and biographies; all §11 boundaries present; number check passes [PROJECT]

## Sources (accessed 2026-12-13)

- TQE: https://tqe.ieee.org/ · https://tqe.ieee.org/subject-areas/ · https://tqe.ieee.org/submission-process/ · https://tqe.ieee.org/faq/
- IEEE Access: https://ieeeaccess.ieee.org/about/ · https://ieeeaccess.ieee.org/authors/submission-guidelines/ · https://ieeeaccess.ieee.org/authors/preparing-your-article/ · https://ieeeaccess.ieee.org/authors/post-acceptance-guide/ · https://ieeeaccess.ieee.org/about/article-processing-charges/ · https://ieeeaccess.ieee.org/authors/reproducibility/
- IEEE Open APCs: https://open.ieee.org/for-authors/article-processing-charges/
- TAFE (IEEE CAS Society): https://ieee-cas.org/publication/ieee-transactions-agrifood-electronics · https://ieee-cas.org/tafe-manuscript-submission-guide · https://ieee-cas.org/guidelines-authors
- IEEE Author Center: structure-your-article; resolution-and-size; prepare-supplementary-materials; submission-and-peer-review-policies; ieee-editorial-style-manual (Reference Guide); ieee-article-templates (full URLs in §4.4)
