# PhytoQ — Reproducibility Guide (Software-Only)

Run all commands from `C:\Users\CH.SC.U4CSE24138\PhytoQ`:
```powershell
.venv\Scripts\python.exe -m src.pipeline --stage validate
.venv\Scripts\python.exe scripts/generate_phase17_artifacts.py
.venv\Scripts\python.exe -m pytest tests -v
```
All primary Track A results are archived in `runs/final_phase16/` and `paper/TABLES/`.
