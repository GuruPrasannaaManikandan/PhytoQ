# Phase 14.5 — Software-Only Scope Decision

**Effective Date:** 2026-11-30  
**Decision:** PhytoQ is finalized strictly as a **software-only computational research framework**. All physical hardware procurement, field-plot installation, sensor calibration/burn-in, LoRaWAN gateways, physical cameras, weather stations, and wet-lab qPCR requirements from Phases 10–15 are **permanently removed as project dependencies** and marked **SUPERSEDED**.

## Primary Research Scope
- **Primary Foundation (Track A):** ETH Zürich *SympAtique* longitudinal wheat foliar RGB imagery + MeteoSwiss KLO meteorological dynamics (`1,628` pre-lesion origins across `260` leaves and `72` plots) for **pre-lesion-threshold foliar disease emergence forecasting** at `H3` (`+3d`), `H5` (`+5d`), and `H7` (`+7d`).
- **Isolated Secondary Benchmarks (Track B):** AgriDataValue and Lecce IoT datasets analyzed independently (never merged with Track A).
- **Optional Generic Data Platform (`src/field_data/`):** Retained as an optional, zero-hardware software ingestion, QC, governance, and export toolkit; no research completion criterion depends on physical field deployment.
