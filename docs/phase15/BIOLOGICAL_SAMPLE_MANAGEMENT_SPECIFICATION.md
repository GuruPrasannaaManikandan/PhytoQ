# PhytoQ Phase 15 — Biological Sample Management Specification

**Modules:** [biology.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/ingestion/biology.py) & [biology_ops.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/operations/biology_ops.py)

- **Chain of Custody (`biological_workflow`):** Tracks `sample_id`, `barcode`, `storage_location`, `transport_status`, `lab_received_at_utc`, `extraction_batch_id`, `assay_batch_id`, `repeat_assay_of`, `sample_status`, and `degradation_note`.
- **State Preservation:** Maintains strict separation between `EXPOSURE`, `MOLECULAR_DETECTION`, `CONFIRMED_INFECTION`, `LATENT_INFECTION`, `FIRST_VISIBLE_SYMPTOMS`, `LESION_THRESHOLD_EMERGENCE`, `DISEASE_SEVERITY`, `CENSORED`, and `UNKNOWN`.
- **Governance:** Wet-lab thresholds (`internal_ctrl_ct <= 32.0`, surface sterilization) remain configurable and pending qualified plant-pathologist and molecular-lab approval.
