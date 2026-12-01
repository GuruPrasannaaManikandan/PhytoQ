"""Focused unit and edge-case tests for the Phase 11 Field Data Intelligence Platform.

Uses explicitly labelled synthetic fixtures in pytest tmp_path only.
"""

from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from src.field_data.biology.ground_truth import (
    DiseaseProgressionState,
    classify_biological_state,
    compute_infection_interval,
    evaluate_qpcr_sample,
)
from src.field_data.calibration.calibrator import apply_calibration, register_calibration
from src.field_data.dashboard.report import generate_quality_dashboard
from src.field_data.export.three_modality_exporter import TrainOnlyScaler, export_three_modality_dataset
from src.field_data.ingestion.biology import ingest_biological_assays
from src.field_data.ingestion.iot import GenericPayloadAdapter, PayloadMappingRule, ingest_iot_measurements
from src.field_data.ingestion.rgb import ingest_rgb_records
from src.field_data.ingestion.weather import ingest_weather_csv
from src.field_data.quality.qc import run_sensor_qc
from src.field_data.schema import (
    CANONICAL_UNITS,
    assert_required_keys,
    load_schema,
    validate_non_empty_id,
    validate_utc_timestamp,
)
from src.field_data.storage.store import FieldDataStore
from src.field_data.temporal.sync import (
    align_time_series,
    apply_clock_drift_correction,
    assert_causal_cutoff,
    get_forecast_cutoffs,
    to_utc_iso,
    utc_to_local_display,
)


def _seed_minimal(store: FieldDataStore, n_plots: int = 2) -> None:
    store.register_entity("research_project", {"project_id": "P", "title": "T", "created_at_utc": "2027-01-01T00:00:00Z", "schema_version": "1.0.0"}, ignore_dup=True)
    store.register_entity("season", {"season_id": "2027", "project_id": "P", "year": 2027, "start_date_utc": "2027-01-01T00:00:00Z"}, ignore_dup=True)
    store.register_entity("field", {"field_id": "F1", "season_id": "2027", "site_name": "S", "timezone_iana": "Europe/Zurich"}, ignore_dup=True)
    store.register_entity("block", {"block_id": "B1", "field_id": "F1", "block_number": 1}, ignore_dup=True)
    store.register_entity("cultivar", {"cultivar_id": "C1", "cultivar_name": "CH_CLARO"}, ignore_dup=True)
    store.register_entity("treatment", {"treatment_id": "T1", "treatment_code": "T1_0F0I"}, ignore_dup=True)
    store.register_entity("camera", {"camera_id": "CAM1", "model": "Cam"}, ignore_dup=True)
    store.register_entity("weather_station", {"station_id": "WX1", "field_id": "F1", "station_name": "WX", "timezone_iana": "Europe/Zurich"}, ignore_dup=True)
    store.register_entity("sensor", {"sensor_id": "SEN1", "manufacturer": "G", "model": "M", "interface_type": "SDI-12", "measured_variables_json": "[\"soil_vwc\"]"}, ignore_dup=True)
    for i in range(1, n_plots + 1):
        pid = f"P{i}"
        store.register_entity("plot", {"plot_id": pid, "block_id": "B1", "cultivar_id": "C1", "treatment_id": "T1", "plot_number": i}, ignore_dup=True)
        store.register_entity("plant", {"plant_id": f"{pid}_PL1", "plot_id": pid, "plant_number": 1}, ignore_dup=True)
        store.register_entity("leaf", {"leaf_id": f"{pid}_L1", "plant_id": f"{pid}_PL1", "leaf_position": "F", "tagged_at_utc": "2027-04-01T00:00:00Z"}, ignore_dup=True)
        store.register_entity("sensor_deployment", {"deployment_id": f"DEP_{pid}", "sensor_id": "SEN1", "plot_id": pid, "deployed_at_utc": "2027-03-01T00:00:00Z"}, ignore_dup=True)


# --- Schema & Validation ---

def test_schema_rejects_offset_without_z():
    with pytest.raises(ValueError):
        validate_utc_timestamp("2027-05-14T06:15:00+02:00")


def test_schema_accepts_subsecond_utc_with_z():
    assert validate_utc_timestamp("2027-05-14T06:15:00.123456Z") == "2027-05-14T06:15:00.123456Z"


def test_validate_non_empty_id_rejects_blank():
    with pytest.raises(ValueError):
        validate_non_empty_id("   ", "plot_id")


