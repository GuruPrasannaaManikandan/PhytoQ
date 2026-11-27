"""
Sequence Selection & Exclusion Audit Script (Work 02)
Project: Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Risk Forecasting

Selects eligible longitudinal wheat leaf sequences from ETH 739194 (data_leaf.rds)
for future visible lesion emergence prediction, prioritizing:
1. Sequences beginning with zero detected lesions (n_lesion == 0 at t0)
2. Sequences with >= 5 zero-lesion observations, then >= 3 zero-lesion observations
3. Sequences transitioning to lesion emergence (plus rare zero-lesion controls)
4. Plot-level and year-level diversity (2023 & 2024)
"""

import argparse
from pathlib import Path

import pandas as pd
import pyreadr


def build_sequence_table(base: Path) -> pd.DataFrame:
    res_path = base / "data/raw/longitudinal/eth_739194/processed/res/dataset_2023/data_leaf.rds"
    exp_path = base / "data/raw/metadata/eth_739194/experimental_design.csv"
    hd_path = base / "data/raw/metadata/eth_739194/heading_date.csv"
    weather_path = base / "data/raw/metadata/eth_739194/weather_covariates.csv"

    leaf = pyreadr.read_r(str(res_path))[None]
    exp = pd.read_csv(exp_path)
    hd = pd.read_csv(hd_path)
    weather = pd.read_csv(weather_path)
    weather["ts"] = pd.to_datetime(weather["timestamp"], format="mixed")
    w_min, w_max = weather["ts"].min(), weather["ts"].max()

    leaf["ts"] = pd.to_datetime(leaf["timestamp"])
    leaf = leaf.sort_values(["leaf_UID", "ts"]).reset_index(drop=True)

    rows = []
    for uid, sub in leaf.groupby("leaf_UID", sort=False):
        n_obs = len(sub)
        t_start = sub["ts"].iloc[0]
        t_end = sub["ts"].iloc[-1]
        dur_days = (t_end - t_start).total_seconds() / 86400.0

        starts_zero_lesion = bool(sub["n_lesion"].iloc[0] == 0)
        has_lesion = bool((sub["n_lesion"] > 0).any())
        first_les_ts = sub.loc[sub["n_lesion"] > 0, "ts"].iloc[0] if has_lesion else pd.NaT

        if has_lesion:
            pre_sub = sub[sub["ts"] < first_les_ts]
        else:
            pre_sub = sub
        n_pre_lesion = len(pre_sub)

        # Count horizon-valid pre-lesion origins
        h3_valid = h5_valid = h7_valid = 0
        for t0 in pre_sub["ts"]:
            if has_lesion:
                dt = (first_les_ts - t0).total_seconds() / 86400.0
                if dt > 0:
                    h3_valid += 1
                    h5_valid += 1
                    h7_valid += 1
            else:
                dt_end = (t_end - t0).total_seconds() / 86400.0
                if dt_end >= 3.0:
                    h3_valid += 1
                if dt_end >= 5.0:
                    h5_valid += 1
                if dt_end >= 7.0:
                    h7_valid += 1

        # Weather 14d lookback check (image t0 in UTC+1 -> t0_utc = t0 - 1h)
        t0_utc_first = t_start - pd.Timedelta(hours=1)
        has_14d_weather = bool((t0_utc_first - pd.Timedelta(days=14)) >= w_min and t0_utc_first <= w_max)

        rows.append({
            "leaf_UID": uid,
            "plot_UID": sub["plot_UID"].iloc[0],
            "leaf_nr": sub["leaf_nr"].iloc[0],
            "year": int(t_start.year),
            "n_obs": n_obs,
            "start_timestamp": t_start.strftime("%Y-%m-%d %H:%M:%S"),
            "end_timestamp": t_end.strftime("%Y-%m-%d %H:%M:%S"),
            "duration_days": round(dur_days, 4),
            "starts_zero_lesion": starts_zero_lesion,
            "has_future_lesion": has_lesion,
            "first_lesion_timestamp": first_les_ts.strftime("%Y-%m-%d %H:%M:%S") if pd.notna(first_les_ts) else "",
            "n_pre_lesion_obs": n_pre_lesion,
            "h3_valid_origins": h3_valid,
            "h5_valid_origins": h5_valid,
            "h7_valid_origins": h7_valid,
            "has_14d_weather": has_14d_weather,
            "max_lesion": int(sub["n_lesion"].max()),
            "max_rust": int(sub["n_rust"].max()),
            "max_pycn": int(sub["n_pycn"].max()),
            "max_placl": round(float(sub["placl"].max()), 6),
        })

    sdf = pd.DataFrame(rows)
    sdf = sdf.merge(
        exp[["plot_UID", "genotype_name", "trt", "fungicide_treatment", "inoculation_treatment", "block"]].drop_duplicates(),
        on="plot_UID",
        how="left",
    ).merge(hd[["plot_UID", "hd"]], on="plot_UID", how="left")
    return sdf


