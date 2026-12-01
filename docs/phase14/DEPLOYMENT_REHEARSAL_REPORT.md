# PhytoQ Phase 14 — Synthetic Deployment Rehearsal Report

**Test Module:** [test_phase14_deployment.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/tests/field_data/test_phase14_deployment.py)  
**Boundary Notice:** Executed strictly inside `pytest` `tmp_path` using explicitly labelled synthetic fixtures; **zero synthetic data entered any research dataset**.

## Simulated Scope & Verified Properties
1. **Two Seasons × Five Blocks × 90 Plots/Season (`180` plot-seasons, `10` blocks):** Independent seeds (`2027`, `2028`), `verify_randomization()` passed for both seasons, `0` duplicate `plot_id`s, `18` combinations × `5` replicates/season.
2. **Interrupted Ingestion Recovery:** Pre-seeded `CRASHED_PRE_REHEARSAL` batch recovered via `recover_interrupted_ingestions() == 1`.
3. **Weather Ingestion:** `Europe/Zurich` local timestamps converted to UTC; missing `precip` preserved as `MISSING`; `float('inf')` rejected (`inserted=5, rejected=1`).
4. **RGB & Missing Images:** `87/90` images ingested per season (`174` total across `2` seasons), simulating `3` missing plot images without crashing export.
5. **IoT Outages, Delayed Packets, Invalid Readings & Calibration Switch:** Simulated `1/15` sensor outages, out-of-order delayed `07:00` packet, calibration transition (`v1` -> `v2`), out-of-range `9.9` (`run_sensor_qc` flagged), `float('inf')` rejected, and future `12:00` (`> t0=10:00`) excluded from exported `sequences_raw.npz` (`max < 0.50`).
6. **qPCR & Quality Dashboard:** Ingested `36` biological assay records/season (`Block 1`), generated HTML/CSV/JSON dashboards, and exported `rehearsal_manifest.json` (`plot=180`, `block=10`, `image=174`).
