# PHYTOQ PHASE 10.5 — PRE-DEPLOYMENT CHECKLIST

**Status:** **MANDATORY GATE BEFORE ANY PROCUREMENT OR SOWING**

## 1. Institutional, Land & Regulatory Approvals
- [ ] Written land-use allocation for `~0.20 ha` (`54` or `72` plots + `1–2 m` buffers) at an agricultural research station for `2` consecutive seasons.
- [ ] Institutional biosafety / plant pathology approval for field spray-inoculation of *Zymoseptoria tritici* (`T2_0FI1`, local endemic isolate) and fungicide application (`T0_F0I`).
- [ ] Wireless spectrum compliance check (`EU868` / `US915` duty cycle `< 1%`) and farm IT/cellular backhaul approval for LoRaWAN gateways.
- [ ] Formal access & service agreement with molecular plant pathology core lab for `~650` qPCR assays/season + positive/negative standards.

## 2. Statistical & Protocol Sign-Off
- [ ] Confirm block count (`3` blocks = `54` plots minimum; **`4` blocks = `72` plots strongly recommended** for Cultivar $\times$ Treatment interaction power).
- [ ] Lock randomization seed and RCBD plot map before sowing; verify `0` shared `plot_uid` across future train/val/test assignments.
- [ ] Validate qPCR surface-sterilization (`70% EtOH` / `1% NaOCl`) pilot on `10` control leaves to separate surface spore presence from established internal infection.

## 3. Hardware, Calibration & Field Readiness
- [ ] Obtain binding vendor quotations for all BOM items (sensors, multi-channel LoRaWAN nodes, weather station, qPCR consumables, field labor, and `15–25%` institutional overhead).
- [ ] Complete `72 h` indoor burn-in of all LoRaWAN nodes + `2` gateways (`RAK7289CV2`) verifying `>= 99%` packet delivery and GNSS/NTP UTC sync.
- [ ] Complete pre-season soil gravimetric VWC calibration, `pH 4.01/7.00` buffer calibration, LWD dry/wet chamber calibration, and `5500K` LED ColorChecker pipeline test.
- [ ] Confirm dedicated field-scout staffing (`~2.5–3.5 h/day` or `48 h` + post-rain capture schedule) and `15%` hot-swap spare sensor inventory on site.
