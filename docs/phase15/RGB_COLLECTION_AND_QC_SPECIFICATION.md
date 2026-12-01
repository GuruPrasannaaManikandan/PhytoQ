# PhytoQ Phase 15 — RGB Collection & Quality Control Specification

**Modules:** [rgb.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/ingestion/rgb.py) & [rgb_ops.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/operations/rgb_ops.py)

- **Traceability Chain:** `Season -> Field -> Block -> Plot -> Plant -> Leaf -> Camera -> Image` enforced via SQLite foreign keys.
- **Non-Destructive Quality Assessment (`assess_image_quality`):** Evaluates resolution (`width_px`, `height_px`), gradient sharpness (`BLUR_OR_FLAT_IMAGE`), exposure clipping (`EXPOSURE_CLIPPING`), mean luma, ColorChecker (`MISSING_COLORCHECKER`), and scale reference flags.
- **Preservation Guarantee:** Failing quality checks attach `qc_status` flags without deleting or modifying raw `JPEG`/`JPG`/`PNG` files; `sha256` prevents duplicate ingestion; `CameraProfile.clock_drift_seconds` adjusts capture timestamps to UTC.
