# 12 — Research Paper Explained

Mapping every section of `paper/PHYTOQ_MANUSCRIPT.md` to code & evidence:
- **Abstract & Intro:** Defines pre-lesion-threshold forecasting (`class 85`) and software-only boundaries.
- **Section 3 (Materials & Methods):** Backed by `src/data/` (`1,628` origins, `336h` weather) and `src/models/quantum_layers.py` (`VariationalQuantumTransform`).
- **Section 4 (Experimental Design):** Backed by `src/validation/integrity.py` (`0` overlap) and `src/evaluation/metrics.py` (`1,000`-resample plot-cluster bootstrap + Holm/BH-FDR).
- **Section 5 (Results):** Backed by `data/processed/phase*/predictions/` and `runs/final_phase16/`, verified in `RESULTS_RECOMPUTATION_AUDIT.csv`.
- **Sections 6–8 (Discussion, Limitations, Conclusion):** Explicitly defend negative/null QML findings, Grad-CAM background bias (`N = 71`), and absence of molecular qPCR labels.
