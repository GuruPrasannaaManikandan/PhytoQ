# PhytoQ Phase 15 — IoT Monitoring & Fleet Management Specification

**Modules:** [iot.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/ingestion/iot.py) & [iot_ops.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/operations/iot_ops.py)

- **Supported Variables:** `soil_vwc`, `soil_temp`, `soil_ec`, `soil_ph`, `leaf_wetness`, `canopy_temp`, `canopy_rh`.
- **Lifecycle & Fleet Tracking:** `register_sensor_firmware()`, `record_sensor_maintenance()` (including replacement sensor linkage), and `get_sensor_health_summary()` (last-seen timestamp, heartbeat age, `OUTAGE` / `NO_DATA_OUTAGE` / `DEGRADED_QC` / `HEALTHY`, `mean_rssi_dbm`, `mean_snr_db`, flagged counts).
- **Hardware Boundary:** Vendor payload adapters (`GenericPayloadAdapter`) and protocol decoders remain software-validated only until physical bench testing (`SDI-12`, `RS485 Modbus`, `I2C`, `Analog mV`).
