"""Phase 12 independent adversarial audit & defect-reproduction tests.

All synthetic fixtures are strictly isolated in pytest `tmp_path`.
Known defects discovered during Phase 12 are marked `xfail(strict=True)` so
each test executes the exact failure reproduction without altering Phase 11 code.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from src.field_data.calibration.calibrator import apply_calibration, register_calibration
from src.field_data.export.three_modality_exporter import export_three_modality_dataset
from src.field_data.ingestion.iot import ingest_iot_measurements
from src.field_data.ingestion.rgb import ingest_rgb_records
from src.field_data.ingestion.weather import ingest_weather_csv
from src.field_data.storage.store import FieldDataStore, sha256_file
from src.field_data.temporal.sync import align_time_series, to_utc_iso


def _seed_store(store: FieldDataStore, n_plots: int = 4) -> None:
    store.register_entity("research_project", {"project_id": "PRJ", "title": "Audit", "created_at_utc": "2027-01-01T00:00:00Z", "schema_version": "1.0.0"}, ignore_dup=True)
    store.register_entity("season", {"season_id": "2027", "project_id": "PRJ", "year": 2027, "start_date_utc": "2027-01-01T00:00:00Z"}, ignore_dup=True)
    store.register_entity("field", {"field_id": "F1", "season_id": "2027", "site_name": "AuditSite", "timezone_iana": "Europe/Zurich"}, ignore_dup=True)
    store.register_entity("block", {"block_id": "B1", "field_id": "F1", "block_number": 1}, ignore_dup=True)
    store.register_entity("cultivar", {"cultivar_id": "C1", "cultivar_name": "CH_CLARO"}, ignore_dup=True)
    store.register_entity("treatment", {"treatment_id": "T1", "treatment_code": "T1"}, ignore_dup=True)
    store.register_entity("camera", {"camera_id": "CAM1", "model": "AuditCam"}, ignore_dup=True)
    store.register_entity("weather_station", {"station_id": "WX1", "field_id": "F1", "station_name": "AuditWX", "timezone_iana": "Europe/Zurich"}, ignore_dup=True)
    store.register_entity("sensor", {"sensor_id": "SEN1", "manufacturer": "Gen", "model": "M", "interface_type": "SDI-12", "measured_variables_json": "[]"}, ignore_dup=True)
    for i in range(1, n_plots + 1):
        pid = f"P{i}"
        store.register_entity("plot", {"plot_id": pid, "block_id": "B1", "cultivar_id": "C1", "treatment_id": "T1", "plot_number": i}, ignore_dup=True)
        store.register_entity("plant", {"plant_id": f"{pid}_PL1", "plot_id": pid, "plant_number": 1}, ignore_dup=True)
        store.register_entity("leaf", {"leaf_id": f"{pid}_L1", "plant_id": f"{pid}_PL1", "leaf_position": "F", "tagged_at_utc": "2027-04-01T00:00:00Z"}, ignore_dup=True)
        store.register_entity("sensor_deployment", {"deployment_id": f"DEP_{pid}", "sensor_id": "SEN1", "plot_id": pid, "deployed_at_utc": "2027-03-01T00:00:00Z"}, ignore_dup=True)


# --- Verified Security / Integrity Properties ---

def test_concurrent_iot_writes_succeed_without_lock_errors(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_store(store, n_plots=2)
    errors = []

    def worker(idx: int) -> None:
        try:
            s = FieldDataStore(tmp_path / "store")
            ingest_iot_measurements(s, [{
                "sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1",
                "timestamp_utc": f"2027-05-11T{idx:02d}:00:00Z", "variable_name": "soil_vwc",
                "raw_value": 0.25, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "provenance": "conc",
            }])
        except Exception as exc:
            errors.append(repr(exc))

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []


def test_rgb_rejects_unsupported_bmp_and_zero_byte_preserving_source(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_store(store, n_plots=1)
    bmp = tmp_path / "leaf.bmp"
    Image.new("RGB", (16, 16), color=(10, 80, 20)).save(bmp, format="BMP")
    zero = tmp_path / "empty.jpg"
    zero.write_bytes(b"")
    bmp_sha = sha256_file(bmp)

    res = ingest_rgb_records(store, [
        {"image_id": "I_BMP", "camera_id": "CAM1", "plot_id": "P1", "plant_id": "P1_PL1", "leaf_id": "P1_L1", "capture_timestamp_utc": "2027-05-10T10:00:00Z", "local_timezone": "Europe/Zurich", "file_path": str(bmp)},
        {"image_id": "I_ZERO", "camera_id": "CAM1", "plot_id": "P1", "plant_id": "P1_PL1", "leaf_id": "P1_L1", "capture_timestamp_utc": "2027-05-10T10:05:00Z", "local_timezone": "Europe/Zurich", "file_path": str(zero)},
    ])
    assert res["inserted"] == 0 and res["rejected"] == 2
    assert sha256_file(bmp) == bmp_sha


def test_exporter_blocks_future_observations_and_preserves_train_only_scaler(tmp_path: Path):
    def _build(sub: Path, future_val: float | None) -> Path:
        st = FieldDataStore(sub / "store")
        _seed_store(st, n_plots=6)
        for i in range(1, 7):
            pid = f"P{i}"
            img = sub / f"imgs/{pid}.jpg"
            img.parent.mkdir(parents=True, exist_ok=True)
            Image.new("RGB", (24, 24), color=(10 * i, 120, 40)).save(img)
            ingest_rgb_records(st, [{"image_id": f"IMG_{pid}", "camera_id": "CAM1", "plot_id": pid, "plant_id": f"{pid}_PL1", "leaf_id": f"{pid}_L1", "capture_timestamp_utc": "2027-05-10T10:00:00Z", "local_timezone": "Europe/Zurich", "file_path": str(img)}])
            recs = [{"sensor_id": "SEN1", "deployment_id": f"DEP_{pid}", "plot_id": pid, "timestamp_utc": "2027-05-10T09:00:00Z", "variable_name": "soil_vwc", "raw_value": 0.2 + 0.01 * i, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "provenance": "t"}]
            if future_val is not None:
                recs.append({"sensor_id": "SEN1", "deployment_id": f"DEP_{pid}", "plot_id": pid, "timestamp_utc": "2027-05-10T10:00:00Z", "variable_name": "soil_vwc", "raw_value": future_val, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "provenance": "t0"})
                recs.append({"sensor_id": "SEN1", "deployment_id": f"DEP_{pid}", "plot_id": pid, "timestamp_utc": "2027-05-10T11:00:00Z", "variable_name": "soil_vwc", "raw_value": future_val, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "provenance": "fut"})
            ingest_iot_measurements(st, recs)
        wx = sub / "wx.csv"
        wx_txt = "timestamp,air_temp\n2027-05-10T09:00:00Z,15.0\n"
        if future_val is not None:
            wx_txt += "2027-05-10T10:00:00Z,99.0\n2027-05-10T11:00:00Z,99.0\n"
        wx.write_text(wx_txt, encoding="utf-8")
        ingest_weather_csv(st, wx, "WX1", variable_units={"air_temp": "degC"})
        out = sub / "exp"
        export_three_modality_dataset(st, "2027", out, lookback_hours=4, freq_minutes=60, seed=42)
        return out

    o1 = _build(tmp_path / "clean", None)
    o2 = _build(tmp_path / "perturbed", 999.0)
    z1, z2 = np.load(o1 / "sequences_raw.npz"), np.load(o2 / "sequences_raw.npz")
    assert np.nanmax(np.abs(z1["iot_raw"] - z2["iot_raw"])) == 0.0
    assert np.nanmax(np.abs(z1["weather_raw"] - z2["weather_raw"])) == 0.0
    assert (o1 / "scalers.json").read_text() == (o2 / "scalers.json").read_text()


# --- Remediated Phase 12 Defects Converted to Passing Regression Tests ---

def test_remediated_weather_partial_invalid_batch_preserves_valid_rows(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_store(store, n_plots=1)
    wx = tmp_path / "partial_bad.csv"
    wx.write_text("timestamp,air_temp\n2027-05-10T08:00:00Z,12.5\nBAD_TS,13.0\n", encoding="utf-8")
    res = ingest_weather_csv(store, wx, "WX1", variable_units={"air_temp": "degC"})
    assert res["inserted"] == 1 and res["rejected"] == 1


def test_remediated_weather_rejects_inf_without_marking_observed(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_store(store, n_plots=1)
    wx = tmp_path / "inf.csv"
    wx.write_text("timestamp,air_temp\n2027-05-10T08:00:00Z,inf\n", encoding="utf-8")
    res = ingest_weather_csv(store, wx, "WX1", variable_units={"air_temp": "degC"})
    assert res["rejected"] == 1 and res["inserted"] == 0


def test_remediated_iot_nan_rejected_not_marked_observed(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_store(store, n_plots=1)
    res = ingest_iot_measurements(store, [{
        "sensor_id": "SEN1", "deployment_id": "DEP_P1", "plot_id": "P1",
        "timestamp_utc": "2027-05-10T08:00:00Z", "variable_name": "soil_vwc",
        "raw_value": float("nan"), "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "provenance": "adv",
    }])
    assert res["rejected"] == 1 and res["inserted"] == 0
    with store.connect() as conn:
        cnt = conn.execute("SELECT COUNT(*) FROM sensor_measurement WHERE observation_state='OBSERVED'").fetchone()[0]
    assert cnt == 0


def test_remediated_calibration_returns_uncertainty_and_reference(tmp_path: Path):
    store = FieldDataStore(tmp_path / "store")
    _seed_store(store, n_plots=1)
    register_calibration(store, "CAL1", "SEN1", "v1", "soil_vwc", 0.0, 1.0, 0.015, "RefMeter", "2027-03-01T00:00:00Z", "2027-03-01T00:00:00Z", "2027-09-01T00:00:00Z")
    out = apply_calibration(store, "SEN1", "soil_vwc", 0.25, "2027-05-01T00:00:00Z")
    assert out["calibration_id"] == "CAL1"
    assert out["uncertainty"] == pytest.approx(0.015)
    assert out["reference_instrument"] == "RefMeter"
    assert out["calibration_valid"] is True


def test_remediated_cli_import_weather_accepts_canonical_variables(tmp_path: Path):
    store_dir = tmp_path / "store"
    st = FieldDataStore(store_dir)
    _seed_store(st, n_plots=1)
    wx = tmp_path / "wx.csv"
    wx.write_text("timestamp,air_temp\n2027-05-10T08:00:00Z,14.5\n", encoding="utf-8")
    cp = subprocess.run(
        [sys.executable, "-m", "src.field_data.cli", "--store-dir", str(store_dir), "import-weather", "--input", str(wx), "--station-id", "WX1"],
        capture_output=True, text=True, check=True,
    )
    out = json.loads(cp.stdout)
    assert out["inserted"] == 1 and out["rejected"] == 0
