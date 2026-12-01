# PhytoQ Phase 14 — Sensor Bench Validation Protocol

**Status:** **PROCEDURE READY — PHYSICAL HARDWARE BENCH TESTING NOT YET EXECUTED**  
**Software Test Adapters (Synthetic Fixtures Only):** [bench.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/deployment/bench.py)

## 1. Bench Validation Procedure (Must Run on Actual Hardware Before Field Install)
1. **Electrical & Protocol Verification:** Verify supply voltage, excitation current, and wiring pinout for `SDI-12`, `RS485 Modbus`, `I2C`, and `Analog mV` (`PHYTOS 31`) on a physical aggregator node.
2. **Payload Decoding & Unit Conversion:** Capture live hex/ASCII frames from each sensor, decode with `GenericPayloadAdapter` / interface decoder, and verify SI canonical units (`m3/m3`, `degC`, `dS/m`, `pH`, `pct`).
3. **Timestamp & Clock Drift:** Inject NTP/gateway timestamps, verify UTC `'Z'` storage, and measure 72-hour RTC clock drift (`< 30 s` target).
4. **Calibration Curve Verification:** Run 2-point soil VWC / pH buffer / saturated-salt RH checks and log `calibration_record` with `uncertainty` and `reference_instrument`.
5. **Failure & Recovery Tests:**
   - Disconnect sensor lead -> verify `MISSING` / `OUT_OF_RANGE` QC flag (never silent `0.0`).
   - Replay duplicate `seq_no` packet -> verify `REPEATED_PACKET_SEQ` flag and idempotent deduplication.
   - Cut power mid-transmission -> verify gateway buffer / `recover_interrupted_ingestions()` recovery.
   - Run 7-day continuous burn-in stability test prior to field deployment.
