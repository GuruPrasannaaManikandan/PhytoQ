# PhytoQ Phase 15 — Two-Season Synthetic Deployment Rehearsal Report

**Test Suite:** `test_stage14_and_15_two_season_ecosystem_rehearsal_and_failures` in [test_phase15_ecosystem.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/tests/field_data/test_phase15_ecosystem.py)

Executed in isolated `pytest` `tmp_path` across `2` seasons × `5` blocks × `90` plots (`180` plot-seasons), `6` cultivars, and `3` treatments (`T0_F0I`, `T1_0F0I`, `T2_0FI1`), verifying:
- Interrupted batch recovery (`recover_interrupted_ingestions() == 1`)
- RGB daily batch QC + corrupt image rejection (`inserted=90, rejected=1`)
- Weather missing/inf handling, IoT outages (`1/18`), firmware & maintenance logs, and invalid unit rejection
- Biological sample workflow + failed qPCR control detection (`failed_qc_samples == 2`)
- Cross-modal QC + issue resolution, central dashboard, daily operations pack, 5-tier dataset acceptance (`scientific_acceptance == NOT_ACCEPTED` without approvals), causal 3-modality export (`n_samples=90`), feature extraction, and plot-level confirmatory ANOVA (`df1=10`).
