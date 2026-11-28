# PHYTOQ — PHASE 6 PART H: REPRODUCIBILITY & SOFTWARE QUALITY AUDIT (`P6-H-01`)

**Audit Date:** 2026-11-28  
**Verified Environment:** Windows x64, `.venv\Scripts\python.exe` (`Python 3.13.14`), `torch 2.15.0+cpu`, `pennylane 0.45.1`, `scikit-learn 1.9.1`, `lightgbm 4.7.0`, `scipy 1.18.1`, `numpy 2.5.5`, `pandas 3.1.1`, `matplotlib 3.11.2`, `reportlab 5.1.2`, `pytest 9.2.0` (`requirements-phase4.txt`).

---

## 1. Three-Level Reproducibility Verification

We strictly separate **software unit testing**, **end-to-end pipeline execution**, and **independent scientific result reproduction**:

1. **Automated Unit & Integration Test Suite (`25 / 25 PASSED`):**
   - Command run directly in Phase 6: `.venv\Scripts\python.exe -m pytest tests -v`
   - Outcome: **`25 passed in 19.57s`** (`0` failures, `0` skips), spanning Phase 2 dataset/label/split/weather invariants (`5` tests), Phase 4 leakage guards/scalers/metrics/VQC gradients (`16` tests), and Phase 5 cohort/entanglement/Zenodo/artifact checks (`4` tests).
   - *Limitation:* Unit tests verify deterministic shapes, guards, and schema existence—not empirical robustness or causal generalization.

2. **Pipeline Execution Verification:**
   - Verified clean execution of core scripts using repository environment (`configs/phase4_base.yaml`, `requirements-phase4.txt`): `69/69` Phase 4 `.pt` checkpoints load via `weights_only=True`; independent scripts [`p6_part_a_integrity_and_manuscript_trace.py`](../scripts/p6_part_a_integrity_and_manuscript_trace.py), [`p6_part_bd_independent_data_and_biology.py`](../scripts/p6_part_bd_independent_data_and_biology.py), [`p6_part_bf_reproduction_and_stats.py`](../scripts/p6_part_bf_reproduction_and_stats.py), and [`p6_part_eg_external_and_interpretability.py`](../scripts/p6_part_eg_external_and_interpretability.py) all exited cleanly with code `0`.

3. **Independent Scientific Reproduction Assessment:**
   - **Track A (`Cohort B`, `Cohort C`, `2023->2024`, `E5/E6` multi-seed, masks, weather, RDS):** **100% reproduced (`0.0000` metric delta)** once `TrainOnlyScaler` float64 summation precision (`1e-4` rel on `klo_pressure_hpa`) is accounted for and `entanglement="ring"` is passed explicitly.
   - **Identified Software / Reproducibility Gaps:**
     1. **`runs/phase5/` contains `0` saved model checkpoints:** Phase 5 trained models in-memory without writing `.pt` weights, preventing post-hoc loading without retraining.
     2. **Historical `entanglement` vs `dropout` positional signature hazard:** Fixed in `src/models/deep_models.py`, though older scripts calling positional args could differ unless keywords are explicit (verified `P5-STR-02` CSV actually matches `"ring"` identically).
     3. **`P5-GEN-03` `224x224` preprocessing inconsistency:** `run_generalization_and_robustness.py` omitted `suppress_white_marks_constrained` on the `224x224` resize branch.
     4. **`Zenodo` multi-thread PyTorch plateau sensitivity:** On small validation splits (`48` tiles/fold), OpenMP CPU thread reductions slightly alter Fold 3 `seed 1337` early-stopping epoch (`ROC 0.9097 -> 0.9706`), shifting paired `E6 vs E5` `p`-value from `0.010` to `0.090` (`PR`) / `0.084` (`ROC`).
     5. **Environment dependency pinning:** `.venv` uses cutting-edge versions (`torch 2.15.0+cpu`, `numpy 2.5.5`, `pandas 3.1.1`) exact-pinned in `requirements-phase4.txt`; full `requirements.txt` at repo root should remain synchronized before journal code archival.
