# PHYTOQ — PHASE 6 PART I: MANUSCRIPT & REFERENCES AUDIT

**Audit Completion Date:** 2026-11-28  
**Audited Manuscript:** [`docs/phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.md`](../../phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.md) & [`PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.pdf`](../../phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.pdf) (`11` pages, preserved untouched)  
**Revised Deliverable:** [`docs/phase6/paper/PHYTOQ_RESEARCH_MANUSCRIPT_PHASE6_REVISED.md`](PHYTOQ_RESEARCH_MANUSCRIPT_PHASE6_REVISED.md) & [`PHASE6_MANUSCRIPT_CHANGELOG.md`](PHASE6_MANUSCRIPT_CHANGELOG.md)

---

## 1. Twelve-Point Manuscript Verification Matrix

| # | Audit Criterion | Status | Specific Findings & Required Corrections |
|---|---|---|---|
| 1 | **Every reported metric matches original result files** | **1 Discrepancy Caught** | `42/42` checked core cells in Table 2 match `<= 5e-5`. **Discrepancy:** Table 2 row `E1_weather_rf (Tab)` Primary `H7` listed `0.8586 / 0.624*` (copying `GRU`'s value into both row and footnote); actual `tabular_baselines_summary.csv` value is **`0.8684 / 0.6568`**. |
| 2 | **Every figure matches its source data** | **Verified** | All `12` PNGs trace directly via `generate_publication_figures.py` / `strict_cohorts.py` to the `19` CSVs under `data/processed/phase5/figure_source_data/` (`12` exact copies, `1` sorted copy, `6` deterministic tables). |
| 3 | **Every method description matches actual implementation** | **2 Minor Precision Fixes** | (a) VQC total trainable params are `48` (`4q, L=2`) and `72` (`6q, L=2`) across `2` QNodes (`32`/`48` rotation + `16`/`24` affine scale/shift), and full train+val+test token-vector evals total `~125k–187k` (`384–688` batched calls), not just train epochs. (b) `P5-GEN-03` `224x224` arm omitted white-mark suppression (`0.6037 A / 0.4963 B` when mark-suppressed consistently). (c) `P5-STR-02` footnote claiming `E6` used `"linear"` entanglement was inaccurate (`P6-B1` reproduced `"ring"` bit-for-bit). |
| 4 | **Dataset descriptions are accurate** | **Verified** | ETH `739194` (`1,628` / `260` / `72`), `Zenodo` (`240` tiles / `718` rows), `AgriDataValue`, `Lecce`, `Pomegranate`, `PlantDoc` verified directly from disk. Need to state clearly that `Cohort B` (`N=670`) still carries `343` rust (`51.2%`) and `29` pycnidia (`4.3%`) samples (`29` w/ `placl > 0`), whereas `Cohort C` (`N=326`) is `100%` clean across `{85,127,170,212,255}`. |
| 5 | **Citations genuinely support the claims** | **Verified (w/ Reference Updates Needed)** | Primary papers (`SympAtique`, `FIP 1.0`, `Sugar4D`, `PlantVillage`, `PlantDoc`, `NLB`, `PlantSeg`, `Paddy Doctor`) match claims. Standard ML/XAI/QML software & backbone citations (`PyTorch`, `ResNet-18`, `LightGBM`, `PennyLane`, `Grad-CAM`) should be added for journal completeness. |
| 6 | **Bibliographic metadata is correct** | **Needs Cleanup** | Ref #3 (`Bömer et al.`) lacked full author list (`Bömer, Marks, Ispizua Yamati, Stachniss, Paulus, & Mahlein`) and year; Ref #9 (`Petchiammal et al.`) had uncertain `(2022/2023)` instead of verified **`(2023)`** + full co-authors (`Petchiammal, Briskline Kiruba S., D. Murugan, & Pandarasamy Arjunan`). |
| 7 | **No DOI or publication detail is fabricated** | **1 Unverified DOI Flagged** | **`10.5281/zenodo.22769969` (Ref #4) is NOT verified in `publications_verified.md`, archive `README.md`, or Crossref/Web index!** Its origin is workspace directory `zenodo_22769969` + `scripts/download_datasets.py`. Revised manuscript removes the unverified `10.5281/` DOI string and cites archive record ID `22769969` (`Thermal–Multispectral UAV Sensing Improves Early Detection of Wheat Stripe Rust`) transparently. Same archive-ID transparency applied to `AgriDataValue` (`14989522`) & `Lecce` (`c837v6p8ph`). |
| 8 | **Novelty claim is defensible** | **Verified** | Core contribution sits in **causal anti-leakage auditing + strict lesion-free (`Cohort B/C`) evaluation + cross-year domain-shift rescue by meteorology + rigorous negative QML ablations**. |
| 9 | **Quantum contribution described honestly** | **Statistical Phrasing Tightened** | Revise `"empirical parity"` -> **`"no demonstrated quantum advantage on Track A wheat (p >= 0.10 unadjusted, Holm-adjusted p = 1.000; formal TOST equivalence inconclusive at ±0.03 PR-AUC)"`**, and note `Zenodo E6 vs E5` `p` sensitivity (`0.010` vs `0.084–0.090` across CPU thread schedules) plus `seed 2026` epoch-2 prediction collapse (`p_std = 0.0066–0.026`). |
| 10 | **Biological claims do not exceed dataset evidence** | **Verified** | Manuscript correctly frames SympAtique as pre-lesion-threshold STB emergence (`1,000`-px ROI cutoff). Clarifying `Cohort B` rust/pycnidia presence removes any ambiguity. |
| 11 | **External validation described correctly** | **Tightened** | Explicitly classify `Zenodo 22769969` as **`related-task external benchmark`** (canopy `512x512` UAV tiles straddling micro-plots, `DAI >= 33`, `LogReg 28d ROC 0.959` vs `9d ROC 0.899`). |
| 12 | **Limitations are explicit** | **Verified** | Covers noise-free simulator (`default.qubit`), unmeasured `t_inf`, `~24h` interval uncertainty, background Grad-CAM leak (`0.217–0.271`), cross-year Platt failure, zero Phase 5 saved `.pt` weights, and `d_bot=4` uniform attention collapse (`~1.384`). |

---

## 2. Reference Verification Audit (`research/publications/publications_verified.md` vs External Check)

| MS Ref | Citation in Phase 5 Manuscript | Verification Source & Status | Required Action |
|---|---|---|---|
| **#1** | Anderegg & McDonald (2026), *Sci. Data*, `10.1038/s41597-026-06567-y` / `10.3929/ethz-b-000739194` | **Verified Primary Record** (`PMC12913674_Anderegg_2026.xml`, `eth_739194_item.json`) | Retain unchanged |
| **#2** | Roth et al. (2025), *GigaScience*, `10.1093/gigascience/giaf051` | **Verified in `publications_verified.md`** (`handle 20.500.11850/697773`) | Retain |
| **#3** | Bömer et al., *Sugar4D*, `10.60507/FK2/IS8YBZ` | **Incomplete metadata in P5** -> Full authors verified via `bonndata` web lookup | Add full authors & `bonndata` repository |
| **#4** | `Zenodo DOI: 10.5281/zenodo.22769969` | **UNVERIFIED DOI STRING** (directory/script ID only; archive `README.md` has paper title without DOI) | Remove `10.5281/`; cite exact archive title + local ID `22769969` |
| **#5–#8** | PlantDoc, PlantVillage, Wiesner-Hanks NLB, PlantSeg | **Verified in `publications_verified.md`** | Retain |
| **#9** | Petchiammal et al. (2022/2023), *Paddy Doctor*, `10.1145/3570991.3570994` | **Incomplete metadata in P5** -> Verified `(2023)` & co-authors via ACM/SemanticScholar lookup | Update to exact full authors & `(2023)` |
| **#10** | `AgriDataValue` & `Lecce` IoT datasets | Workspace archive provenance only (no DOIs printed in P5 MS) | Label explicitly as local archive provenance (`14989522`, `mendeley_c837v6p8ph`) |
| *New* | Method/software citations (PyTorch, PennyLane, ResNet-18, LightGBM, Grad-CAM) | Standard published literature/toolboxes used directly in `requirements-phase4.txt` & `src/` | Recommended to add before journal submission |
