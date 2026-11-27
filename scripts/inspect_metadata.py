"""
Metadata & Sequence Normalization Script
Project: Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction

Normalizes ETH 739194 experimental design, heading dates, and leaf-level longitudinal metadata,
and summarizes Pomegranate (Mendeley 8mcz3w2wxd) and Wheat UAV (Zenodo 22769969) metadata.
Does NOT generate synthetic labels or fabricate onset dates.
"""

import json
from pathlib import Path

import pandas as pd
import pyreadr


def normalize_eth_metadata(base: Path) -> dict:
    meta_raw = base / "data/raw/metadata/eth_739194"
    res_raw = base / "data/raw/longitudinal/eth_739194/processed/res/dataset_2023"
    out_meta = base / "data/processed/metadata"
    out_meta.mkdir(parents=True, exist_ok=True)

    exp = pd.read_csv(meta_raw / "experimental_design.csv")
    hd = pd.read_csv(meta_raw / "heading_date.csv")
    hd["hd_iso"] = pd.to_datetime(hd["hd"], errors="coerce").dt.strftime("%Y-%m-%d")

    leaf_df = pyreadr.read_r(str(res_raw / "data_leaf.rds"))[None]
    leaf_df["timestamp_utc_local"] = pd.to_datetime(leaf_df["timestamp"], errors="coerce")
    leaf_df["timestamp_iso"] = leaf_df["timestamp_utc_local"].dt.strftime("%Y-%m-%dT%H:%M:%S")
    leaf_df["year"] = leaf_df["timestamp_utc_local"].dt.year

    # Join plot-level experimental design & heading date onto leaf observations
    merged = leaf_df.merge(exp, on="plot_UID", how="left").merge(hd[["plot_UID", "hd_iso"]], on="plot_UID", how="left")
    merged.to_csv(out_meta / "eth_739194_leaf_observations_normalized.csv", index=False)

    # Export clean plot-level metadata table
    plot_meta = exp.merge(hd[["plot_UID", "hd_iso"]], on="plot_UID", how="left")
    plot_meta.to_csv(out_meta / "eth_739194_plots_normalized.csv", index=False)

    stats = {
        "experimental_design_rows": int(len(exp)),
        "experimental_design_missing": {k: int(v) for k, v in exp.isna().sum().items() if v > 0},
        "heading_date_rows": int(len(hd)),
        "heading_date_missing": int(hd["hd_iso"].isna().sum()),
        "leaf_observations_rows": int(len(merged)),
        "unique_leaf_UID": int(merged["leaf_UID"].nunique()),
        "unique_plot_UID_in_images": int(merged["plot_UID"].nunique()),
        "unmatched_plots": int(merged["trt"].isna().sum()),
        "treatments": {str(k): int(v) for k, v in merged.groupby("trt")["leaf_UID"].nunique().items()},
        "years": {str(k): int(v) for k, v in merged.groupby("year")["leaf_UID"].nunique().items()},
        "genotypes_imaged": int(merged["genotype_name"].nunique()),
    }
    return stats


def inspect_zenodo_22769969_metadata(base: Path) -> dict:
    ext = base / "data/extracted/longitudinal/zenodo_22769969"
    primary_csv = ext / "data/primary_feature_dataset.csv"
    long_csv = ext / "longitudinal/pooled_feature_table.csv"
    out = {}
    if primary_csv.exists():
        dfp = pd.read_csv(primary_csv)
        out["primary_rows"] = int(len(dfp))
        out["primary_cols"] = list(dfp.columns)
        out["primary_missing"] = int(dfp.isna().sum().sum())
    if long_csv.exists():
        dfl = pd.read_csv(long_csv)
        out["longitudinal_rows"] = int(len(dfl))
        out["longitudinal_cols"] = list(dfl.columns)[:15]
    else:
        # list longitudinal csv files
        lfiles = list((ext / "longitudinal").glob("*.csv")) if (ext / "longitudinal").exists() else []
        out["longitudinal_csvs"] = [f.name for f in lfiles]
        if lfiles:
            dfl = pd.read_csv(lfiles[0])
            out["sample_longitudinal_file"] = lfiles[0].name
            out["sample_longitudinal_shape"] = list(dfl.shape)
    return out


def inspect_pomegranate_metadata(base: Path) -> dict:
    pom_dir = base / "data/raw/longitudinal/mendeley_8mcz3w2wxd_pomegranate"
    xlsx_files = sorted(pom_dir.glob("week_*.xlsx"))
    total_rows = 0
    corrupted_date_files = []
    for xf in xlsx_files:
        xl = pd.ExcelFile(xf)
        for sh in xl.sheet_names:
            dfx = pd.read_excel(xf, sheet_name=sh)
            total_rows += len(dfx)
            if "date" in dfx.columns:
                sample_d = str(dfx["date"].iloc[0]) if len(dfx) > 0 else ""
                if "days" in sample_d or ":" not in sample_d:
                    corrupted_date_files.append(f"{xf.name}:{sh} -> {sample_d}")
    return {
        "weekly_xlsx_count": len(xlsx_files),
        "total_image_weather_rows": int(total_rows),
        "corrupted_excel_date_entries": corrupted_date_files[:15],
        "corrupted_excel_date_count": len(corrupted_date_files),
    }


def main():
    base = Path(__file__).resolve().parent.parent
    summary = {
        "eth_739194": normalize_eth_metadata(base),
        "zenodo_22769969": inspect_zenodo_22769969_metadata(base),
        "mendeley_8mcz3w2wxd_pomegranate": inspect_pomegranate_metadata(base),
    }
    out_path = base / "data/processed/metadata/metadata_audit_summary.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
