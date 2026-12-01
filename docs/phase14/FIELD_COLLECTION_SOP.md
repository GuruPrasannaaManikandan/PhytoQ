# PhytoQ Phase 14 — Field Data Collection Standard Operating Procedure

1. **Daily Pre-Check:** Verify weather-station telemetry, LoRaWAN gateway heartbeat, and battery levels before entering blocks.
2. **Order of Field Entry (Biosecurity):** Always enter **`T0_F0I` (fungicide control)** plots first, then **`T1_0F0I` (natural)**, and **`T2_0FI1` (inoculated)** last; sanitize boots/gloves between treatment arms when wet.
3. **RGB Capture:** `48 h` baseline cadence across `4–6` tagged focal leaves/plot (`F` and `F-1`), switching to `< 12 h` post-rain capture after `>= 1.0 mm` rainfall and daily `24 h` cadence during `4–14 dpi`.
4. **qPCR Sibling Sampling:** Sample adjacent sibling leaves (never focal RGB leaves) at `0, 2, 4, 7, 10, 14 dpi` into pre-barcoded chilled tubes; transport on ice packs within `2 h`.
5. **End-of-Day Ingestion & Verification:** Copy raw RGB SD cards to mirrored NAS (read-only raw archive), run `cli.py import-rgb / import-weather / import-iot / import-biology`, execute `cli.py validate && cli.py qc && cli.py report`, and inspect `dashboard_report.html` before leaving site.
