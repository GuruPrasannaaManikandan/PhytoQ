"""Command-line interface for the PhytoQ Field Data Intelligence & Engineering Platform."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict

from src.field_data.dashboard.central_dashboard import generate_central_dashboard
from src.field_data.dashboard.report import generate_quality_dashboard
from src.field_data.export.three_modality_exporter import export_three_modality_dataset
from src.field_data.features.pipeline import build_feature_table_from_export
from src.field_data.governance import record_approval, record_deviation, register_experiment_design
from src.field_data.ingestion.biology import ingest_biological_assays
from src.field_data.ingestion.iot import ingest_iot_measurements
from src.field_data.ingestion.rgb import ingest_rgb_records
from src.field_data.ingestion.weather import ingest_weather_csv
from src.field_data.layout.randomizer import generate_rcbd_layout, register_layout_in_store, render_pdf_field_map, render_svg_field_map, verify_randomization
from src.field_data.operations.daily_ops import generate_daily_operations_pack
from src.field_data.quality.acceptance import evaluate_dataset_acceptance
from src.field_data.quality.cross_modal_qc import run_cross_modal_qc
from src.field_data.quality.qc import run_sensor_qc
from src.field_data.schema import CANONICAL_UNITS
from src.field_data.storage.store import FieldDataStore, utc_now_iso


def _parse_variable_units(raw: str | None) -> Dict[str, str]:
    """Parse canonical weather variable units from JSON or `var=unit,var2=unit2` CLI arg."""
    units: Dict[str, str] = {
        var: sorted(allowed)[0]
        for var, allowed in CANONICAL_UNITS.items()
        if len(allowed) == 1
    }
    if not raw:
        return units
    text = raw.strip()
    if text.startswith("{"):
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise ValueError("--variable-units JSON must be an object mapping variable -> unit")
        units.update({str(k): str(v) for k, v in parsed.items()})
        return units
    for item in text.split(","):
        item = item.strip()
        if not item:
            continue
        if "=" not in item:
            raise ValueError(f"Invalid --variable-units item {item!r}; expected key=unit")
        k, v = item.split("=", 1)
        units[k.strip()] = v.strip()
    return units


def main() -> None:
    parser = argparse.ArgumentParser(description="PhytoQ Field Data Engineering CLI")
    parser.add_argument("--store-dir", type=Path, default=Path("data/field_store"), help="Local offline SQLite/audit store directory")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init-season", help="Initialize a research project and field season")
    p_init.add_argument("--project-id", default="PHYTOQ_FIELD")
    p_init.add_argument("--season", required=True, help="Season ID, e.g., 2027")
    p_init.add_argument("--year", type=int, default=2027)

    p_fld = sub.add_parser("register-field", help="Register a field")
    p_fld.add_argument("--season", required=True)
    p_fld.add_argument("--field-id", required=True)
    p_fld.add_argument("--site-name", required=True)
    p_fld.add_argument("--tz", default="Europe/Zurich")

    p_plt = sub.add_parser("register-plot", help="Register block, cultivar, treatment, and plot")
    p_plt.add_argument("--field-id", required=True)
    p_plt.add_argument("--block-id", required=True)
    p_plt.add_argument("--block-num", type=int, default=1)
    p_plt.add_argument("--plot-id", required=True)
    p_plt.add_argument("--plot-num", type=int, default=1)
    p_plt.add_argument("--cultivar", default="CH_CLARO")
    p_plt.add_argument("--treatment", default="T2_0FI1")

    p_lf = sub.add_parser("register-leaf", help="Register plant and focal leaf")
    p_lf.add_argument("--plot-id", required=True)
    p_lf.add_argument("--plant-id", required=True)
    p_lf.add_argument("--leaf-id", required=True)
    p_lf.add_argument("--position", default="F")

    p_cam = sub.add_parser("register-camera", help="Register RGB camera hardware")
    p_cam.add_argument("--camera-id", required=True)
    p_cam.add_argument("--model", default="FieldCam")
    p_cam.add_argument("--sensor-mp", type=float, default=None)
    p_cam.add_argument("--lens", default=None)
    p_cam.add_argument("--serial-number", default=None)

    p_wxst = sub.add_parser("register-weather-station", help="Register co-located weather station")
    p_wxst.add_argument("--station-id", required=True)
    p_wxst.add_argument("--field-id", required=True)
    p_wxst.add_argument("--station-name", required=True)
    p_wxst.add_argument("--tz", default="Europe/Zurich")

    p_sen = sub.add_parser("register-sensor", help="Register sensor hardware")
    p_sen.add_argument("--sensor-id", required=True)
    p_sen.add_argument("--manufacturer", default="Generic")
    p_sen.add_argument("--model", default="SDI12_Node")
    p_sen.add_argument("--interface", default="SDI-12")

    p_dep = sub.add_parser("register-deployment", help="Register sensor deployment to plot or block")
    p_dep.add_argument("--deployment-id", required=True)
    p_dep.add_argument("--sensor-id", required=True)
    p_dep.add_argument("--plot-id", default=None)
    p_dep.add_argument("--block-id", default=None)

    p_rgb = sub.add_parser("import-rgb", help="Import RGB images from JSONL/JSON manifest")
    p_rgb.add_argument("--input", type=Path, required=True)
    p_rgb.add_argument("--base-dir", type=Path, default=None)

    p_wx = sub.add_parser("import-weather", help="Import meteorological CSV")
    p_wx.add_argument("--input", type=Path, required=True)
    p_wx.add_argument("--station-id", required=True)
    p_wx.add_argument("--tz", default="UTC")
    p_wx.add_argument("--variable-units", default=None, help="Optional JSON or comma-separated var=unit pairs")

    p_iot = sub.add_parser("import-iot", help="Import canonical IoT JSON/JSONL measurements")
    p_iot.add_argument("--input", type=Path, required=True)

    p_bio = sub.add_parser("import-biology", help="Import biological sample & qPCR assay JSON")
    p_bio.add_argument("--input", type=Path, required=True)

    p_val = sub.add_parser("validate", help="Recover interrupted batches & verify foreign keys")
    p_val.add_argument("--input", type=Path, default=None)

    p_qc = sub.add_parser("qc", help="Run non-destructive sensor QC")
    p_qc.add_argument("--season", required=True)

    p_rep = sub.add_parser("report", help="Generate CSV, JSON, HTML & PNG data-quality dashboard")
    p_rep.add_argument("--season", required=True)
    p_rep.add_argument("--out-dir", type=Path, default=Path("data/field_store/dashboard"))

    p_exp = sub.add_parser("export", help="Export aligned 3-modality causal dataset")
    p_exp.add_argument("--season", required=True)
    p_exp.add_argument("--out-dir", type=Path, default=Path("data/field_store/export"))

    p_man = sub.add_parser("manifest", help="Generate reproducibility manifest with SHA-256 checksums")
    p_man.add_argument("--season", required=True)
    p_man.add_argument("--out", type=Path, default=Path("data/field_store/reproducibility_manifest.json"))

    # Phase 15 Operational Ecosystem Subcommands
    p_exp_init = sub.add_parser("init-experiment", help="Register and lock provisional experimental design")
    p_exp_init.add_argument("--experiment-id", required=True)
    p_exp_init.add_argument("--project-id", default="PHYTOQ_FIELD")
    p_exp_init.add_argument("--protocol-version", default="1.0.0-provisional")

    p_lay = sub.add_parser("generate-layout", help="Generate & register 5x6x3 RCBD layout + SVG/PDF maps")
    p_lay.add_argument("--season", required=True)
    p_lay.add_argument("--year", type=int, default=2027)
    p_lay.add_argument("--seed", type=int, default=2027)
    p_lay.add_argument("--field-id", default="F1")
    p_lay.add_argument("--out-dir", type=Path, default=Path("data/field_store/layout"))

    p_dev = sub.add_parser("log-deviation", help="Record authorized experimental deviation")
    p_dev.add_argument("--experiment-id", required=True)
    p_dev.add_argument("--season", required=True)
    p_dev.add_argument("--entity-type", required=True)
    p_dev.add_argument("--entity-id", required=True)
    p_dev.add_argument("--authorized-by", required=True)
    p_dev.add_argument("--reason", required=True)
    p_dev.add_argument("--affected", default="See QC log")

    p_app = sub.add_parser("record-approval", help="Record formal gate sign-off")
    p_app.add_argument("--experiment-id", required=True)
    p_app.add_argument("--gate", required=True)
    p_app.add_argument("--role", required=True)
    p_app.add_argument("--name", required=True)
    p_app.add_argument("--status", default="APPROVED")

    p_cd = sub.add_parser("central-dashboard", help="Generate central experiment management dashboard")
    p_cd.add_argument("--season", required=True)
    p_cd.add_argument("--out-dir", type=Path, default=Path("data/field_store/central_dashboard"))

    p_dp = sub.add_parser("daily-plan", help="Generate daily operations plan & integrity report")
    p_dp.add_argument("--season", required=True)
    p_dp.add_argument("--out-dir", type=Path, default=Path("data/field_store/daily_ops"))

    p_xqc = sub.add_parser("cross-qc", help="Run cross-modal consistency QC engine")
    p_xqc.add_argument("--season", required=True)

    p_acc = sub.add_parser("dataset-acceptance", help="Evaluate 5-tier dataset acceptance statuses")
    p_acc.add_argument("--season", required=True)

    p_feat = sub.add_parser("export-features", help="Extract model-ready features from 3-modality export")
    p_feat.add_argument("--export-dir", type=Path, required=True)
    p_feat.add_argument("--out-csv", type=Path, required=True)

    args = parser.parse_args()
    store = FieldDataStore(args.store_dir)

    if args.cmd == "init-season":
        store.register_entity("research_project", {"project_id": args.project_id, "title": "PhytoQ Field Experiment", "created_at_utc": utc_now_iso(), "schema_version": "1.0.0"}, ignore_dup=True)
        store.register_entity("season", {"season_id": args.season, "project_id": args.project_id, "year": args.year, "start_date_utc": f"{args.year}-01-01T00:00:00Z", "status": "ACTIVE"}, ignore_dup=True)
        print(json.dumps({"status": "OK", "season_id": args.season}))
    elif args.cmd == "register-field":
        store.register_entity("field", {"field_id": args.field_id, "season_id": args.season, "site_name": args.site_name, "timezone_iana": args.tz}, ignore_dup=True)
        print(json.dumps({"status": "OK", "field_id": args.field_id}))
    elif args.cmd == "register-plot":
        store.register_entity("block", {"block_id": args.block_id, "field_id": args.field_id, "block_number": args.block_num}, ignore_dup=True)
        store.register_entity("cultivar", {"cultivar_id": args.cultivar, "cultivar_name": args.cultivar}, ignore_dup=True)
        store.register_entity("treatment", {"treatment_id": args.treatment, "treatment_code": args.treatment}, ignore_dup=True)
        store.register_entity("plot", {"plot_id": args.plot_id, "block_id": args.block_id, "cultivar_id": args.cultivar, "treatment_id": args.treatment, "plot_number": args.plot_num}, ignore_dup=True)
        print(json.dumps({"status": "OK", "plot_id": args.plot_id}))
    elif args.cmd == "register-leaf":
        store.register_entity("plant", {"plant_id": args.plant_id, "plot_id": args.plot_id, "plant_number": 1}, ignore_dup=True)
        store.register_entity("leaf", {"leaf_id": args.leaf_id, "plant_id": args.plant_id, "leaf_position": args.position, "tagged_at_utc": utc_now_iso()}, ignore_dup=True)
        print(json.dumps({"status": "OK", "leaf_id": args.leaf_id}))
    elif args.cmd == "register-camera":
        store.register_entity("camera", {"camera_id": args.camera_id, "model": args.model, "sensor_mp": args.sensor_mp, "lens": args.lens, "serial_number": args.serial_number}, ignore_dup=True)
        print(json.dumps({"status": "OK", "camera_id": args.camera_id}))
    elif args.cmd == "register-weather-station":
        store.register_entity("weather_station", {"station_id": args.station_id, "field_id": args.field_id, "station_name": args.station_name, "timezone_iana": args.tz}, ignore_dup=True)
        print(json.dumps({"status": "OK", "station_id": args.station_id}))
    elif args.cmd == "register-sensor":
        store.register_entity("sensor", {"sensor_id": args.sensor_id, "manufacturer": args.manufacturer, "model": args.model, "interface_type": args.interface, "measured_variables_json": "[]"}, ignore_dup=True)
        print(json.dumps({"status": "OK", "sensor_id": args.sensor_id}))
    elif args.cmd == "register-deployment":
        store.register_entity("sensor_deployment", {"deployment_id": args.deployment_id, "sensor_id": args.sensor_id, "plot_id": args.plot_id, "block_id": args.block_id, "deployed_at_utc": utc_now_iso()}, ignore_dup=True)
        print(json.dumps({"status": "OK", "deployment_id": args.deployment_id}))
    elif args.cmd == "import-rgb":
        recs = json.loads(args.input.read_text(encoding="utf-8"))
        print(json.dumps(ingest_rgb_records(store, recs, base_dir=args.base_dir, source_label=str(args.input)), indent=2))
    elif args.cmd == "import-weather":
        v_units = _parse_variable_units(args.variable_units)
        print(json.dumps(ingest_weather_csv(store, args.input, station_id=args.station_id, source_timezone=args.tz, variable_units=v_units), indent=2))
    elif args.cmd == "import-iot":
        recs = json.loads(args.input.read_text(encoding="utf-8"))
        print(json.dumps(ingest_iot_measurements(store, recs, source_label=str(args.input)), indent=2))
    elif args.cmd == "import-biology":
        recs = json.loads(args.input.read_text(encoding="utf-8"))
        print(json.dumps(ingest_biological_assays(store, recs, source_label=str(args.input)), indent=2))
    elif args.cmd == "validate":
        rec_n = store.recover_interrupted_ingestions()
        with store.connect() as conn:
            fk = conn.execute("PRAGMA foreign_key_check").fetchall()
        print(json.dumps({"recovered_interrupted": rec_n, "foreign_key_violations": len(fk)}, indent=2))
    elif args.cmd == "qc":
        print(json.dumps(run_sensor_qc(store), indent=2))
    elif args.cmd == "report":
        res = generate_quality_dashboard(store, args.season, args.out_dir)
        print(json.dumps({"csv": res["csv"], "json": res["json"], "html": res["html"]}, indent=2))
    elif args.cmd == "export":
        print(json.dumps(export_three_modality_dataset(store, args.season, args.out_dir), indent=2))
    elif args.cmd == "manifest":
        print(json.dumps(store.export_manifest(args.out), indent=2))
    elif args.cmd == "init-experiment":
        print(json.dumps(register_experiment_design(store, args.experiment_id, args.project_id, args.protocol_version), indent=2))
    elif args.cmd == "generate-layout":
        df_l, _ = generate_rcbd_layout(args.season, n_blocks=5, seed=args.seed)
        verify_randomization(df_l, n_blocks=5)
        reg = register_layout_in_store(store, df_l, field_id=args.field_id, year=args.year, leaves_per_plot=2)
        args.out_dir.mkdir(parents=True, exist_ok=True)
        df_l.to_csv(args.out_dir / f"layout_{args.season}.csv", index=False)
        svg = render_svg_field_map(df_l, args.out_dir / f"map_{args.season}.svg")
        pdf = render_pdf_field_map(df_l, args.out_dir / f"map_{args.season}.pdf")
        print(json.dumps({**reg, "svg": str(svg), "pdf": str(pdf)}, indent=2))
    elif args.cmd == "log-deviation":
        did = record_deviation(store, args.experiment_id, args.season, args.entity_type, args.entity_id, args.authorized_by, args.reason, args.affected)
        print(json.dumps({"deviation_id": did}, indent=2))
    elif args.cmd == "record-approval":
        aid = record_approval(store, args.experiment_id, args.gate, args.role, args.name, args.status)
        print(json.dumps({"approval_id": aid}, indent=2))
    elif args.cmd == "central-dashboard":
        print(json.dumps(generate_central_dashboard(store, args.season, args.out_dir), indent=2))
    elif args.cmd == "daily-plan":
        res = generate_daily_operations_pack(store, args.season, args.out_dir)
        print(json.dumps(res["integrity_report"], indent=2))
    elif args.cmd == "cross-qc":
        iss = run_cross_modal_qc(store, args.season)
        print(json.dumps({"n_issues": len(iss)}, indent=2))
    elif args.cmd == "dataset-acceptance":
        print(json.dumps(evaluate_dataset_acceptance(store, args.season), indent=2))
    elif args.cmd == "export-features":
        res = build_feature_table_from_export(args.export_dir, out_csv=args.out_csv)
        print(json.dumps(res["provenance"], indent=2))


if __name__ == "__main__":
    main()
