# PHYTOQ — PHASE 6 PART E: INDEPENDENT EXTERNAL DATASET VALIDATION AUDIT (`Zenodo 22769969`)

**Audit Date:** 2026-11-28  
**Audited Archive:** [`data/raw/longitudinal/zenodo_22769969/Plant_Phenomics_Data_and_Models.zip`](../../../data/raw/longitudinal/zenodo_22769969/Plant_Phenomics_Data_and_Models.zip) + [`README.md`](../../../data/raw/longitudinal/zenodo_22769969/README.md)  
**Independent Script:** [`docs/phase6/scripts/p6_part_eg_external_and_interpretability.py`](../scripts/p6_part_eg_external_and_interpretability.py) (`P6-E-01`)  
**Result Artifacts:** [`p6_e_zenodo_audit.json`](../results/p6_e_zenodo_audit.json), [`p6_e_zenodo_repro_oof.csv`](../results/p6_e_zenodo_repro_oof.csv), [`p6_e_zenodo_seed_diagnostics.csv`](../results/p6_e_zenodo_seed_diagnostics.csv).

---

## 1. Provenance, Biological Framing & Cohort Verification

Inspecting the raw ZIP documentation (`README.md`, `data/data_dictionary.md`, `longitudinal/longitudinal_data_dictionary.md`, `fold_level_results.json`) establishes the exact external task structure:

1. **Source Provenance:** Data and estimators accompanying *"Thermal–Multispectral UAV Sensing Improves Early Detection of Wheat Stripe Rust"*. *(Audit note: the workspace directory names this record `zenodo_22769969`, but neither the `.zip` archive, `README.md`, nor `publications_verified.md` contains a Crossref/Zenodo-verified `"10.5281/zenodo.22769969"` DOI string.)*
2. **Exact Cohort & Temporal Structure (`Verified`):**
   - `240` spatial `512 x 512 px` UAV canopy tiles (`718` early rows: `239` tiles with `3` observations at `DAI in {20, 26, 27}` and `tile 267` with `1` observation; `DAI` = Days After Inoculation).
   - **Inclusion boundary:** All `240` tiles had maximum early encoded disease annotation `early_annotation_mean_max < 0.10005` (`0.00556` DI; max observed `0.10004985`), i.e., annotated `Healthy` across `DAI 20–27`.
   - **Target rule (`future_threshold_status`):** From `DAI >= 33` (`{33, 38, 39}`), **`182` positive tiles** (`75.83%`) crossed into `0.10005 <= late_annotation_mean_max < 0.40` (`0.10006` to `0.19297` observed), while **`58` negative tiles** remained `< 0.10005` (`<= 0.100043`); tiles reaching `>= 0.40` (`Moderate/Severe`) were excluded upstream.
   - **Five-Fold Spatial Splitting:** Uses upstream `longitudinal_fold_assignments.csv` (`GroupKFold` by `tile_group_id`, `48` tiles/fold, **`0` overlapping tile IDs**). Notice, however, the upstream authors' own caveat in `longitudinal_data_dictionary.md`:
     > *"One tile may intersect several 1 m x 1 m micro-plots, micro-plot identity is not encoded... [and it] cannot tell apart pre-symptomatic infection vs stable tile-level differences (soil, cultivar susceptibility, microtopography)."*
   - Notice also that `DAI >= 33` evaluates **future boundary crossing under inoculation at `75.8%` positive base rate** (with Moderate/Severe trajectories pruned out by upstream cohort filtering), which differs structurally from SympAtique's tracked individual-leaf continuous monitoring (`H3/H5/H7`).

---

## 2. Why Did `LogReg` Reach `ROC = 0.9588` vs Upstream `0.9009`? (Resolved Without Leakage)

