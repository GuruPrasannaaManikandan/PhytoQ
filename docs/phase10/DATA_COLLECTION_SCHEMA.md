# PHYTOQ PHASE 10 — DATA COLLECTION SCHEMA & LORAWAN INFRASTRUCTURE

**Status:** **PROSPECTIVE SPECIFICATION — NOT YET EXECUTED**  
**Repository:** `C:\Users\CH.SC.U4CSE24138\PhytoQ`

---

## 1. End-to-End LoRaWAN & Software Architecture (Section 6)

```mermaid
flowchart LR
    subgraph Field["54 Wheat Plots (RCBD)"]
        S_SOIL["Soil VWC/T/EC\n(10 cm, 15 min)"]
        S_LWD["PHYTOS 31 LWD\n(Canopy, 15 min)"]
        S_CAN["Canopy T/RH\n(40 cm, 15 min)"]
        NODE["LoRaWAN Class-A Node\n(Local Ring Buffer >= 72h)"]
        CAM["Daily RGB Rig\n(09:00-13:00 UTC)"]
        WX["Site Weather Station\n(10 min UTC)"]
    end

    subgraph Network["Telemetry & Ingestion"]
        GW["2x Outdoor LoRaWAN Gateways\n(RAK7289CV2 LTE + PoE)"]
        LNS["ChirpStack v4 / TTN\n(AES-128 AppKey/NwkKey)"]
        ING["FastAPI/MQTT Ingestion Worker\n(Idempotent Upsert)"]
    end

    subgraph Storage["Storage, QC & PhytoQ"]
        TSDB["TimescaleDB / Parquet\n(UTC + Calibration Version)"]
        OBJ["Object Storage / NAS\n(Raw + Aligned RGB PNG/JPG)"]
        QC["Automated Daily QC\n(Range, Gap, EXIF, ColorChecker)"]
        PQ["PhytoQ Feature & Split Builder\n(Strict t <= t0_utc, Plot-Grouped)"]
    end

    S_SOIL & S_LWD & S_CAN --> NODE -->|EU868/US915 OTAA| GW
    GW -->|MQTT/TLS| LNS --> ING --> TSDB
    WX -->|LTE/SD Card| ING
    CAM -->|Field Tablet Sync| OBJ --> QC
    TSDB --> QC --> PQ
```

### Communication, Buffering, Security & Synchronization
- **Protocol & Duty Cycle:** LoRaWAN `v1.0.4` Class A (`OTAA`, `ADR` disabled or bounded `SF7–SF10`), `15`-min uplink (`~32 bytes` compact binary payload: `plot_id`, `seq_no`, `batt_mv`, `vwc`, `soil_t`, `ec`, `lwd`, `canopy_t`, `canopy_rh`), well within EU868 `1%` duty cycle.
- **Offline Buffering & Recovery:** Each node stores `>= 288` readings (`72 h`) in onboard FRAM/Flash with monotonic sequence counter `seq_no`; gateways buffer packets on industrial SD card during LTE outages and replay via MQTT QoS 1 upon reconnect.
- **Time Synchronization:** All gateways use **GNSS + NTP** (`< 100 ms` drift); nodes sync RTC via LoRaWAN `DeviceTimeReq` MAC command every `24 h`. **All raw storage uses UTC (`ISO-8601 Z`)**; local solar/civil time (`Europe/Zurich` or local TZ) is recorded only as a display attribute.
- **Security:** Per-device `AES-128` `AppKey`/`NwkKey` (OTAA), TLS 1.3 between gateways/LNS/TimescaleDB, signed SHA-256 checksums on daily image batches.
- **Monitoring:** Daily automated digest alerts if any node battery `< 3.2 V`, RSSI `< -120 dBm`, gap `> 60 min`, or daily RGB QC failure rate `> 5%`.

---

## 2. Relational Traceability Schema (Section 5)

