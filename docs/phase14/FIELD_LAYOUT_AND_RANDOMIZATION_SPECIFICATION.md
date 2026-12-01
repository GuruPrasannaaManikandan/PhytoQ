# PhytoQ Phase 14 — Field Layout & Randomization Specification

**Module:** [randomizer.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/layout/randomizer.py)  
**Season 1 Layout:** [SEASON1_RANDOMIZATION.csv](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase14/SEASON1_RANDOMIZATION.csv) (`seed=2027`, `5` blocks × `18` = `90` plots)  
**Season 2 Layout:** [SEASON2_RANDOMIZATION.csv](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase14/SEASON2_RANDOMIZATION.csv) (`seed=2028`, `5` blocks × `18` = `90` plots)

## 1. Layout & Buffer Geometry
- Configurable `FieldGeometry`: default `1.5 m × 6.0 m` plots (`9.0 m^2`), `1.5 m` inter-plot buffer alleys (non-host spring barley/ryegrass barrier per Phase 10.5), `2.0 m` inter-block buffers.
- All coordinates (`x_local_m`, `y_local_m`) are local relative meter offsets from `(0.0, 0.0)`; **no site GPS coordinates are fabricated**.

## 2. Verification & Exclusion Policy
- `verify_randomization()` enforces: exact `90` plots/season, zero duplicate `plot_id` or `(block_id, plot_number)`, every block contains all `18` `(cultivar_id, treatment_id)` pairs once, and every combination appears `5` times per season.
- Unusable/damaged plots are marked `status='EXCLUDED'` with `exclusion_reason` and are **never silently replaced** by another assignment.
