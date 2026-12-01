# PhytoQ Phase 11 — Canonical Data Model Specification

**Schema Name:** `phytoq_field_experiment_schema`  
**Schema Version:** `1.0.0`  
**Canonical Machine Definition:** [field_data_schema.json](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/config/phase11/field_data_schema.json)  
**Validation Module:** [schema.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/schema.py)

---

## 1. Design Principles

1. **UTC-First Temporal Storage:** Every event timestamp in the relational store is an ISO-8601 UTC string ending in `Z` (e.g., `2027-05-14T06:15:00Z`), validated by `validate_utc_timestamp`. Local site timezones are stored separately as IANA timezone identifiers (e.g., `Europe/Zurich`).
2. **Non-Destructive Lineage:** Raw sensor values (`raw_value`, `raw_unit`) and raw image files (`file_path`, `sha256`) are never overwritten. Calibration, QC flags, and ingestion provenance are layered as explicit columns and linked audit records.
3. **Referential Integrity:** Foreign keys are strictly enforced in SQLite (`PRAGMA foreign_keys = ON`) across experimental hierarchy, sensing hardware, and biological sampling.
4. **Canonical Units:** Physical measurements enforce canonical SI/agricultural units via `CANONICAL_UNITS`:
   - `soil_vwc`: `m3/m3`
   - `soil_temp`, `canopy_temp`, `air_temp`: `degC`
   - `soil_ec`: `dS/m`
   - `soil_ph`: `pH`
   - `leaf_wetness`: `pct`
   - `canopy_rh`, `air_rh`: `pct`
   - `precip`: `mm`
   - `solar_rad`: `W/m2`
   - `wind_speed`: `m/s`

---

## 2. Canonical 21-Entity Inventory

| # | Entity | Primary Key | Foreign Keys | Purpose |
|---:|---|---|---|---|
| 1 | `research_project` | `project_id` | — | Top-level study metadata and schema version |
| 2 | `season` | `season_id` | `project_id` | Growing season year and lifecycle boundaries |
| 3 | `field` | `field_id` | `season_id` | Experimental site coordinates, elevation, and IANA timezone |
| 4 | `block` | `block_id` | `field_id` | RCBD spatial replicate block |
| 5 | `cultivar` | `cultivar_id` | — | Wheat cultivar identity and STB resistance rating |
| 6 | `treatment` | `treatment_id` | — | Inoculation and fungicide protection factorial level |
| 7 | `plot` | `plot_id` | `block_id`, `cultivar_id`, `treatment_id` | Experimental unit linking block, cultivar, and treatment |
| 8 | `plant` | `plant_id` | `plot_id` | Tagged focal plant within a plot |
| 9 | `leaf` | `leaf_id` | `plant_id` | Tagged focal leaf (e.g., flag leaf `F`, `F-1`) |
| 10 | `camera` | `camera_id` | — | RGB imaging hardware specification |
| 11 | `image` | `image_id` | `camera_id`, `plot_id`, `plant_id`, `leaf_id`, `ingestion_id` | Longitudinal RGB image metadata, SHA-256, sharpness, QC |
| 12 | `sensor` | `sensor_id` | — | IoT sensor hardware, manufacturer, and interface type |
| 13 | `sensor_deployment` | `deployment_id` | `sensor_id`, `plot_id`, `block_id` | Physical installation of a sensor at a plot/block and depth/height |
| 14 | `calibration_record` | `calibration_id` | `sensor_id` | Versioned linear calibration (`offset_val`, `slope_val`) and validity window |
| 15 | `sensor_measurement` | `measurement_id` | `sensor_id`, `deployment_id`, `ingestion_id` | Raw + calibrated IoT readings, radio link metrics (`rssi_dbm`, `snr_db`), QC flag |
| 16 | `weather_station` | `station_id` | `field_id` | Co-located meteorological station metadata |
| 17 | `weather_observation` | `weather_obs_id` | `station_id`, `ingestion_id` | Timestamped meteorological readings with explicit `observation_state` |
| 18 | `biological_sample` | `sample_id` | `plot_id`, `plant_id`, `leaf_id` | Destructive/non-destructive tissue sample metadata and DPI |
| 19 | `qpcr_assay` | `assay_record_id` | `sample_id`, `ingestion_id` | Technical-replicate qPCR Ct values, NTC/positive/internal controls |
| 20 | `data_quality_event` | `qc_event_id` | `ingestion_id` | Non-destructive anomaly/audit events across all modalities |
| 21 | `data_ingestion_event` | `ingestion_id` | — | Batch ingestion provenance, SHA-256, counts, and crash-recovery state |
