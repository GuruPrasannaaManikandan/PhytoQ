"""Phase 14 layout, bench-adapter, and full 2-season x 5-block x 90-plot deployment rehearsal tests.

All synthetic observations are strictly isolated in pytest `tmp_path` and never
touch research datasets.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from src.field_data.biology.ground_truth import DiseaseProgressionState, compute_infection_interval
from src.field_data.calibration.calibrator import apply_calibration, register_calibration
from src.field_data.dashboard.report import generate_quality_dashboard
from src.field_data.deployment.bench import (
    decode_analog_lwd_mv,
    decode_i2c_canopy_frame,
    decode_rs485_ph_register,
    decode_sdi12_soil_frame,
)
from src.field_data.export.three_modality_exporter import export_three_modality_dataset
from src.field_data.ingestion.biology import ingest_biological_assays
from src.field_data.ingestion.iot import ingest_iot_measurements
from src.field_data.ingestion.rgb import ingest_rgb_records
from src.field_data.ingestion.weather import ingest_weather_csv
from src.field_data.layout.randomizer import (
    DEFAULT_CULTIVARS,
    DEFAULT_TREATMENTS,
    FieldGeometry,
    generate_rcbd_layout,
    register_layout_in_store,
    render_printable_field_map,
    verify_randomization,
)
from src.field_data.quality.qc import run_sensor_qc
from src.field_data.storage.store import FieldDataStore


def test_rcbd_5_blocks_90_plots_and_independent_season2():
    df1, m1 = generate_rcbd_layout("2027", n_blocks=5, seed=2027)
    df2, m2 = generate_rcbd_layout("2028", n_blocks=5, seed=2028)
    v1 = verify_randomization(df1, n_blocks=5)
    v2 = verify_randomization(df2, n_blocks=5)
    assert v1["total_plots"] == 90 and v2["total_plots"] == 90
    assert m1["total_plots"] == 90 and m2["total_plots"] == 90
    # Independent Season 2 randomization differs from Season 1
    assert list(df1["cultivar_id"]) != list(df2["cultivar_id"])
    assert set(df1["treatment_id"].unique()) == set(DEFAULT_TREATMENTS.keys())
    assert set(df1["cultivar_id"].unique()) == set(DEFAULT_CULTIVARS)
    assert len(set(df1["plot_id"]) & set(df2["plot_id"])) == 0
    assert "Block 5:" in render_printable_field_map(df1)


def test_excluded_plot_preserved_without_silent_replacement():
    df, meta = generate_rcbd_layout(
        "2027", n_blocks=5, seed=2027,
        geometry=FieldGeometry(plot_width_m=1.5, plot_length_m=6.0, alley_width_m=2.0),
        excluded_plots={"S2027_B2_P07": "Waterlogged depression"},
    )
    v = verify_randomization(df, n_blocks=5)
    assert v["active_plots"] == 89 and v["excluded_plots"] == 1
    assert meta["excluded_count"] == 1
    row = df[df["plot_id"] == "S2027_B2_P07"].iloc[0]
    assert row["status"] == "EXCLUDED" and "Waterlogged" in row["exclusion_reason"]


def test_bench_adapters_decode_all_four_interfaces():
    sdi = decode_sdi12_soil_frame("0+0.28+14.2+1.1", "SEN1", "DEP1", "P1", "2027-05-10T08:00:00Z", seq_no=1)
    assert len(sdi) == 3 and sdi[0]["variable_name"] == "soil_vwc" and sdi[0]["raw_value"] == pytest.approx(0.28)
    ph = decode_rs485_ph_register(645, "SEN_PH", "DEP_B1", "B1", "2027-05-10T08:00:00Z")
    assert ph["variable_name"] == "soil_ph" and ph["raw_value"] == pytest.approx(6.45)
    lwd = decode_analog_lwd_mv(500.0, "SEN_LWD", "DEP1", "P1", "2027-05-10T08:00:00Z")
    assert lwd["calibrated_value"] == pytest.approx(50.0) and lwd["calibrated_unit"] == "pct"
    i2c = decode_i2c_canopy_frame(18.5, 82.0, "SEN_CAN", "DEP1", "P1", "2027-05-10T08:00:00Z")
    assert len(i2c) == 2 and i2c[1]["raw_value"] == pytest.approx(82.0)


def test_full_2_season_5_block_90_plot_deployment_rehearsal(tmp_path: Path):
    store = FieldDataStore(tmp_path / "rehearsal_store")
    store.register_entity("camera", {"camera_id": "CAM_R10", "model": "EOS_R10"}, ignore_dup=True)
    store.register_entity("sensor", {"sensor_id": "NODE_PLOT", "manufacturer": "Multi", "model": "SDI12_RS485", "interface_type": "LoRaWAN", "measured_variables_json": "[]"}, ignore_dup=True)

    # Interrupted batch prior to rehearsal to verify crash recovery
    store.start_ingestion("CRASHED_PRE_REHEARSAL", "iot", "pre.json")
    assert store.recover_interrupted_ingestions() == 1

    season_exports = {}
    for season_id, year, seed in (("2027", 2027, 2027), ("2028", 2028, 2028)):
        df_lay, _ = generate_rcbd_layout(season_id, n_blocks=5, seed=seed)
        verify_randomization(df_lay, n_blocks=5)
        reg = register_layout_in_store(
            store, df_lay, project_id="PHYTOQ_REHEARSAL",
            field_id=f"F_{season_id}", site_name="RehearsalSite",
            tz_iana="Europe/Zurich", year=year, leaves_per_plot=2,
        )
        assert reg["blocks"] == 5 and reg["plots"] == 90 and reg["leaves"] == 180

        store.register_entity("weather_station", {"station_id": f"WX_{season_id}", "field_id": f"F_{season_id}", "station_name": "ATMOS41", "timezone_iana": "Europe/Zurich"}, ignore_dup=True)
        register_calibration(store, f"CAL_{season_id}_v1", "NODE_PLOT", "v1", "soil_vwc", 0.01, 1.0, 0.02, "GravRef", f"{year}-03-01T00:00:00Z", f"{year}-03-01T00:00:00Z", f"{year}-05-09T00:00:00Z")
        register_calibration(store, f"CAL_{season_id}_v2", "NODE_PLOT", "v2", "soil_vwc", 0.00, 1.02, 0.015, "GravRef", f"{year}-05-09T00:00:00Z", f"{year}-05-09T00:00:00Z", f"{year}-09-01T00:00:00Z")

        # Weather ingestion (with a missing value and a non-finite inf value)
        wx_csv = tmp_path / f"wx_{season_id}.csv"
        wx_csv.write_text(
            f"timestamp,air_temp,precip\n"
            f"{year}-05-10 08:00:00,14.2,0.4\n"
            f"{year}-05-10 09:00:00,15.1,\n"
            f"{year}-05-10 10:00:00,inf,0.0\n",
            encoding="utf-8",
        )
        wx_res = ingest_weather_csv(store, wx_csv, f"WX_{season_id}", source_timezone="Europe/Zurich", variable_units={"air_temp": "degC", "precip": "mm"})
        assert wx_res["inserted"] == 5 and wx_res["rejected"] == 1

        rgb_recs = []
        iot_recs = []
        bio_recs = []

        for idx, (_, r) in enumerate(df_lay.iterrows()):
            pid = r["plot_id"]
            dep_id = f"DEP_{pid}"
            store.register_entity("sensor_deployment", {"deployment_id": dep_id, "sensor_id": "NODE_PLOT", "plot_id": pid, "deployed_at_utc": f"{year}-03-15T00:00:00Z"}, ignore_dup=True)

            # Simulate 3 missing images (plots 88..90) out of 90
            if idx < 87:
                img_p = tmp_path / f"imgs/{season_id}/{pid}.png"
                img_p.parent.mkdir(parents=True, exist_ok=True)
                Image.new("RGB", (24, 24), color=(idx * 2, 50 + (year - 2027) * 80, idx)).save(img_p)
                rgb_recs.append({
                    "image_id": f"IMG_{pid}", "camera_id": "CAM_R10", "plot_id": pid,
                    "plant_id": f"{pid}_PL1", "leaf_id": f"{pid}_L1",
                    "capture_timestamp_utc": f"{year}-05-10T10:00:00Z", "local_timezone": "Europe/Zurich", "file_path": str(img_p),
                })

            # Simulate sensor outage on idx % 15 == 0, invalid reading on idx == 5, delayed packet arriving out-of-order, and calibration switch
            if idx % 15 != 0:
                cal = apply_calibration(store, "NODE_PLOT", "soil_vwc", 0.25 + 0.001 * (idx % 10), f"{year}-05-10T08:00:00Z")
                iot_recs.append({
                    "sensor_id": "NODE_PLOT", "deployment_id": dep_id, "plot_id": pid,
                    "timestamp_utc": f"{year}-05-10T08:00:00Z", "variable_name": "soil_vwc",
                    "raw_value": cal["raw_value"], "calibrated_value": cal["calibrated_value"],
                    "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "calibration_version": cal["calibration_version"],
                    "seq_no": 2, "provenance": "rehearsal",
                })
                # Delayed earlier packet (07:00)
                iot_recs.append({
                    "sensor_id": "NODE_PLOT", "deployment_id": dep_id, "plot_id": pid,
                    "timestamp_utc": f"{year}-05-10T07:00:00Z", "variable_name": "soil_vwc",
                    "raw_value": 0.24, "calibrated_value": 0.24, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3",
                    "seq_no": 1, "provenance": "rehearsal_delayed",
                })
            if idx == 5:
                iot_recs.append({
                    "sensor_id": "NODE_PLOT", "deployment_id": dep_id, "plot_id": pid,
                    "timestamp_utc": f"{year}-05-10T09:00:00Z", "variable_name": "soil_vwc",
                    "raw_value": 9.9, "calibrated_value": 9.9, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3",
                    "seq_no": 3, "provenance": "rehearsal_oob",
                })
                iot_recs.append({
                    "sensor_id": "NODE_PLOT", "deployment_id": dep_id, "plot_id": pid,
                    "timestamp_utc": f"{year}-05-10T09:15:00Z", "variable_name": "soil_vwc",
                    "raw_value": float("inf"), "raw_unit": "m3/m3", "calibrated_unit": "m3/m3", "provenance": "rehearsal_inf",
                })
            # Future reading at 12:00 (after t0=10:00) to test causal exclusion
            iot_recs.append({
                "sensor_id": "NODE_PLOT", "deployment_id": dep_id, "plot_id": pid,
                "timestamp_utc": f"{year}-05-10T12:00:00Z", "variable_name": "soil_vwc",
                "raw_value": 0.99, "calibrated_value": 0.99, "raw_unit": "m3/m3", "calibrated_unit": "m3/m3",
                "seq_no": 4, "provenance": "rehearsal_future",
            })

            # qPCR records on first 18 plots (Block 1)
            if idx < 18:
                bio_recs.extend([
                    {"sample_id": f"SMP_{pid}_D0", "plot_id": pid, "sampling_timestamp_utc": f"{year}-05-01T08:00:00Z", "sampling_location": "F", "surface_sterilized": True, "assay_id": "ZT1", "technical_replicate_id": "R1", "target_pathogen": "Zymoseptoria_tritici", "detection_status": "NEGATIVE", "ntc_passed": True, "positive_ctrl_passed": True, "internal_ctrl_ct": 22.0},
                    {"sample_id": f"SMP_{pid}_D7", "plot_id": pid, "sampling_timestamp_utc": f"{year}-05-08T08:00:00Z", "sampling_location": "F", "surface_sterilized": True, "assay_id": "ZT1", "technical_replicate_id": "R1", "target_pathogen": "Zymoseptoria_tritici", "detection_status": "POSITIVE" if r["treatment_id"] == "T2_0FI1" else "NEGATIVE", "ct_value": 28.0 if r["treatment_id"] == "T2_0FI1" else None, "ntc_passed": True, "positive_ctrl_passed": True, "internal_ctrl_ct": 22.1},
                ])

        r_rgb = ingest_rgb_records(store, rgb_recs)
        r_iot = ingest_iot_measurements(store, iot_recs)
        r_bio = ingest_biological_assays(store, bio_recs)
        assert r_rgb["inserted"] == 87
        assert r_iot["rejected"] == 1  # float('inf') rejected
        assert r_bio["inserted"] == 36

        qc_res = run_sensor_qc(store, now_utc=pd.Timestamp(f"{year}-05-10T13:00:00Z").to_pydatetime())
        assert qc_res["out_of_range"] >= 1

        dash = generate_quality_dashboard(store, season_id, tmp_path / f"dash_{season_id}")
        assert Path(dash["html"]).exists()

        exp = export_three_modality_dataset(store, season_id, tmp_path / f"exp_{season_id}", lookback_hours=4, freq_minutes=60)
        assert exp["n_samples"] == 87 and exp["n_plots"] == 87
        z = np.load(tmp_path / f"exp_{season_id}/sequences_raw.npz")
        # Future 0.99 and OOB 9.9 must never enter exported tensor
        assert float(np.nanmax(z["iot_raw"])) < 0.50
        season_exports[season_id] = exp

    man = store.export_manifest(tmp_path / "rehearsal_manifest.json")
    assert man["table_counts"]["plot"] == 180
    assert man["table_counts"]["block"] == 10
    assert man["table_counts"]["image"] == 174  # 87 x 2 seasons
