"""Download the inputs R2 needs: aligned RGB images for the 1,628 samples plus ETH and MeteoSwiss weather.

Sources: ETH 739194 public share (libdrive.ethz.ch WebDAV) and MeteoSwiss open data (data.geo.admin.ch).
Resumable: existing files of the right size are skipped. Writes a SHA-256 manifest.
"""

import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[2]
ETH = "https://libdrive.ethz.ch/public.php/webdav"
TOKEN = "Agn94FpGxtKyLkd"  # public share token, same as scripts/download_datasets.py
KLO = "https://data.geo.admin.ch/ch.meteoschweiz.ogd-smn/klo/ogd-smn_klo_h_historical_2020-2029.csv"


def session():
    s = requests.Session()
    s.mount("https://", HTTPAdapter(pool_maxsize=8, max_retries=Retry(total=6, backoff_factor=1.5,
                                                                         status_forcelist=[429, 500, 502, 503, 504])))
    return s


def fetch(s, url, dest: Path, auth=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        status = "exists"
    else:
        tmp = dest.with_suffix(dest.suffix + ".part")
        with s.get(url, auth=auth, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(tmp, "wb") as f:
                for c in r.iter_content(1 << 20):
                    f.write(c)
        tmp.replace(dest)
        status = "downloaded"
    h = hashlib.sha256(dest.read_bytes()).hexdigest()
    return {"url": url, "path": str(dest.relative_to(ROOT)), "bytes": dest.stat().st_size, "sha256": h, "status": status}


def main():
    s = session()
    samples = pd.read_csv(ROOT / "data/processed/metadata/samples.csv")
    jobs = [(f"{ETH}/meta/weather_covariates.csv", ROOT / "data/raw/metadata/eth_739194/weather_covariates.csv", (TOKEN, "")),
            (KLO, ROOT / "data/raw/weather/ogd-smn_klo_h_historical_2020-2029.csv", None)]
    for rel in list(samples["raw_aligned_rgb_path"]) + list(samples["raw_aligned_mask_path"]):
        remote = rel.split("eth_739194/", 1)[1]
        jobs.append((f"{ETH}/{remote}", ROOT / rel, (TOKEN, "")))

    out, fails = [], []
    with ThreadPoolExecutor(6) as ex:
        futs = {ex.submit(fetch, s, u, d, a): u for u, d, a in jobs}
        for i, f in enumerate(as_completed(futs), 1):
            try:
                out.append(f.result())
            except Exception as e:  # report, do not substitute
                fails.append({"url": futs[f], "error": repr(e)})
            if i % 100 == 0:
                print(f"{i}/{len(jobs)}", flush=True)
    man = {"created_utc": datetime.now(timezone.utc).isoformat(), "n_ok": len(out), "n_fail": len(fails),
           "files": out, "failures": fails,
           "citation": "Anderegg & McDonald (2026) Sci. Data doi:10.1038/s41597-026-06567-y; data doi:10.3929/ethz-b-000739194 (CC BY 4.0); MeteoSwiss OGD SMN KLO"}
    p = ROOT / "data/raw/recovery_v1_download_manifest.json"
    p.write_text(json.dumps(man, indent=1))
    print(f"ok={len(out)} fail={len(fails)} -> {p}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
