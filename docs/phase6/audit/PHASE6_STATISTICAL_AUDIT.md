# PHYTOQ — PHASE 6 PART F: INDEPENDENT STATISTICAL VALIDITY & QUANTUM AUDIT

**Audit Date:** 2026-11-28  
**Independent Verification Artifacts:**  
- [`docs/phase6/results/p6_b5_qml_repro.csv`](../results/p6_b5_qml_repro.csv)  
- [`docs/phase6/results/p6_f_qml_repro_tost.csv`](../results/p6_f_qml_repro_tost.csv)  
- [`docs/phase6/results/p6_f_p5_qml_holm_corrected.csv`](../results/p6_f_p5_qml_holm_corrected.csv)  
- Inspected Implementation: [`src/evaluation/metrics.py`](../../../src/evaluation/metrics.py), [`src/models/quantum_layers.py`](../../../src/models/quantum_layers.py), [`src/phase5/run_quantum_critical_ablations.py`](../../../src/phase5/run_quantum_critical_ablations.py)

---

## 1. Independent Statistical Method Verification

| Statistical Component | Audited Implementation & Behavior | Phase 6 Assessment |
|---|---|---|
| **`PR-AUC` & `ROC-AUC`** | Uses `sklearn.metrics.average_precision_score` (step-wise precision-recall integral, standard for imbalanced forecasting) and `roc_auc_score`, guarded cleanly against single-class slices (`NaN` returned when `n_pos==0` or `n_neg==0`). | **Verified Sound** |
| **Confidence Interval Construction** | `cluster_bootstrap_ci` resamples `plot_UID` clusters with replacement (`n_grp` plots per draw), preserving within-plot leaf & repeated-observation correlation (`2.5th`–`97.5th` percentile). However, Phase 4 strata `S3a/S3b/sym0` use only `n_boot = 200` (`400` on `S0`), yielding coarse tail quantiles on small slices (`11` test plots). | **Sound Concept; Low `n_boot` Tail Precision on Sub-Strata** |
| **Paired Cluster Bootstrap (`E6 - E5`)** | Resamples identical plot clusters simultaneously for `prob_a` and `prob_b`, returning empirical two-sided `p = min(1.0, 2 * min(P(d <= 0), P(d >= 0)))`. On `Zenodo` & `AgriDataValue`, `clusters=None` (independent observation/tile bootstrap; exact for non-grouped tiles in Zenodo `N=240`, though daily autocorrelation remains unclustered in `AgriDataValue` `TB-1`!). | **Sound on Track A Plots; Unclustered Autocorrelation Caveat on `AgriDataValue`** |
| **Multiple-Comparison Correction** | **Absent across Phase 4 (`21` comparisons), Phase 5 `P5-STR-02/03` (`8` tests), and `P5-QML` (`12` tests).** Applying **Holm-Bonferroni** across all `12` `P5-QML` comparisons pushes all `12` adjusted `PR-AUC` `p`-values to **`1.000`** (`p6_f_p5_qml_holm_corrected.csv`). | **Minor Omission; Unadjusted `p`-values Reported** |
| **Calibration (`ECE`, `Brier`)** | `compute_ece` uses `10` uniform `[0,1]` bins weighted by bin count. `pos_weight` BCE training inflates raw `ECE` (`0.22–0.27`), repaired within-season by validation Platt scaling (`-43%` to `-67%`). Notice `P5-STR-02/03` & `P5-EXT-01` pooled OOF metrics evaluate `threshold=0.5` without post-hoc calibration. | **Sound; Fixed `0.5` Threshold on OOF `pos_weight` Logits Degrades `F1/BalAcc` Only** |
| **Random-Seed Variance & Budgets** | Core `E5_4d/6d`, `E6_4q/6q`, `E5_16d/32d` report `3` seeds (`42, 1337, 2026`), whereas depth/entanglement (`L1/L3/lin/noent`) & `P5-GEN-03` geometry report `2` seeds, and **`P5-STR-02/03` & `P5-GEN-04` rely on single seed `42`**. | **Explicit Variance Constraint on Single-Seed Sub-Runs** |
| **Model Selection / Test-Set Reuse** | `primary_plot_grouped` test (`N = 242`, `~11` plots) is evaluated repeatedly across Phase 4 baselines, Phase 5 ablations, and Platt checks (`no` hyperparameters were fitted on test splits, verified in code, though repeated benchmarking across `~11` plots reduces effective degrees of freedom). | **Moderate Multiple-Testing Exposure on `N = 242` Test Plots** |

