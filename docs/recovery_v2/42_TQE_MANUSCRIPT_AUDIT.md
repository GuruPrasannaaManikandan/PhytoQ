# 42 — TQE manuscript audit (2026-12-31)

A line-level audit of the manuscript against the verified outputs, requested as a full TQE-reviewer pass. This document is
the deliverable set; it changes no manuscript file. The numerical verification it rests on was done against the stored
`runs/recovery_v2/` outputs in [doc 41](41_INDEPENDENT_SCIENTIFIC_AUDIT.md) and re-checked this session, not taken from any
execution report.

**Headline: one blocking decision, not a rewrite.** The manuscript already traces to the completed work, keeps its results
central, states a defensible gap, and carries the quantum-engineering content TQE expects. The one request in the brief
that cannot be actioned without a decision is Section 9 (first-person voice): it reverses the standing impersonal-voice
instruction recorded in CLAUDE.md and memory, and enforced at 0 pronouns throughout. No voice change, and no other
manuscript edit, was made pending that decision. The five scientific corrections from doc 41 are already in (commit
`be37cd7`), and `main.pdf` is refreshed from Overleaf (commit `e32fdcc`).

State at audit: branch `research/stageHIJ-tqe-extensions`, HEAD `e32fdcc`; `main.tex` SHA-256 `86afb7c5…` = live Overleaf;
`main.pdf` 17 pages = the same source; supplement 44 pages; 66 references; build 17 pages, 3 Overleaf warnings.

---

## Deliverable 1 — Experiment-to-manuscript traceability matrix
Every completed experiment class in the brief (A–U) maps to a manuscript location. "Main" = numbers in the body;
"Supp" = full tables in `PHYTOQ_SUPPLEMENTARY_DRAFT.md`.

| # | Experiment | Source output | Main | Supp | Result shown |
|---|---|---|---|---|---|
| A | Longitudinal survival task | stageB/stageG | §III, §V-A | S1–S5 | Event, cohort (460 leaves, 456 events, 4 censored) |
| B | Classical vs quantum | stageB; `I1` | Exp IV, Table 5 | S19 | No circuit supported over matched heads |
| C | Synthetic positive controls | stageJ/synthetic | Exp VI, Fig. synth | S21.1–S21.3 | Circuit lead 0.055 (CI 0.041–0.069) on circuit data only |
| D | Approximability / distillation | stageJ/approx | Exp VII | S21.7 | Median held-out R² 1.00 from 800 images |
| E | Fourier + entanglement | stageH/fourier; stageI | Exp V, Exp VII | S19, S21.8 | 58–100% cross-input share, 0 without entanglement |
| F | Expressivity / functional dimension | stageJ/expressivity | Exp VII, Table arch | S21.8 | 17→414→127 dims; ρ = −0.56 vs gain |
| G | Parameter-matched head | stageJ (rp24); `J2` | Exp V, Table robust | S21.6 | Difference 0.010, not supported |
| H | Classical surrogate | stageJ/approx | Exp VII, Fig. mech | S21.7 | R² 1.00; 88/103 coeffs carry 90% |
| I | Qubit scaling (2–8) | stageI; stageJ | Exp V, Table arch | S19, S21.8 | No gain; gradient variance falls ~480× |
| J | Depth (L1–L6) | stageI; stageJ | Exp V, Table arch | S21.8 | No gain at 3/4/6 layers |
| K | Gradient variance | stageJ/expressivity | Exp VII, Fig. mech | S21.8 | ≤1.5% of gradients < 1e-3 at L≥2 |
| L | Architecture comparison | stageJ/analysis | Exp VII, Table arch | S21.8 | 14 architectures, none supported |
| M | Finite shots | stageH; stageI | Exp V, Table robust | S19 | 512 shots within 0.001 nats |
| N | Noise sensitivity | stageH/noise; stageI | Exp V, Table robust | S19 | +0.020 at depolarizing p₂=0.1 |
| O | Compilation | stageJ/transpile | Exp VII | S21.9 | 8 CNOTs native, 17 heavy-hex |
| P | Connectivity / gate counts | stageJ/transpile | Exp VII, Table arch | S21.9 | line/ring/heavy-hex gate counts |
| Q | Resource / execution cost | stageJ/transpile | Exp VII | S21.9 | ≈5×10⁹ executions per fit |
| R | Decision-rule Monte Carlo | stageJ/mc | Exp VI, Table mc | S21.4 | Rule level 0.037 vs single 0.30; MDE 0.05–0.08 |
| S | Classical survival baselines (trees) | stageJ/trees; `J4` | Exp V, Table robust | S21.6 | Highest mean, none supported |
| T | Robustness / shift | stageJ/synthetic shifts | Exp V, Exp VI | S21.3 | Rankings hold under 5 shifts |
| U | Audit items (B=20k, equivalence) | stageJ/audit | Exp II, Exp IV | S21.5 | 0 reclassifications; 2 of 7 equivalent date-aware |

