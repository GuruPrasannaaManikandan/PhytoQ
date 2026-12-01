# Phase 16 — Dataset and Cohort Final Report

- **Primary Track A Dataset (ETH *SympAtique* + MeteoSwiss KLO):** `1,628` pre-lesion origins (`260` unique leaves, `72` unique plots; `2023`: `936`, `2024`: `692`).
- **Horizon Label Counts (`phase4_sample_manifest.csv`):**
  - `H3` (`+3d`): `1,018` negative, `596` positive, `14` right-censored (`base_rate = 0.3693`, `S0` test `n = 238`, `base_rate = 0.3739`).
  - `H5` (`+5d`): `609` negative, `998` positive, `21` right-censored (`S0` test `base_rate = 0.6186`).
  - `H7` (`+7d`): `378` negative, `1,224` positive, `26` right-censored (`S0` test `base_rate = 0.7821`).
- **Strict Cohorts (`p5_str02_03_strict_retrained_cv.csv`):** `Cohort_B` (`strict_mask85_zero`, `n = 663` OOF at `H3`, `140` positive, `base_rate = 0.2112`) restricts origins to zero prior `class 85` lesion pixels. Zero `class 85` pixels does **not** establish absence of biological infection.
- **External & Isolated Benchmarks:** External Zenodo wheat (`5`-fold CV, `base_rate = 0.7355`), Track B AgriDataValue & Lecce IoT (strictly isolated).
