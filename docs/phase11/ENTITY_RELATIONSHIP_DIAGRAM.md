# PhytoQ Phase 11 — Entity Relationship Diagram

This diagram reflects all 21 canonical entities defined in [field_data_schema.json](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/config/phase11/field_data_schema.json).

```mermaid
erDiagram
    research_project ||--o{ season : has
    season ||--o{ field : contains
    field ||--o{ block : divides_into
    field ||--o{ weather_station : hosts
    block ||--o{ plot : contains
    cultivar ||--o{ plot : planted_in
    treatment ||--o{ plot : applied_to
    plot ||--o{ plant : contains
    plant ||--o{ leaf : bears

    camera ||--o{ image : captures
    plot ||--o{ image : depicts
    plant ||--o{ image : depicts
    leaf ||--o{ image : depicts

    sensor ||--o{ sensor_deployment : deployed_as
    plot ||--o{ sensor_deployment : monitors
    block ||--o{ sensor_deployment : monitors
    sensor ||--o{ calibration_record : calibrated_by
    sensor ||--o{ sensor_measurement : emits
    sensor_deployment ||--o{ sensor_measurement : records

    weather_station ||--o{ weather_observation : records

    plot ||--o{ biological_sample : sampled_from
    plant ||--o{ biological_sample : sampled_from
    leaf ||--o{ biological_sample : sampled_from
    biological_sample ||--o{ qpcr_assay : assayed_by

    data_ingestion_event ||--o{ image : ingests
    data_ingestion_event ||--o{ sensor_measurement : ingests
    data_ingestion_event ||--o{ weather_observation : ingests
    data_ingestion_event ||--o{ qpcr_assay : ingests
    data_ingestion_event ||--o{ data_quality_event : logs
```
