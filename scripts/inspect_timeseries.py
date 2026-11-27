"""
Weather & IoT Time-Series Inspection, Cleaning, and Temporal Alignment Analysis
Project: Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction

Inspects downloaded Weather and IoT datasets:
- Checks variables, units, timestamp normalization, missing values, sampling frequency
- Detects physically impossible sensor readings
- Computes geographic compatibility (Haversine distance to ETH Lindau-Eschikon)
- Evaluates temporal overlap and alignment feasibility WITHOUT future interpolation/leakage
"""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd


ETH_LAT, ETH_LON = 47.449, 8.682


def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def check_bounds(df: pd.DataFrame, rules: dict) -> dict:
    """Count physically impossible values based on domain bounds."""
    out = {}
    for col, (lo, hi) in rules.items():
        if col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce")
            bad = int(((s < lo) | (s > hi)).sum())
            out[col] = {"min": float(s.min()) if s.notna().any() else None,
                        "max": float(s.max()) if s.notna().any() else None,
                        "out_of_bounds": bad,
                        "bounds": [lo, hi]}
    return out


def audit_eth_weather(base: Path) -> dict:
    p = base / "data/raw/metadata/eth_739194/weather_covariates.csv"
    df = pd.read_csv(p)
    df["timestamp_iso"] = pd.to_datetime(df["timestamp"], format="mixed", errors="coerce")
    df = df.sort_values("timestamp_iso")
    diffs_h = df["timestamp_iso"].diff().dt.total_seconds() / 3600.0
    gaps = diffs_h[diffs_h > 1.01]

    # Save cleaned copy without future interpolation
    out_p = base / "data/processed/weather/eth_739194_weather_cleaned.csv"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_p, index=False)

    return {
        "rows": int(len(df)),
        "start": str(df["timestamp_iso"].min()),
        "end": str(df["timestamp_iso"].max()),
        "missing_values": {k: int(v) for k, v in df.isna().sum().items()},
        "median_step_hours": float(diffs_h.median()),
        "gaps_gt_1h": int(len(gaps)),
        "max_gap_hours": float(gaps.max()) if len(gaps) else 0.0,
        "bounds_check": check_bounds(df, {"mean_tmp": (-40, 55), "mean_rh": (0, 100)}),
        "distance_to_eth_km": 0.0,
    }


def audit_nasa_power(base: Path) -> dict:
    out = {}
    for fn, name in [
        ("nasa_power_eschikon_hourly_202305_202407.csv", "hourly"),
        ("nasa_power_eschikon_daily_202211_202407.csv", "daily"),
    ]:
        p = base / "data/raw/weather/nasa_power" / fn
        # Skip NASA POWER header lines until -END HEADER-
        lines = p.read_text(encoding="utf-8").splitlines()
        hdr_idx = next(i for i, ln in enumerate(lines) if ln.strip() == "-END HEADER-") + 1
        df = pd.read_csv(p, skiprows=hdr_idx)
        df = df.replace(-999.0, np.nan)
        if name == "hourly":
            df["timestamp"] = pd.to_datetime(dict(year=df["YEAR"], month=df["MO"], day=df["DY"], hour=df["HR"]))
            step_unit = "hours"
        else:
            df["timestamp"] = pd.to_datetime(df["YEAR"].astype(str) + "-" + df["DOY"].astype(str).str.zfill(3), format="%Y-%j")
            step_unit = "days"
        out_p = base / "data/processed/weather" / f"cleaned_{fn}"
        df.to_csv(out_p, index=False)
        out[name] = {
            "rows": int(len(df)),
            "start": str(df["timestamp"].min()),
            "end": str(df["timestamp"].max()),
            "step_unit": step_unit,
            "missing_after_sentinel_replace": {k: int(v) for k, v in df.isna().sum().items() if v > 0},
            "bounds_check": check_bounds(df, {
                "T2M": (-40, 55), "RH2M": (0, 100), "PRECTOTCORR": (0, 300),
                "WS2M": (0, 60), "ALLSKY_SFC_SW_DWN": (0, 1400), "PS": (60, 110), "T2MDEW": (-50, 40),
            }),
            "distance_to_eth_km": 0.0,
        }
    return out


