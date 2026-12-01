# Phase 14.5 — Existing Architecture Audit (Phases 14 & 15)

Classification legend: **A** = Directly useful software-only; **B** = Useful with software-only framing; **C** = Hardware/field-specific and unnecessary (kept optional, zero dependency); **D** = Historical documentation marked superseded.

| Module | Classification | Software-Only Role |
|---|---|---|
| `src/field_data/governance.py` | **A** | Protocol versioning, experiment locking, deviation & approval registry |
| `src/field_data/operations/rgb_ops.py` | **A** | Software RGB quality assessment (blur, exposure, ColorChecker, clock drift) |
| `src/field_data/operations/weather_ops.py` | **A** | Multi-source weather compatibility guard & gap/outage detection |
| `src/field_data/quality/cross_modal_qc.py` | **A** | Cross-modal consistency & append-only issue resolution history |
| `src/field_data/quality/acceptance.py` | **A** | Five-tier dataset completeness & scientific acceptance engine |
| `src/field_data/statistics/analysis_framework.py` | **A** | Plot-level experimental-unit aggregation & Type-III factorial ANOVA |
| `src/field_data/features/pipeline.py` | **A** | Reproducible RGB/weather/telemetry feature extraction interface |
| `src/field_data/layout/randomizer.py` | **B** | Computational RCBD simulation & layout verification (no physical GPS) |
| `src/field_data/dashboard/central_dashboard.py` | **B** | Local offline experiment & QC dashboard |
| `src/field_data/operations/daily_ops.py` | **B** | Batch completeness & SQLite SHA-256 backup verification |
| `src/field_data/export/three_modality_exporter.py` | **B** | Causal dataset exporter (3rd modality optional; Track A uses 2 modalities) |
| `src/field_data/cli.py` | **B** | Unified offline CLI (all workflows run without physical hardware) |
| `src/field_data/deployment/bench.py` | **C** | Hardware protocol frame decoders (`SDI-12`/`RS485`/`I2C`/`mV`) — optional synthetic test utility only |
| `src/field_data/operations/iot_ops.py` | **C** | Physical sensor firmware/maintenance/heartbeat — optional generic telemetry only |
| `src/field_data/operations/biology_ops.py` | **C** | Physical wet-lab qPCR chain-of-custody — optional generic assay interface only |
| `docs/phase10/`, `phase10_5/`, `phase14/`, `phase15/` hardware docs | **D** | Preserved as historical engineering records; superseded by Phase 14.5 |