---

## 2. Independent Reproduction of Core `E5` vs `E6` Comparisons (`P6-B5`) & Equivalence Testing (`TOST`)

All `24` individual seed runs (`E5_4d`, `E6_4q_ring`, `E5_6d`, `E6_6q_ring` x `H3, H5` x seeds `42, 1337, 2026`) reproduced Phase 5 reported values **exactly to `0.0000`**. Two crucial methodological corrections emerged during reproduction:

1. **Exact QNode Count & Parameter Arithmetic Caught:**
   - Phase 5 computed `qnode_token_evals = epochs_run * len(y_tr) * 8` (`~99.6k` on `H3 4q`, `~150.3k` on `H5 4q`), omitting validation forward passes (`~242 * 8 * epochs_run`) and final inference. Actual runtime PyTorch hooks measure **`113,936–146,960` (`H3`)** and **`168,360–201,264` (`H5`)** token-vector VQC evaluations across **`384–498` (`H3`)** and **`574–688` (`H5`)** batched statevector calls.
   - Trainable VQC parameters equal **`48`** (`4q, L=2`: `2 QNodes * (4 scale + 4 shift + 16 rotation)`) and **`72`** (`6q, L=2`), representing **`0.070%`–`0.104%`** of the `68,475–69,179` network total (Phase 5 text imprecise when citing `"24–48 rotation parameters"` without clarifying scale/shift vs two QNodes).

2. **Two One-Sided Equivalence Test (`TOST`) Audit (`p6_f_qml_repro_tost.csv`, `n_boot = 1,000`):**

| Horizon | Comparison (`E6` minus `E5`) | `Delta PR-AUC` | `95% Bootstrap CI` | Two-Sided `p` (Holm-adj) | `90% CI` (`TOST`) | `TOST ±0.03` | `TOST ±0.05` |
|---|---|---:|---|---:|---|---|---|
| `H3` | `E6_qattn_4q_ring` - `E5_cattn_4d` | `-0.0029` | `[-0.0504, +0.0547]` | `0.850` (`1.000`) | `[-0.0446, +0.0447]` | **False** | **True** |
| `H3` | `E6_qattn_6q_ring` - `E5_cattn_6d` | `-0.0104` | `[-0.0584, +0.0439]` | `0.910` (`1.000`) | `[-0.0516, +0.0360]` | **False** | **False** |
| `H5` | `E6_qattn_4q_ring` - `E5_cattn_4d` | `-0.0051` | `[-0.0406, +0.0334]` | `0.814` (`1.000`) | `[-0.0352, +0.0272]` | **False** | **True** |
| `H5` | `E6_qattn_6q_ring` - `E5_cattn_6d` | `+0.0368` | `[-0.0059, +0.0842]` | `0.128` (`1.000`) | `[-0.0016, +0.0766]` | **False** | **False** |

---

## 3. Verdict on the Quantum Contribution Claim

Because **none** of the 4 core comparisons pass formal `TOST` equivalence at `±0.03` PR-AUC (`6q vs 6d` even fails at `±0.05`, spanning up to `+0.077` on `H5` and `-0.052` on `H3` under limited test plot cluster sample size), **absence of significance (`p = 0.128–0.910`) does NOT formally prove equivalence ("quantum parity")**.

The strictly defensible Phase 6 statistical classification is:
> **No demonstrated quantum advantage on Track A wheat (`H3/H5`, `p >= 0.10` unadjusted, `1.000` Holm-adjusted), with formal equivalence remaining statistically inconclusive at tight (`±0.03` PR-AUC) clinical margins due to small held-out plot cluster counts (`~11` test plots).** Meanwhile, `E6` incurs `3–5x` per-seed wall-clock overhead in `P6-B5` (`13–29s` vs `4–11s`, and up to `6–15x` on longer runs) and exhibits multi-seed instability on small external cohorts (`Zenodo seed 2026`), where regularized classical linear baselines (`LogReg`) lead overall.
