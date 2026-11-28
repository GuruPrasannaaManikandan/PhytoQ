"""Phase 6 Part B3 & Part D (`P6-B3`, `P6-D-01`): Independent Reconstruction of Raw Masks, Biology, & Temporal Bounds.

Reads strictly from `samples.csv`, `data_leaf.rds`, raw processed masks (`data/processed/rgb/masks/*.png`),
and hourly weather CSVs (`weather_7d/*.csv` and `weather_14d/*.csv`) — never reading Phase 5 cohort manifests!
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[3]
P6_RES = ROOT / "docs/phase6/results"

STRUCT8 = np.ones((3, 3), dtype=int)


def scan_mask_independent(args: tuple[str, Path]) -> dict:
    sid, mpath = args
    with Image.open(mpath) as mk:
        arr = np.asarray(mk)
        if arr.ndim == 3:
            arr = arr[:, :, 0]
    vals, cnts = np.unique(arr, return_counts=True)
    cmap = {int(v): int(c) for v, c in zip(vals, cnts)}
    known = {0, 42, 85, 127, 170, 212, 255}
    n_other = sum(c for v, c in cmap.items() if v not in known)

    m85 = arr == 85
    n85 = cmap.get(85, 0)
    max_cc_85 = 0
    survives_symtracker_no_poly = False
    if n85 > 0:
        lbl, _ = ndimage.label(m85, structure=STRUCT8)
        sizes = np.bincount(lbl.ravel())[1:]
        max_cc_85 = int(sizes.max()) if len(sizes) else 0

        # Exact SymptomTracker.py L176-232 morphology without ROI polygon
        keep1 = (np.bincount(lbl.ravel()) >= 500)
        keep1[0] = False
        f = keep1[lbl]
        if f.any():
            f = ndimage.binary_dilation(f, structure=STRUCT8, iterations=2)
            f = ndimage.binary_erosion(f, structure=STRUCT8, iterations=2)
            f = ndimage.binary_erosion(f, structure=STRUCT8, iterations=1)
            f = ndimage.binary_dilation(f, structure=STRUCT8, iterations=1)
            lbl2, _ = ndimage.label(f, structure=STRUCT8)
            sz2 = np.bincount(lbl2.ravel())[1:]
            if len(sz2) and sz2.max() >= 1000:
                survives_symtracker_no_poly = True

    return {
        "sample_id": sid,
        "total_px": int(arr.size),
        "n0": cmap.get(0, 0),
        "n42": cmap.get(42, 0),
        "n85": n85,
        "n127": cmap.get(127, 0),
        "n170": cmap.get(170, 0),
        "n212": cmap.get(212, 0),
        "n255": cmap.get(255, 0),
        "n_other": n_other,
        "n85_max_cc": max_cc_85,
        "survives_symtracker_no_poly": survives_symtracker_no_poly,
    }


def check_weather_file_independent(args: tuple[str, str, str, str]) -> dict:
    sid, t0_utc_str, w7_rel, w14_rel = args
    t0_utc = pd.to_datetime(t0_utc_str)
    exp_end = t0_utc.floor("h") - pd.Timedelta(hours=1)
    errs = 0
    for rel, n_exp in ((w7_rel, 168), (w14_rel, 336)):
        dfw = pd.read_csv(ROOT / rel)
        if len(dfw) != n_exp:
            errs += 1
            continue
        ts = pd.to_datetime(dfw["timestamp_utc"]).dt.tz_localize(None)
        if ts.iloc[-1] != exp_end:
            errs += 1
        if not np.all(dfw["hours_before_t0"].to_numpy() < 0):
            errs += 1
        diffs = ts.diff().dropna()
        if not (diffs == pd.Timedelta(hours=1)).all():
            errs += 1
        # Check if KLO has NaNs
        klo_nans = int(dfw[[c for c in dfw.columns if c.startswith("klo_")]].isna().sum().sum())
        eth_nans = int(dfw[["eth_temp_c", "eth_rh_pct"]].isna().sum().sum())
        if rel == w14_rel:
            klo14_nan = klo_nans
            eth14_nan = eth_nans
    return {"sid": sid, "errs": errs, "klo14_nan": klo14_nan, "eth14_nan": eth14_nan}


def run_part_bd_independent() -> None:
    P6_RES.mkdir(parents=True, exist_ok=True)
    samples = pd.read_csv(
        ROOT / "data/processed/metadata/samples.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )

    # 1. Independently scan all 1,628 processed PNG masks
    tasks = [(str(r["sample_id"]), ROOT / str(r["mask_path"])) for _, r in samples.iterrows()]
    with ThreadPoolExecutor(max_workers=8) as ex:
        mrows = list(ex.map(scan_mask_independent, tasks))
    mdf = pd.DataFrame(mrows)
    df = samples.merge(mdf, on="sample_id", how="one_to_one" if False else "inner", validate="one_to_one")
    assert len(df) == len(samples)

    # 2. Check RDS cross-reference if pyreadr available
    rds_checks = {}
    try:
        import pyreadr
        rds23 = pyreadr.read_r(str(ROOT / "data/raw/longitudinal/eth_739194/processed/res/dataset_2023/data_leaf.rds"))[None]
        rds_checks["rds_rows"] = int(len(rds23))
        rds_checks["rds_years"] = {str(k): int(v) for k, v in pd.to_datetime(rds23["timestamp"]).dt.year.value_counts().items()}
        rds23["sid"] = rds23["leaf_UID"].astype(str) + "__" + rds23["file_id"].astype(str).str.replace(".txt", "", regex=False).str.slice(0, 15)
        sub_r = rds23[rds23["sid"].isin(set(df["sample_id"]))].copy()
        m_r = df.merge(sub_r, left_on="sample_id", right_on="sid", how="inner")
        # Verify n_lesion == 0 in RDS and placl parity
        rds_checks["matched_in_rds"] = int(len(m_r))
        rds_checks["max_rds_n_lesion_among_samples"] = int(m_r["n_lesion"].max())
        rds_checks["placl_zero_and_n85_gt0"] = int(((m_r["placl"] == 0) & (m_r["n85"] > 0)).sum())
        rds_checks["n85_gt0_and_placl_gt0"] = int(((m_r["n85"] > 0) & (m_r["placl"] > 0)).sum())
    except Exception as exc:
        rds_checks["error"] = str(exc)

    # 3. Independently verify weather causality across all 1,628 * 2 files
    w_tasks = [(str(r["sample_id"]), str(r["t0_utc"]), str(r["weather_7d_path"]), str(r["weather_14d_path"])) for _, r in df.iterrows()]
    with ThreadPoolExecutor(max_workers=8) as ex:
        wrows = list(ex.map(check_weather_file_independent, w_tasks))
    wdf = pd.DataFrame(wrows)

    # 4. Reconstruct strict cohorts independently
    coh_A = df["n_lesion_at_t0"] == 0
    coh_B = coh_A & (df["n85"] == 0)
    coh_C1 = coh_B & (df["n_rust_at_t0"] == 0) & (df["n_pycn_at_t0"] == 0) & (df["n212"] == 0) & (df["n255"] == 0)
    coh_C2 = coh_C1 & (df["n127"] == 0) & (df["n170"] == 0)
    coh_D = coh_A & (df["n85"] > 0)
    coh_D1 = coh_D & (df["n85_max_cc"] < 500)
    coh_D2 = coh_D & (df["n85_max_cc"] >= 500) & (df["n85_max_cc"] < 1000)
    coh_D3 = coh_D & (df["n85_max_cc"] >= 1000)

    # Check if ANY Cohort B/C sample has nonzero placl_at_t0 or nonzero la_damaged
    b_check = {
        "n85_sum": int(df.loc[coh_B, "n85"].sum()),
        "n127_gt0": int((df.loc[coh_B, "n127"] > 0).sum()),
        "n255_gt0": int((df.loc[coh_B, "n255"] > 0).sum()),
        "n_rust_gt0": int((df.loc[coh_B, "n_rust_at_t0"] > 0).sum()),
        "n_pycn_gt0": int((df.loc[coh_B, "n_pycn_at_t0"] > 0).sum()),
        "placl_gt0": int((df.loc[coh_B, "placl_at_t0"] > 0).sum()),
        "la_damaged_f_gt0": int((df.loc[coh_B, "la_damaged_f_at_t0"] > 0).sum()),
    }
    c2_check = {
        "n85_sum": int(df.loc[coh_C2, "n85"].sum()),
        "n127_sum": int(df.loc[coh_C2, "n127"].sum()),
        "n170_sum": int(df.loc[coh_C2, "n170"].sum()),
        "n212_sum": int(df.loc[coh_C2, "n212"].sum()),
        "n255_sum": int(df.loc[coh_C2, "n255"].sum()),
        "n_rust_sum": int(df.loc[coh_C2, "n_rust_at_t0"].sum()),
        "n_pycn_sum": int(df.loc[coh_C2, "n_pycn_at_t0"].sum()),
        "placl_gt0": int((df.loc[coh_C2, "placl_at_t0"] > 0).sum()),
        "la_damaged_f_gt0": int((df.loc[coh_C2, "la_damaged_f_at_t0"] > 0).sum()),
    }

    # 5. Reconstruct temporal metrics independently
    df["t0_dt"] = pd.to_datetime(df["t0"])
    first_les = pd.to_datetime(df["first_lesion_timestamp"], errors="coerce")
    # Independent check of days_until_first_lesion vs t0_dt
    dt_recalc = (first_les - df["t0_dt"]).dt.total_seconds() / 86400.0
    dt_orig = pd.to_numeric(df["days_until_first_lesion"], errors="coerce")
    max_dt_diff = float(np.nanmax(np.abs(dt_recalc - dt_orig)))

    # Independent check of horizon labels and right censoring
    censor_mismatches = 0
    has_les = df["has_future_lesion"].astype(bool)
    dt_end = pd.to_numeric(df["days_until_seq_end"], errors="coerce")
    for h_col, h_d in (("label_H3", 3.0), ("label_H5", 5.0), ("label_H7", 7.0)):
        y = df[h_col]
        p = has_les & (dt_orig > 0) & (dt_orig <= h_d)
        n = (has_les & (dt_orig > h_d)) | ((~has_les) & (dt_end >= h_d))
        na = ~(p | n)
        censor_mismatches += int((p & (y != 1)).sum() + (n & (y != 0)).sum() + (na & y.notna()).sum())

    # Inter-obs intervals and last-zero-to-first-lesion intervals
    inter_obs = []
    seq_order_errs = 0
    for lid, grp in df.sort_values("t0_dt").groupby("leaf_UID"):
        if grp["split"].nunique() != 1:
            seq_order_errs += 1
        ts = grp["t0_dt"].tolist()
        for i in range(1, len(ts)):
            inter_obs.append((ts[i] - ts[i - 1]).total_seconds() / 3600.0)

    last_zero_h = (df[has_les].groupby("leaf_UID")["days_until_first_lesion"].apply(lambda s: pd.to_numeric(s).min() * 24.0)).to_numpy()

    def stats_for(mask: pd.Series) -> dict:
        s = df[mask]
        h3 = s["label_H3"].dropna()
        h5 = s["label_H5"].dropna()
        h7 = s["label_H7"].dropna()
        return {
            "N": int(len(s)),
            "leaves": int(s["leaf_UID"].nunique()),
            "plots": int(s["plot_UID"].nunique()),
            "H3_valid": int(len(h3)),
            "H3_pos": int((h3 == 1).sum()),
            "H3_rate": round(float((h3 == 1).mean()), 4),
            "H5_valid": int(len(h5)),
            "H5_pos": int((h5 == 1).sum()),
            "H5_rate": round(float((h5 == 1).mean()), 4),
            "H7_valid": int(len(h7)),
            "H7_pos": int((h7 == 1).sum()),
            "H7_rate": round(float((h7 == 1).mean()), 4),
            "median_dt_days": round(float(pd.to_numeric(s["days_until_first_lesion"], errors="coerce").median()), 3),
        }

    out = {
        "samples_total": int(len(df)),
        "leaves_total": int(df["leaf_UID"].nunique()),
        "plots_total": int(df["plot_UID"].nunique()),
        "pixel_totals": {
            "total_pixels": int(df["total_px"].sum()),
            "n0": int(df["n0"].sum()),
            "n42": int(df["n42"].sum()),
            "n85": int(df["n85"].sum()),
            "n127": int(df["n127"].sum()),
            "n170": int(df["n170"].sum()),
            "n212": int(df["n212"].sum()),
            "n255": int(df["n255"].sum()),
            "n_other": int(df["n_other"].sum()),
        },
        "d3_survives_symtracker_no_poly_count": int(df.loc[coh_D3, "survives_symtracker_no_poly"].sum()),
        "all_survives_symtracker_no_poly_count": int(df["survives_symtracker_no_poly"].sum()),
        "cohorts": {
            "Cohort_A": stats_for(coh_A),
            "Cohort_B": stats_for(coh_B),
            "Cohort_C1": stats_for(coh_C1),
            "Cohort_C2": stats_for(coh_C2),
            "Cohort_D": stats_for(coh_D),
            "Cohort_D1": stats_for(coh_D1),
            "Cohort_D2": stats_for(coh_D2),
            "Cohort_D3": stats_for(coh_D3),
        },
        "cohort_B_purity_checks": b_check,
        "cohort_C2_purity_checks": c2_check,
        "rds_verification": rds_checks,
        "weather_verification": {
            "files_checked": int(len(wdf) * 2),
            "error_count": int(wdf["errs"].sum()),
            "klo14_total_nans": int(wdf["klo14_nan"].sum()),
            "eth14_total_nans": int(wdf["eth14_nan"].sum()),
        },
        "temporal_verification": {
            "n_leaves_future_lesion": int(df[has_les]["leaf_UID"].nunique()),
            "n_leaves_right_censored": int(df[~has_les]["leaf_UID"].nunique()),
            "max_dt_recalc_diff_days": max_dt_diff,
            "horizon_censor_mismatches": censor_mismatches,
            "seq_split_errors": seq_order_errs,
            "inter_obs_h": {
                "p10": round(float(np.percentile(inter_obs, 10)), 2),
                "median": round(float(np.median(inter_obs)), 2),
                "mean": round(float(np.mean(inter_obs)), 2),
                "p90": round(float(np.percentile(inter_obs, 90)), 2),
                "max": round(float(np.max(inter_obs)), 2),
            },
            "last_zero_to_lesion_h": {
                "n": int(len(last_zero_h)),
                "min": round(float(np.min(last_zero_h)), 4),
                "p10": round(float(np.percentile(last_zero_h, 10)), 2),
                "median": round(float(np.median(last_zero_h)), 2),
                "mean": round(float(np.mean(last_zero_h)), 2),
                "p90": round(float(np.percentile(last_zero_h, 90)), 2),
                "max": round(float(np.max(last_zero_h)), 2),
            },
            "sub12h_count": int((dt_orig < 0.5).sum()),
            "sub1h_count": int((dt_orig < 1.0 / 24.0).sum()),
        },
    }

    (P6_RES / "p6_bd_independent_data_biology.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    # Also save independently computed cohort dataframe for B1/B2 scripts (avoiding reading Phase 5 manifest!)
    df_out = df.drop(columns=["t0_dt"]).copy()
    df_out["p6_cohort_B"] = coh_B.to_numpy()
    df_out["p6_cohort_C1"] = coh_C1.to_numpy()
    df_out["p6_cohort_C2"] = coh_C2.to_numpy()
    df_out.to_csv(P6_RES / "p6_independent_samples_with_masks.csv", index=False)

    print("Part B3/D Independent Verification Summary:")
    print(f"  Samples={out['samples_total']}, Leaves={out['leaves_total']}, Plots={out['plots_total']}, n_other={out['pixel_totals']['n_other']}")
    print(f"  Cohort B: N={out['cohorts']['Cohort_B']['N']}, H3+={out['cohorts']['Cohort_B']['H3_rate']}, Cohort C2: N={out['cohorts']['Cohort_C2']['N']}, H3+={out['cohorts']['Cohort_C2']['H3_rate']}")
    print(f"  D3 survives SymptomTracker (no polygon): {out['d3_survives_symtracker_no_poly_count']} / {out['cohorts']['Cohort_D3']['N']} (all={out['all_survives_symtracker_no_poly_count']})")
    print(f"  RDS check: {out['rds_verification']}")
    print(f"  Weather errors={out['weather_verification']['error_count']} (KLO NaNs={out['weather_verification']['klo14_total_nans']}, ETH NaNs={out['weather_verification']['eth14_total_nans']})")
    print(f"  Censoring mismatches={censor_mismatches}, dt_diff={max_dt_diff:.2e}, gap median={out['temporal_verification']['last_zero_to_lesion_h']['median']}h")


if __name__ == "__main__":
    run_part_bd_independent()
