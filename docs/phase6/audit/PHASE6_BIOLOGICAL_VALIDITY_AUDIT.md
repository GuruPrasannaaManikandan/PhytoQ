# PHYTOQ — PHASE 6 PART D: INDEPENDENT BIOLOGICAL & TEMPORAL VALIDITY AUDIT (`P6-B3`, `P6-D-01`)

**Audit Date:** 2026-11-28  
**Independent Script:** [`docs/phase6/scripts/p6_part_bd_independent_data_and_biology.py`](../scripts/p6_part_bd_independent_data_and_biology.py)  
**Machine-Readable Evidence:** [`docs/phase6/results/p6_bd_independent_data_biology.json`](../results/p6_bd_independent_data_biology.json)

---

## 1. Independent Reconstruction of Upstream Segmentation & `mask == 85` Semantics

Direct source inspection of [`SymptomTracker.py`](../../../research/source_links/sympathique-wheat/Processors/SymptomTracker.py) (`L172-298`), [`MaskAligner.py`](../../../research/source_links/sympathique-wheat/Processors/MaskAligner.py) (`L31-124`), raw ETH `data_leaf.rds` (`11,768` total observations: `5,312` in `2023`, `6,456` in `2024`), and an exhaustive independent pixel scan across **all `1,628` masks (`7,656,516,544` total pixels)** establishes:

| Mask Pixel Value | Count Across All `1,628` Masks | Exact Identity (`MaskAligner.py` / `SymptomTracker.py`) | Verification Status |
|---:|---:|---|---|
| `0` | `1,692,938,224` | `LEAF_BACKGROUND` (outside segmented leaf blade) | **Verified** |
| `42` | `5,961,735,932` | `LEAF_HEALTHY` (`class 1 * 255 // 6`) | **Verified** |
| `85` | `640,963` | `LESION` / necrosis (`class 2 * 255 // 6`) | **Verified** |
| `127` | `1,169,640` | `INSECT_DAMAGE` (`class 3 * 255 // 6`) | **Verified** |
| `170` | `0` | `POWDERY_MILDEW` (`class 4 * 255 // 6`) | **Verified (absent)** |
| `212` | `1,206` | `PYCNIDIA` (`(1 + 4) * 255 // 6`) | **Verified** |
| `255` | `30,579` | `RUST` pustules (`(2 + 4) * 255 // 6`) | **Verified** |
| `other` | **`0`** | Unmapped / interpolated pixel values | **Verified Zero** |

### Cross-Verification Against ETH `data_leaf.rds` & `SymptomTracker.py` Gates
1. **100% RDS Agreement:** All `1,628` pre-lesion sample IDs match rows in ETH's `data_leaf.rds` with `max(n_lesion) == 0`, **`0 / 1,628` cases where `placl == 0 & n85 > 0`**, and **`958 / 958` cases where `n85 > 0` carrying `placl > 0`**.
2. **Morphological & Polygon Gates Reconstructed:** Replicating `SymptomTracker.py` (`filter_objects_size >= 500` -> `dilate(2) -> erode(2) -> erode(1) -> dilate(1)` -> `filter_objects_size >= 1000`) *without* white-dot polygon cropping shows **`32 / 33` `Cohort D3` masks survive size/morphology gating** (`1` erodes just below `1,000` during `erode(3)`). Thus `32–33` frames already harbor `>= 1,000`-pixel necrotic patches excluded solely because keypoint-polygon ROI multiplication (`seg * leaf_mask`) crops leaf margins.

---

## 2. Independent Reproduction of Cohorts & Temporal Bounds

