# PhytoQ Phase 11 — Ingestion Specification

All four ingestion adapters record batch provenance in `data_ingestion_event`, enforce foreign keys and canonical units, log anomalies to `data_quality_event`, and preserve raw source files/values without mutation.

| Modality | Module | Entry Point | Deduplication / Idempotency |
|---|---|---|---|
| Longitudinal RGB | [rgb.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/ingestion/rgb.py) | `ingest_rgb_records` | Content `sha256` + `image_id` |
| In-situ IoT | [iot.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/ingestion/iot.py) | `GenericPayloadAdapter.decode`, `ingest_iot_measurements` | `UNIQUE(sensor_id, deployment_id, timestamp_utc, variable_name)` |
| Meteorological CSV | [weather.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/ingestion/weather.py) | `ingest_weather_csv` | `UNIQUE(station_id, timestamp_utc, variable_name)` |
| Biology & qPCR | [biology.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/ingestion/biology.py) | `ingest_biological_assays` | `UNIQUE(sample_id, assay_id, technical_replicate_id)` |

## Adapter Guarantees
- **RGB Adapter:** Verifies file existence and image decode integrity via `PIL.Image`, computes raw SHA-256 checksums, records `width_px`, `height_px`, and `file_format`, and rejects corrupt or metadata-incomplete records while logging `data_quality_event` rows.
- **IoT Adapter:** Maps heterogeneous vendor payloads (`PayloadMappingRule`) into canonical variable names and units (`CANONICAL_UNITS`), rejecting unit mismatches without inserting invalid rows.
- **Weather CSV Adapter:** Converts local site timestamps to UTC using `ZoneInfo(source_timezone)` and preserves missing numeric cells as explicit `observation_state='MISSING'` (`value=NULL`), never silently imputing zero.
- **Biology qPCR Adapter:** Stores `biological_sample` and individual `qpcr_assay` technical replicates separately so technical replicates are never collapsed into independent biological plots.
