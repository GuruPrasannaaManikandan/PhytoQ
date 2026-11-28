# PHYTOQ — PHASE 4 DATA INTEGRITY AND READINESS REPORT

**Project:** PhytoQ — Hybrid Quantum-Classical Multimodal Temporal Framework for Pre-Symptomatic Plant Disease Risk Forecasting  
**Date:** 2026-11-27  
**Gate Verdict:** **`PASS — READY FOR PHASE 4 MODELING WITH DOCUMENTED LIMITATIONS`**  
**Immutable Upstream Records:**
- [`docs/PHYTOQ_Phase_3_Final_Data_Integrity_Audit.md`](../PHYTOQ_Phase_3_Final_Data_Integrity_Audit.md)
- [`docs/PHYTOQ_Phase_3_Technical_Research_and_Documentation_v1.1.md`](../PHYTOQ_Phase_3_Technical_Research_and_Documentation_v1.1.md)
- [`data/processed/metadata/validation_report.json`](../../data/processed/metadata/validation_report.json)

---

## 1. Track A Readiness Summary (ETH Zurich Wheat `10.3929/ethz-b-000739194`)

All Phase 2/3 integrity guarantees have been re-verified against primary dataset artifacts and encoded into automated Phase 4 runtime contracts:

| Verification Dimension | Verified State | Enforcement Mechanism in Phase 4 |
|---|---|---|
| **Sample Universe (`S0`)** | `1,628` pre-lesion observations across `260` tracked leaves (`72` unique `plot_UID`s; `2023`: `936`, `2024`: `692`) | [`data/processed/metadata/samples.csv`](../../data/processed/metadata/samples.csv) treated as read-only source of truth; Phase 4 adds derived manifests in `data/processed/phase4/` only. |
| **Target Censoring (`H3`, `H5`, `H7`)** | Nullable `Int64` with explicit `<NA>` for right-censored sequences (`H3`: `14` `<NA>`, `596` pos, `1,018` neg; `H5`: `21` `<NA>`, `998` pos, `609` neg; `H7`: `26` `<NA>`, `1,224` pos, `378` neg) | Loss functions and metrics strictly mask out `<NA>` targets per horizon; censored origins are never imputed as `0`. |
| **Temporal Causality (`t0` & Weather)** | `t0 < first_lesion_timestamp` and `n_lesion_at_t0 == 0` for `1,628/1,628`; causal hourly weather windows end strictly at `floor(t0_utc, 'h') - 1h` (`168` rows for `7d`, `336` rows for `14d`) | Re-checked programmatically per batch/run; no future frames (`obs_index > idx_t0`) or future meteorology (`hours_before_t0 >= 0`) allowed. |
| **Plot & Leaf Split Isolation** | Plot-grouped stratified splits: `train = 1,142` (`44` plots, `180` leaves), `validation = 244` (`10` plots, `39` leaves), `test = 242` (`18` plots, `41` leaves); `0` shared `plot_UID` or `leaf_UID` | Preserved verbatim from `data/processed/splits/*.csv`, alongside secondary cross-year protocol (`train_2023 = 936`, `test_2024 = 692`, `0` plot overlap). |
| **Scaler & Normalization Isolation** | Raw physical units in `weather_7d`/`14d` | Standardizers/imputers (`StandardScaler`, medians) must call `.fit()` **exclusively on the training split** inside each protocol/fold. |

---

## 2. Phase 3 Mask-Semantics & Leakage Audit Carry-Over Rules

Following [`docs/PHYTOQ_Phase_3_Final_Data_Integrity_Audit.md`](../PHYTOQ_Phase_3_Final_Data_Integrity_Audit.md), pixel value `85` across `1,628` segmentation masks (`{0: bg, 42: leaf, 85: LESION/LeafDamage, 127: INSECT_DAMAGE, 170: POWDERY_MILDEW (0 px), 212: PYCNIDIA, 255: RUST}`, `n_other == 0`) was traced to `RadekZenkl/leaf-toolkit` and `sympathique-wheat/Processors/SymptomTracker.py`:

