# PhytoQ Phase 15 — Three-Modality Data Pipeline Specification

**Module:** [three_modality_exporter.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/export/three_modality_exporter.py)

- **Explicit Linkage:** Every exported sample records `linkage_level="leaf_rgb_to_plot_iot_explicit"` alongside `plot_id`, `plant_id`, `leaf_id`, `iot_calibration_versions`, `bio_t_last_neg_utc`, `bio_t_first_pos_utc`, `bio_state`, `bio_confidence`, and modality masks (`has_rgb`, `has_weather`, `has_iot`).
- **Leakage Controls:** Plot-grouped splits, strict `t < t0_utc` for IoT/weather, `t <= t0_utc` for RGB, `max_interp_gap_steps=0`, `TrainOnlyScaler` fit strictly on `train` split, and `H3_end_utc` / `H5_end_utc` / `H7_end_utc` forecast cutoffs.
- **Isolation:** Does not read or merge Track A or Track B datasets.
