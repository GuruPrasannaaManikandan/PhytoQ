# 03 — Data Engineering in PhytoQ

## 1. Ingestion & Manifests
- `data/processed/phase4/phase4_sample_manifest.csv` (`1,628` rows × `64` cols) indexes every forecast origin `sample_id`, `leaf_UID`, `plot_UID`, `t0`, `split`, `image_path`, `weather_14d_path`, and `label_H3`/`label_H5`/`label_H7`.

## 2. Causal Sequence & Weather Alignment
- **Images (`src/data/sequence_builder.py`):** `build_causal_sequence_index` groups by `leaf_UID`, sorts by `obs_index_in_seq` and `t0_dt`, and asserts `r["t0_dt"] <= cur_t0` so no future photo can ever enter the `<= 4`-frame sequence.
- **Weather (`src/data/weather_loader.py`):** Loads `336`-hour (`14`-day) CSVs where `hours_before_t0 < 0` (`11` channels = `9` core variables + `2` missingness flags).

## 3. Anti-Leakage Controls
- **Plot/Leaf Isolation:** `train` (`1,142`), `validation` (`244`), and `test` (`242`) have `0` shared `plot_UID` and `0` shared `leaf_UID`.
- **Train-Only Scaling (`src/data/metadata_features.py`):** `TrainOnlyScaler` and `MetadataEncoder` fit solely on `train`.
- **Forbidden Columns (`src/data/config.py`):** `FORBIDDEN_FEATURE_COLS` blocks `sample_id`, targets, and `t0` mask pixel counts.
