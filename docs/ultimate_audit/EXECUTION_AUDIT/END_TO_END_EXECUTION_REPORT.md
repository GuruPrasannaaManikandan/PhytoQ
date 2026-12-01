# End-to-End Execution Report (`docs/ultimate_audit/EXECUTION_AUDIT/END_TO_END_EXECUTION_REPORT.md`)

1. **Validation (`--stage validate`):** `overall_passed: true` across `1,628` samples.
2. **Smoke Inference (`--stage smoke`):** Executed in `7.89 s`, producing valid probabilities for `E6_quantum_4q`, `E5_classical_4d`, `E1_weather_lgbm`, `agridatavalue_E6`, and `lecce_E5`.
3. **Publication Pipeline:** `generate_phase17_artifacts.py` + `build_phase17_docs.py` executed cleanly (`exit 0`).