| Metric | Phase 5 Reported | Phase 6 Reproduced | Difference | Status |
|---|---:|---:|---:|---|
| Total pre-lesion origins / leaves / plots | `1,628 / 260 / 72` | `1,628 / 260 / 72` | `0 / 0 / 0` | **Reproduced** |
| Sub-threshold `Cohort D` (`n85 > 0`) `N` / `H3+` | `958` / `47.95%` | `958` / `47.95%` (`456/951`) | `0` / `0.00%` | **Reproduced** |
| `D1 (<500)` / `D2 (500–999)` / `D3 (>=1000)` `N` | `728 / 197 / 33` | `728 / 197 / 33` | `0 / 0 / 0` | **Reproduced** |
| `D2 H3+` / `D3 H3+` rates | `72.02%` / `75.76%` | `72.02%` (`139/193`) / `75.76%` (`25/33`) | `0.00%` | **Reproduced** |
| `Cohort B` (`n85 == 0`) `N` / leaves / plots / `H3+` | `670 / 186 / 56 / 21.12%` | `670 / 186 / 56 / 21.12%` (`140/663`) | `0` | **Reproduced** |
| `Cohort C1 == C2` (`Clean`) `N` / leaves / plots / `H3+` | `326 / 160 / 49 / 8.67%` | `326 / 160 / 49 / 8.67%` (`28/323`) | `0` | **Reproduced** |
| Uncensored vs Right-censored leaves | `256 / 4` (`260` total) | `256 / 4` (`260` total) | `0` | **Reproduced** |
| Inter-observation interval `p10 / med / p90` (h) | `7.02 / 22.81 / 43.55` | `7.02 / 22.81 / 43.55` | `0.00` | **Reproduced** |
| Final-zero to first-lesion gap `min / med / p90` (h) | `0.017 / 24.34 / 45.47` | `0.0167 / 24.34 / 45.47` | `0.00` | **Reproduced** |
| Horizon censoring mismatches (`H3/H5/H7`) | `0` | `0` (`max dt diff = 5e-7 d`) | `0` | **Reproduced** |
| Causal `7d`/`14d` weather errors across `3,256` CSVs | `0` | `0` (`0` KLO/ETH NaNs) | `0` | **Reproduced** |

### Critical Purity Qualification Uncovered in Phase 6 (`Cohort B` vs `Cohort C`)
While Phase 5 accurately calls `Cohort B` "zero-`85`", independent auditing establishes that **`Cohort B` is NOT symptom-free**:
- **`343 / 670` (`51.2%`)** of `Cohort B` observations contain rust (`n_rust_at_t0 > 0` and `n255 > 0`).
- **`29 / 670` (`4.3%`)** contain pycnidia (`n_pycn_at_t0 > 0`) and already carry positive `placl_at_t0 > 0` (`SymptomTracker` includes pycnidia `212` in `placl`!).
- **`344 / 670` (`51.3%`)** have `la_damaged_f_at_t0 > 0`.
- By contrast, **`Cohort C2` (`N = 326`) has identically ZERO `85`, `127`, `170`, `212`, `255` pixels, ZERO `n_rust`, ZERO `n_pycn`, ZERO `placl > 0`, and ZERO `la_damaged_f > 0`** across all `326` observations. Even here, non-necrotic chlorosis or sub-pixel stress inside `42`-healthy lamina remains physically possible without molecular assays.

---

## 3. Mandatory Three-Way Biological Terminology Standard

The evidence mandates strictly distinguishing three biological regimes (never conflating them):

1. **Prediction Before Biological Infection (`t < t_inf`):** **NOT SUPPORTED** by SympAtique (`t_inf` is unmeasured; natural/inoculated outdoor field infection already occurred days to weeks prior to monitoring).
2. **Prediction Before Any Visible Symptoms:** **NOT SUPPORTED ON POOLED `Cohort A` (`958/1,628` have `85>0`) OR `Cohort B` (`51.2%` have rust/pycnidia)**; **PARTIALLY APPROXIMATED ONLY ON `Cohort C` (`N = 326`, `8.67%` `H3+`)** conditional on `leaf-toolkit` segmentation sensitivity (which may miss faint visual yellowing below semantic segmentation threshold).
3. **Prediction Before Crossing a Defined Lesion-Detection Threshold (`n_lesion > 0`, `>=1,000`-px central-ROI component):** **EXACTLY SUPPORTED** operational definition of PhytoQ on SympAtique (`~24 h` median interval discretization, `45.5 h` `p90`).