Running both feature sets inside identical `5`-fold spatial GroupKFold splits resolves the gap completely:
- **Causal `9d_mean` Only** (matching upstream pooled-mean early features): `LogReg` achieves **`ROC-AUC = 0.8986` / `PR-AUC = 0.9686`**, practically matching upstream `VI+TBDI LogReg` (`mean AUC = 0.9009`).
- **Causal `28d_traj` (`mean + last DAI27 + delta (DAI27 - DAI20) + n_early_obs`)**: `LogReg` jumps to **`ROC-AUC = 0.9588` / `PR-AUC = 0.9875`** (`Brier = 0.0825`).
- **Conclusion:** No target leakage entered the `28d` features (`last` and `delta` use strictly `DAI <= 27`). Preserving longitudinal trajectory progression (`last` + `delta`) instead of collapsing early visits into a single unweighted average explains the entire `+0.060` ROC-AUC gain.

---

## 3. Why `E6 seed 2026` Collapses (`ROC = 0.7887`) & Reproducibility Brittleness of `E6 > E5`

Diagnostic logging (`p6_e_zenodo_seed_diagnostics.csv`) across all `5` folds explains BOTH why `seed 2026` collapses AND why `p`-values shifted under Phase 6 re-execution:

1. **Mechanism of `E6 seed 2026` Collapse:** Across `4 / 5` outer folds (`folds 1, 2, 4, 5`), `E6_QuantumAttn_4q` initialized at `seed = 2026` stops early right after **`best_epoch = 2..4` (`11–13` total epochs)** with **vanishing prediction variance (`p_test_std = 0.0066–0.0260`, vs `0.355–0.384` for `E5_seed_2026`)**, yielding fold test ROC-AUCs as low as `0.7130` (`Fold 5`) and `0.7842` (`Fold 2`). Thus small-sample (`N = 144` train / `48` val) VQC optimization exhibits severe initialization-sensitive barren/flat prediction collapse.
2. **Thread-Sensitivity of `E6 > E5` Ensemble Significance:** Under 8-thread CPU execution in `P6-E-01`, `Fold 3 E5 seed 1337` exited early-stopping plateau differently (`ROC = 0.9706` vs `0.9097` in Phase 5), lifting `E5_mean3s` (`0.9163 -> 0.9258 ROC`, `0.9724 -> 0.9752 PR`) so **`paired E6_mean3s vs E5_mean3s` moved from `p = 0.010` (`P5-EXT-01`) to `p = 0.090 PR / p = 0.084 ROC` (`n.s.`)**! Moreover, **`LogReg 28d` (`0.9875 / 0.9588`) outperforms `E6_mean3s` (`0.9819 / 0.9426`)** on every discrimination and calibration metric (`Brier 0.0825` vs `0.1208`).

---

## 4. Independent Classification Decision

Evaluating all structural, spatial, biological, and statistical criteria, Zenodo `22769969` (`P5-EXT-01`) is formally classified as:

> ### **Classification: `B. Related-task external benchmark`**

**Evidence-Backed Justification:**
- **Why NOT `A. Direct external validation`:** (1) Analytical unit is coarse `512x512` multi-microplot UAV canopy tiles (`micro-plot` & `cultivar` unencoded, upstream warns soil/topography/cultivar differences cannot be separated from pre-symptomatic infection); (2) uses thermal/multispectral canopy averages rather than tracked single-leaf high-res RGB + hourly weather; (3) endpoint (`DAI >= 33` threshold crossing with `>= 0.40` severe plots excluded) evaluates long-interval post-inoculation epidemic severity transition rather than `3–7d` natural STB lesion threshold emergence.
- **Why NOT `C` or `D`:** Zero target/split leakage exists across spatial `tile_group_id` folds (`0` overlap), early observations cleanly satisfy `DAI <= 27` (`< 0.10005` Healthy), and causal trajectory models generalize strongly across held-out spatial folds (`ROC 0.90–0.96`), genuinely corroborating the broader thesis that pre-threshold multi-date optical/thermal trajectories carry predictive signal ahead of later disease severity crossings.
