# PHYTOQ — PHASE 4 SPLIT AND LEAKAGE PROTOCOL

**Project:** PhytoQ  
**Date:** 2026-11-27  
**Applies to:** Track A (ETH Zurich Wheat `S0`–`S3c`) and Track B (Isolated IoT Forecasting)

---

## 1. Track A Split Protocols (Plot-Disjoint & Temporal Cross-Year)

### 1.1 Primary Protocol (`primary_plot_grouped`)
Preserved immutably from [`data/processed/splits/`](../../data/processed/splits/):
- **Grouping Unit:** Entire field plots (`plot_UID`) stay strictly inside a single split. Because multiple monitored leaves (`leaf_UID`) come from the same plot and consecutive observations (`t0`) come from the same leaf, plot-level grouping simultaneously blocks repeated-leaf memorization and plot microclimate leakage.
- **Exact Counts (`S0`, `N = 1,628`):**
  - **`train`:** `1,142` samples (`70.15%`), `44` plots, `180` leaves (`2023`: `650`, `2024`: `492`).
  - **`validation`:** `244` samples (`14.99%`), `10` plots, `39` leaves (`2023`: `128`, `2024`: `116`).
  - **`test`:** `242` samples (`14.86%`), `18` plots, `41` leaves (`2023`: `158`, `2024`: `84`).
  - **Overlap:** `0` shared `plot_UID`, `0` shared `leaf_UID`, `0` shared `sample_id`.

### 1.2 Secondary Temporal Generalization Protocol (`year_generalization`)
Evaluates out-of-season robustness where seasonal fungal dynamics and weather baselines shift:
- **`train_2023`:** `936` samples (`28` plots, `133` leaves; `90%` train / `10%` plot-grouped internal early-stopping slice when training neural models).
- **`test_2024`:** `692` samples (`44` plots, `127` leaves).
- **Plot overlap (`2023` vs `2024`):** `0`.

### 1.3 Stratified Evaluation Slices
Models are evaluated (without re-tuning thresholds on test strata) on:
`S0` (`N=1,628`), `S3a` (`n85_max_cc < 500`, `N=1,398`), `S3b` (`n85 == 0`, `N=670`), `sym0` (`n_rust == 0 & n_pycn == 0`, `N=598`), `S3c` (`la_damaged == 0`, `N=326`, descriptive), and `dt >= 0.5d` (`N=1,617`, excluding `11` sub-12h boundary pairs).

---

## 2. Hard Anti-Leakage Rules Enforced in Code

1. **Right-Censoring Preservation:** `label_H3`, `label_H5`, and `label_H7` retain nullable `<NA>` whenever `(seq_end_timestamp - t0) < H` without prior lesion onset. Censored samples are masked out of binary cross-entropy loss and metric calculation; never imputed as `0`.
2. **Causal Weather Boundary (`hours_before_t0 < 0`):** Weather sequences end at `floor(t0_utc, 'h') - 1h`. Exact assertions run inside `src/data/weather_loader.py` and `src/validation/integrity.py`.
3. **Causal Longitudinal RGB Boundary (`t <= t0`):** Historical frame sequence builders (`src/data/sequence_builder.py`) admit only frames from the same `leaf_UID` and same `split` whose timestamp and `obs_index_in_seq` are `<= t0`.
4. **Forbidden Column Allowlist (`FORBIDDEN_FEATURE_COLS`):** Identifiers (`sample_id`, `leaf_UID`, `plot_UID`), future outcomes (`first_lesion_timestamp`, `days_until_*`, `has_future_lesion`), file paths, targets, and upstream mask-derived counts (`n_lesion_at_t0`, `n85*`, `placl_at_t0`, `la_*`) are hard-blocked via `assert_feature_allowlist()`.
5. **No Mask Input to Models (`assert_non_mask_path`):** Segmentation class-ID PNGs (`mask_path`) cannot enter any dataloader or forward pass; only intact leaf-masked RGB `.jpg` crops are consumed.
6. **Train-Only Fitting of Preprocessing & Thresholds:** `TrainOnlyScaler`, `MetadataEncoder`, missing-value medians, and operating classification thresholds (tuned on `validation` via Youden-J / F1 if reported) are fitted strictly without peeking at `test`.

---

## 3. Track B Split Protocol (Strictly Isolated)

1. **`AgriDataValue` Grapevine Real-Only (`N = 1,511` daily rows, `2020–2024`):**
   - Strictly chronological year-ordered block split with `>= 14`-day embargo gaps between blocks: `train = 2020–2021`, `validation = 2022`, `test = 2023–2024` (after sliding lookback `W = 7` or `14` days strictly `<= t`).
   - Targets: future `down_mildew` and `powdery_mildew` occurrence over `H in {1, 3, 7}` days (`max` label inside `(t, t+H]` for multi-day risk forecasting, tested alongside exact day-`t+H`).
2. **Lecce 5-Sector Real IoT (`dataset_zone_{1..5}_preprocessed.csv`):**
   - Strictly chronological per-zone contiguous split (`70%` train / `15%` validation / `15%` test) with `48`-hour embargo buffer between blocks so `24h` lookback windows and `24h` forecast targets never overlap across split boundaries.
