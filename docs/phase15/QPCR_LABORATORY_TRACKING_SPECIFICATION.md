# PhytoQ Phase 15 — qPCR Laboratory Tracking Specification

**Modules:** [biology_ops.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/operations/biology_ops.py) & [ground_truth.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/biology/ground_truth.py)

- **Technical Replicates:** Stored individually in `qpcr_assay` (`technical_replicate_id`) and aggregated per `sample_id` by `evaluate_qpcr_sample()`.
- **Controls & QC (`generate_lab_qc_report`):** Enforces `ntc_passed`, `positive_ctrl_passed`, and endogenous `internal_ctrl_ct` checks; failed plates yield `FAILED_QC` (`valid_controls=False`).
- **Non-Absence Rule:** A single negative sample returns `NEGATIVE_SINGLE_SAMPLE` and never proves biological absence across a plot.
