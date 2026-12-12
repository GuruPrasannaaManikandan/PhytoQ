"""recovery_v2: download aligned RGB images and masks for the at-risk leaves that v1 did not use.

Scope: every lesion-free observation (n_lesion == 0) of the at-risk leaves outside the v1 260.
Lesion-free observations are the only valid prediction origins. Source and licence match the v1 download
(ETH 739194 public share, CC BY 4.0). Resumable. A missing file is recorded as a failure; nothing is substituted.
"""
import json, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "recovery"))
from download_r2 import ETH, TOKEN, ROOT, session, fetch  # noqa: E402

def main():
    L = pd.read_csv(ROOT / "runs/recovery_v2/data_quality/leaf_event_table.csv")
    extra = set(L[L.at_risk_cohort & ~L.selected_v1].leaf_UID)
    o = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
    o = o[o.leaf_UID.isin(extra) & (o.n_lesion == 0)]
    jobs = []
    for leaf, fid in zip(o.leaf_UID, o.file_id):
        stem = fid.rsplit(".", 1)[0]
        for sub, ext in (("result/piecewise", "JPG"), ("mask_aligned/piecewise", "png")):
            rel = f"processed/reg/{leaf}/{sub}/{stem}.{ext}"
            jobs.append((f"{ETH}/{rel}", ROOT / "data/raw/longitudinal/eth_739194" / rel))
    print(f"leaves={len(extra)} obs={len(o)} files={len(jobs)}", flush=True)
    s, out, fails = session(), [], []
    with ThreadPoolExecutor(6) as ex:
        futs = {ex.submit(fetch, s, u, d, (TOKEN, "")): u for u, d in jobs}
        for i, f in enumerate(as_completed(futs), 1):
            try: out.append(f.result())
            except Exception as e: fails.append({"url": futs[f], "error": repr(e)})
            if i % 200 == 0: print(f"{i}/{len(jobs)} fail={len(fails)}", flush=True)
    p = ROOT / "data/raw/recovery_v2_download_manifest_extra_leaves.json"
    p.write_text(json.dumps({"created_utc": datetime.now(timezone.utc).isoformat(), "n_ok": len(out),
        "n_fail": len(fails), "files": out, "failures": fails,
        "citation": "ETH 739194 doi:10.3929/ethz-b-000739194 (CC BY 4.0)"}, indent=1))
    print(f"ok={len(out)} fail={len(fails)} -> {p}")

if __name__ == "__main__":
    main()