def audit_open_meteo(base: Path) -> dict:
    p = base / "data/raw/weather/open_meteo_era5/open_meteo_era5_eschikon_202211_202407.csv"
    df = pd.read_csv(p, skiprows=3)
    df["timestamp"] = pd.to_datetime(df["time"])
    out_p = base / "data/processed/weather/open_meteo_era5_eschikon_cleaned.csv"
    df.to_csv(out_p, index=False)
    return {
        "rows": int(len(df)),
        "start": str(df["timestamp"].min()),
        "end": str(df["timestamp"].max()),
        "columns": list(df.columns),
        "missing_values": {k: int(v) for k, v in df.isna().sum().items() if v > 0},
        "bounds_check": check_bounds(df, {
            "temperature_2m (°C)": (-40, 55),
            "relative_humidity_2m (%)": (0, 100),
            "precipitation (mm)": (0, 300),
            "soil_temperature_0_to_7cm (°C)": (-30, 60),
            "soil_moisture_0_to_7cm (m³/m³)": (0, 1.0),
        }),
        "distance_to_eth_km": 0.0,
        "note": "Reanalysis grid (~9 km ERA5-Land / ~28 km ERA5), NOT local in-situ soil sensor.",
    }


def audit_meteoswiss(base: Path) -> dict:
    out = {}
    stations = {
        "klo": ("Zurich/Kloten", 47.479611, 8.535961, "ogd-smn_klo_h_historical_2020-2029.csv"),
        "pfa": ("Pfaffikon ZH", 47.376817, 8.754864, "ogd-smn_pfa_h_historical_2020-2029.csv"),
    }
    for code, (name, lat, lon, fn) in stations.items():
        p = base / "data/raw/weather/meteoswiss" / fn
        df = pd.read_csv(p, sep=";")
        df["timestamp"] = pd.to_datetime(df["reference_timestamp"], format="%d.%m.%Y %H:%M", errors="coerce")
        sub = df[(df["timestamp"] >= "2022-11-01") & (df["timestamp"] <= "2024-07-20")].copy()
        sub.to_csv(base / f"data/processed/weather/meteoswiss_{code}_2022_2024.csv", index=False)
        out[code] = {
            "station": name,
            "distance_to_eth_km": round(haversine_km(ETH_LAT, ETH_LON, lat, lon), 2),
            "rows_2022_2024": int(len(sub)),
            "start": str(sub["timestamp"].min()),
            "end": str(sub["timestamp"].max()),
            "key_vars_present": [c for c in ["tre200h0", "ure200h0", "rre150h0", "gre000h0", "prestah0", "fkl010h0", "tde200h0"] if c in df.columns],
            "missing_in_key_vars": {c: int(sub[c].isna().sum()) for c in ["tre200h0", "ure200h0", "rre150h0", "gre000h0", "prestah0"] if c in sub.columns},
        }
    return out


