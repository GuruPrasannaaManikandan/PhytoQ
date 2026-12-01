# PHYTOQ PHASE 10 — BUDGET, TIERS & INSTITUTIONAL FEASIBILITY

**Status:** **PROSPECTIVE BUDGET ESTIMATE — NOT EXECUTED**  
**Full Line-Item BOM:** [`IOT_HARDWARE_BOM.csv`](IOT_HARDWARE_BOM.csv)

---

## 1. Three-Tier Budget Summary (2 Growing Seasons, 54 Plots)

| Tier | Soil / Canopy / LWD / pH IoT | Gateways & Weather | RGB Imaging | qPCR Lab Assays (2 Seasons) | Install / Power / Storage / Spares | **Estimated Total (USD)** |
|---|---:|---:|---:|---:|---:|---:|
| **Low-Cost** *(Sentinel LWD/Canopy, 108 qPCR/yr)* | `$9,150` | `$1,482` | `$950` | `$3,888` | `$3,630` | **`$19,100`** |
| **Moderate** *(Full 54-plot Soil+LWD+Canopy, 324 qPCR/yr)* | `$28,710` | `$3,044` | `$1,850` | `$14,256` | `$8,280` | **`$56,140`** |
| **Research-Grade** *(TEROS 12 + Vaisala + WMO + R5 + Triplicate qPCR)* | `$61,740` | `$6,800` | `$6,500` | `$18,144` | `$12,000` | **`$105,184`** |

*Note on Pricing Basis:* Dragino `LSE01/SE01` (`$100–$170`), SenseCAP `S2105` (`$110–$140`), METER `PHYTOS 31` (`$173`), METER `TEROS 12` (`$299–$365`), and RAKwireless `RAK7289V2/CV2` (`$382–$422`) reflect verified distributor/manufacturer list ranges. Weather stations, custom RGB hoods, LoRaWAN node enclosures, installation labor, and qPCR per-sample assay rates are engineering estimates requiring formal vendor and core-lab quotations.

---

## 2. Resource & Institutional Feasibility Assessment

| Requirement | Can Be Executed With Existing PhytoQ Resources? | External Dependency Required |
|---|---|---|
| **Software Pipeline, Ingestion, QC & ML/QML Training** | **Yes** | Existing PhytoQ codebase (`src/`), PyTorch, PennyLane, FastAPI/TimescaleDB stack |
| **Experimental Land, Plot Sowing & Agronomic Management** | **No** | **Institutional Permission & Field Station Allocation** (university/agricultural research farm for `~0.15 ha` RCBD + buffer strips over `2` years) |
| **Hardware Procurement, Sensors & Field Technician Labor** | **No** | **External Grant / Institutional Capital Funding** (`$19.1k–$105.2k` depending on tier) |
| **Controlled *Z. tritici* Inoculation & qPCR Assays** | **No** | **External Plant Pathology & Molecular Lab Support** (biosafety/inoculum preparation + DNA extraction & qPCR thermocycler core facility) |
| **Daily Manual RGB Capture (120 days/season)** | **Partial** | Requires dedicated field scout / student RA (~`2.5–3.5 h/day` for `324` leaves) |