def select_sequences(sdf: pd.DataFrame, target_n: int = 260) -> tuple[pd.DataFrame, pd.DataFrame]:
    sdf = sdf.copy()
    reasons = []
    eligible_flags = []
    for _, r in sdf.iterrows():
        if not r["starts_zero_lesion"]:
            eligible_flags.append(False)
            reasons.append("starts_with_existing_lesion")
        elif not r["has_14d_weather"]:
            eligible_flags.append(False)
            reasons.append("insufficient_14d_weather_history")
        elif r["n_pre_lesion_obs"] < 3:
            eligible_flags.append(False)
            reasons.append("fewer_than_3_pre_lesion_observations")
        elif r["h3_valid_origins"] == 0 and r["h5_valid_origins"] == 0 and r["h7_valid_origins"] == 0:
            eligible_flags.append(False)
            reasons.append("all_observations_censored_across_horizons")
        else:
            eligible_flags.append(True)
            reasons.append("eligible")

    sdf["eligible_pool"] = eligible_flags
    sdf["pool_status_reason"] = reasons

    pool = sdf[sdf["eligible_pool"]].copy()
    # Priority tiering:
    # Tier 1: n_pre >= 5 and has_future_lesion (or rare lesion-free controls with h3_valid > 0)
    # Tier 2: 3 <= n_pre < 5 and has_future_lesion, maximizing unique plot coverage first
    already_local = {
        "ESWW0070173_4", "ESWW0070112_9", "ESWW0070138_9", "ESWW0070020_1",
        "ESWW0090025_4", "ESWW0090026_8", "ESWW0090053_3",
        "ESWW0070023_10", "ESWW0070141_4", "ESWW0090214_4",
    }

    pool["is_local"] = pool["leaf_UID"].isin(already_local)
    pool["tier_ge5"] = pool["n_pre_lesion_obs"] >= 5

    # Ensure every plot in the eligible pool gets at least 1 representative first, then fill by tier & n_pre
    selected_uids = set()
    # 1. Keep local eligible sequences
    for uid in pool[pool["is_local"]]["leaf_UID"]:
        selected_uids.add(uid)
    # 2. Keep all rare lesion-free eligible controls
    for uid in pool[~pool["has_future_lesion"]]["leaf_UID"]:
        selected_uids.add(uid)
    # 3. Ensure every unique plot in eligible pool has at least 2 representatives (preferring tier_ge5 & highest n_pre)
    pool_sorted = pool.sort_values(
        ["tier_ge5", "has_future_lesion", "n_pre_lesion_obs", "n_obs", "leaf_UID"],
        ascending=[False, False, False, False, True],
    )
    for plot_id, psub in pool_sorted.groupby("plot_UID"):
        for uid in psub["leaf_UID"].head(2):
            if len(selected_uids) < target_n:
                selected_uids.add(uid)
    # 4. Fill remaining slots up to target_n by priority score (all >=5 first, then >=3)
    for uid in pool_sorted["leaf_UID"]:
        if len(selected_uids) >= target_n:
            break
        selected_uids.add(uid)

    sdf["selected"] = sdf["leaf_UID"].isin(selected_uids)
    final_reasons = []
    for _, r in sdf.iterrows():
        if r["selected"]:
            final_reasons.append("selected")
        elif r["eligible_pool"]:
            final_reasons.append("not_selected_beyond_target_cap")
        else:
            final_reasons.append(r["pool_status_reason"])
    sdf["selection_status"] = final_reasons

    exclusions = sdf[~sdf["selected"]][
        ["leaf_UID", "plot_UID", "year", "n_obs", "n_pre_lesion_obs", "starts_zero_lesion", "has_future_lesion", "selection_status"]
    ].copy()
    return sdf, exclusions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--target-n", type=int, default=260)
    args = parser.parse_args()

    sdf = build_sequence_table(args.project_dir)
    sdf, exclusions = select_sequences(sdf, target_n=args.target_n)

    meta_out = args.project_dir / "data/processed/metadata"
    rep_out = args.project_dir / "reports"
    meta_out.mkdir(parents=True, exist_ok=True)
    rep_out.mkdir(parents=True, exist_ok=True)

    sdf.to_csv(meta_out / "sequence_metadata.csv", index=False)
    exclusions.to_csv(meta_out / "exclusions.csv", index=False)
    exclusions.to_csv(rep_out / "exclusion_report.csv", index=False)

    sel = sdf[sdf["selected"]]
    print(f"Total sequences in RDS: {len(sdf)}")
    print(f"Eligible pool (n_pre>=3, starts_zero, weather_14d, >=1 valid horizon): {int(sdf['eligible_pool'].sum())}")
    print(f"Selected sequences: {len(sel)} across {sel['plot_UID'].nunique()} unique plots")
    print("Selected by year:", sel["year"].value_counts().to_dict())
    print("Selected n_pre >= 5:", int((sel["n_pre_lesion_obs"] >= 5).sum()))
    print("Selected lesion-free controls:", int((~sel["has_future_lesion"]).sum()))
    print("Total pre-lesion observations in selected sequences:", int(sel["n_pre_lesion_obs"].sum()))
    print("Exclusion breakdown:", exclusions["selection_status"].value_counts().to_dict())


if __name__ == "__main__":
    main()
