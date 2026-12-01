# PhytoQ Phase 15 — Experiment Management & Governance Specification

**Module:** [governance.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/governance.py) & [randomizer.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/layout/randomizer.py)

- **Provisional Planning Baseline:** `6` cultivars (`CH_CLARO`, `RIBAND`, `ARINA`, `MONTALBANO`, `EXTASE`, `CELLULE`) × `3` treatments (`T0_F0I`, `T1_0F0I`, `T2_0FI1`) × `5` blocks/season = `90` plots/season × `2` independently randomized seasons (`180` plot-seasons). Marked `PROVISIONAL_PENDING_APPROVAL` until PI & biostatistician sign-off.
- **Protocol Locking:** `register_experiment_design(..., lock=True)` blocks silent re-registration/mutation once locked; changes require `record_deviation()` with author, timestamp, reason, and affected observations.
- **Approvals & Replacements:** `record_approval()` tracks formal sign-off gates (`APPROVED` / `NOT_APPROVED` / `CONDITIONAL`); `record_plot_replacement()` logs authorized plot substitutions without silent replacement.
- **Map Formats:** Exports CSV, vector SVG (`render_svg_field_map`), and printable PDF (`render_pdf_field_map`) with local meter coordinates only (never fabricating GPS).
