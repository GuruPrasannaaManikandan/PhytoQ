# PHYTOQ PHASE 10.5 — ADVERSARIAL FIELD EXPERIMENT DESIGN AUDIT

**Audit Date:** 2026-11-28  
**Audited Package:** [`docs/phase10/`](../phase10/FIELD_EXPERIMENT_PROTOCOL.md) (Preserved Untouched)  
**Companion Tables:** [`STATISTICAL_POWER_SENSITIVITY.csv`](STATISTICAL_POWER_SENSITIVITY.csv) | [`SENSOR_DEPLOYMENT_COMPARISON.csv`](SENSOR_DEPLOYMENT_COMPARISON.csv)

---

## 1. Statistical Design Audit

- **Exact Design Structure:** `3` Blocks $\times$ `6` Cultivars $\times$ `3` Treatments (`T0_F0I` fungicide control, `T1_0F0I` natural infection, `T2_0FI1` controlled *Z. tritici* inoculation) = **`54` plots/season**. It is a **two-factor factorial RCBD** (`Cultivar [6] x Treatment [3]`).
- **Units & Replication:**
  - **Experimental Unit:** **Plot** (`1.5 m x 6.0 m`), since inoculation (`T2`) and fungicide (`T0`) are applied at plot level.
  - **Observational Unit:** **Focal leaf** (`6` leaves/plot = `324` leaves/season) and daily RGB frame.
  - **Biological Replicates:** `3` plots per `Cultivar x Treatment` cell per season (`6` across 2 seasons); `18` plots per treatment arm/season. Leaves within a plot are **subsamples (pseudoreplicates)**, not independent biological replicates!
  - **Technical Replicates:** Repeated qPCR wells (only explicitly budgeted in `Research-Grade` BOM, missing in `Low-Cost`/`Moderate`).
- **Power & Sensitivity Findings ([`STATISTICAL_POWER_SENSITIVITY.csv`](STATISTICAL_POWER_SENSITIVITY.csv)):**
  1. **Single-Season Underpowering (CRITICAL — Class A):** With `3` blocks (`df_err = 34`), a single season has only **`14.9%` power** at `Cohen's f = 0.25` (and **`46.5%`** even at `f = 0.45`) to detect `Cultivar x Treatment` interactions, and only **`54.8%` power** ($\rho = 0.20, m = 6$) to detect a `20%` (`0.40 vs 0.60`) 2-arm risk difference.
  2. **Two-Season Pooled Power:** Across `2` seasons (`108` plot-seasons, `N_eff = 108`/arm at $\rho=0.20, m=6$), 2-arm power reaches **`84.1%`** for `delta = 0.20`, **but stays underpowered (`31.4%–59.9%`) for smaller `10–15%` effects**. Increasing to **`4` blocks (`72` plots/season)** lifts `Cultivar x Treatment` 2-season power at `f=0.35` from `62.3%` to **`79.8%` (`~80%`)**.
  3. **Spatial Dependence & Two-Season Analysis:** Adjacent plots risk inter-plot rain-splash spillover (`1 m` buffer is tight; `>= 1.5 m` recommended) and must be analyzed using **mixed-effects models (`Season` + `Block(Season)` + `Plot(Block, Season)` random effects)** and **plot-clustered bootstrap** for ML metrics.

---

## 2. Sensor Architecture Audit

See [`SENSOR_DEPLOYMENT_COMPARISON.csv`](SENSOR_DEPLOYMENT_COMPARISON.csv):
- **CRITICAL BOM Architecture Flaw (Class A):** The Phase 10 `Moderate` BOM budgets **3 separate LoRaWAN radios per plot** (`SenseCAP S2105` + `SenseCAP S2101` + `PHYTOS 31 w/ Node` = `162` LoRaWAN nodes on `54` plots), tripling radio cost and RF collision risk. Using **1 multi-channel LoRaWAN aggregator (`SDI-12/RS485`) per plot** cuts node count from `162` to `54` (`~$9,800` saved).
- **Plot vs Block Justification:** **Leaf wetness (LWD)** and **in-canopy T/RH** genuinely vary with cultivar canopy architecture and treatment density, justifying plot-level sensing. **Soil pH** varies slowly at block scale (`3`–`9` probes sufficient). **Soil VWC/T** at `10 cm` misses `0–5 cm` surface soil splash/evaporation microclimate; dual `5 cm` + `15 cm` or `5 cm` surface-layer sensing is biologically stronger.

---

## 3. RGB Imaging Audit

