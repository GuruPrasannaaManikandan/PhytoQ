"""Phase 13 remediation & cross-system integration regression tests.

Covers P12-D1 through P12-D7 fixes, clean-environment 17-subcommand CLI workflow,
cross-component interactions, and corrected statistical power cross-check.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from src.field_data.biology.ground_truth import DiseaseProgressionState, compute_infection_interval
from src.field_data.calibration.calibrator import apply_calibration, register_calibration
from src.field_data.dashboard.report import generate_quality_dashboard
from src.field_data.export.three_modality_exporter import export_three_modality_dataset
from src.field_data.ingestion.biology import ingest_biological_assays
from src.field_data.ingestion.iot import ingest_iot_measurements
from src.field_data.ingestion.rgb import ingest_rgb_records
from src.field_data.ingestion.weather import ingest_weather_csv
from src.field_data.quality.qc import run_sensor_qc
from src.field_data.statistics.power_revalidation import analytical_rcbd_power, simulate_power_suite
from src.field_data.storage.store import FieldDataStore


def _seed(store: FieldDataStore, n_plots: int = 4) -> None:
    store.register_entity("research_project", {"project_id": "PRJ", "title": "P13", "created_at_utc": "2027-01-01T00:00:00Z", "schema_version": "1.0.0"}, ignore_dup=True)
    store.register_entity("season", {"season_id": "2027", "project_id": "PRJ", "year": 2027, "start_date_utc": "2027-01-01T00:00:00Z"}, ignore_dup=True)
    store.register_entity("field", {"field_id": "F1", "season_id": "2027", "site_name": "Site", "timezone_iana": "Europe/Zurich"}, ignore_dup=True)
    store.register_entity("block", {"block_id": "B1", "field_id": "F1", "block_number": 1}, ignore_dup=True)
    store.register_entity("cultivar", {"cultivar_id": "C1", "cultivar_name": "CH_CLARO"}, ignore_dup=True)
    store.register_entity("treatment", {"treatment_id": "T1", "treatment_code": "T1"}, ignore_dup=True)
    store.register_entity("camera", {"camera_id": "CAM1", "model": "Cam"}, ignore_dup=True)
    store.register_entity("weather_station", {"station_id": "WX1", "field_id": "F1", "station_name": "WX", "timezone_iana": "Europe/Zurich"}, ignore_dup=True)
    store.register_entity("sensor", {"sensor_id": "SEN1", "manufacturer": "Gen", "model": "M", "interface_type": "SDI-12", "measured_variables_json": "[]"}, ignore_dup=True)
    for i in range(1, n_plots + 1):
        pid = f"P{i}"
        store.register_entity("plot", {"plot_id": pid, "block_id": "B1", "cultivar_id": "C1", "treatment_id": "T1", "plot_number": i}, ignore_dup=True)
        store.register_entity("plant", {"plant_id": f"{pid}_PL1", "plot_id": pid, "plant_number": 1}, ignore_dup=True)
        store.register_entity("leaf", {"leaf_id": f"{pid}_L1", "plant_id": f"{pid}_PL1", "leaf_position": "F", "tagged_at_utc": "2027-04-01T00:00:00Z"}, ignore_dup=True)
        store.register_entity("sensor_deployment", {"deployment_id": f"DEP_{pid}", "sensor_id": "SEN1", "plot_id": pid, "deployed_at_utc": "2027-03-01T00:00:00Z"}, ignore_dup=True)


# --- Stage 2 & 3: Non-finite & Partial-Batch Weather/IoT ---

def test_weather_rejects_neg_inf_overflow_and_bad_strings_preserving_valid_rows(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed(store, n_plots=1)
    wx = tmp_path / "wx_mixed.csv"
    wx.write_text(
        "timestamp,air_temp\n"
        "2027-05-10T08:00:00Z,14.5\n"
        "2027-05-10T09:00:00Z,-inf\n"
        "2027-05-10T10:00:00Z,1e500\n"
        "2027-05-10T11:00:00Z,not_a_num\n"
        "2027-05-10T12:00:00Z,\n",
        encoding="utf-8",
    )
    res = ingest_weather_csv(store, wx, "WX1", variable_units={"air_temp": "degC"})
    assert res["inserted"] == 2  # 14.5 (OBSERVED) + empty (MISSING)
    assert res["rejected"] == 3  # -inf, 1e500, not_a_num

    # Re-import is idempotent
    res2 = ingest_weather_csv(store, wx, "WX1", variable_units={"air_temp": "degC"})
    assert res2["inserted"] == 0 and res2["skipped_dup"] == 2 and res2["rejected"] == 3

    with store.connect() as conn:
        states = {r["timestamp_utc"]: r["observation_state"] for r in conn.execute("SELECT timestamp_utc, observation_state FROM weather_observation").fetchall()}
        ing_status = conn.execute("SELECT status FROM data_ingestion_event WHERE ingestion_id=?", (res["ingestion_id"],)).fetchone()["status"]
    assert states == {"2027-05-10T08:00:00Z": "OBSERVED", "2027-05-10T12:00:00Z": "MISSING"}
    assert ing_status == "COMPLETED"


def test_iot_rejects_inf_neginf_overflow_and_invalid_strings(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed(store, n_plots=1)
    res = ingest_iot_measurements(store, [
        {"sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1", "timestamp_utc": "2027-05-10T08:00:00Z", "variable_name": "soil_vwc", "raw_value": float("inf"), "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "provenance": "t"},
        {"sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1", "timestamp_utc": "2027-05-10T08:15:00Z", "variable_name": "soil_vwc", "raw_value": float("-inf"), "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "provenance": "t"},
        {"sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1", "timestamp_utc": "2027-05-10T08:30:00Z", "variable_name": "soil_vwc", "raw_value": "bad_str", "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "provenance": "t"},
        {"sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1", "timestamp_utc": "2027-05-10T08:45:00Z", "variable_name": "soil_vwc", "raw_value": None, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "provenance": "t"},
    ])
    assert res["rejected"] == 3 and res["inserted"] == 1
    with store.connect() as conn:
        row = conn.execute("SELECT observation_state FROM sensor_measurement").fetchone()
    assert row["observation_state"] == "MISSING"


# --- Stage 4: Calibration Uncertainty & Validation ---

def test_calibration_preserves_none_uncertainty_and_rejects_invalid_ref(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed(store, n_plots=1)
    register_calibration(store, "CAL_NONE", "SEN1", "v1", "soil_vwc", 0.01, 1.02, None, "RefLab", "2027-03-01T00:00:00Z", "2027-03-01T00:00:00Z", "2027-09-01T00:00:00Z")
    out = apply_calibration(store, "SEN1", "soil_vwc", 0.25, "2027-05-01T00:00:00Z")
    assert out["uncertainty"] is None and out["propagated_uncertainty"] is None
    assert out["reference_instrument"] == "RefLab"
    assert out["raw_value"] == pytest.approx(0.25)

    with pytest.raises(ValueError):
        register_calibration(store, "CAL_BAD", "SEN1", "v2", "soil_vwc", 0.0, 1.0, 0.01, "   ", "2027-03-01T00:00:00Z", "2027-03-01T00:00:00Z", "2027-09-01T00:00:00Z")


# --- Stage 7: Storage Safety, Empty CSV, SQL Allowlist & Windows Cleanup ---

def test_empty_weather_csv_marks_batch_failed_and_keeps_db_usable(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed(store, n_plots=1)
    empty = tmp_path / "empty.csv"
    empty.write_text("", encoding="utf-8")
    with pytest.raises(ValueError):
        ingest_weather_csv(store, empty, "WX1", variable_units={"air_temp": "degC"})
    with store.connect() as conn:
        in_prog = conn.execute("SELECT COUNT(*) FROM data_ingestion_event WHERE status='IN_PROGRESS'").fetchone()[0]
        failed = conn.execute("SELECT COUNT(*) FROM data_ingestion_event WHERE status='FAILED'").fetchone()[0]
    assert in_prog == 0 and failed == 1


def test_store_blocks_malicious_sql_identifiers_and_releases_windows_handles(tmp_path: Path):
    store_dir = tmp_path / "clean_rm"
    store = FieldDataStore(store_dir)
    with pytest.raises(ValueError):
        store.register_entity("plot; DROP TABLE plot;--", {"plot_id": "X"})
    with pytest.raises(ValueError):
        store.register_entity("cultivar", {"cultivar_id": "C1", "evil_col": "1"})
    # Deterministic close allows immediate Windows directory rename/delete without WinError 32
    shutil.rmtree(store_dir)
    assert not store_dir.exists()


# --- Stage 5 & 10: Clean-Environment All-17-Subcommands CLI Test ---

def test_cli_all_17_subcommands_from_clean_temp_dir(tmp_path: Path):
    repo_root = Path(".").resolve()
    env = os.environ.copy()
    env["PYTHONPATH"] = str(repo_root)

    def _run(args: list[str], check: bool = True) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-m", "src.field_data.cli", *args],
            cwd=str(tmp_path), env=env, capture_output=True, text=True, check=check,
        )

    assert "PhytoQ Field Data Engineering CLI" in _run(["--help"]).stdout
    store_rel = "field_store"
    _run(["--store-dir", store_rel, "init-season", "--project-id", "PRJ", "--season", "2027", "--year", "2027"])
    _run(["--store-dir", store_rel, "register-field", "--season", "2027", "--field-id", "F1", "--site-name", "Clean"])
    _run(["--store-dir", store_rel, "register-camera", "--camera-id", "CAM1", "--model", "EOS"])
    _run(["--store-dir", store_rel, "register-weather-station", "--station-id", "WX1", "--field-id", "F1", "--station-name", "WS1"])
    _run(["--store-dir", store_rel, "register-sensor", "--sensor-id", "SEN1"])
    for i in range(1, 5):
        _run(["--store-dir", store_rel, "register-plot", "--field-id", "F1", "--block-id", "B1", "--block-num", "1", "--plot-id", f"P{i}", "--plot-num", str(i)])
        _run(["--store-dir", store_rel, "register-leaf", "--plot-id", f"P{i}", "--plant-id", f"PL{i}", "--leaf-id", f"L{i}"])
        _run(["--store-dir", store_rel, "register-deployment", "--deployment-id", f"DEP{i}", "--sensor-id", "SEN1", "--plot-id", f"P{i}"])

    rgb_recs = []
    for i in range(1, 5):
        p = tmp_path / f"leaf{i}.jpg"
        Image.new("RGB", (24, 24), color=(20 * i, 120, 40)).save(p)
        rgb_recs.append({"image_id": f"I{i}", "camera_id": "CAM1", "plot_id": f"P{i}", "plant_id": f"PL{i}", "leaf_id": f"L{i}", "capture_timestamp_utc": "2027-05-10T10:00:00Z", "local_timezone": "Europe/Zurich", "file_path": f"leaf{i}.jpg"})
    (tmp_path / "rgb.json").write_text(json.dumps(rgb_recs), encoding="utf-8")
    (tmp_path / "wx.csv").write_text("timestamp,air_temp\n2027-05-10T08:00:00Z,14.5\n", encoding="utf-8")
    (tmp_path / "iot.json").write_text(json.dumps([{"sensor_id": "SEN1", "deployment_id": "DEP1", "plot_id": "P1", "timestamp_utc": "2027-05-10T08:00:00Z", "variable_name": "soil_vwc", "raw_value": 0.24, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "provenance": "cli"}]), encoding="utf-8")
    (tmp_path / "bio.json").write_text(json.dumps([{"sample_id": "S1", "plot_id": "P1", "sampling_timestamp_utc": "2027-05-01T08:00:00Z", "sampling_location": "F", "assay_id": "A1", "technical_replicate_id": "R1", "target_pathogen": "Zt", "detection_status": "NEGATIVE", "ntc_passed": True, "positive_ctrl_passed": True, "internal_ctrl_ct": 22.0}]), encoding="utf-8")

    assert json.loads(_run(["--store-dir", store_rel, "import-rgb", "--input", "rgb.json", "--base-dir", "."]).stdout)["inserted"] == 4
    assert json.loads(_run(["--store-dir", store_rel, "import-weather", "--input", "wx.csv", "--station-id", "WX1"]).stdout)["inserted"] == 1
    # Incompatible explicit unit rejected cleanly
    assert json.loads(_run(["--store-dir", store_rel, "import-weather", "--input", "wx.csv", "--station-id", "WX1", "--variable-units", "air_temp=kelvin"]).stdout)["rejected"] == 1
    assert json.loads(_run(["--store-dir", store_rel, "import-iot", "--input", "iot.json"]).stdout)["inserted"] == 1
    assert json.loads(_run(["--store-dir", store_rel, "import-biology", "--input", "bio.json"]).stdout)["inserted"] == 1
    assert json.loads(_run(["--store-dir", store_rel, "validate"]).stdout)["foreign_key_violations"] == 0
    _run(["--store-dir", store_rel, "qc", "--season", "2027"])
    _run(["--store-dir", store_rel, "report", "--season", "2027", "--out-dir", "dash"])
    exp = json.loads(_run(["--store-dir", store_rel, "export", "--season", "2027", "--out-dir", "exp"]).stdout)
    man = json.loads(_run(["--store-dir", store_rel, "manifest", "--season", "2027", "--out", "man.json"]).stdout)
    assert exp["n_samples"] == 4 and man["table_counts"]["weather_observation"] == 1


# --- Stage 8: Cross-System Pipeline Interaction & Stage 6 Statistical Cross-Check ---

def test_cross_system_calibration_qc_biology_and_export(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed(store, n_plots=4)
    register_calibration(store, "CAL1", "SEN1", "v1", "soil_vwc", 0.01, 1.0, 0.01, "Ref", "2027-03-01T00:00:00Z", "2027-03-01T00:00:00Z", "2027-09-01T00:00:00Z")
    cal = apply_calibration(store, "SEN1", "soil_vwc", 0.24, "2027-05-10T08:00:00Z")

    for i in range(1, 5):
        img = tmp_path / f"img_{i}.jpg"
        Image.new("RGB", (24, 24), color=(15 * i, 110, 40)).save(img)
        ingest_rgb_records(store, [{"image_id": f"IM_{i}", "camera_id": "CAM1", "plot_id": f"P{i}", "plant_id": f"P{i}_PL1", "leaf_id": f"P{i}_L1", "capture_timestamp_utc": "2027-05-10T10:00:00Z", "local_timezone": "Europe/Zurich", "file_path": str(img)}])
        ingest_iot_measurements(store, [
            {"sensor_id": "SEN1", "deployment_id": f"DEP_P{i}", "plot_id": f"P{i}", "timestamp_utc": "2027-05-10T08:00:00Z", "variable_name": "soil_vwc", "raw_value": cal["raw_value"], "calibrated_value": cal["calibrated_value"], "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "calibration_version": cal["calibration_version"], "provenance": cal["provenance"]},
            {"sensor_id": "SEN1", "deployment_id": f"DEP_P{i}", "plot_id": f"P{i}", "timestamp_utc": "2027-05-10T09:00:00Z", "variable_name": "soil_vwc", "raw_value": 5.0, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "provenance": "out_of_range"},
        ])

    wx = tmp_path / "wx.csv"
    wx.write_text("timestamp,air_temp\n2027-05-10 10:00:00,15.0\n2027-05-10 10:00:00,inf\n", encoding="utf-8")
    ingest_weather_csv(store, wx, "WX1", source_timezone="Europe/Zurich", variable_units={"air_temp": "degC"})
    qc = run_sensor_qc(store, now_utc=pd.Timestamp("2027-05-10T10:00:00Z").to_pydatetime())
    assert qc["out_of_range"] == 4

    dash = generate_quality_dashboard(store, "2027", tmp_path / "dash")
    assert Path(dash["html"]).exists()

    exp = export_three_modality_dataset(store, "2027", tmp_path / "exp", lookback_hours=4, freq_minutes=60)
    z = np.load(tmp_path / "exp/sequences_raw.npz")
    # Out-of-range IoT (5.0) was QC-flagged and excluded from exported tensor (must be NaN or <= 1.0)
    assert np.nanmax(z["iot_raw"]) <= 1.0

    # Biology interval construction
    ingest_biological_assays(store, [
        {"sample_id": "S1", "plot_id": "P1", "sampling_timestamp_utc": "2027-05-01T08:00:00Z", "sampling_location": "F", "assay_id": "A1", "technical_replicate_id": "R1", "target_pathogen": "Zt", "detection_status": "NEGATIVE", "ntc_passed": True, "positive_ctrl_passed": True, "internal_ctrl_ct": 22.0},
        {"sample_id": "S2", "plot_id": "P1", "sampling_timestamp_utc": "2027-05-05T08:00:00Z", "sampling_location": "F", "assay_id": "A1", "technical_replicate_id": "R1", "target_pathogen": "Zt", "detection_status": "POSITIVE", "ct_value": 28.0, "ntc_passed": True, "positive_ctrl_passed": True, "internal_ctrl_ct": 22.0, "surface_sterilized": True},
    ])
    iv = compute_infection_interval([
        {"sampling_timestamp_utc": "2027-05-01T08:00:00Z", "surface_sterilized": True, "replicates": [{"detection_status": "NEGATIVE", "ntc_passed": 1, "positive_ctrl_passed": 1, "internal_ctrl_ct": 22.0}]},
        {"sampling_timestamp_utc": "2027-05-05T08:00:00Z", "surface_sterilized": True, "replicates": [{"detection_status": "POSITIVE", "ct_value": 28.0, "ntc_passed": 1, "positive_ctrl_passed": 1, "internal_ctrl_ct": 22.0}]},
    ], "P1")
    assert iv.state == DiseaseProgressionState.CONFIRMED_INFECTION


def test_corrected_power_simulation_matches_analytical_cross_check():
    df = simulate_power_suite(out_csv=None, n_sim=150, seed=7)
    sub = df[(df["outcome_type"] == "BlockAdjusted_RCBD_PlotMean") & (df["blocks"] == 4) & (df["seasons"] == 2) & (df["missing_plot_rate"] == 0.0) & (df["effect_trt_sd"] == 0.40) & (df["effect_interaction_sd"] == 0.50)]
    row = sub.iloc[0]
    ana = analytical_rcbd_power(4, 2, 0.50, 0.50, contrast_var_factor=4.0, alpha=0.05, missing_rate=0.0)
    assert abs(float(row["power_interaction_2x2"]) - ana) < 0.12
    assert float(row["power_interaction_2x2"]) < 0.75  # Never overstates 0.84 as Phase 11 did
