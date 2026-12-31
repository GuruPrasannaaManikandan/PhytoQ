# 08 — Reproducibility report

**Status: provenance check only.** Phase C (doc 03) classified the candidate as the same underlying cohort (doc 01), so no
external-validation computation was carried out. The only computation of this extension is the provenance check below.

| Item | Value |
|---|---|
| Command | `.venv/bin/python scripts/external_validation/check_candidate_provenance.py` |
| Inputs | Crossref `works/10.1038/s41597-026-06567-y`; DataCite `dois/10.3929/ethz-b-000739194`; tracked tables (SHA-256 in doc 00); `paper/ieee_latex/main.tex` |
| Output | `docs/external_validation/artifacts/provenance_check.json` (timestamped; classification "4. Same underlying cohort") |
| Environment | Python 3.12.7, pandas 2.3.3, numpy 2.4.6 (`.venv`, pinned `requirements-recovery_v2.txt`) |
| Network | Public metadata APIs only; no credentials; no data download |

Tests: the extension adds no model or pipeline code, so the existing suite is unaffected; its status is that of commit
`0d64048` (`tests/recovery_v2`: 65 passed, 1 skipped, 1 failed for derived leaf images absent on this machine; see doc 40,
"Pre-commit verification"). The original tests were not modified.
