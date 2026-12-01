# PhytoQ Phase 14 — qPCR & Biological Sampling Standard Operating Procedure

**Domain Governance Notice:** All wet-lab procedures, surface-sterilization durations, and Ct/LoD thresholds below are **provisional engineering specifications** and **MUST receive formal written approval from a qualified plant pathologist and accredited molecular diagnostics laboratory** prior to field execution.

## 1. Sampling Schedule & Identification
- **Cadence:** `0, 2, 4, 7, 10, 14 dpi` on adjacent sibling leaves (never focal RGB leaves).
- **Identifiers:** Barcoded `sample_id` (`S{season}_B{b}_P{p:02d}_D{dpi}`), linked in SQLite `biological_sample` to `plot_id`, `plant_id`, `leaf_id`, `sampling_timestamp_utc`, and `surface_sterilized=1`.
- **Handling & Transport:** Place excised leaf segment in sterile `2 mL` tube on ice packs (`0–4°C`), deliver to lab within `2 h`, store at `-80°C` if extraction is delayed.

## 2. Provisional Wet-Lab & QC Controls (Pending Lab Sign-Off)
- **Surface Sterilization (Pending Pathologist Sign-Off):** `30 s` in `70% EtOH` + `60 s` in `1% NaOCl` + `3×` sterile $\text{ddH}_2\text{O}$ rinse to remove ungerminated surface spores.
- **Controls & Replicates:** Minimum `2–3` technical qPCR wells per biological sample (`technical_replicate_id`), plus No-Template Control (`ntc_passed`), Positive Control (`positive_ctrl_passed`), and wheat endogenous internal control (`internal_ctrl_ct <= 32.0` provisional).

## 3. Biological State Interpretation Rules
- **Single Negative Never Proves Absence:** `evaluate_qpcr_sample()` returns `NEGATIVE_SINGLE_SAMPLE`, never plot-wide absence.
- **Strict State Separation:** `MOLECULAR_DETECTION` (unconfirmed surface/single PCR) vs. `CONFIRMED_INFECTION` / `LATENT_INFECTION` (surface-sterilized or `>= 2` Ct drop) vs. `FIRST_VISIBLE_SYMPTOMS` vs. `LESION_THRESHOLD_EMERGENCE` vs. `DISEASE_SEVERITY`.
- **Interval Censoring:** Infection timing is strictly represented as `[t_last_neg_utc, t_first_pos_utc]` (`InfectionInterval`), never as an exact timestamp.
