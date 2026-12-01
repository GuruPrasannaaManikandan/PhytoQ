# PHYTOQ PHASE 10 — FIELD EXPERIMENT ENGINEERING PROTOCOL

**Status:** **PROSPECTIVE ENGINEERING DESIGN ONLY — NOT YET EXECUTED**  
**Repository:** `C:\Users\CH.SC.U4CSE24138\PhytoQ`  
**Scope:** Prospective 3-modality field trial co-locating longitudinal leaf RGB imagery, site meteorology, plot-level in-situ IoT telemetry, and qPCR biological ground truth in winter wheat (*Triticum aestivum*).

---

## 1. Experimental & Statistical Design

### 1.1 Statistical Evaluation of 54 Plots & Two Growing Seasons
In Track A (`ETH 739194`), `72` unique plots (`260` leaves, `1,628` pre-lesion origins) yielded `44` train / `10` validation / `18` test plots. Evaluating `54` plots over `2` growing seasons (`108` plot-seasons total) requires checking **plot-level cluster power**, because observations within the same plot share microclimate, inoculum, and soil variance (intraclass correlation $\rho_{\text{plot}} \approx 0.15\text{–}0.30$):

- **Effective Sample Size ($N_{\text{eff}}$):** With `6` tracked leaves/plot (`324` leaves/season, `~8–12` daily pre-lesion frames/leaf $\approx$ `2,600–3,800` origins/season), cluster size $m \approx 6$ leaves/plot gives design effect $\text{DEFF} = 1 + (m - 1)\rho \approx 1.75\text{–}2.50$. Thus `324` leaves/season correspond to $N_{\text{eff}} \approx 130\text{–}185$ independent leaves/season (`260–370` across 2 seasons).
- **Plot-Grouped Split Feasibility:** `54` plots split `36` train / `8` validation / `10` test per season (or `54` Season-1 train/val $\rightarrow$ `54` Season-2 cross-year test). At `10` test plots (`60` leaves, `~480` origins), cluster-bootstrap 95% CI width for PR-AUC is approximately $\pm 0.06\text{–}0.09$.
- **Verdict on 54 Plots:** **54 plots/season (`108` plot-seasons over 2 years) is statistically sufficient** for main-effect comparisons (`RGB+Weather` vs `RGB+Weather+IoT`) and cultivar $\times$ treatment stratification, **provided** all 3 blocks are balanced and `>= 6` leaves/plot are tracked. Increasing to `72` plots (`4` blocks) is recommended if budget permits to narrow test-set cluster CIs.

### 1.2 Agronomic & Pathology Specifications
- **Crop Species & Varieties (6 Winter Wheat Cultivars):**
  - `2` STB-susceptible (`e.g., CH Claro / Riband-class`), `2` intermediate (`e.g., Arina / Montalbano-class`), `2` partially resistant (`e.g., Extase / Cellule-class`). *(Exact local certified cultivars selected per host station).*
- **Disease Targets:**
  - **Primary:** Septoria tritici blotch (*Zymoseptoria tritici*, STB).
  - **Secondary (monitored/annotated):** Yellow/stripe rust (*Puccinia striiformis*) and brown rust (*Puccinia triticina*).
- **Plot Dimensions & Buffer Design:**
  - `1.5 m x 6.0 m` harvested plot (`9.0 m^2`), `1.0 m` bare-soil/ryegrass buffer alley between plots and `2.0 m` border strips around blocks to minimize inter-plot rain-splash and fungicide drift.
- **Randomized Complete Block Design (RCBD):**
  - **`3` Blocks** $\times$ **`6` Cultivars** $\times$ **`3` Treatments** = **`54` Plots/Season** (`18` plots/block).
  - **Treatments:**
    1. `T0_F0I` (**Negative / Fungicide-Protected Control**): Triazole/SDHI fungicide program at GS31/GS39/GS55, no artificial inoculation.
    2. `T1_0F0I` (**Natural Infection Control**): Untreated, natural rain-splash/airborne inoculum only.
    3. `T2_0FI1` (**Controlled Inoculation**): Untreated + calibrated *Z. tritici* pycnidiospore suspension (`10^6 spores/mL` + `0.05%` Tween-20, `50 mL/m^2` backpack sprayer at dusk, GS32–GS33).
