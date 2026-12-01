# PhytoQ Phase 15 — Field Experiment Execution System Architecture

Local-first, offline-capable operational architecture built on SQLite (`WAL` + `PRAGMA foreign_keys = ON`) and JSONL audit logs (`src/field_data/`), extending Phase 11–14 without modifying validated Track A/B models or historical manifests.

## Module Map
- **Governance & Layout:** [governance.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/governance.py), [randomizer.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/layout/randomizer.py) (CSV, SVG, PDF maps + Season 1↔2 mapping).
- **Operational Subsystems:** [rgb_ops.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/operations/rgb_ops.py), [iot_ops.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/operations/iot_ops.py), [weather_ops.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/operations/weather_ops.py), [biology_ops.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/operations/biology_ops.py), [daily_ops.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/operations/daily_ops.py).
- **Dashboards & Quality:** [central_dashboard.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/dashboard/central_dashboard.py), [cross_modal_qc.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/quality/cross_modal_qc.py), [acceptance.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/quality/acceptance.py).
- **Pipeline & Analysis:** [three_modality_exporter.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/export/three_modality_exporter.py), [analysis_framework.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/statistics/analysis_framework.py), [pipeline.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/features/pipeline.py).
- **CLI:** [cli.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/cli.py) (`26` subcommands total).
