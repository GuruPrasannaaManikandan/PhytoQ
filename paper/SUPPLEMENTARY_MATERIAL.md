# PhytoQ — Supplementary Material

## S1. Anti-Leakage Controls & Causal Feature Engineering
- **Causal Meteorological Window:** `336 h` (`14 d`) hourly window strictly satisfying `hours_before_t0 < 0` across `9` core variables (`WEATHER_CORE_VARS` in `src/data/config.py`) plus `2` missingness indicators.
- **Forbidden Columns (`FORBIDDEN_FEATURE_COLS`):** Explicitly excludes `sample_id`, `leaf_UID`, `plot_UID`, `t0_timestamp`, all horizon labels (`y_H3`, `y_H5`, `y_H7`), and `t0` mask pixel counts (`mask85_px`, etc.) from feature matrices.
- **Train-Only Scaling:** `TrainOnlyScaler` and `MetadataEncoder` fit exclusively on each fold/split `train` partition before transforming `validation` or `test`.

## S2. Quantum Circuit Architecture (`VariationalQuantumTransform`)
Implemented in `src/models/quantum_layers.py`:
- **Simulator:** PennyLane `default.qubit`, `diff_method="backprop"`, `interface="torch"`.
- **Input Encoding:** `pi * tanh(flat * in_scale + in_shift)` followed by `RX` data-reuploading across `n_layers = 2` layers.
- **Trainable Ansatz:** Per-qubit `RY` and `RZ` rotations with `ring`, `linear`, or `none` `CNOT` entanglement, measuring `PauliZ` expectation values (`4` or `6` qubits).
- **Parameter Matching:** `E6_quantum_attn_4q` (`68,475` params) vs. `E5_matched_cattn_4d` (`68,507` params); `E6_quantum_attn_6q` (`69,179` params) vs. `E5_matched_cattn_6d` (`69,275` params).

## S3. Full 12-Comparison QML Paired Bootstrap & Multiplicity Table
Uncertainty is estimated via `1,000` plot-cluster bootstrap resamples (`plot_UID`). Adjusted `p`-values use Holm-Bonferroni (`pr_p_holm`) and Benjamini-Hochberg FDR (`pr_p_bh_fdr`) across all `12` comparisons (`paper/TABLES/table03_qml_paired_comparisons.csv`).

| Horizon | Model A | Model B | Delta PR-AUC | 95% CI | Raw p | Holm p | BH-FDR p |
|---|---|---|---:|---|---:|---:|---:|
| H3 | `E6_qattn_4q_L2_ring_reup` | `E5_cattn_4d` | -0.0029 | [-0.0480, +0.0541] | 0.857 | 1.000 | 0.950 |
| H3 | `E6_qattn_6q_L2_ring_reup` | `E5_cattn_6d` | -0.0104 | [-0.0583, +0.0433] | 0.920 | 1.000 | 0.950 |
| H3 | `E6_qattn_4q_L2_ring_reup` | `E6_qattn_4q_noreupload` | +0.0140 | [-0.0128, +0.0346] | 0.377 | 1.000 | 0.753 |
| H3 | `E6_qattn_4q_L2_ring_reup` | `E6_qattn_4q_noent` | +0.0155 | [-0.0542, +0.0764] | 0.740 | 1.000 | 0.950 |
| H3 | `E6_qattn_4q_L2_ring_reup` | `E5_wide_cattn_16d` | -0.0172 | [-0.0597, +0.0096] | 0.217 | 1.000 | 0.650 |
| H3 | `E6_qattn_4q_L2_ring_reup` | `E5_wide_cattn_32d` | -0.0016 | [-0.0303, +0.0328] | 0.950 | 1.000 | 0.950 |
| H5 | `E6_qattn_4q_L2_ring_reup` | `E5_cattn_4d` | -0.0051 | [-0.0423, +0.0334] | 0.760 | 1.000 | 0.950 |
| H5 | `E6_qattn_6q_L2_ring_reup` | `E5_cattn_6d` | +0.0368 | [-0.0045, +0.0791] | 0.137 | 1.000 | 0.573 |
| H5 | `E6_qattn_4q_L2_ring_reup` | `E6_qattn_4q_noreupload` | +0.0252 | [-0.0096, +0.0563] | 0.143 | 1.000 | 0.573 |
| H5 | `E6_qattn_4q_L2_ring_reup` | `E6_qattn_4q_noent` | +0.0605 | [-0.0062, +0.0945] | 0.100 | 1.000 | 0.573 |
| H5 | `E6_qattn_4q_L2_ring_reup` | `E5_wide_cattn_16d` | +0.0473 | [-0.0241, +0.0994] | 0.363 | 1.000 | 0.753 |
| H5 | `E6_qattn_4q_L2_ring_reup` | `E5_wide_cattn_32d` | -0.0087 | [-0.0617, +0.0547] | 0.827 | 1.000 | 0.950 |

## S4. Software Environment & Reproduction Commands
- **Environment:** Python `3.13.14` (Windows 11), PyTorch `2.15.0+cpu`, PennyLane `0.45.1`, scikit-learn `1.9.1`, LightGBM `4.7.0`, NumPy `2.5.5`, Pandas `3.1.1`.
- **Commands:**
  1. `.venv\Scripts\python.exe -m src.pipeline --stage validate`
  2. `.venv\Scripts\python.exe scripts\audit_recompute_all.py`
  3. `.venv\Scripts\python.exe scripts\generate_phase17_artifacts.py`
  4. `.venv\Scripts\python.exe scripts\build_phase17_docs.py`
  5. `.venv\Scripts\python.exe -m pytest tests -v`
