# PhytoQ Phase 12 — Biological Ground-Truth & qPCR Audit

**Target:** [ground_truth.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/biology/ground_truth.py), [biology.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/ingestion/biology.py)

## 1. Verified Properties
- **Technical vs. Biological Replicates:** `qpcr_assay` stores individual `technical_replicate_id` rows linked to `biological_sample`, and `evaluate_qpcr_sample` aggregates technical replicates per sample without treating them as independent plots.
- **Controls:** Failed `ntc_passed`, failed `positive_ctrl_passed`, or inhibited `internal_ctrl_ct > 32.0` yields `status="FAILED_QC"` (`valid_controls=False`).
- **Non-Absence Rule:** A single negative qPCR sample returns `NEGATIVE_SINGLE_SAMPLE` and never asserts plot-wide absence of infection.
- **Discordant Replicates:** `1 POSITIVE` + `1 NEGATIVE` returns `status="INDETERMINATE"`.
- **State Distinction:** `MOLECULAR_DETECTION` (unsterilized positive qPCR without baseline Ct drop) is strictly separated from `LATENT_INFECTION` (surface-sterilized or `ct_drop_vs_baseline >= 2.0`), `FIRST_VISIBLE_SYMPTOMS`, `LESION_THRESHOLD_EMERGENCE`, and `DISEASE_SEVERITY`.
- **Censoring:** Right-censored plots (`no positive qPCR`) return `DiseaseProgressionState.CENSORED` (`confidence="LOW_RIGHT_CENSORED"`).

## 2. Findings Requiring Plant Pathologist / Molecular Lab Review
1. **No Upper Ct Limit in `evaluate_qpcr_sample`:** If upstream lab software sets `detection_status="POSITIVE"` with `ct_value=42.0`, `evaluate_qpcr_sample` accepts it as `POSITIVE` without checking a lab-validated LoD Ct cutoff (e.g., `Ct <= 38.0`).
2. **Left-Censoring Note Wording:** When the very first valid sample is `POSITIVE` (`t_last_neg_utc=None`), `compute_infection_interval` returns `confidence="MODERATE"` with `note="Bounded interval from valid control-passing qPCR samples."` even though the interval is left-censored (unbounded on the left).
3. **Hardcoded Thresholds Requiring Domain Sign-Off:** `internal_ctrl_ct <= 32.0`, `ct_drop_vs_baseline >= 2.0`, `visual_mask85_px >= 50`, and `placl_pct >= 5.0` must be formally approved by a qualified plant pathologist and molecular diagnostics laboratory before field deployment.
