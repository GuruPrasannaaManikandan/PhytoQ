# PhytoQ Phase 12 — Three-Modality Exporter & Leakage Audit

**Target:** [three_modality_exporter.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/export/three_modality_exporter.py)

## 1. Adversarial Leakage Test Results
1. **Future Observation Injection (`t == t0_utc` and `t > t0_utc`):** Injecting `999.0` for IoT `soil_vwc` and `99.0` for weather `air_temp` at `t0_utc` and `t0_utc + 1h` produced **`0.0` maximum absolute difference** in `iot_raw` and `weather_raw` tensors in `sequences_raw.npz`, and bit-for-bit identical `scalers.json`.
2. **Plot-Grouped Split Isolation:** Verified `0` plot overlap across `train`, `validation`, and `test` splits in `samples.csv` (reproduced in `test_exporter_blocks_future_observations_and_preserves_train_only_scaler`).
3. **Train-Only Scaler:** `TrainOnlyScaler.fit(arr[tr_mask])` fits strictly on `split == "train"` tensors.
4. **QC Filtering & Missingness:** `align_time_series` filters `qc_flag == "OK"` and `max_interp_gap_steps=0`, preserving missing intervals as `NaN` in `sequences_raw.npz` and recording `has_rgb`, `has_weather`, and `has_iot` masks in `samples.csv`.
5. **Track A / Track B Isolation:** Confirmed zero reads or writes to `data/processed/phase4/`, `runs/`, or Track B artifacts.

## 2. Operational Limitations Noted
- `export_three_modality_dataset` does not yet join `biological_sample` / `qpcr_assay` infection intervals (`t_last_neg_utc`, `t_first_pos_utc`) into `samples.csv`, because prospective field ground-truth export schema awaits pathologist sign-off.
- When fewer than `3` plots exist (`len(plots) < 3`), all plots are assigned to `train` (`n_va = 0`), which is safe for smoke fixtures but unsuitable for model evaluation.
