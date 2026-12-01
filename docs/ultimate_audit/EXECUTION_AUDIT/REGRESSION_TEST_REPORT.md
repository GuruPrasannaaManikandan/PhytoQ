# Regression Test Report (`docs/ultimate_audit/EXECUTION_AUDIT/REGRESSION_TEST_REPORT.md`)

- **Command:** `.venv\Scripts\python.exe -m pytest tests -v`
- **Outcome:** **`97 passed in 182.31s (0:03:02)`** (`0` failed, `0` skipped, **`0` warnings** after `q_out.detach()` fix in `tests/integration/test_phase7_acceptance.py:44`).
- **Pipeline Validation:** `.venv\Scripts\python.exe -m src.pipeline --stage validate` -> `overall_passed: true` (`1,628` samples, `0` overlaps, `0` causal errors).
- **Smoke Inference:** `.venv\Scripts\python.exe -m src.pipeline --stage smoke` -> `PASSED` in `7.89 s`.
- **CLI Startup:** `.venv\Scripts\python.exe -m src.field_data.cli --help` -> exit code `0` (`26` subcommands).
