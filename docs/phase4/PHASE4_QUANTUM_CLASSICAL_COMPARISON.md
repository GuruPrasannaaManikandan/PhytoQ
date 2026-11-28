# PHYTOQ — PHASE 4 QUANTUM VS. CLASSICAL ATTENTION AUDIT (`E6` VS. `E5`)

**Date:** 2026-11-28  
**Sources Audited:** [`src/models/quantum_layers.py`](../../src/models/quantum_layers.py), [`src/models/deep_models.py`](../../src/models/deep_models.py), [`deep_and_quantum_summary.csv`](../../data/processed/phase4/results/deep_and_quantum_summary.csv), [`deep_and_quantum_comparisons.csv`](../../data/processed/phase4/results/deep_and_quantum_comparisons.csv), [`track_b_agridatavalue_results.csv`](../../data/processed/phase4/results/track_b_agridatavalue_results.csv), [`track_b_lecce_results.csv`](../../data/processed/phase4/results/track_b_lecce_results.csv)

---

## 1. Architecture, Circuit Specifications, Parameters & Memory Footprint

Both models share **100% identical upstream feature encoders**, bottleneck dimensionality (`d_bot = n_qubits`), attention head formulation (`query_proj`, `key_proj`, `out_proj`, `LayerNorm`, residual FFN), `AdamW` optimizer (`lr=1e-3`, `weight_decay=5e-4`, `batch_size=64` on Track A, `batch_size=32/512` on Track B), `pos_weight` BCE loss (or `SmoothL1Loss` on Lecce regression), and validation PR-AUC early stopping (`patience=7`, `epochs=28`). The **only architectural variable** is replacing `VariationalQuantumTransform` (`E6`) with `MatchedClassicalTransform` (`E5`, orthogonal residual `Tanh` blocks).

| Config | Qubits (`d_bot`) | Layers (`reupload`) | Circuit Depth | Gates (`qml.specs`) | `E5` Params | `E6` Params | `E5` Peak Py Mem (`batch=64`) | `E6` Peak Py Mem (`batch=64`) |
|---|---:|:---:|---:|---|---:|---:|---:|---:|
| **Track A Primary (`4q`)** | `4` | `2 (True)` | `14` | `32` (`8 RX, 8 RY, 8 RZ, 8 CNOT`) | `68,507` | `68,475` | `0.27 MB` | `0.37 MB` |
| **Track A Primary (`4q noreup`)** | `4` | `2 (False)` | `13` | `28` (`4 RX, 8 RY, 8 RZ, 8 CNOT`) | `68,507` | `68,475` | `0.14 MB` | `0.25 MB` |
| **Track A Primary (`6q`)** | `6` | `2 (True)` | `18` | `48` (`12 RX, 12 RY, 12 RZ, 12 CNOT`) | `69,275` | `69,179` | `0.14 MB` | `0.31 MB` |
| **Track A Year-Gen (`4q`)** | `4` | `2 (True)` | `14` | `32` (`8 RX, 8 RY, 8 RZ, 8 CNOT`) | `68,411` | `68,379` | `0.27 MB` | `0.37 MB` |
| **Track B AgriDataValue (`4q`)** | `4` | `2 (True)` | `14` | `32` (`8 RX, 8 RY, 8 RZ, 8 CNOT`) | `4,409` | `4,377` | `—` | `—` |
| **Track B Lecce (`4q`)** | `4` | `2 (True)` | `14` | `32` (`8 RX, 8 RY, 8 RZ, 8 CNOT`) | `4,565` | `4,533` | `—` | `—` |

*Notes:* Track A parameter count differs by `96` between `primary` (`22` metadata cols) and `year_generalization` (`20` metadata cols due to `year`-specific genotypes). Within every matched pair, parameter parity holds within `32–96` parameters (`0.047%–0.72%`). PennyLane `default.qubit` statevector simulator (`diff_method="backprop"`) was used across all `E6` runs.

---

## 2. Track A Primary Plot-Grouped (`S0`) Seed-by-Seed Comparison (`3` Seeds: `42, 1337, 2026`)

