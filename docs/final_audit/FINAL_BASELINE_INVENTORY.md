# Final Baseline Inventory (`docs/final_audit/FINAL_BASELINE_INVENTORY.md`)

- **Repository:** `C:\Users\CH.SC.U4CSE24138\PhytoQ`
- **Scope:** 100% Software-Only Computational Study (ETH Zürich *SympAtique* + MeteoSwiss KLO/ETH; isolated Track B IoT benchmarks).
- **Manuscript Formats (Finalized):**
  - `paper/PHYTOQ_MANUSCRIPT.md` — Complete Markdown manuscript with embedded summary tables and 5 figure links.
  - `paper/PHYTOQ_MANUSCRIPT.pdf` — `756,858` bytes, `8` pages, `9` image XObjects, page numbers on all pages.
  - `paper/PHYTOQ_MANUSCRIPT.docx` — `475,673` bytes (`zipfile.testzip() == None`), `174` paragraphs, `2` OOXML `<w:tbl>` tables, `2,612` words, `5` embedded PNG figures (`word/media/image1.png`–`image5.png`).
- **Figures (`paper/FIGURES/`):** `5` PNG files (`fig01_architecture_overview.png`, `fig02_model_benchmark_horizons.png`, `fig03_quantum_vs_classical_comparison.png`, `fig04_cross_year_and_modality_drop.png`, `fig05_interpretability_audit.png`).
- **Tables (`paper/TABLES/`):** `7` CSV files (`table01`–`table07`).
- **References (`paper/REFERENCES.bib`):** `12` verified BibTeX entries, all cited in-text.
- **Supplementary Material:** `paper/SUPPLEMENTARY_MATERIAL.md` (anti-leakage controls, `VariationalQuantumTransform` specification, full 12-row QML multiplicity table, environment & reproduction commands).
- **Experiment & Checkpoint Inventory:** `runs/phase4` (`369` files: `75` `.pt`, `108` `.joblib`, `185` `.json`, `1` `.csv`), `runs/phase5` (`1,273` files: `394` `.pt`, `240` `.joblib`, `635` `.json`, `4` `.csv`), `runs/track_b` (`118` files), `runs/final_phase16` (`15` `.csv` files), raw predictions in `data/processed/phase4/predictions/` and `data/processed/phase5/predictions/`.
- **Defects Resolved in This Pass:** Removed prohibited "statistical equivalence" claims; regenerated `fig03` (`fig03_quantum_vs_classical_comparison.png`); fixed `fig04` Cohort B grouped bar plot; corrected Zenodo OOF `n = 240` / `base_rate = 0.7583`; clarified `H7` prevalence (`0.7821`) & `E2_rgb_handcrafted_supp` `H5` (`0.8177`); added Holm-Bonferroni & BH-FDR multiplicity adjustments; rebuilt full DOCX with OOXML tables & embedded images.
