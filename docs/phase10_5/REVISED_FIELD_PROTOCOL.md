# PHYTOQ PHASE 10.5 — REVISED FIELD EXPERIMENT PROTOCOL

**Status:** **REVISED PROSPECTIVE SPECIFICATION (PRESERVES ORIGINAL `docs/phase10/` UNTOUCHED)**  
**Scope:** Incorporates all **Class A (Critical)** and **Class B (Important)** audit corrections from [`EXPERIMENTAL_DESIGN_AUDIT.md`](EXPERIMENTAL_DESIGN_AUDIT.md).

---

## 1. Revised Statistical & Plot Design (Fixes W-03, W-07)
- **Recommended Scale:** **`4` Blocks $\times$ `6` Cultivars $\times$ `3` Treatments = `72` Plots/Season** (`144` plot-seasons over `2` years; `~80%` power at `Cohen's f = 0.35` for `Cultivar x Treatment`, `93%` power for `20%` 2-arm risk difference). *(Minimum fallback if land-limited: `3` blocks/`54` plots strictly pooled over `2` full seasons).*
- **Inter-Plot Isolation:** Widen buffer alleys to **`1.5–2.0 m`** (planted with non-host spring barley/ryegrass barrier) to prevent *Z. tritici* splash cross-contamination and `T0` fungicide drift.
- **Statistical Model:** Analyze plot-level outcomes with mixed-effects models (`Season + Block(Season) + Plot(Block, Season)`) and evaluate ML models using **plot-grouped splits** (`48` train / `10` val / `14` test plots per season) + plot-cluster bootstrap CIs.

---

## 2. Revised IoT Architecture (Fixes W-01, W-06)
- **Single Multi-Sensor Node Per Plot:** Deploy **1 LoRaWAN `SDI-12/RS485` aggregator node per plot** (`54` or `72` nodes total, **not** `162`), wiring:
  1. Soil VWC/Temp/EC probe at **`5 cm`** root-surface layer (captures evaporation/splash microclimate).
  2. Dielectric Leaf Wetness (`PHYTOS 31`) at flag-leaf canopy height.
  3. Shielded Canopy Air Temp/RH (`SHT45`) at `40 cm`.
- **Block-Level Sensors:** Soil pH (`3` probes/block = `9–12` total, bi-weekly buffer calibration) + `1` co-located WMO site weather station (`10 min`).
- **Budget-Constrained Hybrid Fallback:** If funding is capped (`~$25k–$35k`), instrument `18–24` sentinel plots (`1` full block + `T2` inoculated plots) with full plot nodes + `3–4` block soil stations.

---

## 3. Revised RGB Capture Schedule (Fix W-05)
- **Cadence:** **`48`-hour baseline capture** across `4–6` tagged leaves/plot **plus mandatory post-rain capture within `12 h` of any rainfall `>= 1.0 mm`** (switching to daily `24 h` capture during peak `4–14 dpi` emergence window).
- **Format & Storage:** Save **`JPG (Quality=95)`** (`~8–12 MB/image` $\rightarrow$ `~450 GB` over 2 seasons, fitting comfortably on `2 TB` mirrored NAS + cloud backup) with embedded `24`-patch ColorChecker and outer-margin fiducial dots.

---

## 4. Revised qPCR Ground-Truth Protocol (Fix W-02)
- **Distinguish Surface Presence from Established Infection:**
  1. Surface-sterilize sampled sibling leaves (`30 s` in `70% EtOH` + `60 s` in `1% NaOCl` + `3x` sterile $\text{ddH}_2\text{O}$ rinse) before DNA extraction so ungerminated surface spores do **not** trigger false-positive `t_inf`.
  2. Pool **`4` sibling leaves/plot** at `0, 2, 4, 7, 10, 14 dpi`, run **triplicate technical qPCR wells** + wheat `Actin/EF1a` endogenous control + standard curve (`10^1–10^6` copies).
  3. Assign **plot-level bounded infection interval `[t_last_neg, t_first_pos]`** only when fungal DNA shows monotonic amplification (`Ct` drop $\ge 2$ cycles over consecutive timepoints), preserving strict honesty that `t_inf` is a **plot-level** molecular benchmark while focal RGB leaves track **visual onset & lesion-threshold emergence**.

---

## 5. Revised Budget Requirements (Fix W-04)
- Any grant submission must explicitly add:
  - Field-scout labor (`~250–350 h/season` at local institutional RA rate).
  - Research farm land & agronomy service fee (`sowing, fertilizer, herbicide, harvest`).
  - Molecular qPCR assay optimization + triplicate technical wells (`~$28–$40/plot-timepoint`).
  - Institutional indirect overhead (`15–30%` per host policy).