Every observation traces cleanly via foreign keys across **5 canonical tables**:
1. `experiment_plots.csv`: `(season_id, field_id, block_id, plot_uid, cultivar, treatment, lat, lon, plot_area_m2)`
2. `focal_leaves.csv`: `(leaf_uid, plot_uid, plant_nr, leaf_position, tag_color, t_inoc_utc)`
3. `iot_telemetry_15min.parquet`: `(record_id, season_id, plot_uid, sensor_id, timestamp_utc, local_time, vwc_m3m3, soil_temp_c, soil_ec_dsm, soil_ph, lwd_pct, canopy_temp_c, canopy_rh_pct, calib_version, qc_flag)`
4. `rgb_observations.csv`: `(image_id, season_id, plot_uid, leaf_uid, timestamp_utc, image_rel_path, colorchecker_ok, sharpness_laplacian, n_lesion, mask_85_px, placl_pct, qc_flag)`
5. `qpcr_assays.csv`: `(assay_id, season_id, plot_uid, dpi, sample_timestamp_utc, target_pathogen, ct_pathogen, ct_wheat_ctrl, fungal_dna_pg, qpcr_status, plate_id)`

---

## 3. Example Records

### Example CSV Row (`iot_telemetry_15min`)
```csv
record_id,season_id,plot_uid,sensor_id,timestamp_utc,local_time,vwc_m3m3,soil_temp_c,soil_ec_dsm,lwd_pct,canopy_temp_c,canopy_rh_pct,calib_version,qc_flag
IOT_2027_P012_00481,S1_2027,FLD1_B1_P012,NODE_012,2027-05-14T06:15:00Z,2027-05-14T08:15:00+02:00,0.284,14.2,0.42,88.5,11.8,93.4,CAL_V1.2,OK
```

### Example JSON Record (`rgb_observations` + linked `qpcr_assays`)
```json
{
  "image_id": "IMG_2027_P012_L03_20270514T093210Z",
  "season_id": "S1_2027",
  "field_id": "FLD1",
  "block_id": "B1",
  "plot_uid": "FLD1_B1_P012",
  "plant_nr": 2,
  "leaf_uid": "FLD1_B1_P012_L03",
  "timestamp_utc": "2027-05-14T09:32:10Z",
  "image_rel_path": "images/S1_2027/FLD1_B1_P012/FLD1_B1_P012_L03/20270514_093210.jpg",
  "colorchecker_ok": true,
  "sharpness_laplacian": 412.6,
  "visual_state": "LATENT_INFECTION",
  "linked_qpcr": {
    "assay_id": "QPCR_2027_P012_DPI04",
    "dpi": 4,
    "fungal_dna_pg": 18.4,
    "ct_wheat_ctrl": 21.3,
    "qpcr_status": "POSITIVE"
  }
}
```

---

## 4. Proposed Directory Structure & Quality Rules

```text
phytoq_field_data/
├── manifests/
│   ├── experiment_plots.csv
│   ├── focal_leaves.csv
│   ├── calibration_registry.json
│   └── master_observations.parquet
├── iot_plots/<season_id>/<plot_uid>_15min_utc.parquet
├── weather_site/<season_id>/site_station_10min_utc.parquet
├── images/<season_id>/<plot_uid>/<leaf_uid>/<YYYYMMDD_HHMMSS>.jpg
└── biology/<season_id>/qpcr_assays.csv
```

- **Missing Data & Sensor Failure Policy:** Never linearly interpolate across `> 2 h` IoT gaps without setting an explicit `is_missing_iot` binary flag channel; failed nodes (`> 24 h` outage) are swapped from the `15%` spare pool and logged in `calibration_registry.json` with exact `replaced_at_utc` timestamp.
- **Calibration Records:** Every pre-season soil VWC gravimetric fit, pH buffer curve, and LWD dry/wet reference is versioned (`calib_version`) and linked to every telemetry row.