- **Biological Sampling & Confounders:**
  - `6` tagged focal leaves/plot (`3` Flag-1 + `3` Flag leaves) for non-destructive daily RGB + `2` adjacent sibling leaves/plot destructively sampled at `0, 2, 4, 7, 10, 14` days post-inoculation (dpi) for qPCR.
  - **Confounders Controlled:** Canopy nitrogen uniformity (split N fertilization equal across plots), lodging/aphid insect damage logged in masks, camera white-balance drift, and soil heterogeneity (blocked by RCBD).

---

## 2. IoT Hardware Architecture & Block-vs-Plot Evaluation

### 2.1 Does Every Plot Need an Independent Node?
- **Soil Moisture, Temperature, EC & Canopy Microclimate:** Spatial heterogeneity across `54` plots (`~0.15 ha` field) makes plot-level soil VWC and canopy RH/LWD informative, **especially** for testing whether plot-level IoT beats shared station meteorology.
- **Cost-Optimized Hybrid Allocation (Recommended if Budget-Constrained) vs Full 54-Node Deployment:**
  - **Full Research Deployment:** `54` plot nodes (`1` per plot) for soil VWC/T/EC + canopy T/RH + dielectric LWD.
  - **Shared / Tiered Alternative:** Place **Soil pH** at **Block level (`3` probes/block = `9` total)** rather than all `54` plots (soil pH varies slowly over weeks at block scale, saving `~$6,000–$12,000` with negligible information loss), while keeping **Soil VWC/T/EC + Leaf Wetness + Canopy T/RH** at plot level (`54` or `18` sentinel plots across `1` full block + `T2` plots).

### 2.2 Per-Sensor Engineering Specifications
| Sensor / Measurement | Accuracy | Range | Interval | Placement / Depth | Calibration | Expected Lifetime | Power & Interface | Approx. Unit Cost & Alternatives |
|---|---|---|---|---|---|---|---|---|
| **Soil VWC, Temp & EC** (`TEROS 12` / `SenseCAP S2105` / `Dragino LSE01`) | VWC $\pm 0.03\text{ m}^3/\text{m}^3$; Temp $\pm 0.5^\circ\text{C}$; EC $\pm 5\%$ | VWC `0–1.0 m³/m³`; Temp `-40..+60°C`; EC `0–20 dS/m` | `15 min` | `10 cm` root zone (central plot row) | 2-point air/water + lab gravimetric soil curve pre-season | `3–5 yr` | `3.6V Li-SOCl2` / Solar LiFePO4; `SDI-12` or `RS485` | Sourced: Dragino `SE01/LSE01` `$100–$170`; SenseCAP `S2105` `$110–$140`; METER `TEROS 12` `$299–$365` |
| **Leaf Wetness (LWD)** (`PHYTOS 31` / resistive grid) | $\pm 2\%$ wetness threshold | `0–100%` dielectric counts (`dry/wet`) | `15 min` | Flag-leaf canopy height (`45°` tilt facing N) | Dry-air & mist-chamber reference counts pre-season | `2–4 yr` | `3–5V` excitation (`< 2 mA`); Analog mV / `SDI-12` | Sourced: METER `PHYTOS 31` `$173`; Est: Low-cost resistive LWD `$25–$45` (quote) |
| **Canopy Air Temp & RH** (`Sensirion SHT45` / `S2101` in radiation shield) | Temp $\pm 0.2^\circ\text{C}$; RH $\pm 1.5\%$ | `-40..+85°C`; `0–100% RH` | `15 min` | `40 cm` inside wheat canopy (aspirated/louvred shield) | Saturated salt check (`33%/75% RH`) pre-season | `3–5 yr` | `3.3V` (`< 1 mW` avg); `I2C` / `RS485` | Est: Shielded `SHT45` probe `$35–$65`; SenseCAP `S2101` `~$99` |
| **Soil pH** (Block-level, `RS485` industrial glass/ISFET probe) | $\pm 0.1\text{ pH}$ | `3.0–10.0 pH` | `60 min` | `10 cm` depth (`3` per block = `9` total) | 2-point `pH 4.01 / 7.00` buffer bi-weekly | `1–2 yr` (electrolyte drift) | `5–12V` boost; `RS485 Modbus` | Est: Industrial soil pH `$120–$280` (vendor quote) |
| **Site Weather Station** (`Davis Vantage Pro2` / `ATMOS 41`) | Rain $\pm 4\%$; Rad $\pm 5\%$; Wind $\pm 3\%$ | Rain `0–999 mm/h`; Rad `0–1750 W/m²` | `10 min` | Open grass `< 50 m` from blocks, `2 m` height | Factory cert + rain-gauge tipping-bucket check | `5–8 yr` | Solar + 12V SLA; `RS485/LoRaWAN` | Est: Davis `~$900–$1,400`; METER `ATMOS 41` `~$2,200` (quote) |

