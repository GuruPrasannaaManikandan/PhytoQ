# PhytoQ Repository Structure Explained

**Repository Root:** `C:\Users\CH.SC.U4CSE24138\PhytoQ`  
**Total Inventoried Directories:** `1,579` (excluding `.git/`, `.venv/`, `__pycache__/`, `.pytest_cache/`)  
**Total Inventoried Files:** `15,949` (see `docs/ultimate_audit/REPOSITORY_COMPLETE_INVENTORY.csv`)

## Top-Level Directory Map

| Directory / File | Category | Role in PhytoQ |
|---|---|---|
| `src/` | `B_Research_Implementation` & `A_Application_Source` | Core Python package: `data/` (ingestion, causal alignment, splits, leakage guards), `models/` (classical, ResNet, GRU, multimodal attention, PennyLane `VariationalQuantumTransform`), `evaluation/` (metrics, ECE, cluster bootstrap), `interpretability/`, `field_data/` (offline SQLite/CLI data-engineering platform), and `pipeline.py`. |
| `tests/` | `G_Tests` | Automated `pytest` suite (`17` test modules, `97` tests) covering data integrity, temporal causality, split isolation, model shapes, quantum gradients, Phase 7 acceptance, and `field_data` platform/adversarial/remediation/deployment tests. |
| `scripts/` | `B_Research_Implementation` | Reproducible experiment runners, Phase 16/17 artifact generators, PDF/DOCX builder (`build_phase17_docs.py`), and independent metric recomputation scripts (`audit_recompute_all.py`, `audit_recompute_p5.py`). |
| `configs/` | `D_Experiment_Config` | `phase4_base.yaml` defining primary experiment hyperparameters, seeds, and paths. |
| `data/` | `C_Data_And_Metadata` | `13,700` files: raw/extracted ETH Zürich *SympAtique* RGB imagery & 7-class masks, MeteoSwiss KLO/ETH weather records, Track B isolated benchmarks (AgriDataValue, Lecce), Zenodo wheat stripe rust imagery, processed manifests/splits, and raw OOF/test predictions. |
| `runs/` | `E_Model_Checkpoints` & `F_Experiment_Outputs` | Saved `.pt` (`507`) and `.joblib` (`448` across `runs/`/`E_Model_Checkpoints`: `875` total) bundles, `.bundle.json` metadata, and curated Phase 16 CSV summaries under `runs/final_phase16/`. |
| `paper/` | `I_Publication_Artifacts` | Finalized publication package: `PHYTOQ_MANUSCRIPT.{md,pdf,docx}`, `SUPPLEMENTARY_MATERIAL.md`, `REFERENCES.bib` (`12` entries), `COVER_LETTER.md`, `AUTHOR_CHECKLIST.md`, `REPRODUCIBILITY_GUIDE.md`, `FIGURES/` (`5` PNGs), `TABLES/` (`7` CSVs), `FINAL_PUBLICATION_PACKAGE_MANIFEST.json`. |
| `docs/` | `H_Documentation` | Historical phase reports (`phase7/`, `phase10/`–`phase17/`), `final_audit/`, `ultimate_audit/`, and `learning/` knowledge-transfer suite. |
| `reports/` | `K_Historical_Files` | Historical Phase 9 compatibility matrices (`reports/dataset_compatibility_matrix.csv`, preserved untouched). |
| `research/` | `M_External_References` | Literature notes and verified DOI bibliography (`research/publications/publications_verified.md`). |
| `.venv/`, `.git/`, `__pycache__/`, `.pytest_cache/` | Excluded Env/VCS/Cache | Virtual environment (`Python 3.13.14`), Git history, bytecode, and pytest cache (excluded from source audit). |

## End-to-End Dependency Flow
`data/raw` & `data/extracted` -> `src/data/` (causal windowing, splits, `TrainOnlyScaler`, `FORBIDDEN_FEATURE_COLS`) -> `src/models/` (classical `sklearn`/`lightgbm`, PyTorch `ResNet18`/`GRU`/Attention, PennyLane `default.qubit`) -> `runs/` (`.pt`/`.joblib` bundles) + `data/processed/phase*/predictions/` -> `src/evaluation/` (`PR-AUC`, `ROC-AUC`, `ECE`, `Brier`, plot-cluster bootstrap) -> `runs/final_phase16/` -> `scripts/generate_phase17_artifacts.py` + `scripts/build_phase17_docs.py` -> `paper/`.
