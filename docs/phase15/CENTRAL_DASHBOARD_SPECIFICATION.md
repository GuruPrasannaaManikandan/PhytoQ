# PhytoQ Phase 15 — Central Experiment Management Dashboard Specification

**Module:** [central_dashboard.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/dashboard/central_dashboard.py)  
**CLI:** `python -m src.field_data.cli central-dashboard --season 2027 --out-dir data/field_store/central_dashboard`

## Outputs (`100%` Local / Offline)
- `central_overview.json`: Season totals (`total_plots`, `registered_plants`, `registered_leaves`, `images_collected`, `iot_measurements`, `weather_observations`, `biological_samples`, `qpcr_assays`, `outstanding_qc_issues`, `free_disk_gb`).
- `plot_level_view.csv`: Per-plot block, cultivar, treatment, plant/leaf counts, modality counts, and deviation counts.
- `sensor_health_view.csv`: Per-deployment heartbeat, last-seen, RSSI/SNR, flagged count, and outage status.
- `alerts.json`: Automated alerts for `MISSING_IMAGES`, `SENSOR_OUTAGE`, `WEATHER_STATION_FAILURE`, `INVALID_MEASUREMENTS`, `CALIBRATION_EXPIRY`, `DELAYED_QPCR_RESULTS`, `FAILED_INGESTION`, and `STORAGE_CAPACITY_WARNING`.
- `central_dashboard.html`: Consolidated offline operator view.
