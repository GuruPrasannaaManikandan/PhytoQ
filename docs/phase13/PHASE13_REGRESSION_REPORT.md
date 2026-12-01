# PhytoQ Phase 13 — Complete Regression & Manifest Verification Report

**Command Executed:** `.venv\Scripts\python.exe -m pytest tests -v`  
**Observed Summary:** **`87 passed, 0 failed, 0 skipped, 0 xfailed, 1 warning in 146.23s (0:02:26)`**

---

## 1. Suite Breakdown
| Suite | Total | Passed | Failed | Skipped | XFailed | Notes |
|---|---:|---:|---:|---:|---:|---|
| Pre-Phase-11 Track A / Track B / Phase 5 (`tests/data`, `evaluation`, `integration`, `models`, `phase5`, `test_*.py`) | 32 | 32 | 0 | 0 | 0 | All historical research & inference tests intact |
| Phase 11 (`tests/field_data/test_field_data_platform.py`, `test_field_data_edge_cases.py`) | 39 | 39 | 0 | 0 | 0 | Existing Phase 11 platform & edge-case tests pass |
| Phase 12 Remediated (`tests/field_data/test_phase12_adversarial_audit.py`) | 8 | 8 | 0 | 0 | 0 | All `5` Phase 12 `xfail` tests converted to passing regression tests |
| Phase 13 Cross-System & Remediation (`tests/field_data/test_phase13_remediation.py`) | 8 | 8 | 0 | 0 | 0 | Covers `P12-D1`–`D7`, clean-dir 17-command CLI, cross-system pipeline & power cross-check |
| **Total** | **87** | **87** | **0** | **0** | **0** | `1` existing PyTorch scalar-conversion `UserWarning` in `test_phase7_acceptance.py` |

## 2. Historical Manifest Integrity Check (Unmodified)
- **Phase 7 Track A/B Manifest ([reproducibility_manifest.json](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase7/reproducibility_manifest.json)):** `8/8` checksums match (`0` changed).
- **Phase 11 Manifest ([PHASE11_REPRODUCIBILITY_MANIFEST.json](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase11/PHASE11_REPRODUCIBILITY_MANIFEST.json)):** Out of `40` tracked files, `34` remain unchanged (`docs/phase11/*`, `config/phase11/*`, `tests/field_data/test_field_data_*.py`, unchanged `src/field_data/*`), and exactly the `6` Phase 13-remediated source files changed (`calibrator.py`, `cli.py`, `iot.py`, `weather.py`, `power_revalidation.py`, `store.py`). Historical manifests were not rewritten.
