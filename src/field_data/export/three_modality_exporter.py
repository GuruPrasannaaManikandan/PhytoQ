"""Future three-modality aligned dataset preparation & export interface.

Does NOT modify existing Track A or Track B loaders and does NOT train any 3-modality model.
Enforces strict causal cutoffs (t < t0_utc for weather/IoT, t <= t0_utc for RGB),
plot-grouped train/val/test isolation, train-only scalers, and explicit modality availability masks.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from src.data.weather_loader import TrainOnlyScaler
from src.field_data.biology.ground_truth import compute_infection_interval
from src.field_data.storage.store import FieldDataStore, utc_now_iso
from src.field_data.temporal.sync import align_time_series, assert_causal_cutoff, format_utc, get_forecast_cutoffs, parse_utc
from datetime import timedelta


def export_three_modality_dataset(
    store: FieldDataStore,
    season_id: str,
    out_dir: Path,
    lookback_hours: int = 336,
    freq_minutes: int = 60,
    seed: int = 42,
) -> Dict[str, Any]:
    """Export aligned causal 3-modality sample manifest, tensors, masks, and train-only scalers."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with store.connect() as conn:
        imgs = pd.read_sql_query(
            """
            SELECT i.image_id, i.plot_id, i.plant_id, i.leaf_id, i.capture_timestamp_utc,
                   i.file_path, i.sha256, i.qc_status, p.block_id, c.cultivar_name, t.treatment_code
            FROM image i
            JOIN plot p ON i.plot_id = p.plot_id
            JOIN block b ON p.block_id = b.block_id
            JOIN field f ON b.field_id = f.field_id
            JOIN cultivar c ON p.cultivar_id = c.cultivar_id
            JOIN treatment t ON p.treatment_id = t.treatment_id
            WHERE f.season_id = ?
            ORDER BY i.leaf_id, i.capture_timestamp_utc
            """,
            conn, params=(season_id,),
        )
        iot_df = pd.read_sql_query(
            "SELECT plot_id, timestamp_utc, variable_name, calibrated_value AS value, calibration_version, observation_state, qc_flag, provenance FROM sensor_measurement",
            conn,
        )
        wx_df = pd.read_sql_query(
            "SELECT station_id, timestamp_utc, variable_name, value, observation_state, qc_flag, provenance FROM weather_observation",
            conn,
        )
        bio_df = pd.read_sql_query(
            """
            SELECT b.sample_id, b.plot_id, b.sampling_timestamp_utc, b.surface_sterilized,
                   q.detection_status, q.ct_value, q.internal_ctrl_ct, q.ntc_passed, q.positive_ctrl_passed
            FROM biological_sample b
            JOIN qpcr_assay q ON b.sample_id = q.sample_id
            """,
            conn,
        )

    # Precompute plot-level interval-censored biological ground truth
    plot_bio: Dict[str, Dict[str, Any]] = {}
    if len(bio_df):
        for pid, pgrp in bio_df.groupby("plot_id"):
            smp_list = []
            for sid, sgrp in pgrp.groupby("sample_id"):
                smp_list.append({
                    "sampling_timestamp_utc": str(sgrp["sampling_timestamp_utc"].iloc[0]),
                    "surface_sterilized": bool(sgrp["surface_sterilized"].iloc[0]),
                    "replicates": sgrp.to_dict("records"),
                })
            iv = compute_infection_interval(smp_list, str(pid))
            plot_bio[str(pid)] = {
                "bio_t_last_neg_utc": iv.t_last_neg_utc,
                "bio_t_first_pos_utc": iv.t_first_pos_utc,
                "bio_state": iv.state.value,
                "bio_confidence": iv.confidence,
            }

    if len(imgs) == 0:
        raise ValueError(f"No RGB images registered for season '{season_id}' to export.")

    # Plot-grouped deterministic split (70/15/15)
    plots = sorted(imgs["plot_id"].unique().tolist())
    rng = np.random.default_rng(seed)
    perm = rng.permutation(len(plots)).tolist()
    n_tr = max(1, int(round(0.70 * len(plots)))) if len(plots) >= 3 else len(plots)
    n_va = max(1, int(round(0.15 * len(plots)))) if len(plots) >= 3 else 0
    tr_plots = {plots[i] for i in perm[:n_tr]}
    va_plots = {plots[i] for i in perm[n_tr : n_tr + n_va]}

    def _split_of(pid: str) -> str:
        if pid in tr_plots:
            return "train"
        if pid in va_plots:
            return "validation"
        return "test"

    iot_vars = sorted(iot_df["variable_name"].unique().tolist()) if len(iot_df) else []
    wx_vars = sorted(wx_df["variable_name"].unique().tolist()) if len(wx_df) else []
    n_steps = lookback_hours * 60 // freq_minutes + 1

    sample_rows: List[Dict[str, Any]] = []
    iot_tensors: List[np.ndarray] = []
    wx_tensors: List[np.ndarray] = []

    for _, row in imgs.iterrows():
        t0_utc = row["capture_timestamp_utc"]
        t0_dt = parse_utc(t0_utc)
        start_dt = t0_dt - timedelta(hours=lookback_hours)
        end_dt = t0_dt - timedelta(minutes=freq_minutes)  # strictly < t0_utc
        start_s, end_s = format_utc(start_dt), format_utc(end_dt)

        # Causal RGB check
        assert_causal_cutoff([t0_utc], t0_utc, allow_equal=True)
        cutoffs = get_forecast_cutoffs(t0_utc)

        # IoT tensor for this plot strictly < t0_utc
        p_iot = iot_df[iot_df["plot_id"] == row["plot_id"]]
        iot_mat = np.full((n_steps - 1, max(1, len(iot_vars))), np.nan, dtype=np.float32)
        has_iot = 0
        for vi, vname in enumerate(iot_vars):
            sub_recs = p_iot[p_iot["variable_name"] == vname].to_dict("records")
            sub_recs = [r for r in sub_recs if parse_utc(r["timestamp_utc"]) < t0_dt]
            if sub_recs:
                assert_causal_cutoff([r["timestamp_utc"] for r in sub_recs], t0_utc, allow_equal=False)
                grid = align_time_series(sub_recs, start_s, end_s, freq_minutes=freq_minutes, max_interp_gap_steps=0)
                vals = [np.nan if g["value"] is None else g["value"] for g in grid]
                if any(np.isfinite(vals)):
                    has_iot = 1
                iot_mat[: len(vals), vi] = vals[: n_steps - 1]
        iot_tensors.append(iot_mat)

        # Weather tensor strictly < t0_utc
        wx_mat = np.full((n_steps - 1, max(1, len(wx_vars))), np.nan, dtype=np.float32)
        has_wx = 0
        for vi, vname in enumerate(wx_vars):
            sub_recs = wx_df[wx_df["variable_name"] == vname].to_dict("records")
            sub_recs = [r for r in sub_recs if parse_utc(r["timestamp_utc"]) < t0_dt]
            if sub_recs:
                assert_causal_cutoff([r["timestamp_utc"] for r in sub_recs], t0_utc, allow_equal=False)
                grid = align_time_series(sub_recs, start_s, end_s, freq_minutes=freq_minutes, max_interp_gap_steps=0)
                vals = [np.nan if g["value"] is None else g["value"] for g in grid]
                if any(np.isfinite(vals)):
                    has_wx = 1
                wx_mat[: len(vals), vi] = vals[: n_steps - 1]
        wx_tensors.append(wx_mat)

        cal_vers = sorted({str(v) for v in p_iot["calibration_version"].dropna().unique()}) if len(p_iot) else []
        bio_info = plot_bio.get(str(row["plot_id"]), {
            "bio_t_last_neg_utc": None,
            "bio_t_first_pos_utc": None,
            "bio_state": "UNKNOWN",
            "bio_confidence": "NONE",
        })
        sample_rows.append({
            "sample_id": f"{row['leaf_id']}__{t0_utc}",
            "season_id": season_id,
            "plot_id": row["plot_id"],
            "plant_id": row["plant_id"],
            "leaf_id": row["leaf_id"],
            "linkage_level": "leaf_rgb_to_plot_iot_explicit",
            "t0_utc": t0_utc,
            "split": _split_of(row["plot_id"]),
            "cultivar_name": row["cultivar_name"],
            "treatment_code": row["treatment_code"],
            "image_path": row["file_path"],
            "image_sha256": row["sha256"],
            "has_rgb": 1,
            "has_weather": has_wx,
            "has_iot": has_iot,
            "iot_calibration_versions": ";".join(cal_vers) if cal_vers else "NONE",
            **bio_info,
            **cutoffs,
        })

    df_samples = pd.DataFrame(sample_rows)
    df_samples.to_csv(out_dir / "samples.csv", index=False)

    iot_arr = np.stack(iot_tensors, axis=0)
    wx_arr = np.stack(wx_tensors, axis=0)
    tr_mask = (df_samples["split"] == "train").to_numpy()
    iot_scaler = TrainOnlyScaler.fit(iot_arr[tr_mask])
    wx_scaler = TrainOnlyScaler.fit(wx_arr[tr_mask])

    np.savez_compressed(
        out_dir / "sequences_raw.npz",
        iot_raw=iot_arr,
        weather_raw=wx_arr,
        iot_vars=np.array(iot_vars, dtype=object),
        wx_vars=np.array(wx_vars, dtype=object),
    )
    scalers_payload = {"iot_scaler": iot_scaler.to_dict(), "weather_scaler": wx_scaler.to_dict()}
    (out_dir / "scalers.json").write_text(json.dumps(scalers_payload, indent=2), encoding="utf-8")

    manifest = {
        "season_id": season_id,
        "exported_at_utc": utc_now_iso(),
        "n_samples": len(df_samples),
        "n_plots": len(plots),
        "split_counts": df_samples["split"].value_counts().to_dict(),
        "iot_vars": iot_vars,
        "wx_vars": wx_vars,
    }
    (out_dir / "export_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