Also present and traced: Experiment I (color signal, §V-A), Experiment II (what it reflects, §V-B), Experiment III
(transfer/forecasting, §V-C). **No completed experiment class is absent from the manuscript.** Items correctly left in the
supplement (supporting detail, not central): the second fold map, seed stability, the extended-λ sensitivity heads, and
the per-mode replicate tables.

## Deliverable 2 — Scientific-content audit
The body is already evidence-led: each of Experiments I–VII states configuration, measure, numbers, CIs and a verdict,
and Tables 5–8 plus Figs synth/mech carry the quantitative load. The expressivity and gradient passages give actual
configurations and measured statistics rather than narrative (functional dimensions per architecture; the 480× variance
drop; the ≤1.5% small-gradient fraction), which is what Section 3 of the brief asks for. No paragraph was found that
describes an experiment without reporting its outcome.

## Deliverable 3 — Results-section completeness
The Results section answers each of the five introduced questions, in order, with numbers in the body:
beat matched controls (Exp IV: no), find a known signal (Exp VI: yes on circuit data, 0.055), what the circuits compute
and classical reproduction (Exp VII: R² 1.00), trainability/expressivity with width and depth (Exp VII + Table arch), and
cost/noise (Exp VII + Table robust). The central findings are in the main paper, not hidden in the supplement.

## Deliverable 4 — Novelty assessment
**Genuinely new (empirically demonstrated here):**
* A circuit benchmark on a survival objective with controls matched not only on inputs but on *frequency* and on the
  *entire Fourier function class* (the 624-product head), so a gain cannot be charged to the encoding. Prior benchmarking
  (bowles2024) uses classification and does not frequency-match; survival+quantum work (qsurvclin, qsurvarxiv) has no
  frequency-matched control. This is the paper's stated central contribution and the audit agrees it is the strongest one.
* A decision rule whose level and minimum detectable effect are established by Monte Carlo on the real design, paired with
  a synthetic positive control that shows the pipeline can detect a circuit advantage. The combination — proving the test
  could have found the opposite result — is uncommon in applied QML.
* An interval-censored, delayed-entry formulation of first automated lesion detection, and the signal audit showing 80.1%
  of "lesion-free" frames already contain detected damage.
**Established methods applied, not claimed as new:** angle-encoding Fourier structure (schuld2021), classical surrogates
(schreiber2023, landman2022), barren-plateau / gradient-variance analysis (cerezo2021bp, mcclean2018), Qiskit compilation.
The manuscript cites these for what it reuses; the audit found no novelty claim that overreaches.
**No "no prior work exists" claim** is made beyond the literature-search-scoped gap statement, which is correctly hedged
("As far as the authors know", "no study found in the literature search").

## Deliverable 5 — Research-gap assessment
The gap (§II-E) is specific and defensible: three named gaps (frequency-matched control for quantum survival models;
first-automated-detection as an interval-censored event; whether an early signal merely tracks existing damage), each tied
to cited prior work and each addressed by a named experiment. It avoids generic "QML is underexplored" phrasing. No change
needed.

