# PhytoQ Phase 11 — Three-Modality Data Preparation Specification

**Module:** [three_modality_exporter.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/export/three_modality_exporter.py)  
**CLI Trigger:** `python -m src.field_data.cli export --season 2027 --out-dir data/field_store/export`

## Causal & Leakage-Free Guarantees
1. **Plot-Grouped Splits:** Plots are deterministically partitioned into `train` / `validation` / `test` (`70/15/15`) so no plot, plant, or leaf ever leaks across splits.
2. **Strict Causal Cutoffs:**
   - RGB images satisfy `t <= t0_utc` (`allow_equal=True`).
   - IoT and meteorological sequences satisfy `t < t0_utc` (`allow_equal=False`), aligned via `align_time_series(..., max_interp_gap_steps=0)` so missing timestamps remain `NaN` rather than silently interpolated.
   - Forecast endpoints `H3_end_utc`, `H5_end_utc`, and `H7_end_utc` are attached via `get_forecast_cutoffs(t0_utc)`.
3. **Train-Only Scaling:** `TrainOnlyScaler.fit(...)` (reused from [weather_loader.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/data/weather_loader.py)) is fitted strictly on `split == "train"` tensors.
4. **Explicit Availability Masks:** Every row in `samples.csv` carries `has_rgb`, `has_weather`, and `has_iot` binary flags alongside `sequences_raw.npz`, `scalers.json`, and `export_manifest.json`.
5. **Scope Boundary:** No three-modality model is trained in Phase 11 because prospective field data has not yet been collected.
