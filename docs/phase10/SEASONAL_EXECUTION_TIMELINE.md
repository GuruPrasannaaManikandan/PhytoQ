# PHYTOQ PHASE 10 — SEASONAL EXECUTION TIMELINE & QUALITY GATES

**Status:** **PROSPECTIVE TIMELINE — NOT YET EXECUTED**  
**Duration:** `2` Consecutive Winter Wheat Growing Seasons (`Season 1` + `Season 2`)

---

## 1. Season-by-Season Activity Schedule (Repeats Across Season 1 & Season 2)

| Phase | Calendar Window (Northern Hemisphere) | Growth Stage | Core Engineering, Agronomy & Biology Activities |
|---|---|---|---|
| **M1: Pre-Sowing & Bench Calibration** | Sept – Oct (Prior Year) | Pre-sowing | RCBD `54`-plot layout staked; soil cores sampled for gravimetric VWC calibration; `54` IoT nodes + gateways bench-tested (`72 h` burn-in); LWD dry/wet thresholds calibrated; pH buffers verified. |
| **M2: Sowing & Winter Establishment** | Oct – Feb | GS00 – GS29 | Sow `6` cultivars across `54` plots; install `1 m` buffer strips; deploy weather station (`< 50 m`) for baseline overwinter meteorology; maintain `0` fungicide drift. |
| **M3: Field IoT Deployment** | Early March | GS30 | Install `54` soil VWC/T/EC probes (`10 cm`), `54` canopy T/RH shields (`40 cm`), `54` LWD sensors (adjustable mast), and `9` block soil pH probes; verify OTAA join, GNSS/NTP UTC sync & dashboard alerts. |
| **M4: Leaf Tagging & Baseline Imaging** | Late March – Early April | GS31 – GS32 | Tag `6` focal leaves/plot (`324` leaves) + paint outer-margin white alignment dots; capture `3` baseline daily RGB frames/leaf (`n_lesion=0`) + `0 dpi` baseline qPCR (`54` plot sibling samples). |
| **M5: Inoculation & Intensive Monitoring** | April – June (`~75–90 d`) | GS32 – GS69 | Apply `T2_0FI1` *Z. tritici* inoculation (`10^6 spores/mL`); execute **daily RGB imaging** (`09:00–13:00 UTC`), continuous `15`-min IoT logging, `10`-min weather logging, and destructive sibling qPCR at `2, 4, 7, 10, 14 dpi` + weekly post-`14 dpi` checks. |
| **M6: Senescence & Harvest** | July | GS75 – GS92 | Final severity AUDPC scoring; harvest grain yield/thousand-kernel weight per plot; retrieve & clean all IoT probes; run post-season sensor drift check against calibration standards. |
| **M7: Inter-Season Audit & Freezing** | Aug – Sept | Off-season | Freeze Season-1 Parquet/image archive with SHA-256 manifest; replace faulty sensors (`15%` spare pool); recalibrate soil pH & VWC before Season 2. |

---

## 2. Minimum Data Quality Gates Before Model Training Can Begin

No PhytoQ 3-modality model training is permitted unless **all 6 gates pass**:
1. **Temporal Synchronization Gate:** `100%` of RGB, IoT, weather, and qPCR timestamps in UTC with `0` unaligned timezone offsets (`max drift < 5 s`).
2. **IoT Completeness Gate:** `>= 92%` valid `15`-min telemetry coverage per active plot-season (no unflagged outage `> 48 h` during the `[t0 - 14d, t0]` pre-onset window).
3. **RGB Quality Gate:** `>= 90%` of focal leaf-days pass ColorChecker & sharpness QC with median inter-frame gap `<= 28 h`.
4. **Biological Ground-Truth Gate:** `100%` of qPCR plates pass NTC (no amplification), positive standard curve ($R^2 \ge 0.98$, efficiency `90–110%`), and wheat internal control (`Ct < 30`).
5. **Sample Size & Class Balance Gate:** `>= 250` leaves/season with verified pre-lesion origins and `>= 30%` positive emergence events at `H5/H7` across `>= 45` valid plots.
6. **Zero-Leakage Split Gate:** Automated check confirms `0` shared `plot_uid` or `leaf_uid` across train/val/test, `0` future IoT/weather timestamps (`t >= t0_utc`), and `0` segmentation mask inputs.
