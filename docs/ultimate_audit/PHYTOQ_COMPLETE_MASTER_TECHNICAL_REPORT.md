# PhytoQ — Complete Master Technical Report

**Project:** Hybrid Quantum Multimodal Framework (`PhytoQ`) — Software-Only Computational Research System  
**Repository:** `C:\Users\CH.SC.U4CSE24138\PhytoQ`

---

## Chapter 1 — Executive Summary
- **Implemented & Independently Verified:** Software-only pre-lesion-threshold foliar disease emergence forecasting (`H3`, `H5`, `H7`) using ETH Zürich *SympAtique* longitudinal wheat RGB imagery and MeteoSwiss KLO/ETH meteorology (`1,628` origins, `260` leaves, `72` plots, `2023–2024`), isolated Track B IoT benchmarks, `875` saved model bundles (`507` `.pt`, `368` `.joblib`), `51/51` Phase 16 metric recomputations (`max |diff| < 5e-5`), and a complete publication + learning package.
- **Headline Findings:** Regularized classical baselines (`H3` `E2_rgb_handcrafted_supp logreg PR-AUC = 0.6402`, `ROC-AUC = 0.7914`) rival deep multimodal networks; RGB carries the primary `Cohort_B` signal (`0.5406 -> 0.4162` on RGB drop); simulated VQC attention (`E6`) shows **no statistically significant advantage** over parameter-matched classical attention (`E5`) across `12` tests (Holm `p = 1.000`) while costing `1.7–2.7×` more CPU runtime.
- **Out of Scope / Not Established:** Physical IoT hardware, field deployment, molecular qPCR infection timing, physical QPU execution, and formal statistical equivalence.

## Chapter 2 — Research Background
Static single-image disease classifiers (PlantVillage, PlantDoc) detect already-manifested lesions. PhytoQ addresses **pre-lesion-threshold forecasting** (`+3 d`, `+5 d`, `+7 d`) by combining geometrically aligned longitudinal leaf sequences (*SympAtique*) with strictly causal antecedent meteorology (`336 h`), and evaluates whether data-reuploading VQCs offer any inductive-bias advantage under parameter-matched controls.

## Chapter 3 — Complete Repository Architecture
Recursive scan inventoried `1,579` directories and `15,949` files (`docs/ultimate_audit/REPOSITORY_COMPLETE_INVENTORY.csv`, `REPOSITORY_STRUCTURE_EXPLAINED.md`), spanning `src/` (`82` `.py`), `scripts/` (`19` `.py`), `tests/` (`17` `.py`), `data/` (`13,700` files), `runs/` (`875` bundles + `final_phase16/`), `paper/` (`21` files), and `docs/`.

## Chapter 4 — Dataset Engineering
- **Track A:** `1,628` origins (`2023`: `936`, `2024`: `692`), `260` leaves, `72` plots; `train = 1,142`, `val = 244`, `test = 242`.
- **Mask Semantics:** `0` bg, `42` healthy, `85` lesion/damage, `127` insect, `170` mildew, `212` pycnidia, `255` rust (`Cohort_B`: `mask85_px == 0`, `670` origins; `Cohort_C1`: `326` origins).
- **Leakage Controls:** `0` plot/leaf overlap, `hours_before_t0 < 0`, `TrainOnlyScaler`, `FORBIDDEN_FEATURE_COLS`, and `0` historical changes under adversarial future-injection (`2099-01-01 00:00:00`).

## Chapter 5 — Complete Software Architecture
`src/pipeline.py` orchestrates validation (`--stage validate`), smoke inference (`--stage smoke`, `7.89 s`), bundle exports, and Phase 5/Track B workflows, cleanly decoupled from `src/field_data/` (`35` modules, `26` CLI subcommands).

## Chapter 6 — Classical Machine Learning
`DummyClassifier`, `LogisticRegression`, `RandomForestClassifier`, and `LGBMClassifier` (`src/models/classical_tabular.py`). `E2_rgb_handcrafted_supp logreg` reaches `PR-AUC = 0.6402` (`H3`), `0.8177` (`H5`, `unsupp = 0.8219`), and `0.9047` (`H7`).

## Chapter 7 — Deep Learning
`WeatherOnlyNet` (`26,978` params), `RGBPrecomputedNet` (`58,306`), `RGBEndToEndCNNNet` (`61,697`), `MultimodalConcatNet` (`71,971`), and `MultimodalTokenAttentionNet` (`68,507` / `68,475`), all verified for forward shapes and non-zero finite gradients.