- **Operational Workload Gap (Class A):** Daily manual hood imaging of `324` leaves (`~2.5–3.5 h/day` $\times$ `100` days = `~300 h/season`) has **zero labor budget** in Low-Cost and Moderate BOMs.
- **Rain-Day Blindspot (Class A):** *Z. tritici* infection is triggered by rain splash; manual open-field imaging during heavy rain causes wet-leaf specular glare, smudged alignment dots, and missed captures *exactly* at `t_inf`.
- **Practical Minimum Schedule:** Shift to **`48 h` baseline cadence + mandatory post-rain capture within `12 h` of `>= 1 mm` rainfall**, or reduce focal leaves from `6` to `4` leaves/plot (`216` leaves/day) if `4` blocks (`72` plots = `288` leaves/day) are adopted.
- **Storage:** `~38,880` 24-MP `JPG (Q=95)` images/season $\approx$ `310–460 GB/season` (`~0.9 TB` over 2 seasons); `2 TB` NAS is adequate for JPG, **insufficient if uncompressed PNG/RAW is stored**.

---

## 4. qPCR & Biological Ground-Truth Audit

- **CRITICAL Pathology Flaw 1 — Surface Spore Presence vs Established Infection (Class A):** `FIELD_EXPERIMENT_PROTOCOL.md` defines `t_inf` as `qPCR > LOD`, **without surface-sterilization**. After `T2` spray inoculation (`10^6 spores/mL`), ungerminated/dead spores on the leaf surface produce positive qPCR at `0–2 dpi` even without host penetration! **Fix:** Mandatory `70% EtOH` + `1% NaOCl` surface rinse before DNA extraction + tracking monotonic fungal DNA increase (`Ct` drop $\ge 2$ cycles from `2 dpi -> 4/7 dpi`).
- **CRITICAL Pathology Flaw 2 — Sibling-Leaf Mismatch (Class A):** Destructive qPCR on `2` *sibling* leaves cannot prove the exact *focal RGB leaf* was infected at `t_inf`, only that the **plot** crossed an infection prevalence threshold. Thus `t_inf` is a **plot-level bounded interval `[t_last_neg, t_first_pos]`**, not an exact leaf-level timestamp!
- **Technical Replication:** Single-well qPCR (`Low-Cost` / `Moderate`) violates MIQE guidelines; **duplicate or triplicate technical wells** are mandatory.

---

## 5. Budget & Internal Consistency Audit

- **Arithmetic:** All line items in `IOT_HARDWARE_BOM.csv` sum cleanly (`$19,100` / `$56,140` / `$105,184`).
- **CRITICAL Omissions (Class A):**
  1. **Zero Field-Scout & Agronomy Labor** in Low-Cost/Moderate (`~300–400 h/season` RGB capture + plot sowing/spraying/harvesting).
  2. **Zero Institutional Overhead (`15–35%`)** and **Zero Land/Station Rental Fees**.
  3. **Zero qPCR Assay Optimization / Primer Validation / Technical Replicate Cost** in Low-Cost & Moderate (`$18–$22`/sample underestimates commercial extraction + triplicate qPCR + internal control).
  4. **Redundant `162`-node radio count** in Moderate BOM.
  - **Realistic Adjusted Totals (with 15–25% overhead + field labor + triplicate qPCR + fixed 1-node/plot wiring):** Low-Cost `~$28k–$34k`, Moderate `~$58k–$72k`, Research-Grade `~$125k–$145k` (requiring formal quotes).

---

## 6. Prioritized Weakness Classification

| ID | Weakness | Severity | Required Action |
|---|---|---|---|
| **W-01** | `162` LoRaWAN radios budgeted on `54` plots in Moderate BOM | **A. Critical** | Consolidate to `1` multi-input `SDI-12/RS485` aggregator per plot (`54` nodes). |
| **W-02** | qPCR lacks surface-sterilization & triplicate technical reps | **A. Critical** | Add `EtOH/NaOCl` rinse, `>= 2–3` technical reps, and `Ct`-drop growth criterion; label `t_inf` as **plot-level interval**. |
| **W-03** | Single-season `3`-block RCBD severely underpowered (`14.9%` interaction) | **A. Critical** | Enforce `2`-season pooling (`108` plot-seasons) minimum; upgrade to **`4` blocks (`72` plots)** if funded. |
| **W-04** | Missing field-scout labor, agronomy fees & institutional overhead in BOM | **A. Critical** | Add explicit labor, station fee, and `15–30%` overhead lines before grant submission. |
| **W-05** | Rigid daily RGB schedule ignores heavy-rain capture failure | **B. Important** | Adopt `48 h` baseline + mandatory `< 12 h` post-rain capture; use `JPG Q=95` (`2 TB` insufficient for RAW/PNG). |
| **W-06** | `10 cm`-only soil probe misses `0–5 cm` surface splash/evaporation layer | **B. Important** | Install soil VWC/T at `5 cm` (or dual `5/15 cm`). |
| **W-07** | `1.0 m` buffer alley tight against *Z. tritici* splash dispersal | **B. Important** | Widen inter-plot buffer to `1.5–2.0 m` or plant tall barley/rye barrier rows. |
| **W-08** | Automated gantry/rail camera instead of manual hood | **C. Optional** | Consider semi-automated rail if `Research-Grade` budget expands. |