| Horizon | Seed | `E5` PR | `E6` PR | `Delta PR (E6-E5)` | `E5` ROC | `E6` ROC | `E5` ECE | `E6` ECE | `E5` Train (s) | `E6` Train (s) | `E5` Inf (ms/img) | `E6` Inf (ms/img) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`H3`** | `42` | `0.5660` | `0.6084` | `+0.0425` | `0.7178` | `0.7367` | `0.1396` | `0.2252` | `21.62` | `43.17` | `0.543` | `0.875` |
| **`H3`** | `1337` | `0.6117` | `0.6269` | `+0.0152` | `0.7484` | `0.7491` | `0.1650` | `0.1657` | `21.51` | `36.43` | `0.426` | `0.874` |
| **`H3`** | `2026` | `0.5855` | `0.5747` | `-0.0108` | `0.7150` | `0.7162` | `0.1626` | `0.1940` | `22.57` | `31.10` | `0.441` | `0.624` |
| **`H3 Mean±SD`** | — | `0.5877±0.023` | `0.6033±0.027` | **`+0.0156`** | `0.7270±0.019` | `0.7340±0.017` | `0.1557` | `0.1950` | `21.90` | `36.90` | `0.470` | `0.791` |
| **`H5`** | `42` | `0.7842` | `0.7609` | `-0.0232` | `0.7222` | `0.6934` | `0.1181` | `0.2662` | `20.94` | `90.87` | `0.308` | `0.808` |
| **`H5`** | `1337` | `0.7996` | `0.7794` | `-0.0202` | `0.7319` | `0.6995` | `0.1823` | `0.2406` | `29.22` | `67.88` | `0.774` | `0.772` |
| **`H5`** | `2026` | `0.8522` | `0.8436` | `-0.0086` | `0.7844` | `0.7814` | `0.1011` | `0.2150` | `20.32` | `65.67` | `0.431` | `1.488` |
| **`H5 Mean±SD`** | — | `0.8120±0.036` | `0.7946±0.043` | **`-0.0174`** | `0.7462±0.034` | `0.7248±0.049` | `0.1338` | `0.2406` | `23.49` | `74.81` | `0.504` | `1.023` |
| **`H7`** | `42` | `0.8504` | `0.8981` | `+0.0477` | `0.6575` | `0.7650` | `0.1740` | `0.1357` | `15.06` | `35.46` | `0.238` | `0.614` |
| **`H7`** | `1337` | `0.9173` | `0.9193` | `+0.0020` | `0.7577` | `0.7576` | `0.1259` | `0.1848` | `14.39` | `37.53` | `0.236` | `0.634` |
| **`H7`** | `2026` | `0.9245` | `0.8548` | `-0.0697` | `0.7792` | `0.6641` | `0.1638` | `0.1742` | `22.03` | `30.53` | `0.193` | `0.575` |
| **`H7 Mean±SD`** | — | `0.8974±0.041` | `0.8907±0.033` | **`-0.0067`** | `0.7315±0.065` | `0.7289±0.056` | `0.1546` | `0.1649` | `17.16` | `34.51` | `0.222` | `0.608` |

**Primary 3-Seed Ensemble Paired Plot-Cluster Bootstrap Tests (`deep_and_quantum_comparisons.csv`):**
- `H3`: `delta PR-AUC = -0.0029`, 95% CI `[-0.0511, +0.0541]`, `p = 0.8525`; `delta ROC-AUC = -0.0080`, `p = 0.4350`.
- `H5`: `delta PR-AUC = -0.0051`, 95% CI `[-0.0423, +0.0344]`, `p = 0.7925`; `delta ROC-AUC = +0.0070`, `p = 0.7375`.
- `H7`: `delta PR-AUC = -0.0025`, 95% CI `[-0.0546, +0.0212]`, `p = 0.8425`; `delta ROC-AUC = +0.0241`, `p = 0.4125`.

**Single-Seed Capacity & Re-Uploading Ablations (`seed=42` ONLY — Insufficient for Statistical Claim):**
- `H3 6d vs 6q (s42)`: `E5_6d` `PR=0.6472 / ROC=0.7521` vs `E6_6q` `PR=0.6200 / ROC=0.7619`.
- `H5 6d vs 6q (s42)`: `E6_6q` `PR=0.8471 / ROC=0.7762 / ECE=0.0757` vs `E5_6d` `PR=0.8159 / ROC=0.7577 / ECE=0.1049`.
- `Reupload vs No-Reupload (4q s42)`: `H3 PR=0.6084 vs 0.5878`; `H5 PR=0.7609 vs 0.7945` (`reupload=True` helps `H3`, slightly worse calibration on `H5 s42`).

---

## 3. Track A Year Generalization (`2023 -> 2024`, `3` Seeds: `42, 1337, 2026`)