def test_assert_required_keys_raises_on_missing():
    with pytest.raises(ValueError):
        assert_required_keys({"a": 1, "b": ""}, ["a", "b"], "test")


def test_canonical_units_cover_core_variables():
    for var in ["soil_vwc", "soil_temp", "soil_ec", "soil_ph", "leaf_wetness", "canopy_temp", "canopy_rh", "air_temp", "air_rh", "precip"]:
        assert var in CANONICAL_UNITS and len(CANONICAL_UNITS[var]) >= 1


# --- Storage & Recovery ---

def test_store_enforces_foreign_keys(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    with pytest.raises(sqlite3.IntegrityError):
        store.register_entity("plot", {"plot_id": "P_ORPHAN", "block_id": "MISSING_B", "cultivar_id": "C1", "treatment_id": "T1", "plot_number": 1})


def test_store_register_entity_ignore_dup_returns_false(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    assert store.register_entity("cultivar", {"cultivar_id": "C1", "cultivar_name": "Arina"}) is True
    assert store.register_entity("cultivar", {"cultivar_id": "C1", "cultivar_name": "Arina"}, ignore_dup=True) is False


def test_store_audit_log_records_events(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    store.start_ingestion("ING_TEST_1", "rgb", "x.json")
    lines = store.log_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) >= 1
    assert json.loads(lines[-1])["ingestion_id"] == "ING_TEST_1"


def test_store_interrupted_recovery_and_manifest(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    store.start_ingestion("CRASH_1", "iot", "a.csv")
    store.start_ingestion("OK_1", "rgb", "b.csv")
    store.complete_ingestion("OK_1", 1, 0, 0)
    assert store.recover_interrupted_ingestions() == 1
    man = store.export_manifest(tmp_path / "manifest.json")
    assert man["schema_version"] == "1.0.0"
    assert man["table_counts"]["data_ingestion_event"] == 2


# --- RGB Ingestion ---

def test_rgb_rejects_missing_file_and_logs_qc(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_minimal(store)
    res = ingest_rgb_records(store, [{
        "image_id": "IMG_MISS", "camera_id": "CAM1", "plot_id": "P1", "plant_id": "P1_PL1", "leaf_id": "P1_L1",
        "capture_timestamp_utc": "2027-05-10T10:00:00Z", "local_timezone": "Europe/Zurich", "file_path": str(tmp_path / "does_not_exist.jpg"),
    }])
    assert res["rejected"] == 1
    assert res["inserted"] == 0


def test_rgb_valid_image_records_dimensions_and_format(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_minimal(store)
    p = tmp_path / "img.png"
    Image.new("RGB", (80, 40), color=(10, 90, 20)).save(p)
    res = ingest_rgb_records(store, [{
        "image_id": "IMG_OK", "camera_id": "CAM1", "plot_id": "P1", "plant_id": "P1_PL1", "leaf_id": "P1_L1",
        "capture_timestamp_utc": "2027-05-10T10:00:00Z", "local_timezone": "Europe/Zurich", "file_path": str(p),
    }])
    assert res["inserted"] == 1
    with store.connect() as conn:
        row = conn.execute("SELECT width_px, height_px, file_format FROM image WHERE image_id='IMG_OK'").fetchone()
    assert int(row["width_px"]) == 80 and int(row["height_px"]) == 40 and row["file_format"] == "PNG"


# --- IoT Ingestion & Calibration ---

def test_iot_generic_payload_adapter_maps_vendor_fields():
    adapter = GenericPayloadAdapter("dragino", [
        PayloadMappingRule("vwc", "soil_vwc", "m3/m3", "m3/m3"),
    ])
    recs = adapter.decode(
        {"vwc": 0.28, "seq_no": 10, "rssi_dbm": -88.0, "snr_db": 7.5},
        sensor_id="SEN1", deployment_id="DEP_P1", timestamp_utc="2027-05-10T08:00:00Z", plot_id="P1",
    )
    assert len(recs) == 1
    assert recs[0]["variable_name"] == "soil_vwc" and recs[0]["raw_value"] == pytest.approx(0.28)


def test_iot_rejects_invalid_unit_without_inserting(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_minimal(store)
    res = ingest_iot_measurements(store, [{
        "sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1",
        "timestamp_utc": "2027-05-10T08:00:00Z", "variable_name": "soil_vwc",
        "raw_value": 0.25, "raw_unit": "kelvin", "calibrated_unit": "kelvin", "provenance": "t",
    }])
    assert res["rejected"] == 1 and res["inserted"] == 0


def test_calibration_uncalibrated_fallback(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_minimal(store)
    out = apply_calibration(store, "SEN1", "soil_vwc", 0.33, "2027-05-10T08:00:00Z")
    assert out["calibrated_value"] == pytest.approx(0.33)
    assert out["qc_flag"] == "NO_CALIBRATION_RECORD"


def test_calibration_linear_formula(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_minimal(store)
    register_calibration(store, "CAL1", "SEN1", "v2", "soil_vwc", 0.02, 1.05, 0.005, "Ref", "2027-04-01T00:00:00Z", "2027-04-01T00:00:00Z", "2027-09-01T00:00:00Z")
    out = apply_calibration(store, "SEN1", "soil_vwc", 0.20, "2027-05-10T08:00:00Z")
    assert out["calibrated_value"] == pytest.approx(0.02 + 1.05 * 0.20)
    assert out["calibration_version"] == "v2" and out["qc_flag"] == "OK"


def test_calibration_expired_flags_expired(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_minimal(store)
    register_calibration(store, "CAL_OLD", "SEN1", "v1", "soil_vwc", 0.0, 1.0, 0.01, "Ref", "2027-03-01T00:00:00Z", "2027-03-01T00:00:00Z", "2027-04-30T00:00:00Z")
    out = apply_calibration(store, "SEN1", "soil_vwc", 0.20, "2027-05-10T08:00:00Z")
    assert out["qc_flag"] == "EXPIRED_CALIBRATION"


# --- Weather Ingestion ---

def test_weather_csv_dst_spring_and_missing_value(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_minimal(store)
    csv_p = tmp_path / "wx.csv"
    csv_p.write_text("timestamp,air_temp,precip\n2027-03-28 03:30:00,11.2,\n", encoding="utf-8")
    res = ingest_weather_csv(store, csv_p, "WX1", source_timezone="Europe/Zurich", variable_units={"air_temp": "degC", "precip": "mm"})
    assert res["inserted"] == 2
    with store.connect() as conn:
        rows = {r["variable_name"]: r for r in conn.execute("SELECT timestamp_utc, variable_name, value, observation_state FROM weather_observation").fetchall()}
    assert rows["air_temp"]["timestamp_utc"] == "2027-03-28T01:30:00Z"
    assert rows["precip"]["observation_state"] == "MISSING"


# --- Temporal Alignment & Causal Leakage ---

def test_temporal_dst_roundtrip_and_drift():
    utc_s = to_utc_iso("2027-06-15 14:00:00", "Europe/Zurich")
    assert utc_s == "2027-06-15T12:00:00Z"
    assert utc_to_local_display(utc_s, "Europe/Zurich").startswith("2027-06-15T14:00:00+02:00")
    assert apply_clock_drift_correction(utc_s, drift_seconds=120.0) == "2027-06-15T11:58:00Z"


def test_causal_cutoff_blocks_equal_when_disallowed():
    assert_causal_cutoff(["2027-05-10T09:45:00Z"], "2027-05-10T10:00:00Z", allow_equal=False)
    with pytest.raises(ValueError):
        assert_causal_cutoff(["2027-05-10T10:00:00Z"], "2027-05-10T10:00:00Z", allow_equal=False)
    assert_causal_cutoff(["2027-05-10T10:00:00Z"], "2027-05-10T10:00:00Z", allow_equal=True)


def test_forecast_cutoffs_h3_h5_h7():
    cut = get_forecast_cutoffs("2027-05-10T10:00:00Z")
    assert cut["H3_end_utc"] == "2027-05-13T10:00:00Z"
    assert cut["H5_end_utc"] == "2027-05-15T10:00:00Z"
    assert cut["H7_end_utc"] == "2027-05-17T10:00:00Z"


def test_align_time_series_never_interpolates_gaps():
    grid = align_time_series(
        [{"timestamp_utc": "2027-05-10T02:00:00Z", "value": 15.0}, {"timestamp_utc": "2027-05-10T00:00:00Z", "value": 10.0}],
        "2027-05-10T00:00:00Z", "2027-05-10T02:00:00Z", freq_minutes=60, max_interp_gap_steps=0,
    )
    assert [g["observation_state"] for g in grid] == ["OBSERVED", "MISSING", "OBSERVED"]
    assert grid[1]["value"] is None


# --- Biological Ground-Truth State Machine ---

def test_qpcr_invalid_ntc_returns_failed_qc():
    res = evaluate_qpcr_sample([{"detection_status": "POSITIVE", "ct_value": 28.0, "internal_ctrl_ct": 22.0, "ntc_passed": 0, "positive_ctrl_passed": 1}])
    assert res["status"] == "FAILED_QC" and res["valid_controls"] is False


def test_qpcr_invalid_positive_control():
    res = evaluate_qpcr_sample([{"detection_status": "POSITIVE", "ct_value": 28.0, "internal_ctrl_ct": 22.0, "ntc_passed": 1, "positive_ctrl_passed": 0}])
    assert res["status"] == "FAILED_QC" and res["valid_controls"] is False


def test_qpcr_inhibited_internal_control():
    res = evaluate_qpcr_sample([{"detection_status": "NEGATIVE", "ct_value": None, "internal_ctrl_ct": 38.5, "ntc_passed": 1, "positive_ctrl_passed": 1}])
    assert res["status"] == "FAILED_QC" and res["valid_controls"] is False


def test_qpcr_discordant_technical_replicates():
    res = evaluate_qpcr_sample([
        {"detection_status": "POSITIVE", "ct_value": 29.0, "internal_ctrl_ct": 22.0, "ntc_passed": 1, "positive_ctrl_passed": 1},
        {"detection_status": "NEGATIVE", "ct_value": None, "internal_ctrl_ct": 22.0, "ntc_passed": 1, "positive_ctrl_passed": 1},
        {"detection_status": "NEGATIVE", "ct_value": None, "internal_ctrl_ct": 22.0, "ntc_passed": 1, "positive_ctrl_passed": 1},
    ])
    assert res["status"] == "INDETERMINATE" and res["valid_controls"] is True


def test_biological_state_transitions():
    assert classify_biological_state(False, "NEGATIVE", exposed=True) == DiseaseProgressionState.EXPOSURE
    assert classify_biological_state(False, "POSITIVE") == DiseaseProgressionState.MOLECULAR_DETECTION
    assert classify_biological_state(True, "POSITIVE") == DiseaseProgressionState.LATENT_INFECTION
    assert classify_biological_state(True, "POSITIVE", visual_mask85_px=60) == DiseaseProgressionState.FIRST_VISIBLE_SYMPTOMS
    assert classify_biological_state(True, "POSITIVE", n_lesion=2) == DiseaseProgressionState.LESION_THRESHOLD_EMERGENCE
    assert classify_biological_state(True, "POSITIVE", placl_pct=8.5) == DiseaseProgressionState.DISEASE_SEVERITY


def test_interval_censored_infection_window():
    neg_reps = [{"detection_status": "NEGATIVE", "ct_value": None, "internal_ctrl_ct": 22.0, "ntc_passed": 1, "positive_ctrl_passed": 1}] * 2
    pos_reps = [{"detection_status": "POSITIVE", "ct_value": 27.5, "internal_ctrl_ct": 22.0, "ntc_passed": 1, "positive_ctrl_passed": 1}] * 2
    iv = compute_infection_interval([
        {"sampling_timestamp_utc": "2027-05-01T08:00:00Z", "surface_sterilized": True, "replicates": neg_reps},
        {"sampling_timestamp_utc": "2027-05-04T08:00:00Z", "surface_sterilized": True, "replicates": neg_reps},
        {"sampling_timestamp_utc": "2027-05-08T08:00:00Z", "surface_sterilized": True, "replicates": pos_reps},
    ], "P1")
    assert iv.t_last_neg_utc == "2027-05-04T08:00:00Z" and iv.t_first_pos_utc == "2027-05-08T08:00:00Z"
    assert iv.state == DiseaseProgressionState.CONFIRMED_INFECTION


def test_biology_ingestion_stores_samples_and_assays(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_minimal(store)
    res = ingest_biological_assays(store, [
        {"sample_id": "S1", "plot_id": "P1", "sampling_timestamp_utc": "2027-05-01T08:00:00Z", "sampling_location": "F", "assay_id": "A1", "technical_replicate_id": "R1", "target_pathogen": "Zymoseptoria_tritici", "detection_status": "NEGATIVE", "ct_value": None, "internal_ctrl_ct": 22.0, "ntc_passed": True, "positive_ctrl_passed": True},
        {"sample_id": "S1", "plot_id": "P1", "sampling_timestamp_utc": "2027-05-01T08:00:00Z", "sampling_location": "F", "assay_id": "A1", "technical_replicate_id": "R2", "target_pathogen": "Zymoseptoria_tritici", "detection_status": "NEGATIVE", "ct_value": None, "internal_ctrl_ct": 22.1, "ntc_passed": True, "positive_ctrl_passed": True},
    ])
    assert res["inserted"] == 2


# --- TrainOnlyScaler & CLI Full End-to-End ---

def test_train_only_scaler_ignores_nan_and_computes_stats():
    arr = np.array([[[1.0, 10.0], [3.0, np.nan]]], dtype=np.float32)
    sc = TrainOnlyScaler.fit(arr)
    assert sc.medians[0] == pytest.approx(2.0) and sc.medians[1] == pytest.approx(10.0)
    assert sc.means[0] == pytest.approx(2.0) and sc.means[1] == pytest.approx(10.0)


def test_cli_full_pipeline_synthetic_fixture(tmp_path: Path):
    store_dir = tmp_path / "store"
    img = tmp_path / "leaf.jpg"
    Image.new("RGB", (32, 32), color=(50, 130, 50)).save(img)
    rgb_json = tmp_path / "rgb.json"
    rgb_json.write_text(json.dumps([{
        "image_id": "IMG1", "camera_id": "CAM1", "plot_id": "P1", "plant_id": "PL1", "leaf_id": "L1",
        "capture_timestamp_utc": "2027-05-10T10:00:00Z", "local_timezone": "Europe/Zurich", "file_path": str(img),
    }]), encoding="utf-8")
    wx_csv = tmp_path / "wx.csv"
    wx_csv.write_text("timestamp,air_temp\n2027-05-10T08:00:00Z,15.0\n", encoding="utf-8")
    iot_json = tmp_path / "iot.json"
    iot_json.write_text(json.dumps([{
        "sensor_id": "SEN1", "deployment_id": "DEP1", "plot_id": "P1",
        "timestamp_utc": "2027-05-10T08:00:00Z", "variable_name": "soil_vwc",
        "raw_value": 0.25, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "provenance": "cli_test",
    }]), encoding="utf-8")

    setup_cmds = [
        ["init-season", "--project-id", "PRJ1", "--season", "2027", "--year", "2027"],
        ["register-field", "--season", "2027", "--field-id", "F1", "--site-name", "Demo", "--tz", "Europe/Zurich"],
        ["register-plot", "--field-id", "F1", "--block-id", "B1", "--block-num", "1", "--plot-id", "P1", "--plot-num", "1", "--cultivar", "CH_CLARO", "--treatment", "T2_0FI1"],
        ["register-leaf", "--plot-id", "P1", "--plant-id", "PL1", "--leaf-id", "L1", "--position", "F"],
        ["register-sensor", "--sensor-id", "SEN1", "--manufacturer", "Gen", "--model", "SDI", "--interface", "SDI-12"],
        ["register-deployment", "--deployment-id", "DEP1", "--sensor-id", "SEN1", "--plot-id", "P1"],
    ]
    for c in setup_cmds:
        subprocess.run([sys.executable, "-m", "src.field_data.cli", "--store-dir", str(store_dir), *c], check=True, capture_output=True, text=True)

    store = FieldDataStore(store_dir)
    store.register_entity("camera", {"camera_id": "CAM1", "model": "DemoCam"}, ignore_dup=True)
    store.register_entity("weather_station", {"station_id": "WX_F1", "field_id": "F1", "station_name": "DemoWX", "timezone_iana": "Europe/Zurich"}, ignore_dup=True)

    run_cmds = [
        ["import-rgb", "--input", str(rgb_json)],
        ["import-weather", "--input", str(wx_csv), "--station-id", "WX_F1", "--tz", "Europe/Zurich"],
        ["import-iot", "--input", str(iot_json)],
        ["validate"],
        ["qc", "--season", "2027"],
        ["report", "--season", "2027", "--out-dir", str(tmp_path / "dash")],
        ["export", "--season", "2027", "--out-dir", str(tmp_path / "exp")],
    ]
    for c in run_cmds:
        subprocess.run([sys.executable, "-m", "src.field_data.cli", "--store-dir", str(store_dir), *c], check=True, capture_output=True, text=True)

    assert (tmp_path / "dash/dashboard_report.html").exists()
    assert (tmp_path / "exp/samples.csv").exists()