---

## 3. RGB Imaging System & Longitudinal Leaf Tracking

- **Camera & Resolution:** `>= 24 MP` mirrorless/DSLR (e.g., Canon EOS R10 / Sony A6400 + 50mm macro) or `12 MP` industrial global-shutter camera mounted on a rigid portable **diffused-light imaging hood** (`~0.03–0.05 mm/px` ground sampling distance across a `~20 x 5 cm` leaf flattening plate).
- **Illumination & RGB Calibration:** Closed matte-black hood with `5500K` high-CRI (`>= 95`) LED strip + embedded **24-patch ColorChecker Nano** on the leaf plate edge in every frame for automated linear white-balance & exposure normalization.
- **Imaging Geometry:** Fixed `30 cm` working distance, `90°` nadir angle, leaf gently held flat against dark non-reflective matte backing.
- **Daily Capture Schedule:** `09:00–13:00 UTC` daily (`24 h` cadence, max allowable gap `< 36 h`) across `120` days/season (`~38,880` leaf images/season).
- **Longitudinal Identification:**
  - **Plot ID:** QR/AprilTag stake at plot front corner scanned automatically or logged in folder metadata.
  - **Leaf ID:** Flexible color-coded micro-cable tie at leaf base + **2–3 non-reflective matte-white alignment dots** painted strictly on outer leaf margins (`< 1.5%` area) so piecewise affine registration (`SympAtique` pipeline) aligns the exact same lamina coordinates across days without obscuring central leaf veins.
- **Storage & QC:** Lossless `PNG` or high-quality `JPG (Q=95)` + `EXIF` UTC timestamp; automated daily QC rejects out-of-focus (`Laplacian variance < threshold`), clipped highlights (`> 2%` saturated pixels), or missing ColorChecker.

---

## 4. Biological Ground Truth & qPCR Infection Verification

To overcome ETH *SympAtique*'s lack of `t_inf`, this protocol explicitly separates **six distinct pathological states**:

| State | Operational Definition | Measurement Source |
|---|---|---|
| **1. Exposure** | Plot received natural airborne/splash risk or artificial spray (`t_inoc`) | Inoculation log + spore trap (optional) |
| **2. Infection (`t_inf`)** | Successful fungal penetration/colonization confirmed molecularly | **qPCR *Z. tritici* $\beta$-tubulin/ITS DNA > LOD** in sibling leaf |
| **3. Latent Infection** | `qPCR positive` AND `visual score = 0` AND `mask_85 = 0` | Paired sibling qPCR + daily RGB |
| **4. Visible Symptom Onset** | First sub-threshold chlorosis/flecking (`50 <= mask_85 < 1000 px`) | Daily RGB + pathologist review |
| **5. Lesion-Threshold Emergence** | Established necrotic lesion (`n_lesion > 0`, contour `>= 1000 px`) or pycnidia | Piecewise-aligned mask + `SymptomTracker` |
| **6. Disease Severity** | Percentage leaf area covered by lesions (`PLACL %`) & pycnidia density | Segmentation mask + end-of-season AUDPC |

### qPCR Protocol & False-Negative Safeguards
- **Sampling Frequency:** `2` sibling leaves (`F-1` / `F`) per plot at `0, 2, 4, 7, 10, 14` dpi (`6` timepoints $\times$ `54` plots = `324` pooled plot assays/season, or `18` focal plots $\times$ `6` = `108` assays in reduced tier).
- **Controls:**
  1. **No-Template Control (NTC)** & **Healthy Greenhouse Wheat Negative Control** per 96-well plate.
  2. **Positive Standard Curve** (`10^1` to `10^6` copies of *Z. tritici* genomic DNA) + **Wheat *Actin/EF1a* endogenous internal control** (verifies DNA extraction succeeded).
  3. **False-Negative Rule:** A single qPCR-negative leaf does **not** prove absence of infection (spatial sampling variance across leaves). Absence is only inferred if **both** sibling leaves are qPCR-negative **with** passing wheat internal control *and* no visible lesions emerge within the subsequent `14` days (`>1` latent period).