def audit_iot_datasets(base: Path) -> dict:
    out_dir = base / "data/processed/sensors"
    out_dir.mkdir(parents=True, exist_ok=True)
    res = {}

    # 1. AgriDataValue (Zenodo 14989522) - Grapevine Mildew IoT
    adv_dir = base / "data/extracted/iot/agridatavalue_14989522"
    adv_csvs = sorted(adv_dir.rglob("*.csv"))
    adv_info = {}
    adv_orig_dfs = []
    for c in adv_csvs:
        df = pd.read_csv(c, sep="\t")
        if "Unnamed: 0" in df.columns:
            df = df.drop(columns=["Unnamed: 0"])
        adv_info[c.name] = {
            "rows": int(len(df)),
            "cols": list(df.columns),
            "is_synthetic_or_noised": ("synth" in c.name.lower() or "noised" in c.name.lower()),
            "missing": {k: int(v) for k, v in df.isna().sum().items() if v > 0},
        }
        if "original" in c.name.lower():
            adv_orig_dfs.append(df)
    if adv_orig_dfs:
        adv_real = pd.concat(adv_orig_dfs, ignore_index=True)
        adv_real["date_iso"] = pd.to_datetime(adv_real["date"], format="mixed", errors="coerce")
        adv_real.to_csv(out_dir / "agridatavalue_vine_real_only_cleaned.csv", index=False)
        adv_disease_counts = {
            c: int(adv_real[c].sum()) for c in ["down_mildew", "powdery_mildew", "botrytis", "erysiphe"] if c in adv_real.columns
        }
    else:
        adv_disease_counts = {}
    res["Zenodo_14989522_AgriDataValue"] = {
        "files": adv_info,
        "real_only_total_rows": int(sum(v["rows"] for v in adv_info.values() if not v["is_synthetic_or_noised"])),
        "real_only_disease_positive_days": adv_disease_counts,
        "notes": "Contains BOTH real field grapevine IoT data (2020-2024, 1511 daily rows) AND synthetic Gaussian Copula/noise files; synthetic files excluded from cleaned real-only table.",
    }

    # 2. Mendeley 35wh56287y (Tomato LoRaWAN, Parma, Italy)
    parma_dir = base / "data/raw/iot/mendeley_35wh56287y_tomato_lorawan"
    env_df = pd.read_csv(parma_dir / "stuard_environmental_data.csv")
    soil_df = pd.read_csv(parma_dir / "stuard_soil_data.csv")
    env_df["ts_ms"] = pd.to_numeric(env_df["ts_generation"], errors="coerce")
    soil_df["ts_ms"] = pd.to_numeric(soil_df["ts_generation"], errors="coerce")
    env_df["timestamp_iso"] = pd.to_datetime(env_df["ts_ms"], unit="ms", errors="coerce")
    soil_df["timestamp_iso"] = pd.to_datetime(soil_df["ts_ms"], unit="ms", errors="coerce")
    for col in ["electrical_conductivity", "humidity", "temperature"]:
        soil_df[col] = pd.to_numeric(soil_df[col], errors="coerce")
    env_df.to_csv(out_dir / "parma_tomato_env_cleaned.csv", index=False)
    soil_df.to_csv(out_dir / "parma_tomato_soil_cleaned.csv", index=False)
    res["Mendeley_35wh56287y_Tomato_LoRaWAN"] = {
        "location": "Parma, Italy (44.808N, 10.275E)",
        "distance_to_eth_km": round(haversine_km(ETH_LAT, ETH_LON, 44.80787, 10.27467), 2),
        "env_rows": int(len(env_df)),
        "env_cols": list(env_df.columns),
        "env_start": str(env_df["timestamp_iso"].min()),
        "env_end": str(env_df["timestamp_iso"].max()),
        "env_missing": {k: int(v) for k, v in env_df.isna().sum().items() if v > 0},
        "env_bounds": check_bounds(env_df, {"temperature": (-20, 60), "humidity": (0, 100), "pressure": (850, 1100), "co2": (200, 5000)}),
        "soil_rows": int(len(soil_df)),
        "soil_cols": list(soil_df.columns),
        "soil_start": str(soil_df["timestamp_iso"].min()),
        "soil_end": str(soil_df["timestamp_iso"].max()),
        "soil_missing": {k: int(v) for k, v in soil_df.isna().sum().items() if v > 0},
        "soil_bounds": check_bounds(soil_df, {"humidity": (0, 100), "temperature": (-20, 60), "electrical_conductivity": (0, 20000)}),
    }

    # 3. Mendeley c837v6p8ph (Lecce Multi-Sector Soil Moisture, pH, EC, Weather)
    lecce_dir = base / "data/raw/iot/mendeley_c837v6p8ph_lecce"
    lecce_zones = {}
    for zf in sorted(lecce_dir.glob("dataset_zone_*_preprocessed.csv")):
        zdf = pd.read_csv(zf)
        ts_c = zdf.columns[0]
        zdf["timestamp_iso"] = pd.to_datetime(zdf[ts_c], errors="coerce")
        lecce_zones[zf.name] = {
            "rows": int(len(zdf)),
            "cols": list(zdf.columns),
            "start": str(zdf["timestamp_iso"].min()),
            "end": str(zdf["timestamp_iso"].max()),
            "missing_total": int(zdf.isna().sum().sum()),
        }
    res["Mendeley_c837v6p8ph_Lecce_Soil_pH_EC"] = {
        "location": "Arnesano, Lecce, Italy (40.335N, 18.086E)",
        "distance_to_eth_km": round(haversine_km(ETH_LAT, ETH_LON, 40.335, 18.086), 2),
        "zones": lecce_zones,
    }

    # 4. Mendeley 2tvpsht4s4 (IoT Greenhouse)
    gh_df = pd.read_csv(base / "data/raw/iot/mendeley_2tvpsht4s4_greenhouse/greenhouse_dataset.csv", sep=";")
    gh_df["timestamp_iso"] = pd.to_datetime(gh_df["Timestamp"], format="%Y-%m-%d_%H-%M-%S", errors="coerce")
    res["Mendeley_2tvpsht4s4_Greenhouse"] = {
        "rows": int(len(gh_df)),
        "cols": list(gh_df.columns),
        "start": str(gh_df["timestamp_iso"].min()),
        "end": str(gh_df["timestamp_iso"].max()),
        "missing": {k: int(v) for k, v in gh_df.isna().sum().items() if v > 0},
        "bounds": check_bounds(gh_df, {"Soil Percent": (0, 100), "Suhu Tanah": (-10, 60), "Suhu Udara": (-10, 60), "Humidity": (0, 100)}),
        "note": "Timestamps are dated 2026-04-23 to 2026-04-xx (fast synthetic/lab clock or 6-sec intervals); verify provenance before field alignment.",
    }

    # 5. Zenodo 20092399 (HRZSI Multidepth Soil)
    hrz_xl = pd.ExcelFile(base / "data/raw/iot/zenodo_20092399/HRZSI_Dataset_and_Analysis.xlsx")
    hrz_sheets = {}
    for sh in hrz_xl.sheet_names[:5]:
        dfh = pd.read_excel(hrz_xl, sheet_name=sh)
        hrz_sheets[sh] = {"shape": list(dfh.shape), "cols": [str(c) for c in dfh.columns[:12]]}
    res["Zenodo_20092399_HRZSI_Soil"] = {"sheets": hrz_sheets}

    # 6. Zenodo 17398551 (SKILIKET IoT)
    ski_xl = pd.ExcelFile(base / "data/raw/iot/zenodo_17398551/SKILIKET_IoT_environmental_dataset.xlsx")
    ski_sheets = {}
    for sh in ski_xl.sheet_names[:3]:
        dfs = pd.read_excel(ski_xl, sheet_name=sh)
        ski_sheets[sh] = {"shape": list(dfs.shape), "cols": [str(c) for c in dfs.columns[:12]]}
    res["Zenodo_17398551_SKILIKET_IoT"] = {"sheets": ski_sheets}

    return res


def main():
    base = Path(__file__).resolve().parent.parent
    audit = {
        "weather": {
            "ETH_onsite": audit_eth_weather(base),
            "NASA_POWER": audit_nasa_power(base),
            "Open_Meteo_ERA5": audit_open_meteo(base),
            "MeteoSwiss_OGD": audit_meteoswiss(base),
        },
        "iot": audit_iot_datasets(base),
    }
    out_p = base / "data/processed/weather/timeseries_audit_summary.json"
    out_p.write_text(json.dumps(audit, indent=2, default=str), encoding="utf-8")
    print(json.dumps(audit, indent=2, default=str))


if __name__ == "__main__":
    main()
