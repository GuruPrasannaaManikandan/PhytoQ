"""Stage 11: Experiment-level dataset completeness and scientific acceptance engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

import pandas as pd

from src.field_data.operations.biology_ops import generate_lab_qc_report
from src.field_data.storage.store import FieldDataStore


@dataclass(frozen=True)
class AcceptanceThresholds:
    min_plot_coverage: float = 0.85
    min_image_coverage: float = 0.80
    min_iot_coverage: float = 0.80
    min_weather_obs: int = 1
    min_valid_qpcr_rate: float = 0.80
    max_error_qc_rate: float = 0.15


def evaluate_dataset_acceptance(
    store: FieldDataStore,
    season_id: str,
    thresholds: AcceptanceThresholds = AcceptanceThresholds(),
    biological_domain_approved: bool = False,
    statistical_plan_approved: bool = False,
) -> Dict[str, Any]:
    """Evaluate dataset readiness separating operational completeness from scientific acceptance."""
    with store.connect() as conn:
        plots = pd.read_sql_query(
            """
            SELECT p.plot_id, p.block_id, p.cultivar_id, p.treatment_id
            FROM plot p JOIN block b ON p.block_id=b.block_id JOIN field f ON b.field_id=f.field_id
            WHERE f.season_id=?
            """,
            conn, params=(season_id,),
        )
        imgs = pd.read_sql_query("SELECT plot_id, qc_status FROM image", conn)
        meas = pd.read_sql_query("SELECT plot_id, qc_flag, calibration_version FROM sensor_measurement", conn)
        wx = pd.read_sql_query("SELECT weather_obs_id, qc_flag FROM weather_observation", conn)
        bio = pd.read_sql_query("SELECT sample_id, plot_id FROM biological_sample", conn)

    n_plots = len(plots)
    pids = set(plots["plot_id"])
    img_plots = set(imgs.loc[imgs["plot_id"].isin(pids), "plot_id"])
    iot_plots = set(meas.loc[meas["plot_id"].isin(pids), "plot_id"])
    bio_plots = set(bio.loc[bio["plot_id"].isin(pids), "plot_id"])

    img_cov = len(img_plots) / max(1, n_plots)
    iot_cov = len(iot_plots) / max(1, n_plots)
    bio_cov = len(bio_plots) / max(1, n_plots)
    meas_s = meas[meas["plot_id"].isin(pids)]
    iot_err_rate = float((meas_s["qc_flag"] != "OK").mean()) if len(meas_s) else 1.0
    cal_cov = float((meas_s["calibration_version"] != "NONE").mean()) if len(meas_s) else 0.0

    lab_rep = generate_lab_qc_report(store)
    valid_qpcr_rate = lab_rep["valid_control_samples"] / max(1, lab_rep["n_samples"]) if lab_rep["n_samples"] else 0.0

    operational_complete = (
        n_plots > 0
        and img_cov >= thresholds.min_image_coverage
        and iot_cov >= thresholds.min_iot_coverage
        and len(wx) >= thresholds.min_weather_obs
    )
    technical_valid = operational_complete and (iot_err_rate <= thresholds.max_error_qc_rate)
    biological_valid = (lab_rep["n_samples"] > 0) and (valid_qpcr_rate >= thresholds.min_valid_qpcr_rate) and biological_domain_approved
    statistical_ready = operational_complete and statistical_plan_approved
    scientific_accepted = operational_complete and technical_valid and biological_valid and statistical_ready

    return {
        "season_id": season_id,
        "metrics": {
            "n_plots": n_plots,
            "n_blocks": int(plots["block_id"].nunique()) if n_plots else 0,
            "n_cultivars": int(plots["cultivar_id"].nunique()) if n_plots else 0,
            "n_treatments": int(plots["treatment_id"].nunique()) if n_plots else 0,
            "image_plot_coverage": round(img_cov, 4),
            "iot_plot_coverage": round(iot_cov, 4),
            "bio_plot_coverage": round(bio_cov, 4),
            "weather_obs_count": int(len(wx)),
            "iot_flagged_rate": round(iot_err_rate, 4),
            "calibration_coverage": round(cal_cov, 4),
            "valid_qpcr_rate": round(valid_qpcr_rate, 4),
        },
        "statuses": {
            "operational_completeness": "PASS" if operational_complete else "INCOMPLETE",
            "technical_validity": "PASS" if technical_valid else "NOT_VALIDATED",
            "biological_validity": "PASS" if biological_valid else "PENDING_LAB_OR_EXPERT_APPROVAL",
            "statistical_readiness": "PASS" if statistical_ready else "PENDING_BIOSTATISTICIAN_APPROVAL",
            "scientific_acceptance": "ACCEPTED" if scientific_accepted else "NOT_ACCEPTED",
        },
    }
