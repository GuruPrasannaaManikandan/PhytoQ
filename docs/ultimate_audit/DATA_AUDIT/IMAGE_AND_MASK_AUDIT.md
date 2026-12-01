# Image and Mask Audit (`docs/ultimate_audit/DATA_AUDIT/IMAGE_AND_MASK_AUDIT.md`)

- **RGB Crops:** Aspect-preserving `(96, 384, 3)` leaf crops verified by `src/pipeline.py --stage validate` (`non_rgb_image_paths = 0`).
- **Mask Leakage Guard:** `src/data/image_loader.py` rejects mask paths; `mask_integrity_and_exclusion` passed (`n_other_pixels = 0`).
- **Observed Mask Values (20-mask sample):** `[0, 42, 85, 127, 212, 255]`.
