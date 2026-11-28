# PHYTOQ — PHASE 6 PART K: FINAL INDEPENDENT VALIDATION VERDICT

**Audit Completion Date:** 2026-11-28  
**Repository:** `C:\Users\CH.SC.U4CSE24138\PhytoQ` (`main`, `e45cc70`, no commits/pushes executed)  
**Revised Manuscript:** [`docs/phase6/paper/PHYTOQ_RESEARCH_MANUSCRIPT_PHASE6_REVISED.md`](../paper/PHYTOQ_RESEARCH_MANUSCRIPT_PHASE6_REVISED.md) ([Change Log](../paper/PHASE6_MANUSCRIPT_CHANGELOG.md))  
**Original Preserved Phase 5 Manuscript:** [`docs/phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.md`](../../phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.md) & [`.pdf`](../../phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.pdf)  
**Automated Verification Suite:** `25 / 25` passed in `19.57s` (`.venv\Scripts\python.exe -m pytest tests -v`, `0` failed, `0` skipped)

---

## FINAL VERDICT

> # **B. PUBLICATION READY AFTER MINOR CORRECTIONS**

---

## 1. Executive Summary

Following exhaustive, adversarial independent auditing across artifact checksums (`5,164` files), raw masks (`7,656,516,544` pixels across `1,628` PNGs), upstream ETH RDS records (`11,768` rows), `3,256` hourly weather files, `69` trained Phase 4 checkpoints, fresh de novo model training across `Cohort B`, `Cohort C`, cross-year `2023 -> 2024`, multi-seed `E5` vs `E6` + `TOST`/`Holm-Bonferroni`, and the external *Zenodo `22769969`* archive, **all core scientific findings of PhytoQ withstand rigorous scrutiny**. Zero Critical or High leakage defects invalidate any core dataset split or conclusion. However, Phase 6 uncovered **six minor-to-moderate methodological, statistical, and bibliographic discrepancies** (documented below and already patched in [`PHYTOQ_RESEARCH_MANUSCRIPT_PHASE6_REVISED.md`](../paper/PHYTOQ_RESEARCH_MANUSCRIPT_PHASE6_REVISED.md)) that must be reflected in the submission PDF before journal dispatch.

---

## 2. Work Completed & Reproduction Outcomes

