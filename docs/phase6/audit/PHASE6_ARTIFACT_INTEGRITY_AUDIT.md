# PHYTOQ — PHASE 6 PART A: REPOSITORY & ARTIFACT INTEGRITY AUDIT (`P6-A-01`)

**Audit Date:** 2026-11-28  
**Verification Script:** [`docs/phase6/scripts/p6_part_a_integrity_and_manuscript_trace.py`](../scripts/p6_part_a_integrity_and_manuscript_trace.py)  
**Machine-Readable Outputs:**  
- [`docs/phase6/results/p6_artifact_checksum_inventory.json`](../results/p6_artifact_checksum_inventory.json) (`5,164` tracked non-crop/non-cache files)  
- [`docs/phase6/results/p6_a01_integrity_audit.json`](../results/p6_a01_integrity_audit.json)

---

## 1. Checksum & Immutability Verification (Phases 2–5)

Independently recomputing full SHA-256 hashes across repository files and comparing against previously recorded values in [`src/validation/integrity.py`](../../../src/validation/integrity.py) and [`docs/phase5/PHASE5_FINAL_RESEARCH_AUDIT.md`](../../phase5/PHASE5_FINAL_RESEARCH_AUDIT.md) confirms **12 / 12 recorded SHA-256 prefixes match identically**:

| Artifact Path | Size (Bytes) | Recorded SHA-256 Prefix | Independently Recomputed Prefix | Integrity Status |
|---|---:|---|---|---|
| `data/processed/metadata/samples.csv` | `1,455,863` | `69bead687bd54fad` | `69bead687bd54fad` | **Verified Immutable** |
| `docs/phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.md` | `31,514` | `a1f03126d62e4d30` | `a1f03126d62e4d30` | **Verified Match** |
| `docs/phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.pdf` | `11,157,809` | `6c7435649f71c410` | `6c7435649f71c410` | **Verified Match (`11` pages, `%PDF-1.4` + `%%EOF`)** |
| `docs/phase5/PHASE5_EXPERIMENT_REGISTRY.md` | `3,990` | `431484ccba4da053` | `431484ccba4da053` | **Verified Match** |
| `docs/phase5/PHASE5_INITIAL_AUDIT.md` | `6,768` | `f30f3f73d40529c5` | `f30f3f73d40529c5` | **Verified Match** |
| `docs/phase5/PHASE5_TEMPORAL_AND_BIOLOGICAL_VALIDITY.md` | `8,682` | `735434867bbf9101` | `735434867bbf9101` | **Verified Match** |
| `docs/phase5/PHASE5_STRICT_LESION_FREE_EVALUATION.md` | `9,641` | `7ec77bc38736210a` | `7ec77bc38736210a` | **Verified Match** |
| `docs/phase5/PHASE5_GENERALIZATION_AND_ROBUSTNESS.md` | `10,424` | `b18cf68e66022218` | `b18cf68e66022218` | **Verified Match** |
| `docs/phase5/PHASE5_QUANTUM_CLASSICAL_CRITICAL_ANALYSIS.md` | `9,764` | `dd2a0abbbe698c66` | `dd2a0abbbe698c66` | **Verified Match** |
| `docs/phase5/PHASE5_EXTERNAL_DATASET_VALIDATION.md` | `11,475` | `fe270425d9146222` | `fe270425d9146222` | **Verified Match** |
| `docs/phase5/PHASE5_INTERPRETABILITY_AND_ERROR_ANALYSIS.md` | `10,584` | `471e83088c0fab9e` | `471e83088c0fab9e` | **Verified Match** |
| `docs/phase5/PHASE5_REPRODUCIBILITY_PACKAGE.md` | `7,165` | `c01a3c744e236f50` | `c01a3c744e236f50` | **Verified Match** |

Additional upstream hashes verified on disk:
- `configs/phase4_base.yaml`: `1,581` bytes (`abf1fc9cae9415d9`)
- `data/processed/splits/train.csv`: `1,019,886` bytes (`e14d09226c28d6ff`)
- `data/processed/splits/validation.csv`: `219,516` bytes (`b9f4bbe9ff880c21`)
- `data/processed/splits/test.csv`: `217,693` bytes (`4051613dc4d2a230`)
- `data/processed/splits/split_summary.json`: `1,525` bytes (`294840fa6bb2d195`)

---

## 2. Model Checkpoints, Figures & Result File Completeness

1. **Phase 4 Checkpoints (`runs/phase4/`):** All **`69 / 69` `.pt` state_dict checkpoints** load cleanly with `torch.load(..., weights_only=True)` (`0` corrupt/empty checkpoints).
2. **Phase 5 Checkpoints Gap (`runs/phase5/`):** **`0` checkpoint files exist inside `runs/phase5/`**. Every newly trained Phase 5 model (`P5-STR-02`, `P5-STR-03`, `P5-GEN-02`, `P5-GEN-03`, `P5-QML-01/02`, `P5-EXT-01`) evaluated predictions in-memory and wrote metric CSVs without persisting `.pt` model weights. Consequently, Phase 5 retrained models require full re-training from source scripts rather than direct weight loading.
3. **Figures (`12 / 12`) & Source CSVs (`19 / 19`):** All `12` PNG figures (`p5_fig01`..`p5_fig12`) and `19` CSV tables under `data/processed/phase5/figure_source_data/` are referenced directly in [`src/phase5/generate_publication_figures.py`](../../../src/phase5/generate_publication_figures.py) / [`src/phase5/strict_cohorts.py`](../../../src/phase5/strict_cohorts.py). Byte-for-byte SHA-256 verification confirms `12 / 19` source CSVs are exact copies of Phase 4/5 result CSVs, `fig06_year_shift_source.csv` is a `ks_stat`-sorted copy of `p5_gen01_year_distribution_shift.csv`, and the remaining `6` are programmatic aggregations directly from result tables/manifests.

---

## 3. Manuscript Table Traceability Discrepancy Caught

Programmatic verification of `Table 2` in [`PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.md`](../../phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.md) against [`deep_and_quantum_summary.csv`](../../../data/processed/phase4/results/deep_and_quantum_summary.csv) and [`tabular_baselines_summary.csv`](../../../data/processed/phase4/results/tabular_baselines_summary.csv):

- **42 / 42 checked core deep/dummy cells matched within `<= 5e-5` rounding.**
- **Caught Table 2 / Footnote Discrepancy (`Low–Medium Severity`):** Manuscript Table 2 line 104 reports `E1_weather_rf (Tab)` Primary `H7` as `0.8586 / 0.624*` with footnote *"Classical `E1_weather` RF reaches `0.8586` (`H7 GRU` shown)"*. Independently querying `tabular_baselines_summary.csv` reveals that `E1_weather` `rf` on `primary_plot_grouped` `H7` `S0` actually scored **`PR-AUC = 0.8684 / ROC-AUC = 0.6568`** (higher than `E1_weather_gru_14d`'s `0.8586 / 0.624`). The manuscript footnote inadvertently quoted the `GRU` number when trying to reference `RF`.

---

## 4. Part A Conclusion

Repository provenance, `samples.csv` immutability, all `69` Phase 4 checkpoints, all `12` figures, all `19` source CSVs, and the `11`-page PDF are **intact and verified**, with two minor findings documented: (1) zero saved `.pt` checkpoints under `runs/phase5/` and (2) the `E1_weather_rf` `H7` footnote transposition in manuscript Table 2.
