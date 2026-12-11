# PhytoQ Recovery — Master Tracker

| Stage | Part | Status | Output |
|---|---|---|---|
| 1 Label audit | 1 | DONE (raw rebuild blocked: `data/raw` absent) | 01_CURRENT_TASK_AND_LABEL_AUDIT.md |
| 2 Dataset investigation | 2 | PARTIAL (SympAtique article unread; wider search pending) | 02_PUBLIC_WHEAT_DATASET_INVESTIGATION.md |
| 3 Path decision | 3 | DONE — Path B selected (A rejected, C rejected for now) | 02b_RESEARCH_PATH_DECISION.md |
| 4 Novelty audit | 4 | DONE (snippet-level; full-text checks pending) | 03_NOVELTY_AND_LITERATURE_AUDIT.md |
| 5 Quantum audit | 5 | DONE — no meaningful quantum contribution; claims verified | 04_QUANTUM_CONTRIBUTION_AUDIT.md |
| 6 Experimental design | 6 | DONE (design only; nothing run) | 05_IMPROVED_EXPERIMENTAL_DESIGN.md |
| 7 Implementation plan | — | DONE — awaiting approval (R1 runnable; R2 blocked on data) | 06a_IMPLEMENTATION_PLAN.md |
| 8 Execute + stats | 7, 8 | R1 DONE; R2 tabular DONE; R2 deep/quantum DONE (06 §D: no VQC benefit) | 06_STATISTICAL_VALIDITY_AUDIT.md, runs/recovery_v1/ |
| 9 Manuscript plan | 9 | NOT STARTED | — |
| 10 Verdict + learning | 10, 11 | NOT STARTED | — |

## Change log
- 2026-12-11: Created docs/recovery/ (01, 02, tracker). No code, data or results modified. Nothing committed.
- 2026-12-11: Added 02b (Path B decision), 03 (novelty audit). No code/results touched.
- 2026-12-11: Added 04 (quantum audit), 05 (design). Key finding: metadata-only logreg is best at H3/H5/H7. Ran pytest tests/models (7 pass, 1 skip).

- 2026-12-11: R1 executed. Added src/recovery/, scripts/recovery/run_r1.py, tests/recovery/; `final_rz` flag (default True = unchanged) in src/models/quantum_layers.py. Tests: 11 passed, 1 skipped. Labels rebuilt with 0 mismatches.
- 2026-12-11: Downloaded ETH images+masks+weather and MeteoSwiss KLO (manifest + SHA-256 in data/raw/). Regenerated processed images/weather; verified identical to committed metadata; restored committed CSVs. Installed lightgbm (missing from env). R2 tabular run: images give small, non-significant gain; weather fails across years.

- 2026-12-12: R2.3 deep/quantum 10-seed run completed; results in 06 §D and 04 §6.

## Open blockers
- ResNet-18 ImageNet weights not cached locally (needed for deep/quantum reruns).
- Raw ETH data are not in the checkout, so labels cannot be rebuilt from `.rds`.
- The Scientific Data article is behind a login. The user could supply the PDF so the inoculation protocol can be verified.
