# PhytoQ Phase 11 — Biological Ground-Truth State Machine

**Module:** [ground_truth.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/biology/ground_truth.py)

## 1. Nine-State Disease Progression Model (`DiseaseProgressionState`)
1. `EXPOSURE`
2. `MOLECULAR_DETECTION` (positive qPCR without surface sterilization or baseline Ct drop)
3. `CONFIRMED_INFECTION`
4. `LATENT_INFECTION` (surface-sterilized positive qPCR or `ct_drop_vs_baseline >= 2.0` before visible symptoms)
5. `FIRST_VISIBLE_SYMPTOMS` (`visual_mask85_px >= 50`)
6. `LESION_THRESHOLD_EMERGENCE` (`n_lesion > 0`)
7. `DISEASE_SEVERITY` (`placl_pct >= 5.0`)
8. `CENSORED` (right-censored when no positive qPCR occurs across sampled dates)
9. `UNKNOWN`

## 2. Technical Replicate Aggregation (`evaluate_qpcr_sample`)
- Technical qPCR replicates (`technical_replicate_id`) are aggregated per `biological_sample` and never treated as independent plot replicates.
- Replicates fail QC (`FAILED_QC`) if `ntc_passed` is false, `positive_ctrl_passed` is false, or `internal_ctrl_ct > 32.0`.
- A single negative sample returns `NEGATIVE_SINGLE_SAMPLE` rather than claiming plot-wide absence of infection.

## 3. Interval-Censored Infection Window (`compute_infection_interval`)
- Computes `[t_last_neg_utc, t_first_pos_utc]` as an `InfectionInterval` dataclass across chronologically ordered valid qPCR samples for each plot.
