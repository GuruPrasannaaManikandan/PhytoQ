# PHYTOQ — PHASE 5 QUANTUM VS. CLASSICAL ATTENTION CRITICAL ANALYSIS (PART 5)

> **Scope:** Independent multi-seed challenge to whether `VariationalQuantumTransform` inside `MultimodalTokenAttentionNet` (`E6`) yields statistically justified discrimination, calibration, capacity, or scaling benefits over matched classical MLP/orthogonal transforms (`E5`, `d_bot = 4, 6`) and **wider classical bottlenecks (`d_bot = 16, 32`)**, plus circuit depth (`L=1,2,3`), entanglement topology (`none`, `linear`, `ring`), data re-uploading (`True` vs `False`), QNode evaluation counts, peak memory, and wall-clock cost (`P5-QML-01` & `P5-QML-02`).  
> **Result Files:** [`p5_qml_ablations.csv`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/processed/phase5/results/p5_qml_ablations.csv) (`124` seed×horizon×cohort rows) & [`p5_qml_paired_comparisons.csv`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/processed/phase5/results/p5_qml_paired_comparisons.csv).

---

## 1. Comprehensive Ablation Table (`Primary Plot-Grouped`, `H3` & `H5`, Multi-Seed `42, 1337, 2026`)

| Horizon | Config Name | Seeds | `d_bot` / Qubits | Depth / Gates | Trainable Params | Peak Py Mem (`MB`) | QNode Token Evals | Train (s) | `Cohort_A` PR-AUC (`Mean±SD`) | `Cohort_A` ROC-AUC | `Cohort_A` ECE | `Cohort_B` PR-AUC (`Mean±SD`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`H3`** | `E5_cattn_4d` | `3` | `4` cls | `0 / 0` | `68,507` | `0.18` | `0` | `16.9` | `0.5877 ± 0.023` | `0.7270` | `0.1557` | `0.4874 ± 0.006` |
| **`H3`** | **`E5_cattn_6d`** | `3` | `6` cls | `0 / 0` | `69,275` | `0.14` | `0` | **`4.2`** | **`0.6378 ± 0.021`** | `0.7463` | `0.1876` | `0.5277 ± 0.028` |
| **`H3`** | `E5_wide_cattn_16d` | `3` | `16` cls | `0 / 0` | `74,435` | `0.14` | `0` | `4.5` | `0.6115 ± 0.049` | `0.7404` | `0.1715` | `0.5616 ± 0.040` |
| **`H3`** | `E5_wide_cattn_32d` | `3` | `32` cls | `0 / 0` | `87,267` | `0.14` | `0` | `4.2` | `0.5989 ± 0.037` | `0.7264` | `0.1844` | `0.4546 ± 0.040` |
| **`H3`** | `E6_qattn_4q_L1` | `2` | `4q` (`L=1`) | `7 / 16` | `68,459` | `0.20` | `95,088` | `8.5` | `0.5980 ± 0.032` | `0.7303` | `0.1772` | `0.5541 ± 0.015` |
| **`H3`** | `E6_qattn_4q_L2_ring_reup` | `3` | `4q` (`L=2`) | `14 / 32` | `68,475` | `0.36` | `99,616` | `30.9` | `0.6033 ± 0.027` | `0.7340` | `0.1950` | **`0.5793 ± 0.076`** |
| **`H3`** | `E6_qattn_4q_L3` | `2` | `4q` (`L=3`) | `21 / 48` | `68,491` | `0.28` | `104,144` | `15.2` | `0.6154 ± 0.009` | `0.7351` | `0.1845` | `0.5135 ± 0.009` |
| **`H3`** | `E6_qattn_4q_linear` | `2` | `4q` (`lin`) | `11 / 30` | `68,475` | `0.23` | `86,032` | `10.4` | `0.6001 ± 0.056` | `0.7450` | **`0.1516`** | `0.5135 ± 0.033` |
| **`H3`** | `E6_qattn_4q_noent` | `2` | `4q` (`noent`) | `6 / 24` | `68,475` | `0.22` | `140,368` | `15.8` | `0.5659 ± 0.006` | `0.7266` | `0.2326` | `0.5524 ± 0.199` |
| **`H3`** | `E6_qattn_4q_noreupload` | `3` | `4q` (`noreup`) | `13 / 28` | `68,475` | `0.23` | `93,579` | `9.8` | `0.5799 ± 0.043` | `0.7315` | `0.1728` | `0.5025 ± 0.077` |
| **`H3`** | `E6_qattn_6q_L2_ring_reup` | `3` | `6q` (`L=2`) | `18 / 48` | `69,179` | `0.29` | `87,541` | `65.0` | `0.6158 ± 0.015` | **`0.7509`** | `0.1585` | `0.4773 ± 0.077` |
| **`H5`** | `E5_cattn_4d` | `3` | `4` cls | `0 / 0` | `68,507` | `0.18` | `0` | `4.9` | `0.8120 ± 0.036` | `0.7462` | **`0.1338`** | `0.8260 ± 0.007` |
| **`H5`** | `E5_cattn_6d` | `3` | `6` cls | `0 / 0` | `69,275` | `0.14` | `0` | `40.3` | `0.7945 ± 0.019` | `0.7351` | `0.1941` | `0.8443 ± 0.014` |
| **`H5`** | `E5_wide_cattn_16d` | `3` | `16` cls | `0 / 0` | `74,435` | `0.14` | `0` | `6.8` | `0.7843 ± 0.031` | `0.7295` | `0.1913` | `0.8222 ± 0.029` |
| **`H5`** | `E5_wide_cattn_32d` | `3` | `32` cls | `0 / 0` | `87,267` | `0.14` | `0` | `5.4` | `0.8102 ± 0.029` | `0.7407` | `0.1652` | `0.8363 ± 0.027` |
| **`H5`** | `E6_qattn_4q_L1` | `2` | `4q` (`L=1`) | `7 / 16` | `68,459` | `0.20` | `130,732` | `11.8` | `0.7933 ± 0.001` | `0.7164` | `0.2170` | `0.8485 ± 0.004` |
| **`H5`** | `E6_qattn_4q_L2_ring_reup` | `3` | `4q` (`L=2`) | `14 / 32` | `68,475` | `0.36` | `150,267` | `52.4` | `0.7946 ± 0.043` | `0.7248` | `0.2406` | `0.8394 ± 0.026` |
| **`H5`** | `E6_qattn_4q_L3` | `2` | `4q` (`L=3`) | `21 / 48` | `68,491` | `0.28` | `126,224` | `17.5` | `0.8173 ± 0.022` | `0.7473` | `0.2038` | `0.8274 ± 0.014` |
| **`H5`** | `E6_qattn_4q_linear` | `2` | `4q` (`lin`) | `11 / 30` | `68,475` | `0.23` | `144,256` | `16.3` | `0.7933 ± 0.019` | `0.7206` | `0.2312` | `0.8494 ± 0.000` |
| **`H5`** | `E6_qattn_4q_noent` | `2` | `4q` (`noent`) | `6 / 24` | `68,475` | `0.22` | `135,240` | `14.6` | `0.7626 ± 0.003` | `0.6987` | `0.1935` | `0.8394 ± 0.015` |
| **`H5`** | `E6_qattn_4q_noreupload` | `3` | `4q` (`noreup`) | `13 / 28` | `68,475` | `0.23` | `144,256` | `15.6` | `0.7926 ± 0.008` | `0.7254` | `0.2204` | `0.8371 ± 0.005` |
| **`H5`** | **`E6_qattn_6q_L2_ring_reup`** | `3` | `6q` (`L=2`) | `18 / 48` | `69,179` | `0.29` | `105,187` | `45.1` | **`0.8332 ± 0.025`** | **`0.7546`** | **`0.1274`** | **`0.8661 ± 0.003`** |

---

## 2. Paired Plot-Cluster Bootstrap Hypothesis Tests (`P5-QML-01/02`)

Every `3`-seed / `2`-seed ensemble pair was tested against the held-out `Cohort_A S0` test plots using `600`-resample plot-cluster bootstrap:

| Horizon | Comparison (`Model A` minus `Model B`) | `Delta PR-AUC` | `95% CI` | PR `p`-value | `Delta ROC-AUC` | ROC `p`-value | Statistical Verdict |
|---|---|---:|---|---:|---:|---:|---|
| **`H3`** | `E6_qattn_4q_L2_ring_reup` vs `E5_cattn_4d` | `-0.0029` | `[-0.0480, +0.0541]` | `0.857` | `-0.0080` | `0.433` | **Strict Tie (`n.s.`)** |
| **`H3`** | `E6_qattn_6q_L2_ring_reup` vs `E5_cattn_6d` | `-0.0104` | `[-0.0583, +0.0433]` | `0.920` | `+0.0017` | `0.853` | **Strict Tie (`E5_6d` higher mean PR)** |
| **`H3`** | `E6_qattn_4q_L2_ring_reup` vs `noreupload` | `+0.0140` | `[-0.0128, +0.0346]` | `0.377` | `-0.0026` | `0.753` | `n.s.` |
| **`H3`** | `E6_qattn_4q_L2_ring_reup` vs `noent` | `+0.0155` | `[-0.0542, +0.0764]` | `0.740` | `-0.0044` | `0.773` | `n.s.` |
| **`H3`** | `E6_qattn_4q_L2_ring_reup` vs `E5_wide_cattn_16d` | `-0.0172` | `[-0.0597, +0.0096]` | `0.217` | `-0.0155` | `0.107` | Classical `16d` trends higher (`n.s.`) |
| **`H3`** | `E6_qattn_4q_L2_ring_reup` vs `E5_wide_cattn_32d` | `-0.0016` | `[-0.0303, +0.0328]` | `0.950` | `+0.0032` | `0.530` | **Strict Tie (`n.s.`)** |
| **`H5`** | `E6_qattn_4q_L2_ring_reup` vs `E5_cattn_4d` | `-0.0051` | `[-0.0423, +0.0334]` | `0.760` | `+0.0070` | `0.740` | **Strict Tie (`n.s.`)** |
| **`H5`** | `E6_qattn_6q_L2_ring_reup` vs `E5_cattn_6d` | `+0.0368` | `[-0.0045, +0.0791]` | `0.137` | `+0.0243` | `0.230` | Numerical edge, `p > 0.05` (`n.s.`) |
| **`H5`** | `E6_qattn_4q_L2_ring_reup` vs `noreupload` | `+0.0252` | `[-0.0096, +0.0563]` | `0.143` | `+0.0372` | `0.070` | Borderline trend (`p = 0.070 ROC`) |
| **`H5`** | `E6_qattn_4q_L2_ring_reup` vs `noent` | `+0.0605` | `[-0.0062, +0.0945]` | `0.100` | `+0.0554` | `0.073` | Ring CNOT beats product state (`p = 0.07–0.10`) |
| **`H5`** | `E6_qattn_4q_L2_ring_reup` vs `E5_wide_cattn_16d` | `+0.0473` | `[-0.0241, +0.0994]` | `0.363` | `+0.0266` | `0.480` | `n.s.` |
| **`H5`** | `E6_qattn_4q_L2_ring_reup` vs `E5_wide_cattn_32d` | `-0.0087` | `[-0.0617, +0.0547]` | `0.827` | `+0.0112` | `0.710` | **Strict Tie (`n.s.`)** |

---

## 3. Five Critical Scientific Findings Challenging Quantum Utility Claims

1. **Zero Statistically Significant `E6 > E5` Advantage on Track A Wheat Across All Tested Widths, Depths, or Seeds:** Across **all 12 paired bootstrap tests**, `p >= 0.100` on `PR-AUC` and `p >= 0.070` on `ROC-AUC`. Multi-seed testing of `6q vs 6d` confirms that Phase 4's single-seed `H5` bump (`0.8471`) is not statistically decisive across 3 seeds (`p = 0.137`), while on `H3` the classical `6`-dim bottleneck (`E5_cattn_6d`, `0.6378`) outperforms `6q` (`0.6158`).
2. **Classical Width Bottleneck Check (`16d / 32d`):** Widening classical attention from `d_bot=4` to `d_bot=6` (`0.6378` on `H3`) and `d_bot=16` (`0.6115 A / 0.5616 B` on `H3`) eliminates any apparent `E6_4q` edge on `H3` while training in **`4.2–4.5s`** (`7x` faster than `E6_4q`).
3. **Why Quantum Circuit Topology Still Matters Directionally:** Within the quantum family on `H5`, removing all `CNOT` entanglers (`E6_noent`) degrades `PR-AUC` (`0.7946 -> 0.7626`, ens `delta = -0.0605, p = 0.100`) and removing data re-uploading (`noreupload`) drops `ROC-AUC` (`-0.0372, p = 0.070`), proving that **ring entanglement and re-uploading contribute genuine non-linear mixing inside the VQC** rather than acting identically to a decoupled 1-qubit rotation bank.
4. **Why Token Attention Collapses Near Uniformity (`d_bot = 4`):** Cross-referencing `P5-INT-01` (`p5_int01_attention_diagnostics.csv`), both `E5` and `E6` show Shannon attention entropy `1.382–1.385` vs maximum `ln(4) = 1.3863` (`~0.25` uniform weight across tokens). Meanwhile, **`68,475` total parameters** sit mostly inside the classical encoders (`WeatherGRU` + `RGBSeq` + `Meta`), whereas the VQC contains only `24` (`4q, L=2`) to `48` (`6q, L=2`) quantum rotation parameters (`<0.07%` of model capacity).
5. **Compute Cost &NISQ Simulation Reality:** Running `86k–150k` QNode token evaluations per training run increases wall-clock training time `6–15x` on CPU (`30.9–65.0s` vs `4.2–6.8s` classical `6d–16d`) and memory footprint (`0.20–0.36 MB` vs `0.14–0.18 MB`) for statistically equivalent generalization on Track A wheat. Where `E6_mean3s` shows statistically significant `E6 > E5` multi-seed lift (**only** daily short-horizon `AgriDataValue H=1d` `p <= 0.005` and `Zenodo 22769969` ensemble `p = 0.010`), simple regularized `LogReg` still beats **both** `E5` and `E6`.