- **Part A (Artifact Integrity):** `12/12` SHA-256 prefixes match identically (`samples.csv` = `69bead687bd54fad`); `69/69` Phase 4 `.pt` checkpoints load; `12/12` PNGs and `19/19` source CSVs trace programmatically; `42/42` checked core Table 2 cells match (`0` missing Phase 4 assets; `0` checkpoints saved in `runs/phase5/`). Caught `E1_weather_rf H7` footnote transposition (`0.8684 / 0.6568` actual vs `0.8586 / 0.624*` printed).
- **Part B (Independent Reproduction):** Bit-for-bit (`0.0000` delta) reproduction of `B1 Cohort B` (`N=670, H3 E1_LR=0.4074`), `B2 Cohort C` (`N=326, H3 E2_seq4=0.2184`), `B4 Cross-Year 2023->2024` (`E1_GRU 0.7180/0.9024/0.9480`, `2024 Cohort C1 0.6667/0.7000` vs RGB `0.1877/0.1326`), and `B5 Multi-Seed E5 vs E6` (`4q` & `6q`, `H3/H5`). Partial reproduction nuances documented for Zenodo `E6 > E5` (`p=0.010` vs `p=0.084–0.090` due to 8-thread plateau exit in Fold 3 `s1337`), VQC full-pass QNode counts (`~125k/187k` vs `~100k/150k`), and `224x224` suppressed check (`0.6037 A / 0.4963 B`).
- **Part C (Leakage & Validation Audit):** `0` Critical/High leakages across all `18` checklist criteria. Confirmed `0 / 45` folds triggered `run_strict_cohort_eval.py`'s unsafe `te_idx` validation fallback (`p6_c_str02_fallback_audit.csv`). Quantified `P5-GEN-03`'s `224x224` skipped mark suppression (uniform suppression strengthens `128x512 HD` superiority to `+0.050 A / +0.113 B`).
- **Part D (Biological & Temporal Validity):** Verified `7,656,516,544` mask pixels (`0` unmapped), `958` `85>0` frames (`100%` matching `placl > 0` in `data_leaf.rds`), `32/33` `D3` morphology survivors cropped solely by keypoint polygons, `256/260` transitions vs `4` right-censored, `24.34 h` median final-zero gap (`45.47 h p90`), and qualified that **`Cohort B` still carries `51.2%` rust and `4.3%` pycnidia** (only `Cohort C` `N=326` is clean across `{85,127,170,212,255}`).
- **Part E (External Validation Classification):** Audited `Plant_Phenomics_Data_and_Models.zip` (`Zenodo 22769969`) and classified `P5-EXT-01` as **`B. Related-task external benchmark`** (`512x512` UAV tiles straddling micro-plots, soil/cultivar caveats acknowledged upstream). Proved `LogReg 9d` (`ROC 0.8986` ~ upstream `0.9009`) rises to `28d` (`ROC 0.9588`) via genuine causal trajectory features (`last` + `delta`) and diagnosed `E6 seed 2026` epoch-2 prediction collapse (`p_std = 0.0066–0.026`).
- **Part F (Statistical & Quantum Audit):** Computed `Holm-Bonferroni` (`12/12` `p_adj = 1.000`) and `TOST` (`0/4` pass at `±0.03` PR-AUC, `6q vs 6d` also fails `±0.05`). Verdict: **no demonstrated quantum advantage (formal equivalence inconclusive under `~11` test plots)** rather than proven `"quantum parity"`.
- **Part G (Interpretability Audit):** Verified `LightLeafCNN` Grad-CAM silhouette leak (`bg 0.217–0.271 > leaf 0.151–0.227`), 3-seed stability of `DewPoint (KLO)` `#1` ranking (`+0.075..+0.091`) with `0.0000` missing-flag reliance, and non-causal divergence between uniform softmax weights (`~1.384`) and modality drops.
- **Part H & I (Reproducibility & Manuscript Audit):** `25/25` tests passing (`19.57s`), Table 2/reference errors audited, and corrected draft + Change Log produced under `docs/phase6/paper/`.

---

## 3. Critical Unresolved Issues & Exact Actions Required Before Submission

1. **Render Revised Manuscript PDF from Corrected Markdown:** Compile [`docs/phase6/paper/PHYTOQ_RESEARCH_MANUSCRIPT_PHASE6_REVISED.md`](../paper/PHYTOQ_RESEARCH_MANUSCRIPT_PHASE6_REVISED.md) to PDF before journal upload (already incorporates corrected `E1_weather_rf H7 = 0.8684 / 0.657`, `TOST`/`Holm` quantum phrasing, `Cohort B` rust/pycnidia disclosure, uniform `224x224` suppressed comparison, exact `48/72` VQC params, and corrected Ref #3, #4, #9 citations).
2. **Add Formal Software/Method Bibliography Entries:** Insert standard bibliographic citations for `PyTorch`, `PennyLane`, `ResNet-18`, `LightGBM`, and `Grad-CAM`, and add exact public archive URLs/DOIs for `AgriDataValue` (`14989522`) & `Lecce` (`mendeley_c837v6p8ph`) + confirm whether upstream authors of *"Thermal–Multispectral UAV Sensing Improves Early Detection of Wheat Stripe Rust"* published a formal journal DOI before citing `22769969`.
3. **Optional Code Hygiene (Non-Blocking for Paper Results):** Patch line 195 of `src/phase5/run_strict_cohort_eval.py` (`fva_idx = te_idx` latent guard — never triggered `0/45`, replace with inner `StratifiedGroupKFold` for defense-in-depth) and enable `torch.save` in future Phase 5 script runs if checkpoint persistence is desired.
