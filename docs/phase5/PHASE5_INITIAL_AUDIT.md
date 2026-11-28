# PHYTOQ — PHASE 5 INITIAL REPOSITORY AND SCIENTIFIC AUDIT

**Audit Date:** 2026-11-28  
**Branch / Base Commit:** `main` at `e45cc70` (`[origin/main] Merge remote origin/main history and preserve LICENSE`)  
**Inherited Baseline Classification:** `PHASE 4 COMPLETE WITH DOCUMENTED LIMITATIONS`

---

## 1. Preserved Existing Research State (Phase 2–4)

All upstream assets, Phase 3 investigation records, and Phase 4 artifacts remain strictly preserved on disk without alteration:
- **Upstream Immutable Dataset (`data/processed/`):** `samples.csv` (`1,628` origins across `260` leaves / `72` plots; `SHA-256: 69bead687bd54fad9095b11a5fbca9434a80ffd7bf608970691de871cd39a3ab`), plot-grouped `splits/{train,validation,test}.csv` (`1,142 / 244 / 242`), aligned leaf-masked RGB `.jpg` crops, aligned `.png` masks, `168h` (`weather_7d`) and `336h` (`weather_14d`) CSVs.
- **Phase 3 Documentation (`docs/PHYTOQ_Phase_3_*`):** `Technical_Research_and_Documentation_v1.0.{md,pdf}`, `v1.1.{md,pdf}`, and `Final_Data_Integrity_Audit.{md,pdf}`. Preserved read-only.
- **Phase 4 Source Code & Configs (`src/`, `configs/phase4_base.yaml`, `requirements-phase4.txt`):** `data/`, `validation/`, `models/`, `training/`, `evaluation/` modules; `69` trained `.pt` checkpoints under `runs/phase4/`.
- **Phase 4 Result Tables (`data/processed/phase4/results/`):**
  - `tabular_baselines_summary.csv` (`996` rows), `tabular_feature_importances.json`
  - `deep_and_quantum_summary.csv` (`675` rows), `deep_and_quantum_comparisons.csv` (`21` paired tests)
  - `track_b_agridatavalue_results.csv` (`66` rows), `track_b_lecce_results.csv` (`5` rows)
  - `subgroup_breakdown.csv` (`78` rows), `error_analysis_fp_fn.json`, `gradcam_audit_summary.json`
- **Automated Test Suite (`tests/`):** `21 / 21` passing (`pytest tests -v`, `40.43s`), covering `5` Phase 2 legacy invariants plus `16` Phase 4 data, metric, model/VQC, and integration tests.

---

## 2. Critical Scientific Gaps & Missing Evidence Entering Phase 5

Independent auditing of Phase 4 identified **seven major weaknesses** that must be tested rather than accepted before manuscript preparation:

