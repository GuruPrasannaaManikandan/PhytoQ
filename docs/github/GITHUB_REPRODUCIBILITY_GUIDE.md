# GitHub Reproducibility Guide (`docs/github/GITHUB_REPRODUCIBILITY_GUIDE.md`)

Instructions for cloning and reproducing PhytoQ from GitHub on Windows PowerShell:

```powershell
git clone https://github.com/GuruPrasannaaManikandan/PhytoQ.git
cd PhytoQ
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-phase4.txt

# Verify installation & data causality
.venv\Scripts\python.exe -m src.pipeline --stage validate
.venv\Scripts\python.exe -m pytest tests -v

# Rebuild publication figures, tables, PDF, and DOCX
.venv\Scripts\python.exe scripts\generate_phase17_artifacts.py
.venv\Scripts\python.exe scripts\build_phase17_docs.py
```

- **Note on Raw Imagery & Binary Checkpoints:** Large raw archives (`/data/raw/`) and `.pt`/`.joblib` weights (`runs/phase4/`, `runs/phase5/`, `runs/track_b/`) are excluded from Git per `GITHUB_STORAGE_POLICY.md`; all raw predictions (`data/processed/phase*/predictions/`) and Phase 16 summary tables (`runs/final_phase16/`) are included directly in Git for immediate metric recomputation via `scripts/audit_recompute_all.py` and `scripts/audit_recompute_p5.py`.
