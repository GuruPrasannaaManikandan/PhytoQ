# PhytoQ Phase 15 — Model-Ready Feature Extraction Specification

**Module:** [pipeline.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/features/pipeline.py)  
**CLI:** `python -m src.field_data.cli export-features --export-dir ... --out-csv ...`

- **RGB (`extract_rgb_features`):** Channel means, `ExG` greenness index, foreground fraction, gradient sharpness, and optional `cnn_embedder` hook.
- **Weather & IoT (`extract_temporal_modality_features`):** Per-variable availability fraction, mean, max, min, and cumulative rainfall/precip from causal `(T, C)` tensors.
- **Provenance & Scope:** Records `export_samples_sha256` and timestamp; strictly separated from model training (no 3-modality model trained on synthetic fixtures).
