"""Generate locally executable CSV, JSON, HTML, and PNG data-quality dashboard reports."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.field_data.storage.store import FieldDataStore, utc_now_iso


def generate_quality_dashboard(
    store: FieldDataStore,
    season_id: str,
    out_dir: Path,
    expected_images_per_leaf: int = 1,
) -> Dict[str, Any]:
    out_dir = Path(out_dir)
    plots_dir = out_dir / "plots"
    plots_dir.mkdir(parents=True, exist_ok=True)

    with store.connect() as conn:
        plots = pd.read_sql_query(
            """
            SELECT p.plot_id, p.plot_number, b.block_id, b.block_number, f.field_id, f.season_id,
                   c.cultivar_name, t.treatment_code
            FROM plot p
            JOIN block b ON p.block_id = b.block_id
            JOIN field f ON b.field_id = f.field_id
            JOIN cultivar c ON p.cultivar_id = c.cultivar_id
            JOIN treatment t ON p.treatment_id = t.treatment_id
            WHERE f.season_id = ?
            """,
            conn, params=(season_id,),
        )
        plants = pd.read_sql_query("SELECT plant_id, plot_id FROM plant", conn)
        leaves = pd.read_sql_query("SELECT l.leaf_id, l.plant_id, p.plot_id FROM leaf l JOIN plant p ON l.plant_id = p.plant_id", conn)
        images = pd.read_sql_query("SELECT image_id, plot_id, plant_id, leaf_id, capture_timestamp_utc, qc_status FROM image", conn)
        meas = pd.read_sql_query("SELECT sensor_id, deployment_id, plot_id, block_id, timestamp_utc, variable_name, observation_state, qc_flag FROM sensor_measurement", conn)
        wx = pd.read_sql_query("SELECT station_id, timestamp_utc, variable_name, observation_state, qc_flag FROM weather_observation", conn)
        bio = pd.read_sql_query(
            """
            SELECT b.sample_id, b.plot_id, q.assay_id, q.technical_replicate_id, q.detection_status, q.assay_quality_flag
            FROM biological_sample b LEFT JOIN qpcr_assay q ON b.sample_id = q.sample_id
            """,
            conn,
        )
        qc_events = pd.read_sql_query("SELECT entity_type, check_name, severity, flag_code FROM data_quality_event", conn)

    # Per-plot completeness
    plot_rows: List[Dict[str, Any]] = []
    for _, pr in plots.iterrows():
        pid = pr["plot_id"]
        n_pl = int((plants["plot_id"] == pid).sum())
        n_lf = int((leaves["plot_id"] == pid).sum())
        n_img = int((images["plot_id"] == pid).sum())
        exp_img = n_lf * expected_images_per_leaf
        n_iot = int((meas["plot_id"] == pid).sum())
        n_iot_bad = int(((meas["plot_id"] == pid) & (meas["qc_flag"] != "OK")).sum())
        n_bio = int(bio.loc[bio["plot_id"] == pid, "sample_id"].nunique()) if len(bio) else 0
        plot_rows.append({
            "season_id": season_id,
            "block_id": pr["block_id"],
            "plot_id": pid,
            "cultivar": pr["cultivar_name"],
            "treatment": pr["treatment_code"],
            "n_plants": n_pl,
            "n_leaves": n_lf,
            "expected_images": exp_img,
            "received_images": n_img,
            "image_completeness_pct": round(100.0 * n_img / max(1, exp_img), 1) if exp_img > 0 else 0.0,
            "iot_observations": n_iot,
            "iot_flagged": n_iot_bad,
            "qpcr_samples": n_bio,
        })

    df_plot = pd.DataFrame(plot_rows)
    csv_path = out_dir / "dashboard_plot_completeness.csv"
    df_plot.to_csv(csv_path, index=False)

    # Summary JSON
    summary = {
        "season_id": season_id,
        "generated_at_utc": utc_now_iso(),
        "n_plots": int(len(plots)),
        "n_plants": int(len(plants[plants["plot_id"].isin(plots["plot_id"])])) if len(plots) else 0,
        "n_leaves": int(len(leaves[leaves["plot_id"].isin(plots["plot_id"])])) if len(plots) else 0,
        "missing_plants_plots": plots.loc[~plots["plot_id"].isin(plants["plot_id"]), "plot_id"].tolist(),
        "missing_leaves_plots": plots.loc[~plots["plot_id"].isin(leaves["plot_id"]), "plot_id"].tolist(),
        "received_images": int(len(images)),
        "iot_total_observations": int(len(meas)),
        "iot_missing_count": int((meas["observation_state"] == "MISSING").sum()) if len(meas) else 0,
        "iot_out_of_range_count": int((meas["qc_flag"] == "OUT_OF_RANGE").sum()) if len(meas) else 0,
        "iot_expired_calibration_count": int((meas["qc_flag"] == "EXPIRED_CALIBRATION").sum()) if len(meas) else 0,
        "weather_total_observations": int(len(wx)),
        "weather_missing_count": int((wx["observation_state"] == "MISSING").sum()) if len(wx) else 0,
        "qpcr_assay_rows": int(len(bio)),
        "qc_flag_counts": qc_events["flag_code"].value_counts().to_dict() if len(qc_events) else {},
    }
    json_path = out_dir / "dashboard_summary.json"
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Plot 1: Completeness by plot
    p1 = plots_dir / "plot_completeness.png"
    fig, ax = plt.subplots(figsize=(9, 4), dpi=130)
    if len(df_plot) > 0:
        ax.bar(df_plot["plot_id"], df_plot["received_images"], label="Received Images")
        ax.plot(df_plot["plot_id"], df_plot["expected_images"], "r--o", label="Expected")
        ax.tick_params(axis="x", rotation=45)
        ax.legend()
    ax.set_title(f"RGB Image Completeness ({season_id})")
    ax.set_ylabel("Images")
    plt.tight_layout()
    fig.savefig(p1)
    plt.close(fig)

    # Plot 2: QC flags
    p2 = plots_dir / "qc_flags_summary.png"
    fig, ax = plt.subplots(figsize=(8, 4), dpi=130)
    if len(qc_events) > 0:
        vc = qc_events["flag_code"].value_counts()
        ax.barh(vc.index.tolist(), vc.values.tolist())
    else:
        ax.text(0.5, 0.5, "No QC flags recorded", ha="center", va="center")
    ax.set_title(f"Data Quality Events ({season_id})")
    plt.tight_layout()
    fig.savefig(p2)
    plt.close(fig)

    # HTML Report
    html_path = out_dir / "dashboard_report.html"
    table_html = df_plot.to_html(index=False) if len(df_plot) else "<p>No plots registered.</p>"
    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>PhytoQ Field Data QC Dashboard - {season_id}</title>
<style>body{{font-family:Arial,sans-serif;margin:24px;}} table{{border-collapse:collapse;width:100%;}} th,td{{border:1px solid #ccc;padding:6px;text-align:left;}}</style>
</head><body>
<h1>PhytoQ Field Data Quality Dashboard — {season_id}</h1>
<p>Generated: {summary['generated_at_utc']}</p>
<pre>{json.dumps(summary, indent=2)}</pre>
<h2>Per-Plot Completeness</h2>
{table_html}
<h2>Diagnostic Plots</h2>
<img src="plots/plot_completeness.png" width="700"><br>
<img src="plots/qc_flags_summary.png" width="650">
</body></html>"""
    html_path.write_text(html, encoding="utf-8")

    return {"csv": str(csv_path), "json": str(json_path), "html": str(html_path), "plots": [str(p1), str(p2)], "summary": summary}
