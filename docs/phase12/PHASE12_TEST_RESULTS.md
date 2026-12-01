# PhytoQ Phase 12 — Automated Test & Regression Results

**Command Executed:** `.venv\Scripts\python.exe -m pytest tests -v`  
**Observed Result:** **`74 passed, 5 xfailed, 1 warning in 136.90s (0:02:16)`** (exit code `0`)

## Breakdown by Suite
| Suite | Passed | XFailed (Strict Defect Reproductions) | Failed | Notes |
|---|---:|---:|---:|---|
| Original Repo (`tests/data`, `tests/evaluation`, `tests/integration`, `tests/models`, `tests/phase5`, `tests/test_*.py`) | 32 | 0 | 0 | All Track A, Track B, and Phase 5 tests intact |
| Phase 11 (`tests/field_data/test_field_data_platform.py`, `test_field_data_edge_cases.py`) | 39 | 0 | 0 | Existing Phase 11 tests unchanged |
| Phase 12 Adversarial (`tests/field_data/test_phase12_adversarial_audit.py`) | 3 | 5 | 0 | `3` verified properties (`PASS`) + `5` reproducible defects (`XFAIL`) |
| **Total** | **74** | **5** | **0** | — |
