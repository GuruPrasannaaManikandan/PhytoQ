# 37 — Pre-submission review of the TQE manuscript and where each point stands (2026-12-30)

Source: an AI reviewer's assessment of the 12-page PDF, pasted by the first author on 2026-12-30, plus advice from a senior
colleague. This file summarises it so that a new session can continue without the chat. Read with doc 36 (handoff) and
doc 35 (Stage H plan).

## 1. The reviewer's verdict
* Scope fit for IEEE TQE: **8.5/10** (quantum computing, QML, benchmarking). TQE does not require quantum advantage;
  a rigorous negative benchmark is publishable if the evidence is strong.
* Overall scientific quality **7.2/10**; submission readiness **3/10**; predicted outcome **major revision / possible
  rejection** if submitted as it was.
* Scores: novelty 7.5, research gap 8, methodology 8, quantum contribution 7, data and design 7.5, statistics 7,
  results 7.5, figures and tables 7.5, reproducibility 8.
* Strongest contribution: the **frequency-matched trigonometric control** (gap 1). Core message worth keeping:
  "an apparent advantage of a variational circuit may disappear when its classical counterpart gets the same encoding
  frequencies and the statistics account for dependence."
* Novelty limits to state honestly: frequency matching is not new as an idea (the contribution is its systematic use on
  an interval-censored survival objective); interval censoring is established; the data set is public and existing.

## 2. The first author's own concerns
* "The more rigorous the results, the more likely publication." The quantum part looks thin: Table 4 (experiments) is
  "very simple", only a quantum layer, four qubits, two layers. → Add Experiment V (robustness) with real quantum
  engineering content: noise, shots, depth, width, Fourier analysis of what the circuits learn.
* Senior colleague: remove personal pronouns (we/our/they). **Done** (doc 36).

## 3. Reviewer points and status

| # | Point | Status |
|---|---|---|
| 1 | Quantum contrasts lack the three-test rule used for the color contrasts (two-way bootstrap "could not be applied") | **Open → Stage H refit** stores per-interval output; run analysis F1 |
| 2 | Justify / test the ±0.03-nat equivalence margin | **Done (stored data)**: equivalent to trig at ±0.01…0.05 = 1/3/6/7/7 (additive), 0/2/6/7/7 (replacement); vs linear 0/0/0/0/2, 0/0/0/0/1. Equivalence bounds 0.009–0.038. Not yet in the paper. Also state the anchor: 0.03 ≈ 20% of the largest effect in the study (color gain 0.147). |
| 3 | Penalty asymmetry favours the linear head | **Open → Stage H `lin_fs1`** (linear head, input scale fixed) |
| 4 | Shot noise and gate noise; no hardware | **Open → Stage H shots / noise** (simulated only; state clearly, no hardware claim) |
| 5 | Only 4 qubits, 2 layers; more capacity | **Open → Stage H `q1_L4`, `q1_n6`** with matched lin6/trig6 |
| 6 | Why does removing entanglement change nothing? | **Open → Stage H Fourier**; smoke check: trained q1 puts 99.6% of spectral variance in cross-input terms, so entanglement is used but its products carry no held-out information |
| 7 | Table 3: add function complexity, parameters, simulation cost | Open: add a column (s per fit from `stageB_fits.csv sec_per_outer_fit`, and/or max Fourier order) if space allows |
| 8 | Separate confirmatory from exploratory findings clearly | Mostly done in text; Table 4 should mark Experiment IV's formal tests and all of V as post hoc |
| 9 | Covariate sets: separate predictive from diagnostic/reference covariates | Partly done (lesion-area and damage sets "only as references"); consider a column or footnote in Table 2 |
| 10 | Cross-season transfer failed in one direction; forecasting not established | Already stated plainly; keep it prominent; candidate to move Table 8 to the supplement if space is needed (ask the first author) |
| 11 | Selected cohort (568 of 1,029 leaves excluded); one site, two seasons; 4 censored | Already in Limitations; keep conclusions restricted to this cohort |
| 12 | Figure 5 readability / prominence; dense tables; notation consistency check | Open (light polish) |
| 13 | Supplement not seen by reviewer | Not a problem: submitted as a separate file; rebuild it after Stage H (new section S19) |
| 14 | DOI / publication-date placeholders in the header | **Not an author task**: IEEE fills them |
| 15 | Corresponding-author email, acknowledgment, funding | **Open: authors must supply** |
| 16 | Missing co-author biography/photo | **Done** (all three, 11 lines each; Deeraj to confirm his text) |
| 17 | Abstract 150–250 words | Done: 249 words; keep ≤ 250 after adding robustness |
| 18 | External validation / independent split | Cannot be done with this data set; state as a limitation (already there) |

Reviewer questions expected from referees (answer each in the paper or the response letter):
why the frequency-matched control is sufficient; why ±0.03; why the quantum comparisons lacked the three-test rule;
generalisation beyond one site and two seasons; why entanglement does not matter; behaviour under shot noise;
independent reproducibility; sensitivity to the penalty asymmetry.

## 4. Other items still pending (from earlier audits)
* Supplement: add the corrected t-test, neural-head and weather sections; S9 title overruns the margin.
* `paper/COVER_LETTER.md`: update to the benchmark framing; write the response-to-reviewer style justification.
* `check_manuscript_numbers` script: update for the current layout.
* Chiang et al. (2024) reference has no DOI.
* Remove unused Overleaf files (tqe.tex, a1–a3.png, fig_event_timing, fig_primary_contrasts, fig_sensitivity).
* Authors to state any relation to the public repo `sakshid455/Quantum-LSTM-for-plant-disease-prediction` (doc 34).
* ORCID iDs, AI-use disclosure, co-author approval of title and framing.
* Before submission: deposit `runs/recovery_v2/` in a citable archive (the GitHub release is a start).

## 5. How the first author wants the work done
* All paper changes in the **live Overleaf project**, verified by SHA-256 of the editor text before and after; repo copy
  identical. Test-build locally first; stay at **12 pages** (page 12 holds the biographies).
* Never overclaim; keep hedges; label post hoc work as post hoc; no quantum-advantage claim.
* Impersonal voice; prose humanised sentence by sentence (natural, not mechanical passive).
* Commit or push only when asked. Author photos and `notes/` stay out of Git.
