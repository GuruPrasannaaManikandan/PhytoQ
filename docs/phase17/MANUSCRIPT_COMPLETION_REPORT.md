# Phase 17 Manuscript Completion Report

## 1. Publication Package Inventory
All manuscript and submission-support files reside under `paper/`:

- `paper/PHYTOQ_MANUSCRIPT.md` — Primary publication-ready manuscript (software-only multimodal & hybrid quantum-classical wheat foliar disease forecasting).
- `paper/PHYTOQ_MANUSCRIPT.pdf` — Rendered PDF via ReportLab (`726,377` bytes), embedding all figures.
- `paper/PHYTOQ_MANUSCRIPT.docx` — Validated OOXML Word document (`7,822` bytes; `zipfile.testzip() == None`, `5` archive entries).
- `paper/SUPPLEMENTARY_MATERIAL.md` — Extended methodology, causal masking rules, quantum circuit details, and supplementary tables.
- `paper/REFERENCES.bib` — 10 BibTeX entries covering dataset, classical ML/DL, interpretability, and QML foundations.
- `paper/COVER_LETTER.md` — Editorial submission cover letter explicitly disclosing software-only scope and negative quantum advantage result.
- `paper/AUTHOR_CHECKLIST.md` — Pre-submission scientific, statistical, and reproducibility checklist.
- `paper/REPRODUCIBILITY_GUIDE.md` — Step-by-step instructions to reproduce validation, Phase 16 artifacts, and manuscript figures/tables/documents.
- `paper/FIGURES/` — 5 publication figures (`fig01`–`fig05`).
- `paper/TABLES/` — 7 publication CSV tables (`table01`–`table07`).

## 2. Build Scripts
- `scripts/generate_phase17_artifacts.py` — Generates `paper/FIGURES/*.png` and `paper/TABLES/*.csv` from `runs/final_phase16/` and `docs/phase16/`.
- `scripts/build_phase17_docs.py` — Builds `paper/PHYTOQ_MANUSCRIPT.pdf` and `paper/PHYTOQ_MANUSCRIPT.docx` from `paper/PHYTOQ_MANUSCRIPT.md`.

## 3. Scope Compliance
- Software-only evaluation clearly stated throughout abstract, methods, results, discussion, and cover letter.
- Zero fabricated field observations, hardware telemetry, or unverified citations.
- Track A (ETH SympAtique RGB + meteorology) and Track B (IoT microclimate/soil benchmarks) reported as independent tracks without artificial cross-dataset fusion.
