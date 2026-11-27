"""
Longitudinal Pre-Lesion Sample Construction Script (Work 02)
Project: Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Risk Forecasting

Constructs observation-level candidate prediction samples (t0) strictly preceding
first_lesion_timestamp for all selected ETH 739194 sequences, verifying raw RGB and mask files exist.
"""

import argparse
from pathlib import Path

import pandas as pd
import pyreadr


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args()

    base = args.project_dir
    eth_root = base / "data/raw/longitudinal/eth_739194"
    seq_meta = pd.read_csv(base / "data/processed/metadata/sequence_metadata.csv")
    selected_df = seq_meta[seq_meta["selected"]].copy()
    selected_uids = set(selected_df["leaf_UID"])

    leaf = pyreadr.read_r(str(eth_root / "processed/res/dataset_2023/data_leaf.rds"))[None]
    leaf["ts"] = pd.to_datetime(leaf["timestamp"])
    leaf = leaf[leaf["leaf_UID"].isin(selected_uids)].sort_values(["leaf_UID", "ts"]).reset_index(drop=True)

    seq_lookup = selected_df.set_index("leaf_UID").to_dict(orient="index")

    sample_rows = []
    excluded_obs = []

    for uid, sub in leaf.groupby("leaf_UID", sort=False):
        sinfo = seq_lookup[uid]
        has_les = bool(sinfo["has_future_lesion"])
        first_les_ts = pd.to_datetime(sinfo["first_lesion_timestamp"]) if has_les and pd.notna(sinfo["first_lesion_timestamp"]) and str(sinfo["first_lesion_timestamp"]).strip() else pd.NaT
        t_seq_end = sub["ts"].iloc[-1]

        for obs_idx, (_, row) in enumerate(sub.iterrows()):
            t0 = row["ts"]
            stem = str(row["file_id"]).replace(".txt", "")
            raw_rgb_rel = f"data/raw/longitudinal/eth_739194/processed/reg/{uid}/result/piecewise/{stem}.JPG"
            raw_msk_rel = f"data/raw/longitudinal/eth_739194/processed/reg/{uid}/mask_aligned/piecewise/{stem}.png"
            raw_rgb_abs = base / raw_rgb_rel
            raw_msk_abs = base / raw_msk_rel

            # Exclude observations at or after first lesion emergence
            if has_les and t0 >= first_les_ts:
                excluded_obs.append({
                    "leaf_UID": uid,
                    "plot_UID": row["plot_UID"],
                    "t0": t0.strftime("%Y-%m-%d %H:%M:%S"),
                    "n_lesion": int(row["n_lesion"]),
                    "exclusion_reason": "at_or_after_first_lesion_detection",
                })
                continue

            if not raw_rgb_abs.exists() or not raw_msk_abs.exists():
                excluded_obs.append({
                    "leaf_UID": uid,
                    "plot_UID": row["plot_UID"],
                    "t0": t0.strftime("%Y-%m-%d %H:%M:%S"),
                    "n_lesion": int(row["n_lesion"]),
                    "exclusion_reason": "missing_raw_aligned_rgb_or_mask_file",
                })
                continue

            # Compute time differences (in days) strictly from observed timestamps
            dt_les = (first_les_ts - t0).total_seconds() / 86400.0 if pd.notna(first_les_ts) else float("nan")
            dt_end = (t_seq_end - t0).total_seconds() / 86400.0
            # Camera EXIF OffsetTime is +01:00 (CET), so UTC is t0 - 1h
            t0_utc = t0 - pd.Timedelta(hours=1)

            sample_id = f"{uid}__{stem[:15]}"
            sample_rows.append({
                "sample_id": sample_id,
                "leaf_UID": uid,
                "plot_UID": row["plot_UID"],
                "year": int(t0.year),
                "genotype_name": sinfo.get("genotype_name", ""),
                "trt": sinfo.get("trt", ""),
                "obs_index_in_seq": obs_idx,
                "n_obs_total_in_seq": len(sub),
                "t0": t0.strftime("%Y-%m-%d %H:%M:%S"),
                "t0_utc": t0_utc.strftime("%Y-%m-%d %H:%M:%S"),
                "seq_end_timestamp": t_seq_end.strftime("%Y-%m-%d %H:%M:%S"),
                "has_future_lesion": has_les,
                "first_lesion_timestamp": first_les_ts.strftime("%Y-%m-%d %H:%M:%S") if pd.notna(first_les_ts) else "",
                "days_until_first_lesion": round(dt_les, 6) if pd.notna(dt_les) else "",
                "days_until_seq_end": round(dt_end, 6),
                "n_lesion_at_t0": int(row["n_lesion"]),
                "n_rust_at_t0": int(row["n_rust"]),
                "n_pycn_at_t0": int(row["n_pycn"]),
                "placl_at_t0": float(row["placl"]),
                "la_damaged_f_at_t0": float(row["la_damaged_f"]),
                "la_healthy_f_at_t0": float(row["la_healthy_f"]),
                "la_insect_at_t0": int(row["la_insect"]),
                "raw_aligned_rgb_path": raw_rgb_rel,
                "raw_aligned_mask_path": raw_msk_rel,
                "eligibility_status": "eligible_pre_lesion",
            })

    samples_df = pd.DataFrame(sample_rows)
    excl_obs_df = pd.DataFrame(excluded_obs)

    out_meta = base / "data/processed/metadata"
    samples_df.to_csv(out_meta / "samples_base.csv", index=False)
    excl_obs_df.to_csv(out_meta / "excluded_observations.csv", index=False)

    print(f"Constructed {len(samples_df)} pre-lesion candidate samples from {samples_df['leaf_UID'].nunique()} leaves ({samples_df['plot_UID'].nunique()} plots)")
    print(f"Excluded observations: {len(excl_obs_df)} -> {excl_obs_df['exclusion_reason'].value_counts().to_dict()}")


if __name__ == "__main__":
    main()