1. **Zero Mask-ID Leakage into PhytoQ Features:** Only binary `mask > 0` was applied in `scripts/preprocess_images.py` to remove acrylic-plate/edge backgrounds. Class-ID masks (`mask_path`) are **strictly excluded** from all Phase 4 model inputs (`runtime assertion`).
2. **Forbidden `mask == 85` Hole-Zeroing (`Strategy S1 Rejected`):** Blacking out `mask == 85` regions creates artificial shape cutouts correlating strongly with future lesion labels (`H3+ = 75.8%` when `n85_max_cc >= 1,000 px`). Phase 4 preserves `Strategy S0 / S2` intact leaf RGB inputs.
3. **Mandatory Multi-Stratum Evaluation Matrix:** Because `958 / 1,628` samples carry non-zero `85` pixels (`33` with margin-excluded `>= 1,000 px` lesions and insect collars), pooled `S0` metrics alone conflate pre-symptomatic stress with incipient/margin necrosis. Every Track A model is evaluated simultaneously across:
   - **`S0` (`N = 1,628`, `test = 242`)**: Full plot-grouped pre-lesion benchmark.
   - **`S3a` (`n85_max_cc < 500`, `N = 1,398`, `test = 202`)**: Removes out-of-polygon margin lesions and major incipient blobs (`>= 500 px`).
   - **`S3b` (`n85 == 0`, `N = 670`, `test = 68`)**: Strictly zero `mask == 85` pixels.
   - **`sym0` (`n_rust == 0 & n_pycn == 0`, `N = 598`, `test = 61`)**: Zero fruiting-body symptoms at `t0`.
   - **`S3c` (`la_damaged == 0`, `N = 326`, `test = 27`)**: Exploratory ultra-pure zero-damage sensitivity slice (`3` `H3+` in test — treated as descriptive rather than standalone primary benchmark due to low statistical power).
   - **Sub-day exclusion sensitivity (`days_until_first_lesion >= 0.5 d` or `<NA>`)**: Excludes the `11` sub-12h boundary pairs (including `dt = 60 s` in `ESWW0070180_5__20230527_175435`).
4. **Constrained White-Mark Suppression (`Strategy S4` Ablation):** Raw `R,G,B > 210` misclassifies sunlit vein glare (up to `2.28%` in `ESWW0090110_10__20240605_130524`). Phase 4 implements an optional on-the-fly neutral-chroma (`max(R,G,B) - min(R,G,B) < 25`) + top/bottom `22%` foreground edge-band marker suppression with median leaf-inpainting, benchmarked explicitly against unsuppressed RGB.
5. **Aspect-Ratio & Spatial-Resolution Contract:** Native leaf crops are wide elongated ribbons (`width ~ 4500–5100 px`, `aspect_ratio ~ 6:1`). Phase 4 avoids destructive `1:1` squashing by resizing/padding onto an elongated aspect-preserving canvas (`128 × 512`, `aspect = 4:1`) plus center/multi-tile representations.

---

## 3. Track B Readiness Summary (Isolated Real-Only IoT Benchmarks)

No ETH wheat labels or timestamps are mixed with Track B datasets:
1. **`AgriDataValue` Grapevine Real-Only (`data/processed/sensors/agridatavalue_vine_real_only_cleaned.csv`)**: `1,511` real daily rows (`2020-02-26` to `2024-04-28`; synthetic Gaussian-copula files excluded). Verified annual disease counts: `down_mildew` (`204` pos total: `44/45/40/60/15` across `2020–2024`), `powdery_mildew` (`209` pos total: `54/40/40/60/15`), `botrytis` (`20` pos total), `erysiphe` (`5` pos total). Suitable targets: `down_mildew` and `powdery_mildew` under strict chronological split (`2020–2021` train, `2022` val, `2023–2024` test with embargo gap).
2. **Lecce Multi-Sector Precision Irrigation IoT (`data/raw/iot/mendeley_c837v6p8ph_lecce/dataset_zone_{1..5}_preprocessed.csv`)**: Verified real in-situ `soil_moisture`, `ec`, `ph`, `irrigation_duration_minutes`, soil temperatures, and weather covariates across `5` farm sectors (`9,531` / `11,929` / `1,118` / `12,676` / `11,814` hourly rows) with `24h` continuous forecast targets (`target_point_24h`, `target_mean_24h`). Evaluated under strictly chronological block splits with embargo gap.

---

## 4. Documented Limitations Explicitly Accepted Entering Phase 4

1. Biological latent infection time (`t_inf`) is unobserved; labels capture **future visible necrotic lesion onset** (`n_lesion > 0`).
2. Only `2–5` leaves remain completely lesion-free for an entire tracking window (`has_future_lesion == False`), so classification forecasts **near-term emergence timing (`H3`, `H5`, `H7`)** among pre-lesion trajectories rather than disease-free control populations.
3. No on-site soil or leaf-wetness IoT sensors exist in ETH `10.3929/ethz-b-000739194` (evaluated separately in Track B).
4. Purest sub-strata (`S3b` `test=68`, `S3c` `test=27`) carry wider confidence intervals than pooled `S0` (`test=242`).
5. MeteoSwiss `KLO` provides regional auxiliary covariates (`~11.5 km` from Lindau-Eschikon) rather than plot-level radiation/precipitation gauges.