## Chapter 8 — Multimodal Learning
Fuses `336 h` weather (`11` channels), `<= 4`-frame RGB (`512`-d), `t0` RGB, and metadata into `4` aligned tokens `(B, 4, d_bot)`. Track B IoT benchmarks (`TrackBSequenceAttentionNet`) remain strictly isolated.

## Chapter 9 — Quantum Computing and Hybrid Models
`VariationalQuantumTransform` (`src/models/quantum_layers.py`) executes on PennyLane `default.qubit` (`diff_method="backprop"`) using `pi * tanh` scaled `RX` re-uploading, `RY`/`RZ` rotations, `CNOT` entanglement, and `PauliZ` expectations. No physical QPU was used.

## Chapter 10 — Experiment Design
Covers `primary_plot_grouped` (`S0` `n = 238/236/234`), `year_generalization` (`2023 -> 2024`, `n = 685/683/681`), `Cohort_B` 5-fold CV (`n = 663`), modality-drop (`n = 68`), robustness noise/window ablations, Zenodo external CV (`n = 240`), and `3`-seed QML ablations.

## Chapter 11 — Statistical Evaluation
Uses `1,000`-resample plot-cluster bootstrap (`plot_UID`), prevalence-paired `PR-AUC`, `ROC-AUC`, `ECE`, `Brier`, and Holm-Bonferroni / BH-FDR correction across `12` QML comparisons (`pr_p_holm = 1.000`).

## Chapter 12 — Results and Interpretation
Preserves both positive pre-threshold discrimination (`ROC-AUC ~0.73–0.79`) and negative/null findings: no significant quantum advantage, `1.7–2.7×` QML CPU overhead, Grad-CAM background bias (`0.2448` vs. `0.2001`), near-uniform attention (`1.382–1.385`), and `2023 -> 2024` threshold miscalibration.

## Chapter 13 — Software Testing and Validation
Full `pytest tests -v` (`97` tests across `17` modules), `--stage validate` (`1,628` samples, `0` errors), `--stage smoke` (`7.89 s`), and `--help` (`26` CLI subcommands).

## Chapter 14 — Scientific Limitations
No qPCR molecular infection timestamps, no plot-level soil IoT in Track A, simulator-only quantum circuits, `Cohort_B` small-sample sensitivity (`n = 68`), and Grad-CAM background attribution.

## Chapter 15 — Publication Package
Complete `paper/PHYTOQ_MANUSCRIPT.{md,pdf,docx}` (`8`-page PDF, `475,673`-byte DOCX with `2` tables & `5` embedded PNGs), `SUPPLEMENTARY_MATERIAL.md`, `12` verified `REFERENCES.bib` entries, `5` figures, `7` tables, and `FINAL_PUBLICATION_PACKAGE_MANIFEST.json`.

## Chapter 16 — Code Walkthrough
Indexed across `CODE_AUDIT_INDEX.csv` (`144` `.py` files), `FUNCTION_AND_CLASS_CATALOG.csv` (`570` symbols), and `docs/learning/10_COMPLETE_CODEBASE_WALKTHROUGH.md`.

## Chapter 17 — Reproducibility
Deterministic environment (`Python 3.13.14`, `torch 2.15.0+cpu`, `pennylane 0.45.1`), seeds `[42, 1337, 2026]`, and `7` SHA-256 manifests with `0` mismatches.

## Chapter 18 — Learning Roadmap
`docs/PHYTOQ_COMPLETE_LEARNING_GUIDE.md` + `docs/learning/01`–`16` guide the project owner from Python foundations to quantum circuits, exercises, glossary, and paper defense.

## Chapter 19 — Remaining Work
1. `ISS-01` (`MDR-06`, Minor Manual): Insert real author names, affiliations, email, funding, and COI into `PHYTOQ_MANUSCRIPT.md` and `COVER_LETTER.md`, then re-run `scripts/build_phase17_docs.py`.

## Chapter 20 — Final Acceptance
- **Track A & B Research Pipeline, Validation, Recomputed Results, Publication Package, Knowledge Base:** **A — Implemented, executed, and independently verified** (with publication readiness **B — Ready after minor manual author metadata**).
- **Physical IoT / Field Hardware / qPCR / Physical QPU:** **E — Explicitly out of scope (software-only project)**.