1. **Pre-Lesion Claim Fragility (`mask == 85` Sub-Threshold & Margin-Excluded Lesions):** Phase 4 defined pre-lesion solely via `n_lesion_at_t0 == 0`. Yet `958 / 1,628` origins (`58.8%`) already contain `mask == 85` (`LESION / LeafDamage`) pixels excluded by `SymptomTracker.py`'s `<500/1000 px` size gates and white-dot polygon crop (`33` carry components `>= 1,000 px`). Phase 4 tested models *trained on pooled `S0`* on test subsets (`S3b N=68`, `S3c N=27`), leaving unanswered: *(a) how much signal survives when training/evaluation are restricted to zero-`85` (`Cohort B`) or strictly symptom-free (`Cohort C`) cohorts via higher-powered 5-fold plot-grouped CV (`N=670` and `N=326/366`), and (b) whether a stricter target including raw `85` onset yields different learnability?*
2. **Temporal & Biological Terminology Precision:** ETH `739194` lacks molecular `t_inf` inoculation timestamps; inter-visit intervals create detection-delay uncertainty; `n_lesion_at_t0 == 0` coexists with `n_rust > 0` (`999 / 1,628`), `n_pycn > 0` (`~148`), and `n85 > 0` (`958`). An exact operational label definition is needed before titling a manuscript.
3. **Generalization & Calibration Gaps:** Phase 4 lacked systematic `2023 -> 2024` distribution-shift diagnostics (weather/acquisition/cultivar drift), temperature/Platt recalibration checks, multi-window/noise-robustness curves (`3d` vs `7d` vs `14d` + Gaussian weather noise), and image resolution/aspect-squashing ablations (`96x384` vs `128x512` vs `224x224`).
4. **Incomplete Quantum Ablations & Classical Bottleneck Control:** Phase 4 ran `6q`/`6d` and `reupload` ablations for **only `seed=42`** on `primary H3/H5`, tested no entanglement/depth ablations (`L=1,2,3`; product vs linear vs ring CNOT), and never tested an **unconstrained wider classical Transformer (`d_bot=16, 32`)** to check if `d_bot=4` artificially compressed classical attention.
5. **Lack of Independent External Longitudinal Crop Validation:** Phase 4 Track B tested vineyard weather/mildew (`AgriDataValue`) and tomato/irrigation soil IoT (`Lecce`), but did **not** test an independent external longitudinal wheat dataset. Local archive `data/raw/longitudinal/zenodo_22769969/Plant_Phenomics_Data_and_Models.zip` contains `240` longitudinal UAV wheat stripe rust spatial tiles (`718` pre-threshold observations at `DAI 20, 26, 27` -> predicting `DAI >= 33` threshold crossing).
6. **Shallow Interpretability & Modality Reliance Quantification:** Phase 4 ran Grad-CAM on only `4` frames and lacked permutation/temporal-step weather saliency, test-time modality-drop ablations (`E4/E5/E6` without weather vs without RGB), and VQC state/measurement analysis.
7. **Publication Packaging:** Publication figures with machine-readable source CSVs, structured manuscript (`MD` + `PDF`), and clean offline reproducibility checks remain to be produced.

---

## 3. Proposed Phase 5 Execution Sequence

1. **Part 1:** Preserve & audit Phase 3–4 records (`PHASE5_INITIAL_AUDIT.md`, `PHASE5_EXPERIMENT_REGISTRY.md`).
2. **Part 2 & 3:** Reconstruct exact `SymptomTracker.py` / `MaskAligner.py` annotation rules, construct `Cohort A/B/C1/C2/D1–D3`, generate 5-panel native visual evidence, re-evaluate saved checkpoints + retrain models on strict cohorts (`5`-fold plot-grouped CV + held-out test), audit strict onset targets, and define exact forecasting terminology.
3. **Part 4:** Run cross-year domain shift diagnostics, post-hoc validation calibration check, `3d/7d/14d` window & noise stress tests, `(96x384 / 128x512 / 224x224)` image resolution ablations, and multi-seed subgroup robustness.
4. **Part 5:** Execute multi-seed (`42, 1337, 2026`) quantum-classical ablations (`4q vs 6q`, depth `L=1,2,3`, `none/linear/ring` entanglement, `reupload`, wider classical `d=16, 32`), circuit call counts & compute cost profiling.
5. **Part 6:** Audit all local external candidates and execute zero-leakage longitudinal external wheat validation on `Zenodo 22769969` (5 spatial folds × `LogReg`, `RF`, `LGBM`, `GRU+E5 Classical Attn`, `GRU+E6 Quantum Attn`).
6. **Part 7:** Execute multi-image Grad-CAM over `Cohort B/C/D`, temporal weather saliency & permutation importance, test-time modality-drop ablations, and VQC state/measurement variance audit.
7. **Part 8–11:** Export machine-readable figure source CSVs, render publication figures (`12+` figures), draft publication manuscript (`docs/phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.{md,pdf}`), reproducibility guide (`PHASE5_REPRODUCIBILITY_PACKAGE.md`), run full tests, and finalize [`PHASE5_FINAL_RESEARCH_AUDIT.md`](PHASE5_FINAL_RESEARCH_AUDIT.md).
