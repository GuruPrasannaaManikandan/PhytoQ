"""Comprehensive Phase 11 automated tests using explicitly labelled temporary synthetic test fixtures.

No synthetic fixture ever enters research datasets, model training, or scientific result tables.
"""

from __future__ import annotations

import json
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
from src.field_data.export.three_modality_exporter import export_three_modality_dataset
from src.field_data.ingestion.biology import ingest_biological_assays
from src.field_data.ingestion.iot import GenericPayloadAdapter, PayloadMappingRule, ingest_iot_measurements
from src.field_data.ingestion.rgb import ingest_rgb_records
from src.field_data.ingestion.weather import ingest_weather_csv
from src.field_data.quality.qc import run_sensor_qc
from src.field_data.schema import load_schema, validate_utc_timestamp
from src.field_data.statistics.power_revalidation import simulate_power_suite
from src.field_data.storage.store import FieldDataStore, sha256_file
from src.field_data.temporal.sync import (
    align_time_series,
    apply_clock_drift_correction,
    assert_causal_cutoff,
    get_forecast_cutoffs,
    to_utc_iso,
    utc_to_local_display,
)


def _seed_base_entities(store: FieldDataStore, n_plots: int = 4) -> None:
    store.register_entity("research_project", {"project_id": "TEST_PROJ", "title": "Test", "created_at_utc": "2027-01-01T00:00:00Z", "schema_version": "1.0.0"}, ignore_dup=True)
    store.register_entity("season", {"season_id": "2027", "project_id": "TEST_PROJ", "year": 2027, "start_date_utc": "2027-01-01T00:00:00Z"}, ignore_dup=True)
    store.register_entity("field", {"field_id": "F1", "season_id": "2027", "site_name": "TestSite", "timezone_iana": "Europe/Zurich"}, ignore_dup=True)
    store.register_entity("block", {"block_id": "B1", "field_id": "F1", "block_number": 1}, ignore_dup=True)
    store.register_entity("cultivar", {"cultivar_id": "C1", "cultivar_name": "CH_CLARO"}, ignore_dup=True)
    store.register_entity("treatment", {"treatment_id": "T2", "treatment_code": "T2_0FI1"}, ignore_dup=True)
    store.register_entity("camera", {"camera_id": "CAM1", "model": "TestCam"}, ignore_dup=True)
    store.register_entity("weather_station", {"station_id": "WX1", "field_id": "F1", "station_name": "TestWX", "timezone_iana": "Europe/Zurich"}, ignore_dup=True)
    store.register_entity("sensor", {"sensor_id": "SEN1", "manufacturer": "Generic", "model": "SDI12", "interface_type": "SDI-12", "measured_variables_json": "[\"soil_vwc\",\"canopy_temp\"]"}, ignore_dup=True)
    for i in range(1, n_plots + 1):
        pid = f"P{i}"
        store.register_entity("plot", {"plot_id": pid, "block_id": "B1", "cultivar_id": "C1", "treatment_id": "T2", "plot_number": i}, ignore_dup=True)
        store.register_entity("plant", {"plant_id": f"{pid}_PL1", "plot_id": pid, "plant_number": 1}, ignore_dup=True)
        store.register_entity("leaf", {"leaf_id": f"{pid}_L1", "plant_id": f"{pid}_PL1", "leaf_position": "F", "tagged_at_utc": "2027-04-01T00:00:00Z"}, ignore_dup=True)
        store.register_entity("sensor_deployment", {"deployment_id": f"DEP_{pid}", "sensor_id": "SEN1", "plot_id": pid, "deployed_at_utc": "2027-03-01T00:00:00Z"}, ignore_dup=True)


def _make_img(path: Path, color=(40, 120, 40)) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (64, 32), color=color).save(path)


def test_schema_has_all_21_entities_and_utc_validation():
    sch = load_schema()
    assert sch["schema_version"] == "1.0.0"
    assert len(sch["entities"]) == 21
    assert validate_utc_timestamp("2027-05-14T06:15:00Z") == "2027-05-14T06:15:00Z"
    with pytest.raises(ValueError):
        validate_utc_timestamp("2027-05-14 06:15:00")


