# 13 — How to Reproduce PhytoQ (Windows PowerShell)

```powershell
cd C:\Users\CH.SC.U4CSE24138\PhytoQ

# 1. Validate dataset integrity, split isolation & causality (expect overall_passed: true)
.venv\Scripts\python.exe -m src.pipeline --stage validate

# 2. Run fast Track A + Track B smoke inference (expect status: PASSED in ~8s)
.venv\Scripts\python.exe -m src.pipeline --stage smoke

# 3. Independently recompute Phase 16 & Phase 5 metrics from raw predictions
.venv\Scripts\python.exe scripts\audit_recompute_all.py
.venv\Scripts\python.exe scripts\audit_recompute_p5.py

# 4. Rebuild publication figures, tables, PDF, and DOCX
.venv\Scripts\python.exe scripts\generate_phase17_artifacts.py
.venv\Scripts\python.exe scripts\build_phase17_docs.py

# 5. Run full test suite (expect 97 passed, 0 failed)
.venv\Scripts\python.exe -m pytest tests -v
```
*(Never run `git reset --hard`, `git clean -fdx`, or overwrite `data/processed/` or `runs/phase4|5/`.)*
