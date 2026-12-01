# PHYTOQ PHASE 10 — EXPERIMENTAL RISK REGISTER

**Status:** **PROSPECTIVE RISK MANAGEMENT PLAN**

| Risk ID | Category | Risk Description | Likelihood | Impact | Mitigation Strategy |
|---|---|---|---|---|---|
| **RISK-01** | Biological / Weather | Dry spring prevents natural STB splash epidemic in `T1_0F0I` or reduces disease incidence below `20%`. | Medium | High | Include `T2_0FI1` controlled *Z. tritici* inoculation at dusk + overhead misting (`24 h` post-inoculation) if ambient RH `< 70%`; span `2` seasons. |
| **RISK-02** | Biological / Assay | qPCR false negatives from spatial patchiness on sibling leaves. | Medium | High | Sample `2` sibling leaves/plot per timepoint, include wheat endogenous `Actin/EF1a` internal extraction control, and enforce `14`-day post-sample visual follow-up rule. |
| **RISK-03** | Hardware / Field | Soil probe disturbance, rodent cable chewing, or battery depletion during `90`-day season. | Medium | Medium | Armoured UV conduit above ground, `15%` hot-swap spare node pool, `72 h` onboard FRAM ring buffer, and automated `< 3.2 V` / `> 60 min` gap alerts. |
| **RISK-04** | Telemetry / Network | Cellular LTE backhaul dropout causes packet loss at gateway. | Low | Medium | Dual gateways (`RAK7289CV2`) with local industrial SD card packet buffering and MQTT QoS 1 replay on reconnect. |
| **RISK-05** | Imaging / Drift | Illumination shifts or white-mark occlusion confuse CNNs (as observed in Phase 5 `2023->2024` drift). | High | High | Closed `5500K` LED hood + embedded 24-patch ColorChecker in every frame + outer-margin-only fiducial dots + `Strategy S4` suppression. |
| **RISK-06** | Statistical | `54` plots yields wide plot-cluster bootstrap CIs (`±0.08` PR-AUC) if block variance is large. | Medium | Medium | Enforce RCBD blocking across soil gradients, track `>= 6` leaves/plot, and evaluate `Season 1 -> Season 2` cross-year pooling (`108` plot-seasons). |
| **RISK-07** | Agronomic | Fungicide spray drift from `T0_F0I` contaminates adjacent `T1`/`T2` plots. | Low | High | `1.0 m` buffer alleys + hooded low-pressure nozzle spraying only when wind `< 2 m/s`. |
