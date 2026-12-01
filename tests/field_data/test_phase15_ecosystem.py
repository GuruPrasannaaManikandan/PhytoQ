"""Phase 14.5 + Phase 15 complete field execution ecosystem & failure-recovery tests.

All synthetic fixtures are strictly isolated in pytest `tmp_path` and never
enter real research datasets.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from src.field_data.export.three_modality_exporter import export_three_modality_dataset
from src.field_data.features.pipeline import build_feature_table_from_export
from src.field_data.governance import (
    record_approval,
    record_deviation,
    record_plot_replacement,
    register_experiment_design,
)
from src.field_data.ingestion.biology import ingest_biological_assays
from src.field_data.ingestion.iot import ingest_iot_measurements
from src.field_data.ingestion.weather import ingest_weather_csv
from src.field_data.layout.randomizer import (
    generate_rcbd_layout,
    map_seasons_table,
    register_layout_in_store,
    render_pdf_field_map,
    render_svg_field_map,
    verify_randomization,
)
from src.field_data.operations.biology_ops import generate_lab_qc_report, register_sample_workflow
from src.field_data.operations.daily_ops import generate_daily_operations_pack
from src.field_data.operations.iot_ops import get_sensor_health_summary, record_sensor_maintenance, register_sensor_firmware
from src.field_data.operations.rgb_ops import CameraProfile, assess_image_quality, ingest_daily_rgb_batch
from src.field_data.operations.weather_ops import assert_compatible_weather_sources, get_weather_completeness_and_outages
from src.field_data.quality.acceptance import evaluate_dataset_acceptance
from src.field_data.quality.cross_modal_qc import resolve_qc_issue, run_cross_modal_qc
from src.field_data.statistics.analysis_framework import aggregate_to_experimental_unit, run_confirmatory_factorial_anova
from src.field_data.storage.store import FieldDataStore, sha256_file


def test_governance_protocol_lock_deviation_approval_and_replacement(tmp_path: Path):
    store = FieldDataStore(tmp_path / "gov_store")
    res = register_experiment_design(store, "EXP_2027", "PRJ1", lock=True)
    assert res["statistical_status"] == "PROVISIONAL_PENDING_APPROVAL"
    with pytest.raises(ValueError):
        register_experiment_design(store, "EXP_2027", "PRJ1", protocol_version="2.0.0", lock=True)
    dev_id = record_deviation(store, "EXP_2027", "2027", "plot", "S2027_B1_P01", "PI", "Hail damage", "Excluded from RGB")
    app_id = record_approval(store, "EXP_2027", "Pathology", "Plant Pathologist", "Dr. X", "NOT_APPROVED", "Pending review")
    rep_id = record_plot_replacement(store, "EXP_2027", "2027", "S2027_B1_P01", "S2027_B1_P19", "PI", "Formal replacement")
    assert dev_id.startswith("DEV_") and app_id.startswith("APP_") and rep_id.startswith("REP_")


def test_layout_svg_pdf_and_season_mapping(tmp_path: Path):
    df1, _ = generate_rcbd_layout("2027", n_blocks=5, seed=2027)
    df2, _ = generate_rcbd_layout("2028", n_blocks=5, seed=2028)
    verify_randomization(df1, n_blocks=5)
    verify_randomization(df2, n_blocks=5)
    svg = render_svg_field_map(df1, tmp_path / "map1.svg")
    pdf = render_pdf_field_map(df1, tmp_path / "map1.pdf")
    assert svg.exists() and "<svg" in svg.read_text(encoding="utf-8")
    assert pdf.exists() and pdf.stat().st_size > 1000
    mapped = map_seasons_table(df1, df2)
    assert len(mapped) == 90


def test_rgb_quality_preserves_failing_image_and_corrects_clock(tmp_path: Path):
    store = FieldDataStore(tmp_path / "rgb_store")
    df1, _ = generate_rcbd_layout("2027", n_blocks=5, seed=2027)
    register_layout_in_store(store, df1, leaves_per_plot=1)
    store.register_entity("camera", {"camera_id": "CAM1", "model": "R10"})
    pid = df1.iloc[0]["plot_id"]

    # Flat/blurry overexposed image (should be flagged BLUR + EXPOSURE_CLIPPING, yet preserved!)
    bad_img = tmp_path / "flat_bright.png"
    Image.new("RGB", (32, 32), color=(255, 255, 255)).save(bad_img)
    sha_before = sha256_file(bad_img)
    prof = CameraProfile("CAM1", "R10", min_sharpness=5.0, clock_drift_seconds=60.0, require_colorchecker=True)
    res = ingest_daily_rgb_batch(store, [{
        "image_id": "IMG_FLAT", "camera_id": "CAM1", "plot_id": pid,
        "plant_id": f"{pid}_PL1", "leaf_id": f"{pid}_L1",
        "capture_timestamp_utc": "2027-05-10T10:01:00Z", "local_timezone": "Europe/Zurich", "file_path": str(bad_img),
    }], prof)
    assert res["inserted"] == 1 and res["quality_flagged"] == 1
    assert sha256_file(bad_img) == sha_before
    with store.connect() as conn:
        row = conn.execute("SELECT capture_timestamp_utc, qc_status FROM image WHERE image_id='IMG_FLAT'").fetchone()
    assert row["capture_timestamp_utc"] == "2027-05-10T10:00:00Z"
    assert "BLUR_OR_FLAT_IMAGE" in row["qc_status"] and "MISSING_COLORCHECKER" in row["qc_status"]


def test_weather_incompatible_stations_blocked_and_outage_detected(tmp_path: Path):
    store = FieldDataStore(tmp_path / "wx_store")
    store.register_entity("research_project", {"project_id": "P", "title": "T", "created_at_utc": "2027-01-01T00:00:00Z", "schema_version": "1.0.0"})
    store.register_entity("season", {"season_id": "2027", "project_id": "P", "year": 2027, "start_date_utc": "2027-01-01T00:00:00Z"})
    store.register_entity("field", {"field_id": "F1", "season_id": "2027", "site_name": "S1", "timezone_iana": "Europe/Zurich"})
    store.register_entity("field", {"field_id": "F2", "season_id": "2027", "site_name": "S2", "timezone_iana": "UTC"})
    store.register_entity("weather_station", {"station_id": "WX1", "field_id": "F1", "station_name": "W1", "timezone_iana": "Europe/Zurich"})
    store.register_entity("weather_station", {"station_id": "WX2", "field_id": "F2", "station_name": "W2", "timezone_iana": "UTC"})
    with pytest.raises(ValueError):
        assert_compatible_weather_sources(store, ["WX1", "WX2"])

    wx_csv = tmp_path / "wx_gap.csv"
    wx_csv.write_text("timestamp,air_temp\n2027-05-10T01:00:00Z,10.0\n2027-05-10T08:00:00Z,15.0\n", encoding="utf-8")
    ingest_weather_csv(store, wx_csv, "WX1", variable_units={"air_temp": "degC"})
    rep = get_weather_completeness_and_outages(store, "WX1", max_gap_minutes=120)
    assert rep["outage_gaps"] == 1 and rep["status"] == "OUTAGE_GAPS_DETECTED"


def test_stage14_and_15_two_season_ecosystem_rehearsal_and_failures(tmp_path: Path):
    store = FieldDataStore(tmp_path / "eco_store")
    register_experiment_design(store, "EXP_PHYTOQ", "PRJ", lock=True)
    store.register_entity("camera", {"camera_id": "CAM1", "model": "R10"})
    store.register_entity("sensor", {"sensor_id": "SEN_MULTI", "manufacturer": "Gen", "model": "Multi", "interface_type": "LoRaWAN", "measured_variables_json": "[]"})
    register_sensor_firmware(store, "SEN_MULTI", "fw_2.1", {"interval_s": 900}, "iot_eng")

    # Failure injection: interrupted batch prior to run
    store.start_ingestion("CRASH_ING_1", "iot", "lost.json")
    assert store.recover_interrupted_ingestions() == 1

    for season_id, year, seed in (("2027", 2027, 2027), ("2028", 2028, 2028)):
        df_l, _ = generate_rcbd_layout(season_id, n_blocks=5, seed=seed)
        register_layout_in_store(store, df_l, project_id="PRJ", field_id=f"F_{season_id}", year=year, leaves_per_plot=1)
        store.register_entity("weather_station", {"station_id": f"WX_{season_id}", "field_id": f"F_{season_id}", "station_name": "ATMOS", "timezone_iana": "Europe/Zurich"})

        # Weather with missing cell + inf
        wx_csv = tmp_path / f"wx_{season_id}.csv"
        wx_csv.write_text(f"timestamp,air_temp,precip\n{year}-05-10T08:00:00Z,14.0,0.2\n{year}-05-10T09:00:00Z,14.5,\n{year}-05-10T10:00:00Z,inf,0.0\n", encoding="utf-8")
        ingest_weather_csv(store, wx_csv, f"WX_{season_id}", variable_units={"air_temp": "degC", "precip": "mm"})

        rgb_recs, iot_recs, bio_recs = [], [], []
        for idx, (_, r) in enumerate(df_l.iterrows()):
            pid = r["plot_id"]
            dep = f"DEP_{pid}"
            store.register_entity("sensor_deployment", {"deployment_id": dep, "sensor_id": "SEN_MULTI", "plot_id": pid, "deployed_at_utc": f"{year}-03-01T00:00:00Z"})
            img_p = tmp_path / f"imgs/{season_id}/{pid}.png"
            img_p.parent.mkdir(parents=True, exist_ok=True)
            Image.new("RGB", (28, 28), color=(idx * 2, 60 + (year - 2027) * 80, idx)).save(img_p)
            rgb_recs.append({"image_id": f"IM_{pid}", "camera_id": "CAM1", "plot_id": pid, "plant_id": f"{pid}_PL1", "leaf_id": f"{pid}_L1", "capture_timestamp_utc": f"{year}-05-10T10:00:00Z", "local_timezone": "Europe/Zurich", "file_path": str(img_p)})
            if idx % 18 != 0:
                iot_recs.append({"sensor_id": "SEN_MULTI", "deployment_id": dep, "plot_id": pid, "timestamp_utc": f"{year}-05-10T08:00:00Z", "variable_name": "soil_vwc", "raw_value": 0.25, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "rssi_dbm": -85.0, "snr_db": 8.0, "provenance": "eco"})
            if idx < 18:
                bio_recs.append({"sample_id": f"SMP_{pid}", "plot_id": pid, "sampling_timestamp_utc": f"{year}-05-05T08:00:00Z", "sampling_location": "F", "surface_sterilized": True, "assay_id": "A1", "technical_replicate_id": "R1", "target_pathogen": "Zt", "detection_status": "NEGATIVE" if idx > 0 else "FAILED_QC", "ntc_passed": idx > 0, "positive_ctrl_passed": True, "internal_ctrl_ct": 22.0})

        # Inject corrupt RGB & invalid unit IoT
        bad_rgb = tmp_path / f"corrupt_{season_id}.jpg"
        bad_rgb.write_bytes(b"corrupt")
        rgb_recs.append({"image_id": f"IM_BAD_{season_id}", "camera_id": "CAM1", "plot_id": df_l.iloc[0]["plot_id"], "plant_id": f"{df_l.iloc[0]['plot_id']}_PL1", "leaf_id": f"{df_l.iloc[0]['plot_id']}_L1", "capture_timestamp_utc": f"{year}-05-10T10:00:00Z", "local_timezone": "Europe/Zurich", "file_path": str(bad_rgb)})
        iot_recs.append({"sensor_id": "SEN_MULTI", "deployment_id": f"DEP_{df_l.iloc[0]['plot_id']}", "plot_id": df_l.iloc[0]["plot_id"], "timestamp_utc": f"{year}-05-10T08:15:00Z", "variable_name": "soil_vwc", "raw_value": 0.25, "raw_unit": "kelvin", "calibrated_unit": "kelvin", "provenance": "bad_unit"})

        r_rgb = ingest_daily_rgb_batch(store, rgb_recs, CameraProfile("CAM1", "R10"))
        assert r_rgb["inserted"] == 90 and r_rgb["rejected"] == 1
        ingest_iot_measurements(store, iot_recs)
        ingest_biological_assays(store, bio_recs)
        register_sample_workflow(store, f"SMP_{df_l.iloc[1]['plot_id']}", f"BC_{season_id}", "Freezer_A", "RECEIVED")

    record_sensor_maintenance(store, "SEN_MULTI", "BATTERY_SWAP", "iot_eng", notes="Routine check")
    assert len(get_sensor_health_summary(store)) == 180

    # Cross-modal QC + resolution
    issues = run_cross_modal_qc(store, "2027")
    assert len(issues) >= 1
    resolve_qc_issue(store, issues[0]["issue_id"], "ACKNOWLEDGED", "Verified outage", "data_mgr")

    # Daily operations pack + disk alert threshold trigger
    ops = generate_daily_operations_pack(store, "2027", tmp_path / "daily_ops")
    assert ops["integrity_report"]["overview"]["total_plots"] == 90

    # Dataset acceptance (must NOT be ACCEPTED without domain approvals!)
    acc = evaluate_dataset_acceptance(store, "2027", biological_domain_approved=False, statistical_plan_approved=False)
    assert acc["statuses"]["operational_completeness"] == "PASS"
    assert acc["statuses"]["scientific_acceptance"] == "NOT_ACCEPTED"

    # Export 3-modality dataset & extract model-ready features
    exp = export_three_modality_dataset(store, "2027", tmp_path / "exp_2027", lookback_hours=4, freq_minutes=60)
    assert exp["n_samples"] == 90
    feats = build_feature_table_from_export(tmp_path / "exp_2027", out_csv=tmp_path / "feats_2027.csv")
    assert feats["provenance"]["n_samples"] == 90 and (tmp_path / "feats_2027.csv").exists()

    # Pre-registered confirmatory ANOVA at plot experimental-unit level
    df_p = pd.read_csv(tmp_path / "daily_ops/dashboard/plot_level_view.csv")
    df_l1, _ = generate_rcbd_layout("2027", n_blocks=5, seed=2027)
    df_l1["outcome_mean"] = np.random.default_rng(1).normal(5.0, 0.5, size=len(df_l1))
    agg = aggregate_to_experimental_unit(df_l1, "outcome_mean")
    anova = run_confirmatory_factorial_anova(agg)
    assert anova["n_experimental_units"] == 90 and anova["cultivar_x_treatment"]["df1"] == 10

    # Lab QC report
    lab = generate_lab_qc_report(store)
    assert lab["failed_qc_samples"] == 2  # 1 per season


def test_phase15_cli_new_subcommands(tmp_path: Path):
    repo_root = Path(".").resolve()
    env = os.environ.copy()
    env["PYTHONPATH"] = str(repo_root)
    store_rel = "p15_store"
    for cmd in (
        ["--store-dir", store_rel, "init-experiment", "--experiment-id", "EXP1"],
        ["--store-dir", store_rel, "generate-layout", "--season", "2027", "--out-dir", "lay"],
        ["--store-dir", store_rel, "log-deviation", "--experiment-id", "EXP1", "--season", "2027", "--entity-type", "plot", "--entity-id", "S2027_B1_P01", "--authorized-by", "PI", "--reason", "Test"],
        ["--store-dir", store_rel, "record-approval", "--experiment-id", "EXP1", "--gate", "Pathology", "--role", "Pathologist", "--name", "DrY", "--status", "NOT_APPROVED"],
        ["--store-dir", store_rel, "central-dashboard", "--season", "2027", "--out-dir", "cd"],
        ["--store-dir", store_rel, "daily-plan", "--season", "2027", "--out-dir", "dp"],
        ["--store-dir", store_rel, "cross-qc", "--season", "2027"],
        ["--store-dir", store_rel, "dataset-acceptance", "--season", "2027"],
    ):
        subprocess.run([sys.executable, "-m", "src.field_data.cli", *cmd], cwd=str(tmp_path), env=env, check=True, capture_output=True, text=True)
    assert (tmp_path / "lay/map_2027.svg").exists()
    assert (tmp_path / "cd/central_dashboard.html").exists()
    assert (tmp_path / "dp/daily_collection_plan.json").exists()
