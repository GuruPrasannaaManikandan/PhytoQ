"""
Selective Resumable Sequence Downloader (Work 02)
Project: Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Risk Forecasting

Selectively downloads aligned RGB crops (result/piecewise/*.JPG) and aligned segmentation masks
(mask_aligned/piecewise/*.png) from ETH libdrive WebDAV for the 260 selected leaf_UID sequences.
By default (--pre-lesion-plus-onset), downloads all pre-lesion observations plus the first-lesion
onset frame per sequence directly from data_leaf.rds filenames (saving ~45% bandwidth/time while
preserving 100% of pre-lesion inputs and onset verification frames).
"""

import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pyreadr
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ETH_WEBDAV_BASE = "https://libdrive.ethz.ch/public.php/webdav"
ETH_SHARE_TOKEN = "Agn94FpGxtKyLkd"


def make_session() -> requests.Session:
    s = requests.Session()
    retry = Retry(
        total=6,
        backoff_factor=1.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["HEAD", "GET"],
    )
    adapter = HTTPAdapter(pool_connections=10, pool_maxsize=10, max_retries=retry)
    s.mount("https://", adapter)
    s.auth = (ETH_SHARE_TOKEN, "")
    return s


def download_one(session: requests.Session, uid: str, rel: str, dest_root: Path) -> dict:
    dest = dest_root / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return {"leaf_UID": uid, "rel": rel, "bytes": dest.stat().st_size, "status": "cached"}
    url = f"{ETH_WEBDAV_BASE}/{rel}"
    tmp = dest.with_suffix(dest.suffix + ".part")
    with session.get(url, stream=True, timeout=120) as r:
        if r.status_code == 404:
            return {"leaf_UID": uid, "rel": rel, "bytes": 0, "status": "missing_remote_404"}
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 256):
                if chunk:
                    f.write(chunk)
    tmp.replace(dest)
    return {"leaf_UID": uid, "rel": rel, "bytes": dest.stat().st_size, "status": "downloaded"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--all-frames", action="store_true", help="Download post-lesion frames too")
    args = parser.parse_args()

    dest_root = args.project_dir / "data/raw/longitudinal/eth_739194"
    seq_df = pd.read_csv(args.project_dir / "data/processed/metadata/sequence_metadata.csv")
    selected_df = seq_df[seq_df["selected"]].copy()
    selected_uids = set(selected_df["leaf_UID"])

    leaf = pyreadr.read_r(str(dest_root / "processed/res/dataset_2023/data_leaf.rds"))[None]
    leaf["ts"] = pd.to_datetime(leaf["timestamp"])
    leaf = leaf[leaf["leaf_UID"].isin(selected_uids)].sort_values(["leaf_UID", "ts"])

    tasks = []
    for uid, sub in leaf.groupby("leaf_UID", sort=False):
        has_les = (sub["n_lesion"] > 0).any()
        first_les_ts = sub.loc[sub["n_lesion"] > 0, "ts"].iloc[0] if has_les else pd.NaT
        for _, row in sub.iterrows():
            if not args.all_frames and has_les and row["ts"] > first_les_ts:
                continue
            stem = str(row["file_id"]).replace(".txt", "")
            tasks.append((uid, f"processed/reg/{uid}/result/piecewise/{stem}.JPG"))
            tasks.append((uid, f"processed/reg/{uid}/mask_aligned/piecewise/{stem}.png"))

    print(f"Queued {len(tasks)} ETH files (pre-lesion + onset) across {len(selected_uids)} sequences...", flush=True)
    session = make_session()

    results = []
    errors = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        fut_map = {ex.submit(download_one, session, u, r, dest_root): (u, r) for (u, r) in tasks}
        for idx, fut in enumerate(as_completed(fut_map), 1):
            u, r = fut_map[fut]
            try:
                results.append(fut.result())
            except Exception as exc:
                errors.append({"leaf_UID": u, "rel": r, "error": str(exc)})
            if idx % 250 == 0 or idx == len(tasks):
                n_dl = sum(1 for x in results if x["status"] == "downloaded")
                n_ca = sum(1 for x in results if x["status"] == "cached")
                n_404 = sum(1 for x in results if x["status"] == "missing_remote_404")
                print(f"  Progress: {idx}/{len(tasks)} (downloaded={n_dl}, cached={n_ca}, missing_404={n_404}, errors={len(errors)})", flush=True)

    manifest = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "selected_sequences": len(selected_uids),
        "total_files": len(tasks),
        "total_bytes": sum(x["bytes"] for x in results),
        "downloaded_count": sum(1 for x in results if x["status"] == "downloaded"),
        "cached_count": sum(1 for x in results if x["status"] == "cached"),
        "missing_404_count": sum(1 for x in results if x["status"] == "missing_remote_404"),
        "error_count": len(errors),
        "errors": errors,
    }
    log_path = args.project_dir / "logs/phase2_download_manifest.json"
    log_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Download finished! Downloaded={manifest['downloaded_count']}, Cached={manifest['cached_count']}, 404={manifest['missing_404_count']}, Errors={manifest['error_count']}", flush=True)
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
