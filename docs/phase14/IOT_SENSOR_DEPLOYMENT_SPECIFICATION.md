# PhytoQ Phase 14 — IoT Sensor Deployment Specification

- **Architecture (`90` Plots, `5` Blocks):** **1 multi-input LoRaWAN aggregator node per plot (`90` plot nodes)** + **`15` block-level soil pH nodes (`3`/block)** + **`2` redundant outdoor LoRaWAN gateways**.
- **CRITICAL Interface Compatibility Warning:** Do **not** assume all sensors plug into one aggregator port:
  - **Soil VWC, Temp & EC (`10 cm` / `5 cm` surface layer):** `SDI-12` (`TEROS 12`, `LSE01`) or `RS485` (`S2105`).
  - **Leaf Wetness (`PHYTOS 31`):** **Analog mV excitation (`3–5V` `< 2 mA`)**, NOT native `SDI-12` — requires an aggregator with ADC/mV channel or an external `SDI-12`/analog bridge!
  - **Canopy Air Temp & RH (`40 cm` in radiation shield):** `I2C` (`SHT45`) or `RS485` (`S2101`).
  - **Soil pH (`10 cm`, block-level):** `RS485 Modbus` (`5–12V` boost), bi-weekly 2-point `pH 4.01/7.00` buffer calibration.
- **Sampling & Power:** `15-min` cadence for soil/LWD/canopy (`60-min` for block soil pH), `3.6V Li-SOCl2` or solar `LiFePO4` with `15%` spare battery/node pool.
