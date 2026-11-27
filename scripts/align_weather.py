"""
Leak-Free Historical Weather Alignment Script (Work 02)
Project: Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Risk Forecasting

Aligns ETH on-site weather_covariates.csv (hourly mean_tmp, mean_rh in UTC) and
cross-referenced MeteoSwiss KLO hourly observations (precip, solar radiation, dew point,
pressure, wind speed) to each sample's t0_utc using strictly causal completed hours:
  - 7-day window:  [floor(t0_utc, 'h') - 168h, floor(t0_utc, 'h') - 1h] (168 hourly rows)
  - 14-day window: [floor(t0_utc, 'h') - 336h, floor(t0_utc, 'h') - 1h] (336 hourly rows)

No future weather observations (> or == floor(t0_utc, 'h')) are ever included.
Missing values are explicitly preserved and flagged rather than silently filled.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def load_weather_sources(base: Path) -> pd.DataFrame:
    eth_w = pd.read_csv(base / "data/raw/metadata/eth_739194/weather_covariates.csv")
    eth_w["timestamp_utc"] = pd.to_datetime(eth_w["timestamp"], format="mixed")
    eth_w = eth_w.drop_duplicates(subset=["timestamp_utc"]).sort_values("timestamp_utc")
    eth_w = eth_w[["timestamp_utc", "mean_tmp", "mean_rh"]].rename(
        columns={"mean_tmp": "eth_temp_c", "mean_rh": "eth_rh_pct"}
    )

    klo_w = pd.read_csv(base / "data/processed/weather/meteoswiss_klo_2022_2024.csv")
    klo_w["timestamp_utc"] = pd.to_datetime(klo_w["timestamp"])
    klo_w = klo_w.drop_duplicates(subset=["timestamp_utc"]).sort_values("timestamp_utc")
    klo_cols = {
        "tre200h0": "klo_temp_c",
        "ure200h0": "klo_rh_pct",
        "tde200h0": "klo_dewpt_c",
        "rre150h0": "klo_precip_mm",
        "gre000h0": "klo_solar_wm2",
        "prestah0": "klo_pressure_hpa",
        "fkl010h0": "klo_wind_ms",
    }
    keep = ["timestamp_utc"] + [c for c in klo_cols if c in klo_w.columns]
    klo_w = klo_w[keep].rename(columns=klo_cols)

    # Outer merge on complete hourly grid from min to max
    full_idx = pd.date_range(eth_w["timestamp_utc"].min(), eth_w["timestamp_utc"].max(), freq="1h")
    grid = pd.DataFrame({"timestamp_utc": full_idx})
    merged = grid.merge(eth_w, on="timestamp_utc", how="left").merge(klo_w, on="timestamp_utc", how="left")
    merged["is_missing_eth_temp"] = merged["eth_temp_c"].isna().astype(int)
    merged["is_missing_eth_rh"] = merged["eth_rh_pct"].isna().astype(int)
    merged = merged.set_index("timestamp_utc")
    return merged


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args()

    base = args.project_dir
    samples = pd.read_csv(base / "data/processed/metadata/samples_base.csv")
    weather = load_weather_sources(base)

    w7_dir = base / "data/processed/weather/weather_7d"
    w14_dir = base / "data/processed/weather/weather_14d"
    w7_dir.mkdir(parents=True, exist_ok=True)
    w14_dir.mkdir(parents=True, exist_ok=True)

    align_rows = []
    w7_paths = []
    w14_paths = []

    for _, row in samples.iterrows():
        sid = row["sample_id"]
        t0_utc = pd.to_datetime(row["t0_utc"])
        # Strictly causal end hour: last completed hour strictly BEFORE floor(t0_utc, 'h')
        end_hr = t0_utc.floor("h") - pd.Timedelta(hours=1)
        start_7d = end_hr - pd.Timedelta(hours=167)   # 168 hourly rows inclusive
        start_14d = end_hr - pd.Timedelta(hours=335)  # 336 hourly rows inclusive

        w14 = weather.loc[start_14d:end_hr].copy()
        w14.insert(0, "hours_before_t0", ((w14.index - t0_utc).total_seconds() / 3600.0).round(3))
        w14 = w14.reset_index()
        w14["timestamp_utc"] = w14["timestamp_utc"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")

        w7 = w14.iloc[-168:].copy()

        rel7 = f"data/processed/weather/weather_7d/{sid}.csv"
        rel14 = f"data/processed/weather/weather_14d/{sid}.csv"
        w7.to_csv(base / rel7, index=False)
        w14.to_csv(base / rel14, index=False)

        w7_paths.append(rel7)
        w14_paths.append(rel14)

        align_rows.append({
            "sample_id": sid,
            "leaf_UID": row["leaf_UID"],
            "plot_UID": row["plot_UID"],
            "t0": row["t0"],
            "t0_utc": row["t0_utc"],
            "window_start_7d_utc": start_7d.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "window_start_14d_utc": start_14d.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "window_end_utc": end_hr.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "rows_7d": len(w7),
            "rows_14d": len(w14),
            "missing_eth_7d": int(w7["is_missing_eth_temp"].sum() + w7["is_missing_eth_rh"].sum()),
            "missing_eth_14d": int(w14["is_missing_eth_temp"].sum() + w14["is_missing_eth_rh"].sum()),
            "missing_klo_14d": int(w14[[c for c in w14.columns if c.startswith("klo_")]].isna().sum().sum()),
            "weather_valid": (len(w7) == 168 and len(w14) == 336 and int(w14["is_missing_eth_temp"].sum()) == 0 and int(w14["is_missing_eth_rh"].sum()) == 0),
        })

    samples["weather_7d_path"] = w7_paths
    samples["weather_14d_path"] = w14_paths
    samples.to_csv(base / "data/processed/metadata/samples_weather.csv", index=False)

    align_df = pd.DataFrame(align_rows)
    align_df.to_csv(base / "data/processed/metadata/weather_alignment.csv", index=False)

    print(f"Aligned weather windows for {len(align_df)} samples.")
    print(f"Valid 7d (168h) & 14d (336h) with 0 missing on-site ETH values: {int(align_df['weather_valid'].sum())} / {len(align_df)}")
    print(f"Total missing KLO cells across all 14d windows: {int(align_df['missing_klo_14d'].sum())}")


if __name__ == "__main__":
    main()