## Deliverable 6 — TQE positioning
Quantum-engineering content is present and central to Experiments V and VII: circuit/entanglement design, functional
dimension, trainability and gradient scaling, classical approximability, compilation to a native basis, connectivity and
gate counts, finite-shot behaviour, noise sensitivity, and execution budget. The biological task is correctly framed as
the experimental setting, not the contribution. Honest caveats for a TQE reviewer, already visible in the paper: the
scientific result is negative, everything is simulated (no hardware; simulated noise is labelled as such), and the
positive control shares the circuit architecture. The novelty is methodological. This is consistent with the standing
plan to submit to IEEE Access first at TQE-level rigour; the audit does not recommend re-aiming the submission venue.

## Deliverable 7 — First-person writing audit (the blocking item)
The manuscript is deliberately impersonal: 0 occurrences of we/our/us, and third-person self-reference is used throughout
("the article", "this study", "to the authors' knowledge"). Section 9 of the brief asks for the opposite — "we/our"
across abstract, introduction, methods, results, discussion and conclusion. **This reverses an explicit standing
instruction** ("Write in an impersonal voice (no we/our/they)", CLAUDE.md and memory `phytoq-paper-workflow`), enforced
at every prior edit. It is a large, outward-facing change (roughly 180–220 sentences, including the abstract and every
experiment paragraph) and it alters the submitted artifact. It is therefore held for the author's decision (closing
question). If approved, the conversion is mechanical but extensive: self-references become "we" while external-literature
attributions, mathematical definitions and established facts stay as they are, and an invariance check (numbers,
citations, hedges, page count) follows. If declined, the paper keeps the voice it was written in and Section 9 is the one
part of the brief intentionally not applied.

## Deliverable 8 — Narrative / repetitive passages
The paper is already information-dense at 17 pages. Minor, optional trims (only if space is ever needed, each ~1–2 lines):
the second paragraph of the Introduction restates the two interpretation problems that §II then develops; the opening of
the Discussion ("Why the Circuits Did Not Help") lightly restates Exp IV. Neither is filler that hides work, and neither
needs changing now. No unsupported or repeated-conclusion passages were found.

## Deliverable 9 — Missing experimental findings
None material. Every completed experiment is represented (Deliverable 1). Candidates a reviewer might ask to see in the
body rather than the supplement — the second fold map and the seed-stability check (both Stage I) — are robustness
confirmations, appropriately in S19; promoting them would add length without changing a conclusion.

## Deliverable 10 — Necessary manuscript modifications
1. **First-person voice** — only if the author reverses the standing instruction (Deliverable 7). Blocking decision.
2. Nothing else is required. The five scientific corrections are already applied (doc 41 §6, commit `be37cd7`): the
   Conclusion equivalence count, the 22-condition wording, the Fourier-coefficient medians, the 1.5% gradient bound, and
   the parameter-count/penalty-boundary qualifications. The audit found no further inaccuracy, unsupported claim, or
   missing-evidence item that warrants a manuscript edit.

## Deliverable 11 — Final verification report
* `main.tex` SHA-256 `86afb7c5e76fc4b14d3e1d4716f7f3c4271e0e57d3c6f6f9bc7c575220205231`, identical to the live Overleaf
  document (re-hashed in-browser this session).
* `main.pdf` is the Overleaf build: 17 pages, three author photos embedded, all five corrections present, superseded
  wordings gone; decoded bytes hash `91475d9d…`, matching the browser fetch.
* Supplement 44 pages, S0–S18 unchanged, S19–S21 current; the two S21 notes added for the audit corrections.
* 66 references, first-citation order; local build 17 pages, 39 overfull boxes (= pre-edit baseline), no undefined
  references.
* Tests unchanged from commit state: `tests/recovery_v2` 65 passed, 1 skipped, 1 failed (derived leaf images absent).

## Deliverable 12 — Change log for this audit
No manuscript, supplement, figure, result or Overleaf change was made in this audit. The only new file is this document.
Prior related commits on the branch: `be37cd7` (five corrections), `e32fdcc` (main.pdf refresh), `8aeb241` (doc 41).

## Remaining publication blockers (unchanged)
Author-supplied only: acknowledgment and funding (placeholder at `main.tex` line 621), ORCID iDs, corresponding-author
e-mail, AI-use disclosure, co-author approval, biography confirmation. Plus, if wanted, a release asset for the Stage H–J
outputs. None of these can be filled with invented information.
