# Data Quality Report (`docs/ultimate_audit/DATA_AUDIT/DATA_QUALITY_REPORT.md`)

- **Manifest (`data/processed/phase4/phase4_sample_manifest.csv`):** `1,628` rows × `64` columns; `260` unique `leaf_UID`, `72` unique `plot_UID`; `2023`: `936`, `2024`: `692`.
- **Splits:** `train = 1,142`, `validation = 244`, `test = 242` (`H3`: `238`, `H5`: `236`, `H7`: `234` non-censored test origins).
- **Horizons:** `H3` (`1,018` neg / `596` pos / `14` censored), `H5` (`609` / `998` / `21`), `H7` (`378` / `1,224` / `26`).
- **Missingness:** Weather missingness is explicitly encoded via `is_missing_eth_temp` and `is_missing_eth_rh` flags (`11` total channels = `9` core + `2` flags).
