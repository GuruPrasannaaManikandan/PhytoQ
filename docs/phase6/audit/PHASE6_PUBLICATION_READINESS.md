# PHYTOQ — PHASE 6 PART J: PUBLICATION READINESS EVALUATION

**Reviewer Assessment Date:** 2026-11-28  
**Evaluated Package:** Phase 5 Draft + Phase 6 Independent Audit & Revised Manuscript ([`PHYTOQ_RESEARCH_MANUSCRIPT_PHASE6_REVISED.md`](../paper/PHYTOQ_RESEARCH_MANUSCRIPT_PHASE6_REVISED.md))

---

## 1. Twelve-Area Journal Reviewer Assessment

| Area | Evaluation | Concise Justification |
|---|---|---|
| **Research novelty** | **Strong (Methodological & Auditing)** | Combines longitudinal leaf+weather anti-leakage auditing, sub-threshold mask reconstruction (`85`-px gating), `2023->2024` acquisition drift forensics, and controlled negative-result QML ablations. Architectural components (`ResNet-18`, `GRU`, `4q VQC`) are standard rather than fundamentally novel. |
| **Scientific contribution** | **Strong** | Quantifies how `58.8%` sub-threshold necrosis inflates apparent `"pre-lesion"` scores, isolates true `85`-free (`Cohort B`) & clean (`Cohort C`) signal, proves `2024` RGB clean-leaf collapse without weather anchoring, and debunks unsubstantiated QML claims. |
| **Dataset suitability** | **Good (w/ Documented Limits)** | ETH *SympAtique* (`1,628` origins / `260` leaves / `72` plots) supports pre-lesion-threshold emergence forecasting cleanly, though single-site (`Zürich`/`KLO`), two seasons (`2023–2024`), and lacking `t_inf`. |
| **Biological validity** | **Good (Post-Phase 6 Clarification)** | Exactly grounded in `SymptomTracker.py` morphology + `data_leaf.rds` (`0` mismatches). Clarifying `Cohort B`'s `51.2%` rust/`4.3%` pycnidia co-infection prevents biological overstatement. |
| **Temporal forecasting validity** | **Very Strong** | `0` future weather errors across `3,256` CSVs, `0` censoring errors, strict `t <= t0` sequences, and quantified `~24.3 h` median (`45.5 h` `p90`) interval discretization uncertainty. |
| **Model methodology** | **Solid** | Appropriate classical (`LogReg/LGBM/RF`), temporal (`GRU`, `Seq4`), and `4–6q` VQC baselines; one minor Phase 5 `224x224` suppression inconsistency quantified and resolved in Phase 6. |
| **Statistical rigor** | **Good (Minor Polish Needed)** | Plot-cluster bootstrap CIs & multi-seed ablations are strong; Phase 6 added `TOST` equivalence (`0/4` at `±0.03`) & `Holm-Bonferroni` corrections (`p_adj = 1.000`), closing the over-interpretation of `"parity"`. |
| **Quantum contribution** | **Honest Negative Result** | No demonstrated quantum advantage across `12` controlled Track A comparisons (`3–15x` simulation cost; `seed 2026` epoch-2 collapse on Zenodo). Valuable corrective benchmark against hype. |
| **External validation** | **Moderate (Related-Task Benchmark)** | *Zenodo `22769969`* (`N=240` tiles, `LogReg 28d ROC 0.959`) is a credible related-task spatial benchmark (`B`), NOT direct leaf-level cross-geography validation (`micro-plots` unencoded). |
| **Interpretability** | **Candid & Self-Critical** | Quantitative `N=71` Grad-CAM exposes background silhouette leak (`0.217–0.271`); multi-seed `WeatherGRU` permutation confirms `DewPoint` stability (`+0.075..0.091`); explicit non-causal warning on uniform `~1.384` attention. |
| **Reproducibility** | **Strong (Track A Bit-Exact)** | Track A cohorts, cross-year, and multi-seed `E5/E6` reproduced identically (`0.0000` delta); `25/25` pytest passing (`19.57s`); main minor gaps are `0` saved `.pt` weights under `runs/phase5/` and `Zenodo` thread sensitivity on `N=48` val folds. |
| **Manuscript quality** | **Publication-Grade After Minor Corrections** | Clear structure and `12` publication figures backed by source CSVs; Phase 6 corrected the `E1_weather_rf H7` footnote transposition, unverified `Zenodo` DOI string, `"parity"` vs `TOST` phrasing, and software/author citations. |

---

## 2. Summary of Strengths, Weaknesses, Missing Controls & Remaining Limitations

- **Major Strengths:** Exact source-code-level ground-truthing of labels (`SymptomTracker.py` + `data_leaf.rds`); `0` critical split/feature/future leakage; cross-year failure analysis (`2024` RGB clean-leaf collapse rescued by `WeatherGRU`); honest negative QML evidence (`p_adj = 1.000`) plus wider classical width (`16d/32d`) controls; self-critical Grad-CAM & modality-drop diagnostics.
- **Major Weaknesses:** Single site / 2-year Track A wheat cohort (`72` plots, `11` test plots in `Primary`); `5`-fold CV & subgroups rely predominantly on `1` seed (`42`); `LightLeafCNN` background silhouette leak; no hardware NISQ run (justified because noise-free already shows parity/no advantage).
- **Ideal Future / Missing Controls (Optional Strengthening, Not Blocking Submission):** (1) Independent multi-site tracked wheat leaf dataset outside Switzerland; (2) full ROI-masked interior-only Grad-CAM / Seg-free `128x512` end-to-end training; (3) multi-seed execution inside `P5-STR-02` `Cohort B/C` CV; (4) saving Phase 5 `.pt` weights cleanly under `runs/phase5/`.
- **Remaining Limitations:** Unmeasured molecular infection time (`t_inf`); `~1–1.9 d` discrete visit interval noise; static `2023` Platt failure under `2024` climatic shift; Zenodo tile-level micro-plot mixing.

---

## 3. Target Publication Scope & Recommended Venues *(No Acceptance Promised)*

| Publication Category | Fit Assessment | Representative Peer-Reviewed Target Venues |
|---|---|---|
| **Plant Pathology & Precision Agriculture** | **Best Fit** | *Computers and Electronics in Agriculture* (Elsevier), *Plant Phenomics* (AAAS/SPG), *Plant Methods* (BMC), *Frontiers in Plant Science* (Technical Advances) |
| **Agricultural Artificial Intelligence / Data-Centric Audits** | **Strong Fit** | *Smart Agricultural Technology*, *Precision Agriculture*, *NeurIPS* / *ICML* / *CVPR* Workshops on Agriculture & Data-Centric ML Audits |
| **Applied Machine Learning** | **Moderate Fit** | Applied domain tracks emphasizing negative results, distribution shift (`2023->2024`), and causal feature auditing |
| **Multimodal Machine Learning** | **Moderate Fit** | Best positioned as an empirical robustness / modality-reliance case study (`Weather` vs `RGB` cold-start & shift) |
| **Quantum Machine Learning Applications** | **Strong Negative/Benchmarking Fit** | Suitable strictly as a rigorous classical-baseline & negative-result QML audit (*Quantum Machine Intelligence* benchmark section / *IEEE QCE* applications track), **not** as a quantum-advantage paper |