Independent audit verification added `seeds 1337` & `2026` to eliminate earlier single-seed ambiguity on `year_generalization`:

| Horizon | Seed `42` `E5 / E6` PR | Seed `1337` `E5 / E6` PR | Seed `2026` `E5 / E6` PR | `E5 Mean±SD` | `E6 Mean±SD` | `3`-Seed Ens. `Delta PR (CI)` (`p`) | `3`-Seed `E5 / E6` ECE |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`H3`** | `0.6746 / 0.6948` | `0.7145 / 0.7038` | `0.6568 / 0.6636` | `0.6820±0.030` | `0.6874±0.021` | `-0.0098 [-0.058, 0.038]` (`p=0.688`) | `0.1505 /` **`0.1091`** |
| **`H5`** | `0.8358 / 0.8884` | `0.8591 / 0.8354` | `0.8329 / 0.8510` | `0.8426±0.014` | `0.8583±0.027` | `+0.0182 [-0.005, 0.043]` (`p=0.128`) | `0.1240 / 0.1351` |
| **`H7`** | `0.9034 / 0.8712` | `0.8802 / 0.8981` | `0.9215 / 0.8806` | **`0.9017±0.021`** | `0.8833±0.014` | **`-0.0496 [-0.077, -0.016]` (`p<0.001`)** | `0.1804 /` **`0.1324`** |

**Critical Correction Logged:** Earlier single-seed (`seed=42`) evaluation of `year_generalization H5` suggested `p < 0.001` (`+0.0526`). Across `3` independent seeds, `E6`'s `H5` edge shrinks to `+0.0182 (p = 0.1275)` (non-significant), while `E5` wins discrimination on `H7` (`p < 0.001`) and `E6` improves probability calibration (`ECE` lower on `H3` and `H7`).

---

## 4. Track B (`AgriDataValue` `3` Seeds & `Lecce` `1` Seed)

1. **`AgriDataValue` (`2023–2024` Test, `E5` `4,409` vs `E6` `4,377` params):**
   - **`down_mildew H=1d`:** `E6` beats `E5` on **all 3/3 seeds** (`+0.1324, +0.1059, +0.0542`, mean `0.5251` vs `0.4276`; 3-seed ensemble `delta PR = +0.1824, p < 0.001`; `ROC 0.9096 vs 0.8641`).
   - **`powdery_mildew H=1d`:** `E6` beats `E5` on **all 3/3 seeds** (`+0.1539, +0.1091, +0.0312`, mean `0.5185` vs `0.4205`; 3-seed ensemble `delta PR = +0.1408, p = 0.0050`).
   - **`H=3d` & `H=7d`:** Statistically tied / mixed (`H3 delta PR = -0.0287` / `-0.0306`, `p > 0.52`; `H7 = 0.971 vs 0.977`).
   - *Crucial Caveat:* Despite `E6` beating `E5` at `1d`, linear `LogReg` on engineered summaries still achieves higher `1d` PR-AUC (`0.6193 / 0.5938`).
2. **`Lecce` `24h` Soil Moisture (`1` Seed `42`, `E5` `4,565` vs `E6` `4,533` params):**
   - `E5`: `RMSE = 11.2699, MAE = 8.4792, R2 = 0.7212` (`66.7s`) vs `E6`: `RMSE = 12.0621, MAE = 8.8195, R2 = 0.6806` (`149.8s`). Both trail `Ridge` (`RMSE = 4.0161, R2 = 0.9646`).

---

## 5. Overall Scientific Verdict on Quantum Attention

- **Primary Track A Discrimination:** **Empirical parity (`no statistically supported quantum advantage`)** between matched `E6` (`4q`) and `E5` (`4d`) across `H3`, `H5`, and `H7`, plus `~1.7–3.2x` slower CPU simulation runtime.
- **Statistically Supported `E6 > E5` Evidence:** Observed **only** on short-horizon daily environmental forecasting in Track B `AgriDataValue` (`H=1d` across all 3 seeds, `p <= 0.005`), where simple linear regression nevertheless outperforms both neural sequence encoders.
- **Single-Run / Stratum Signals Requiring Larger-Sample Confirmation:** `E6_4q` on pure zero-necrosis `H3 S3b` (`0.5793` vs `0.4874`), `E6_6q` single-seed `H5` (`0.8471` vs `0.8159`), and lower cross-year `ECE` on `H3/H7`.
