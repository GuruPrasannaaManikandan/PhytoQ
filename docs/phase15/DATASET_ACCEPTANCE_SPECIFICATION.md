# PhytoQ Phase 15 — Dataset Completeness & Acceptance Specification

**Module:** [acceptance.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/quality/acceptance.py)  
**CLI:** `python -m src.field_data.cli dataset-acceptance --season 2027`

## Five Independent Acceptance Statuses
1. `operational_completeness` (`PASS` / `INCOMPLETE`)
2. `technical_validity` (`PASS` / `NOT_VALIDATED`)
3. `biological_validity` (`PASS` / `PENDING_LAB_OR_EXPERT_APPROVAL`)
4. `statistical_readiness` (`PASS` / `PENDING_BIOSTATISTICIAN_APPROVAL`)
5. `scientific_acceptance` (`ACCEPTED` / `NOT_ACCEPTED`)

Operational completeness never automatically implies scientific acceptance without explicit domain and biostatistical approvals.
