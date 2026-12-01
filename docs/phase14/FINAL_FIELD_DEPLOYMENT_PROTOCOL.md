# PhytoQ Phase 14 — Final Prospective Field Deployment Protocol

**Status:** **PROVISIONAL PLANNING BASELINE — NOT YET EXECUTED; AWAITING EXTERNAL APPROVALS**  
**Scope:** Prospective three-modality winter wheat (*Triticum aestivum*) field experiment co-locating longitudinal leaf RGB imagery, site meteorology, plot-level IoT telemetry, and paired qPCR biological ground truth for *Zymoseptoria tritici* (STB).

## 1. Approved Planning Baseline
- **Factorial Design:** `6` cultivars (`CH_CLARO`, `RIBAND`, `ARINA`, `MONTALBANO`, `EXTASE`, `CELLULE`) × `3` treatments (`T0_F0I`, `T1_0F0I`, `T2_0FI1`) = `18` treatment combinations per block.
- **Replication:** `5` randomized complete blocks per season (`90` plots/season) × `2` growing seasons = `180` plot-season assignments (Season 2 independently re-randomized).
- **Exact Treatment Definitions (Preserved from Phase 10):**
  - `T0_F0I`: Negative / Fungicide-Protected Control (triazole/SDHI program at GS31/GS39/GS55, no artificial inoculation).
  - `T1_0F0I`: Natural Infection Control (untreated, natural airborne/rain-splash inoculum only).
  - `T2_0FI1`: Controlled Inoculation (untreated + calibrated *Z. tritici* pycnidiospore suspension `10^6 spores/mL` + `0.05%` Tween-20 at dusk, GS32–GS33).

## 2. Provisional Statistical Caveats (Unresolved Assumptions)
- Per Phase 13.5 ([FACTORIAL_POWER_RESULTS.csv](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase13_5/FACTORIAL_POWER_RESULTS.csv)), `5` blocks × `2` seasons achieves `0.8725 ± 0.0167` power for omnibus `10-df` interaction at `Cohen's f = 0.35`, **but only `0.4875 ± 0.0250` at `f = 0.25`** under modeled spatial AR(1) (`rho = 0.30`) and `sigma_sxtrt = 0.08`.
- **These estimates do NOT guarantee adequate power for all endpoints** (e.g., smaller interaction effects `f <= 0.25`, interval-censored time-to-infection with high censoring, or severe weather/plot loss `> 10%`).
- Final statistical analysis plan, wet-lab qPCR thresholds, and site selection require formal external sign-off prior to execution.