def test_rgb_valid_duplicate_corrupt_missing_meta_and_immutability(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_base_entities(store)
    img1 = tmp_path / "raw/leaf1.jpg"
    _make_img(img1)
    orig_sha = sha256_file(img1)

    corrupt = tmp_path / "raw/corrupt.jpg"
    corrupt.write_bytes(b"not-a-real-jpeg-bytes")

    recs = [
        {"image_id": "IMG1", "camera_id": "CAM1", "plot_id": "P1", "plant_id": "P1_PL1", "leaf_id": "P1_L1", "capture_timestamp_utc": "2027-05-10T10:00:00Z", "local_timezone": "Europe/Zurich", "file_path": str(img1)},
        # Duplicate bytes (different ID)
        {"image_id": "IMG1_DUP", "camera_id": "CAM1", "plot_id": "P1", "plant_id": "P1_PL1", "leaf_id": "P1_L1", "capture_timestamp_utc": "2027-05-10T10:05:00Z", "local_timezone": "Europe/Zurich", "file_path": str(img1)},
        # Corrupt
        {"image_id": "IMG_BAD", "camera_id": "CAM1", "plot_id": "P1", "plant_id": "P1_PL1", "leaf_id": "P1_L1", "capture_timestamp_utc": "2027-05-10T10:10:00Z", "local_timezone": "Europe/Zurich", "file_path": str(corrupt)},
        # Missing metadata (empty leaf_id)
        {"image_id": "IMG_NOMETA", "camera_id": "CAM1", "plot_id": "P1", "plant_id": "P1_PL1", "leaf_id": "", "capture_timestamp_utc": "2027-05-10T10:15:00Z", "local_timezone": "Europe/Zurich", "file_path": str(img1)},
    ]
    res = ingest_rgb_records(store, recs)
    assert res["inserted"] == 1
    assert res["skipped_dup"] == 1
    assert res["rejected"] == 2
    assert sha256_file(img1) == orig_sha  # Raw image immutability


def test_iot_adapter_unit_check_and_idempotent_reimport(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_base_entities(store)
    adapter = GenericPayloadAdapter("generic_sdi12", [
        PayloadMappingRule("vwc_raw", "soil_vwc", "m3/m3", "m3/m3", scale=1.02, offset=-0.01),
    ])
    decoded = adapter.decode({"vwc_raw": 0.30, "seq_no": 10, "rssi_dbm": -88}, "SEN1", "DEP_P1", "2027-05-10T08:00:00Z", plot_id="P1")
    assert abs(decoded[0]["calibrated_value"] - (0.30 * 1.02 - 0.01)) < 1e-6

    bad_unit = {"sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1", "timestamp_utc": "2027-05-10T08:15:00Z", "variable_name": "soil_vwc", "raw_value": 0.3, "raw_unit": "liters", "calibrated_unit": "liters", "provenance": "test"}
    bad_id = {"sensor_id": "SEN1", "deployment_id": "DEP_P1", "timestamp_utc": "2027-05-10T08:30:00Z", "variable_name": "soil_vwc", "raw_value": 0.3, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "provenance": "test"}

    r1 = ingest_iot_measurements(store, decoded + [bad_unit, bad_id])
    assert r1["inserted"] == 1 and r1["rejected"] == 2
    # Idempotent re-import
    r2 = ingest_iot_measurements(store, decoded)
    assert r2["inserted"] == 0 and r2["skipped_dup"] == 1


def test_calibration_linear_and_expired_detection(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_base_entities(store)
    register_calibration(store, "CAL1", "SEN1", "V1", "soil_vwc", offset_val=0.02, slope_val=1.05, uncertainty=0.01, reference_instrument="Gravimetric", calibrated_at_utc="2027-03-01T00:00:00Z", valid_from_utc="2027-03-01T00:00:00Z", valid_to_utc="2027-05-01T00:00:00Z")

    ok = apply_calibration(store, "SEN1", "soil_vwc", 0.20, "2027-04-15T00:00:00Z")
    assert ok["qc_flag"] == "OK" and abs(ok["calibrated_value"] - 0.23) < 1e-6

    exp = apply_calibration(store, "SEN1", "soil_vwc", 0.20, "2027-06-01T00:00:00Z")
    assert exp["qc_flag"] == "EXPIRED_CALIBRATION"


def test_sensor_qc_flags_all_anomalies_without_deleting_raw(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_base_entities(store)
    register_calibration(store, "CAL1", "SEN1", "V1", "soil_vwc", 0.0, 1.0, 0.01, "Ref", "2027-03-01T00:00:00Z", "2027-03-01T00:00:00Z", "2027-05-15T00:00:00Z")

    meas = [
        {"sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1", "timestamp_utc": "2027-05-10T01:00:00Z", "variable_name": "soil_vwc", "raw_value": 0.25, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "seq_no": 1, "provenance": "t"},
        # Out of range (> 1.0) & jump
        {"sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1", "timestamp_utc": "2027-05-10T01:15:00Z", "variable_name": "soil_vwc", "raw_value": 1.80, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "seq_no": 2, "provenance": "t"},
        # Stuck sensor (6 identical values) + repeated seq_no=2 on first
        {"sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1", "timestamp_utc": "2027-05-10T01:30:00Z", "variable_name": "soil_vwc", "raw_value": 0.30, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "seq_no": 2, "provenance": "t"},
        {"sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1", "timestamp_utc": "2027-05-10T01:45:00Z", "variable_name": "soil_vwc", "raw_value": 0.30, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "seq_no": 4, "provenance": "t"},
        {"sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1", "timestamp_utc": "2027-05-10T02:00:00Z", "variable_name": "soil_vwc", "raw_value": 0.30, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "seq_no": 5, "provenance": "t"},
        {"sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1", "timestamp_utc": "2027-05-10T02:15:00Z", "variable_name": "soil_vwc", "raw_value": 0.30, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "seq_no": 6, "provenance": "t"},
        {"sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1", "timestamp_utc": "2027-05-10T02:30:00Z", "variable_name": "soil_vwc", "raw_value": 0.30, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "seq_no": 7, "provenance": "t"},
        {"sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1", "timestamp_utc": "2027-05-10T02:45:00Z", "variable_name": "soil_vwc", "raw_value": 0.30, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "seq_no": 8, "provenance": "t"},
        # Large gap (>60m) + expired calibration + future timestamp
        {"sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1", "timestamp_utc": "2027-06-01T00:00:00Z", "variable_name": "soil_vwc", "raw_value": 0.31, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "seq_no": 9, "provenance": "t"},
    ]
    ingest_iot_measurements(store, meas)
    qc = run_sensor_qc(store, max_gap_minutes=60, stuck_run_len=6, now_utc=datetime(2027, 5, 20, tzinfo=timezone.utc))
    assert qc["out_of_range"] >= 1
    assert qc["abrupt_jump"] >= 1
    assert qc["stuck_sensor"] >= 1
    assert qc["repeated_seq"] >= 1
    assert qc["missing_interval"] >= 1
    assert qc["expired_calibration"] >= 1
    assert qc["clock_inconsistency"] >= 1
    # Verify raw records preserved
    with store.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM sensor_measurement").fetchone()[0] == 9


def test_temporal_dst_drift_out_of_order_missing_and_causal_cutoff():
    # DST fall-back in Europe/Zurich (2027-10-31 02:30 happens twice: CEST +02:00 fold=0, CET +01:00 fold=1)
    u0 = to_utc_iso("2027-10-31T02:30:00", "Europe/Zurich", fold=0)
    u1 = to_utc_iso("2027-10-31T02:30:00", "Europe/Zurich", fold=1)
    assert u0 == "2027-10-31T00:30:00Z" and u1 == "2027-10-31T01:30:00Z"
    assert "+02:00" in utc_to_local_display(u0, "Europe/Zurich")

    # Clock drift correction
    assert apply_clock_drift_correction("2027-05-10T10:01:00Z", 60.0) == "2027-05-10T10:00:00Z"

    # Out-of-order + duplicate + missing gap (NOT silently interpolated by default)
    recs = [
        {"timestamp_utc": "2027-05-10T02:00:00Z", "value": 12.0, "seq_no": 2},
        {"timestamp_utc": "2027-05-10T00:00:00Z", "value": 10.0, "seq_no": 1},
    ]
    grid = align_time_series(recs, "2027-05-10T00:00:00Z", "2027-05-10T02:00:00Z", freq_minutes=60, max_interp_gap_steps=0)
    assert [g["observation_state"] for g in grid] == ["OBSERVED", "MISSING", "OBSERVED"]
    assert grid[1]["value"] is None

    # Explicit bounded interpolation when enabled
    grid_i = align_time_series(recs, "2027-05-10T00:00:00Z", "2027-05-10T02:00:00Z", freq_minutes=60, max_interp_gap_steps=1)
    assert grid_i[1]["observation_state"] == "INTERPOLATED" and abs(grid_i[1]["value"] - 11.0) < 1e-6

    # Causal cutoff + H3/H5/H7 horizons
    assert_causal_cutoff(["2027-05-10T09:00:00Z"], "2027-05-10T10:00:00Z", allow_equal=False)
    with pytest.raises(ValueError, match="Causal cutoff"):
        assert_causal_cutoff(["2027-05-10T10:00:00Z"], "2027-05-10T10:00:00Z", allow_equal=False)
    cuts = get_forecast_cutoffs("2027-05-10T00:00:00Z")
    assert cuts["H3_end_utc"] == "2027-05-13T00:00:00Z" and cuts["H7_end_utc"] == "2027-05-17T00:00:00Z"


def test_weather_csv_dst_conversion_and_biology_replicates(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_base_entities(store)
    wx_csv = tmp_path / "wx.csv"
    wx_csv.write_text("timestamp,air_temp,precip\n2027-05-10T08:00:00,15.5,0.0\n2027-05-10T09:00:00,16.2,\n", encoding="utf-8")
    r_wx = ingest_weather_csv(store, wx_csv, "WX1", source_timezone="Europe/Zurich", variable_units={"air_temp": "degC", "precip": "mm"})
    assert r_wx["inserted"] == 4

    # Biology technical replicates & interval-censored infection
    bio = [
        {"sample_id": "S_D0", "plot_id": "P1", "sampling_timestamp_utc": "2027-05-01T08:00:00Z", "sampling_location": "F-1", "surface_sterilized": True, "dpi": 0, "assay_id": "A1", "technical_replicate_id": "R1", "target_pathogen": "Z_tritici", "ct_value": None, "internal_ctrl_ct": 22.0, "ntc_passed": True, "positive_ctrl_passed": True, "detection_status": "NEGATIVE"},
        {"sample_id": "S_D0", "plot_id": "P1", "sampling_timestamp_utc": "2027-05-01T08:00:00Z", "sampling_location": "F-1", "surface_sterilized": True, "dpi": 0, "assay_id": "A1", "technical_replicate_id": "R2", "target_pathogen": "Z_tritici", "ct_value": None, "internal_ctrl_ct": 22.1, "ntc_passed": True, "positive_ctrl_passed": True, "detection_status": "NEGATIVE"},
        {"sample_id": "S_D4", "plot_id": "P1", "sampling_timestamp_utc": "2027-05-05T08:00:00Z", "sampling_location": "F-1", "surface_sterilized": True, "dpi": 4, "assay_id": "A2", "technical_replicate_id": "R1", "target_pathogen": "Z_tritici", "ct_value": 28.5, "internal_ctrl_ct": 21.8, "ntc_passed": True, "positive_ctrl_passed": True, "detection_status": "POSITIVE"},
        {"sample_id": "S_D4", "plot_id": "P1", "sampling_timestamp_utc": "2027-05-05T08:00:00Z", "sampling_location": "F-1", "surface_sterilized": True, "dpi": 4, "assay_id": "A2", "technical_replicate_id": "R2", "target_pathogen": "Z_tritici", "ct_value": 28.7, "internal_ctrl_ct": 21.9, "ntc_passed": True, "positive_ctrl_passed": True, "detection_status": "POSITIVE"},
    ]
    r_bio = ingest_biological_assays(store, bio)
    assert r_bio["inserted"] == 4
    agg_neg = evaluate_qpcr_sample(bio[:2])
    assert agg_neg["status"] == "NEGATIVE_SINGLE_SAMPLE" and agg_neg["n_tech_reps"] == 2
    assert classify_biological_state(False, "POSITIVE") == DiseaseProgressionState.MOLECULAR_DETECTION
    assert classify_biological_state(True, "POSITIVE") == DiseaseProgressionState.LATENT_INFECTION

    iv = compute_infection_interval([
        {"sampling_timestamp_utc": "2027-05-01T08:00:00Z", "surface_sterilized": True, "replicates": bio[:2]},
        {"sampling_timestamp_utc": "2027-05-05T08:00:00Z", "surface_sterilized": True, "replicates": bio[2:]},
    ], plot_id="P1")
    assert iv.t_last_neg_utc == "2027-05-01T08:00:00Z" and iv.t_first_pos_utc == "2027-05-05T08:00:00Z"
    assert iv.state == DiseaseProgressionState.CONFIRMED_INFECTION


def test_interrupted_recovery_dashboard_export_and_cli_e2e(tmp_path: Path):
    store_dir = tmp_path / "cli_store"
    store = FieldDataStore(store_dir)
    store.start_ingestion("CRASHED_BATCH", "iot", "dummy")
    assert store.recover_interrupted_ingestions() == 1

    # End-to-end CLI workflow on explicitly labelled synthetic test fixture
    _seed_base_entities(store, n_plots=4)
    for i in range(1, 5):
        img = tmp_path / f"imgs/P{i}.jpg"
        _make_img(img, color=(40 + i * 20, 120, 40))
        ingest_rgb_records(store, [{
            "image_id": f"IMG_P{i}", "camera_id": "CAM1", "plot_id": f"P{i}", "plant_id": f"P{i}_PL1", "leaf_id": f"P{i}_L1",
            "capture_timestamp_utc": "2027-05-10T10:00:00Z", "local_timezone": "Europe/Zurich", "file_path": str(img),
        }])
        ingest_iot_measurements(store, [{
            "sensor_id": "SEN1", "deployment_id": f"DEP_P{i}", "plot_id": f"P{i}",
            "timestamp_utc": "2027-05-10T08:00:00Z", "variable_name": "soil_vwc",
            "raw_value": 0.25, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "provenance": "fixture",
        }])

    wx_csv = tmp_path / "wx_fixture.csv"
    wx_csv.write_text("timestamp,air_temp\n2027-05-10T08:00:00Z,14.5\n", encoding="utf-8")
    ingest_weather_csv(store, wx_csv, "WX1", variable_units={"air_temp": "degC"})

    dash = generate_quality_dashboard(store, "2027", tmp_path / "dash")
    assert Path(dash["html"]).exists() and Path(dash["csv"]).exists() and Path(dash["json"]).exists()

    exp = export_three_modality_dataset(store, "2027", tmp_path / "export", lookback_hours=4, freq_minutes=60)
    assert exp["n_samples"] == 4 and exp["n_plots"] == 4
    df_s = pd.read_csv(tmp_path / "export/samples.csv")
    tr_p = set(df_s.loc[df_s["split"] == "train", "plot_id"])
    te_p = set(df_s.loc[df_s["split"] == "test", "plot_id"])
    assert len(tr_p & te_p) == 0

    # CLI manifest command
    cp = subprocess.run(
        [sys.executable, "-m", "src.field_data.cli", "--store-dir", str(store_dir), "manifest", "--season", "2027", "--out", str(tmp_path / "man.json")],
        capture_output=True, text=True, check=True,
    )
    man = json.loads(cp.stdout)
    assert man["table_counts"]["image"] == 4 and man["table_counts"]["plot"] == 4


def test_monte_carlo_power_simulation_smoke(tmp_path: Path):
    df = simulate_power_suite(out_csv=tmp_path / "pow.csv", n_sim=30, seed=42)
    assert len(df) > 10 and (tmp_path / "pow.csv").exists()
