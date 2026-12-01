# Mask Semantics Report (`docs/ultimate_audit/DATA_AUDIT/MASK_SEMANTICS_REPORT.md`)

Defined in `src/data/config.py` (`MASK_CLASSES`):
- `0`: background
- `42`: healthy leaf tissue
- `85`: lesion / damage (used for visible lesion-threshold emergence labels)
- `127`: insect damage
- `170`: mildew
- `212`: pycnidia
- `255`: rust

**Scientific Boundary:** `mask85_px == 0` (`Cohort_B`, `670` origins) indicates zero pixels above the segmentation lesion-class threshold at `t0`, **not** biological absence of infection (latent infection or classes `212`/`255` may still be present).
