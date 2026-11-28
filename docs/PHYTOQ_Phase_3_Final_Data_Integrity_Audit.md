# PHYTOQ — PHASE 3 FINAL VERIFICATION: MASK SEMANTICS AND DATA INTEGRITY AUDIT

**Project:** PhytoQ — Hybrid Quantum-Classical Multimodal Temporal Framework for Pre-Symptomatic Plant Disease Risk Forecasting  
**Document Type:** Independent Scientific Data-Integrity & Mask-Semantics Audit  
**Date:** 2026-11-27  
**Repository:** [GuruPrasannaaManikandan/PhytoQ](https://github.com/GuruPrasannaaManikandan/PhytoQ)  
**Predecessor Record (Preserved):** [PHYTOQ_Phase_3_Technical_Research_and_Documentation_v1.0.md](PHYTOQ_Phase_3_Technical_Research_and_Documentation_v1.0.md) (`SHA-256: ef1dac13...`) & [PDF v1.0](PHYTOQ_Phase_3_Technical_Research_and_Documentation_v1.0.pdf) (`SHA-256: 0750e7ed...`)  
**Phase 4 Readiness Verdict:** **`READY FOR PHASE 4 WITH DOCUMENTED LIMITATIONS`**

---

## 1. Executive Summary

During the prior Phase 3 re-audit (`OP-11`), direct pixel scanning of all **1,628** processed segmentation masks (`data/processed/rgb/masks/*.png`, each labeled `n_lesion_at_t0 == 0`) uncovered that **958 masks (58.8%)** contain non-zero `mask == 85` pixels, including **201 masks with `>= 1,000` total `85`-pixels** (maximum `8,872` pixels) and **272 / 598 samples** inside the strictly zero-rust / zero-pycnidia stratum (`n_rust_at_t0 == 0` and `n_pycn_at_t0 == 0`, with `36 >= 1,000` pixels).

To determine whether `mask == 85` represents alignment noise, leaf boundaries, target leakage, or early excluded disease symptoms — and to systematically audit all **six outstanding verification issues** from Section 22 of the v1.0 technical report — we inspected:
1. Primary segmentation software source code ([RadekZenkl/leaf-toolkit](https://github.com/RadekZenkl/leaf-toolkit)),
2. Primary tracking/alignment source code ([sympathique-wheat](../research/source_links/sympathique-wheat/README.md)),
3. Live ETH Zurich WebDAV archive directories (`processed/reg/` and `processed/ts/`),
4. Binary R serialization headers of the unreadable `*_aug.rds` files,
5. Per-pixel intensity and connected-component audits across all **7,655,976,544 pixels** of all **1,628** processed PNG masks and matching aligned RGB images, and
6. Native-resolution zoomed visual overlays across all four strata.

**Key Findings:**
1. **Exact Semantics Established `[VERIFIED — SOURCE CODE / PRIMARY SOURCE]`:** Across all 1,628 masks, only six discrete pixel values occur (`n_other == 0`). Pixel value **`85`** equals **`2 × 255 / 6` = semantic `LESION` / `LeafDamage` (`necrosis`)** emitted by `leaf-toolkit`'s `symptoms_seg` model (`PredictionIds.LESION = 2`), rescaled by `MaskAligner.transform_mask` (`n_classes = 6`). Every `mask == 85` pixel lies strictly **inside the leaf foreground (`mask > 0`)**, exhibits a clear chlorotic/necrotic yellow-tan RGB shift (`R=140.1, G=142.5, B=114.0`, Excess Green `ExG = 30.9` vs. `Healthy(42)` `ExG = 50.7`), and is **already included in `placl_at_t0` and `la_damaged_f_at_t0`** in `data_leaf.rds` (`641 / 641` samples with `placl_at_t0 == 0` have `n85 == 0`).
2. **Why `n_lesion_at_t0 == 0` Despite `mask == 85 > 0` `[VERIFIED — SOURCE CODE / LOCAL DATA]`:** `SymptomTracker.py` excludes `mask == 85` pixels from tracked lesion counts (`n_lesion`) through two explicit deterministic gates: (a) connected-component size filtering (`< 500 px` pre-watershed, `< 1,000 px` post-watershed + morphological erosion/opening), which removes **728** small flecks, incipient spots (`ESWW0090053_3`, `max_cc = 888 px`), and `1–2 px` lesion collars around `127` insect scars (**41.52%** mean proximity to `127`); and (b) keypoint-polygon ROI multiplication (`seg * leaf_mask`), which zeros out **33 samples** whose single connected `85`-component is **already `>= 1,000 px`** (up to `3,468 px`) because the lesion lies on the **outer leaf margin outside the white-ink marker polygon** (`ESWW0070105_7`, `ESWW0070105_9`, `ESWW0070087_8`).
3. **Leakage Assessment `[VERIFIED — LOCAL DATA / SOURCE CODE]`:** PhytoQ's model-input pipeline has **zero mask-to-feature label leakage** because class-ID masks are never loaded into models (`preprocess_images.py` applies only binary `mask > 0` to zero out non-leaf plate background, keeping all leaf tissue intact). Never mask out `mask == 85` pixels into black `(0,0,0)` holes — that would inject artificial lesion-shape leakage. However, because `mask == 85` tracks genuine visual yellowing/incipient lesions on the RGB image itself, future 3-day onset rate (`H3+`) increases sharply with `n85` (**`21.1%`** when `n85 == 0` vs. **`75.8%`** when `n85_max_cc >= 1,000`, and **`8.7%` -> `47.2%`** within the zero-rust/zero-pycnidia `sym0` stratum). Evaluating pooled `N=1,628` without `n85` stratification therefore mixes pure pre-symptomatic forecasting with early/margin-excluded symptom recognition.
4. **Six-Issue Audit Results:** Four issues are **RESOLVED** (Issues 1, 2, 4, 6) and two are **PARTIALLY RESOLVED** with concrete Phase 4 engineering actions (Issue 3: naive `R,G,B > 210` catches solar specular vein glare up to `2.28%` in sunlit frames; Issue 5: `1,031 -> 1,029` delta fully resolved to failed alignment in `ESWW0090084_18` and `ESWW0090124_2`, while the single-sequence `1,032 -> 1,031` delta awaits full raw archive verification).
5. **Phase 4 Verdict:** **`READY FOR PHASE 4 WITH DOCUMENTED LIMITATIONS`**. No label modification, silent sample removal, or raw data mutation is permitted. Current `mask > 0` preprocessing is preserved, paired with mandatory multi-stratum Phase 4 evaluation across **`All` (`N=1,628`)**, **`n85_max_cc < 500` (`N=1,398`)**, **`n85 == 0` (`N=670`)**, **`sym0` (`N=598`)**, and **`la_damaged == 0` (`N=326`)**, plus constrained neutral/edge-band white-mark masking and Grad-CAM spatial checks.

---

## 2. Mask Pixel-Value Semantics (Task 1)

Direct verification across **all 1,628 PNG masks** (`7,655,976,544` total pixels) confirms **zero unmapped or bilinear-interpolated pixel values (`n_other == 0` everywhere)**. Every pixel value matches the exact integer mapping from `RadekZenkl/leaf-toolkit` (`src/leaf/metrics.py`, `PredictionIds`) combined with `sympathique-wheat/Processors/MaskAligner.py`:

| Raw Mask Pixel Value | Exact Encoding Formula (`MaskAligner.py` L38–41, 116–117) | Upstream Source Class (`leaf-toolkit` `PredictionIds`) | Observed Total Pixels (All 1,628 Masks) | Biological / Spatial Meaning `[VERIFIED]` | Verified Role in `SymptomTracker.py` & PhytoQ |
|---:|---|---|---:|---|---|
| **`0`** | `0 × 255 / 6 = 0` | `LEAF_BACKGROUND` (`symptoms_seg = 0`) | `1,692,938,224` (`22.11%`) | Non-leaf background (acrylic plate, black warp border, or opaque hole/debris) | Subtracted from total area for `la_tot`; zeroed in `preprocess_images.py` (`mask == 0`) |
| **`42`** | `int(1 × 255 / 6) = 42` | `LEAF` (`symptoms_seg = 1`) | `5,961,735,932` (`77.87%`) | Healthy green leaf lamina (`ExG = 50.7`) | Counted in `la_healthy = count(m == 42)`; retained in RGB input |
| **`85`** | `int(2 × 255 / 6) = 85` | `LESION` / `LeafDamage` (`symptoms_seg = 2`) | `640,963` (`0.0084%`) | Semantic necrotic/chlorotic lesion tissue (`ExG = 30.9`) inside leaf blade | Used in `placl`, `la_damaged`, and `n_lesion` (after size & polygon gates) |
| **`127`** | `int(3 × 255 / 6) = 127` | `INSECT_DAMAGE` (`symptoms_seg = 3`) | `1,169,640` (`0.0153%`) | Insect feeding scars (`ExG = 24.0`, pale damaged epidermis) | Excluded from denominator `(la_tot - la_insect)` of `placl`; counted in `la_damaged` |
| **`170`** | `int(4 × 255 / 6) = 170` | `POWDERY_MILDEW` (`symptoms_seg = 4`) | **`0`** (`0.0000%`) | Powdery mildew class (defined in `leaf-toolkit`, absent in this ETH cohort) | Not observed in any of the `1,628` processed wheat masks |
| **`212`** | `int((1 + 4) × 255 / 6) = 212` | `PYCNIDIA` (`symptoms_det = 1`, shifted `+4 -> 5`) | `1,206` (`0.000016%`) | *Zymoseptoria tritici* pycnidia keypoint pixels | Counted in `n_pycn` and included in `placl` numerator |
| **`255`** | `int((2 + 4) × 255 / 6) = 255` | `RUST` (`symptoms_det = 2`, shifted `+4 -> 6`) | `30,579` (`0.00040%`) | Rust pustule keypoint pixels | Clustered (`min_distance = 7 px`) into `n_rust` |

*(Correction to v1.0 Schema Note: `PHYTOQ_Phase_3_Technical_Research_and_Documentation_v1.0.md` L213 provisionally labeled `170` as `"Additional disorder class"`. Inspection of `leaf-toolkit/src/leaf/metrics.py` L359 confirms class `4` -> `170` is specifically `POWDERY_MILDEW`, and full-dataset scanning confirms `0` occurrences across all 1,628 masks.)*

---

## 3. Evidence from Original Sources

### 3.1 `RadekZenkl/leaf-toolkit` (`src/leaf/metrics.py`, `visualization.py`, `flattened_leaves.yaml`) `[VERIFIED — SOURCE CODE]`

Inspection of `RadekZenkl/leaf-toolkit` confirms the exact pipeline invoked by `04_predict.py` (`config_name='flattened_leaves'`):
- `symptoms_seg` (`model_name='tracking_latest'`, `input_scaling=0.5`, `patch_sz=[2048, 8192]`) outputs semantic integer class IDs `0..4`:
  `LEAF_BACKGROUND = 0`, `LEAF = 1`, `LESION = 2` (`VisualizationMapping.Symptoms_seg.LeafDamage.NAME = 'necrosis'`), `INSECT_DAMAGE = 3`, `POWDERY_MILDEW = 4`.
- `symptoms_det` (`model_name='latest'`, `keypoints_thresh=0.18`) outputs point detection masks: `PYCNIDIA = 1`, `RUST = 2`.

### 3.2 `sympathique-wheat` Mask Fusion & Tracking (`MaskAligner.py`, `SymptomTracker.py`) `[VERIFIED — SOURCE CODE]`

1. **Class Combination (`MaskAligner.py` L36–41):** Keypoints are shifted (`det_mask + 4` -> `5` pycnidia, `6` rust) and overlaid onto `seg_mask`. After piecewise affine warping (`skimage.transform.warp` for frames `obs_index > 0`, skipped when `obs_index == 0`), `complete = (complete.astype("uint32")) * 255 / 6` truncates classes `0..6` into `uint8` values `{0, 42, 85, 127, 170, 212, 255}`. Notice `obs_index == 0` frames (`117 / 260` with `n85 > 0`, up to `2,543` px) undergo **zero piecewise warping**, proving `mask == 85` is not a warping interpolation artifact.
2. **Exact Agreement with `processed/ts/*/leaf_data/*.txt` & `data_leaf.rds` `[VERIFIED — LOCAL DATA]`:** Direct pixel counts on raw aligned PNGs match ETH's published `leaf_data/*.txt` and `data_leaf.rds` **to the exact pixel**. For example, on pre-lesion `20240615_163413_ESWW0090053_3` (`n_lesion = 0`): `count(42) = 5,033,383`, `count(85) = 1,628`, `count(127) = 26,928`, yielding `la_damaged = 28,556` (`26,928 + 1,628`) and `placl = 0.000323` (`1,628 / (5,033,383 + 1,628)`), identical to `data_leaf.rds`. Across all `1,628` samples, every one of the `641` samples with `placl_at_t0 == 0` has `n85 == 0`, while all `958` samples with `n85 > 0` already carry `placl_at_t0 > 0`.
3. **Why `n_lesion == 0` Despite `mask == 85 > 0` (`SymptomTracker.py` L176–270):**
   - **Gate 1 (Small-Object & Morphological Filtering):** `filter_objects_size(size_th=500)` on raw `85`, morphological `dilate(2) -> erode(2) -> erode(1) -> dilate(1)` opening/closing, and watershed `filter_objects_size(size_th=1000)` drop all components `< 500–1,000 px` (**728 / 958** samples have `n85_max_cc < 500 px`, and `925 / 958` have `n85_max_cc < 1,000 px`).
   - **Gate 2 (White-Ink Polygon Gating):** `SymptomTracker.py` L192–214 & L235 builds a convex/polar-sorted polygon `leaf_mask` connecting detected white reference dots and multiplies `seg = seg * leaf_mask`. Therefore, **even blobs with single connected area `>= 1,000 px` (`33` samples, max `3,468 px`) receive `n_lesion = 0` when they sit outside the white-dot polygon along the leaf margin.**

### 3.3 Quantitative Audit Across All 1,628 Masks `[VERIFIED — LOCAL DATA]`

- **Prevalence & Size Distribution (`n85 > 0`):** Present in `958 / 1,628` (**58.8%**), nearly identical across years (**58.9%** in `2023`, `551/936`; **58.8%** in `2024`, `407/692`). Total `n85` quantiles (`N=958`): median `375.5 px`, P75 `854.8 px`, P90 `1,615.2 px`, P95 `2,413.8 px`, max `8,872 px` (`ESWW0070138_9__20230619_115205`). Largest single connected component (`n85_max_cc`) quantiles: median `161.0 px`, P75 `485.0 px`, max `3,468 px` (`ESWW0070087_8__20230531_171611`).
- **Frame-0 vs. Later Frames:** `obs_index == 0` (`N=260`): `117` have `n85 > 0` (`11` with `max_cc >= 500 px`, `0` with `max_cc >= 1,000 px`, maximum single component `973 px` in `ESWW0070144_3`); `obs_index > 0` (`N=1,368`): `841` have `n85 > 0` (`219` with `max_cc >= 500 px`, `33` with `max_cc >= 1,000 px`, max total `8,872 px`).
- **Proximity to Insect Scars vs. Leaf Borders:** On average, **41.52%** (median **19.32%**) of `mask == 85` pixels lie within `2 px` of `mask == 127` (`INSECT_DAMAGE`); `386` samples have `> 50%` of their `85`-pixels touching `127` borders (classic segmentation transition collars around translucent insect feeding holes). Conversely, only **2.91%** (median **0.00%**) lie within `2 px` of background `0`, with only `11` samples having `> 50%` border contact, and across `100` sampled `n85 > 0` images, **0.00%** are near-black background (`mean(RGB) < 15`) and only **1.38%** show blue-plate tinting.
- **Color Profile Across `160` Stratified Samples:** `Healthy(42)` (`n=160`): `R=74.7, G=102.1, B=78.7`, Excess Green `ExG = 50.7`; `Mask85(85)` (`n=120`): `R=140.1, G=142.5, B=114.0`, **`ExG = 30.9`**; `Insect(127)` (`n=71`): `R=139.2, G=159.8, B=156.4`, `ExG = 24.0`. Thus, `mask == 85` marks **real visible chlorotic/necrotic tissue yellowing inside the leaf**, distinct from background (`0`) and healthy green lamina (`42`).

---

## 4. Representative Visual Comparisons

![Figure 1: Full-Leaf Stratum Comparison](figures/audit_fig1_mask85_comparison.png)  
*Figure 1 — Full-leaf aligned RGB, segmentation mask (`0`=dark slate, `42`=green, `85`=red, `127`=amber, `212`=blue, `255`=purple), and RGB+mask overlay across the four requested strata (`n85 == 0`, `< 1,000`, `>= 1,000` inside `sym0`, and maximum overall `n85 = 8,872`) (`[VERIFIED — LOCAL DATA]`).*

![Figure 2: Native-Resolution Zoomed Crops Around Peak mask == 85 Regions](figures/audit_fig2_zoom_crops_detail.png)  
*Figure 2 — Un-downsampled `700 × 440 px` crops centered on peak `mask == 85` clusters with `2 px` red boundary outlines, proving all four physical regimes (`[VERIFIED — LOCAL DATA]`):*
1. **Out-of-Polygon Leaf-Margin Lesions (`>= 1,000 px`, `n_lesion == 0`):** Rows 1–3 (`ESWW0070105_7__20230530_131045`, `max_cc = 2,778`, `sym0`; `ESWW0070105_9__20230604_135959`, `max_cc = 1,919`, `sym0`; `ESWW0070087_8__20230531_171611`, `max_cc = 3,468`, `n127=0`) clearly show visible yellowish/necrotic streaks on the outer leaf margin **above the white-ink reference dots**, zeroed out by `SymptomTracker.py`'s `leaf_mask` polygon.
2. **Sub-1,000 px Incipient Interior Lesion (`sym0`):** Row 4 (`ESWW0090053_3__20240618_135545`, `max_cc = 888 px`, `n_rust=0, n_pycn=0`) shows a pale tan incipient chlorotic blotch in the leaf interior that erupts into a tracked lesion (`n_lesion = 1, n_pycn = 23`) less than `21 h` later (`2024-06-19 11:02:47`).
3. **Mixed Insect Trail vs. Necrosis (`Frame 0`):** Row 5 (`ESWW0070144_3__20230608_182738`, `max_cc = 973 px`) shows a pale chlorotic streak split between `127` (amber) and `85` (red outline) on the first frame.
4. **Insect-Damage Halo Fragments (`Frame 0`, `max_cc = 11 px`):** Row 6 (`ESWW0070250_2__20230620_154350`, `n85 = 2,543, n127 = 12,258`) confirms tiny `1–11 px` `mask == 85` borders ringing amber `mask == 127` insect feeding scars — not true fungal lesions.

---

## 5. Leakage & Target-Signal Assessment (Task 2)

![Figure 4: Future Lesion Rate vs. mask==85 and Alternative Strategy Counts](figures/audit_fig4_leakage_and_strategies.png)  
*Figure 4 — **Left (A):** Monotonic rise in `H3`, `H5`, and `H7` positive rates with `mask == 85` pixel burden across all `1,628` samples and inside `sym0` (`N=598`). **Right (B):** Resulting total and test-split sample counts under Strategies `S0`–`S3c` (`[VERIFIED — LOCAL DATA]`).*

1. **Label-Generation vs. Model-Input Boundary (Zero Mask-ID Leakage):** Segmentation masks (`{0, 42, 85, 127, 212, 255}`) were used upstream strictly to derive tabular target counts (`n_lesion` in `data_leaf.rds` $\rightarrow$ `label_H3/H5/H7`). In `scripts/preprocess_images.py`, PhytoQ reduces the mask exclusively to a binary foreground silhouette (`msk_arr > 0`) to erase the non-leaf plate background. No class-ID mask is saved or passed as a model feature.
2. **Evidence of Early Visual Symptom Association in RGB Inputs:** As quantified directly across all `1,628` samples (Figure 4A):

| Stratum / `mask == 85` Burden | `N` | `H3+` (`N_valid`) | `H5+` | `H7+` | Median `dt` to Lesion | Mean Rust / Pycn at `t0` | Interpretation |
|---|---:|---:|---:|---:|---:|---:|---|
| **`All Pre-Lesion`** | `1,628` | `36.9%` (`1,614`) | `62.1%` | `76.4%` | `3.95 d` | `18.5 / 0.74` | Full mixed pre-lesion benchmark |
| **`n85 == 0`** | `670` | `21.1%` (`663`) | `48.8%` | `66.4%` | `5.02 d` | `12.0 / 0.13` | Zero `85`-pixels (`0` necrotic area) |
| **`1 <= n85 < 500`** | `550` | `36.1%` (`548`) | `63.1%` | `77.5%` | `3.96 d` | `17.5 / 0.45` | Small flecks / insect halos |
| **`500 <= n85 < 1,000`** | `207` | `59.5%` (`205`) | `78.5%` | `86.8%` | `2.13 d` | `24.5 / 1.30` | Growing incipient / near-threshold spots |
| **`n85 >= 1,000`** | `201` | `68.7%` (`198`) | `86.8%` | `95.9%` | `2.02 d` | `36.8 / 3.00` | Multi-halo or incipient/margin damage |
| **`n85_max_cc >= 500`** | `230` | **`72.6%`** (`226`) | `87.1%` | `94.7%` | **`1.26 d`** | `40.2 / 3.10` | Likely near-threshold/margin lesions |
| **`n85_max_cc >= 1,000`** | `33` | **`75.8%`** (`33`) | `90.9%` | `97.0%` | `1.90 d` | `34.8 / 5.15` | Outside-polygon margin lesions (`>=1,000 px`) |
| **`sym0` (`rust=0 & pycn=0`)** | `598` | `14.5%` (`595`) | `39.9%` | `57.9%` | `5.97 d` | `0.0 / 0.00` | Zero keypoint fruiting bodies at `t0` |
| **`sym0 & n85 == 0` (`la_damaged=0`)** | `326` | **`8.7%`** (`323`) | `32.8%` | `51.7%` | `6.92 d` | `0.0 / 0.00` | Purest symptom- & damage-free subset |
| **`sym0 & n85 > 0`** | `272` | `21.3%` (`272`) | `48.2%` | `65.1%` | `5.21 d` | `0.0 / 0.00` | Zero rust/pycnidia, visible `85`/halo trace |
| **`sym0 & n85 >= 1,000`** | `36` | **`47.2%`** (`36`) | `69.4%` | `88.9%` | `3.74 d` | `0.0 / 0.00` | `sym0` samples with margin/incipient `85` |

3. **Additional Edge Timing Discovery (`< 24 h` Boundary Flips):** Inspecting `days_until_first_lesion < 0.5 d` revealed `11` samples: `10` morning-to-afternoon re-visits (`dt ~ 0.29 d`) plus `1` duplicate-minute capture (`ESWW0070180_5__20230527_175435`, `n_lesion=0` followed **`60 seconds` later** at `17:55:35` by `n_lesion=2`). Because `n_lesion` flips on threshold crossings, very short-horizon (`< 12 h`) edge samples require sensitivity tracking.
4. **Scientific Consequence:** Although `mask == 85` is not directly leaked into features, **RGB models trained only on pooled `N=1,628` can achieve inflated `H3` performance simply by detecting incipient pale spots, leaf-margin lesions (`33` cases `>= 1,000 px`), or insect-collar rings** rather than genuine pre-symptomatic host stress.

---

## 6. Six-Issue Verification Table (Task 3)

![Figure 3: Verification of Issue 2 (Late Non-Black Bg) & Issue 3 (White-Mark Specular Glare)](figures/audit_fig3_issues_2_3_qc.png)  
*Figure 3 — **Rows 1–2 (Issue 2):** `ESWW0070173_8` late frames (`bg_nonblack=23.76%, 22.32%`) showing thin border edges and dark surface debris (`mask==0`) cleanly zeroed in `processed/rgb/images/`. **Row 3 (Issue 3):** Worst-case `white_mark_pixel_pct = 2.28%` (`ESWW0090110_10__20240605_130524`), proving raw `R,G,B > 210` (magenta) falsely hits sunlit specular glare on leaf veins (`[VERIFIED — LOCAL DATA]`).*

| Issue ID & Title | Exact Problem | Relevant Source Files | Reproduction & Observed Evidence | Status | Consequences for Methodology |
|---|---|---|---|---|---|
| **Issue 1:** Sub-threshold / out-of-polygon `mask == 85` pixels (`958 / 1,628`) | `58.8%` of `n_lesion == 0` masks contain `mask == 85` pixels (`201 >= 1,000 px`, `272/598` in `sym0`). | `leaf-toolkit/src/leaf/metrics.py`, `MaskAligner.py`, `SymptomTracker.py`, `samples.csv`, `data/processed/rgb/masks/` | Confirmed `85 = LESION/LeafDamage` (`2×255/6`); `0` unmapped pixel values; `ExG=30.9`; `641/641` `placl==0` have `n85==0`; `SymptomTracker` excludes `<500/1000 px` blobs & outside-polygon margin lesions (`33` cases `max_cc >= 1,000 px`, e.g., `ESWW0070105_7`) plus `127` insect-halo collars (`41.52%` mean proximity). | **RESOLVED** | Keep RGB intact (`mask > 0`); forbid feeding/zeroing `85`-masks; mandate stratified evaluation on `n85_max_cc < 500`, `n85 == 0`, `sym0`, and `la_damaged == 0`. |
| **Issue 2:** Non-black background flag on `260` samples (`250` Frame-0 + `10` later) | Why do `10` non-Frame-0 2023 frames exceed `bg_nonblack_removed_pct > 5%`? | `scripts/preprocess_images.py` (L52–59), `samples.csv`, raw & processed RGB/mask pairs | Inspected all `10` late frames (`ESWW0070087_6`, `ESWW0070087_8`, `ESWW0070138_9`, `ESWW0070173_8`) + visual Figure 3 Rows 1–2: dark edge strips & surface debris/hole (`mask == 0`) had raw `mean RGB = [8..12, 13..17, 9..19]`, slightly above `>15` logging threshold, and are cleanly zeroed (`(0,0,0)`) in processed RGBs. | **RESOLVED** | Zero non-black plate/border leakage remains in `data/processed/rgb/images/`. No pipeline change required. |
| **Issue 3:** White-mark threshold specificity (`R,G,B > 210`) | Does `R,G,B > 210` remove necrotic/specular tissue or only ink dots? Are local keypoints available? | `scripts/preprocess_images.py` (L62–63), local `processed/reg/*/roi/*.json`, RGB+mask images | Across `160` images (`1,597,813` px `>210`): **`99.86%`** lie on `Healthy(42)`, **`0.01%`** on `Mask85(85)`, `0.13%` on `Insect(127)`. However, `ESWW0090110_10__20240605_130524` (`2.28%`, `30.0%` edge band) proves **sunlit specular glare along veins triggers `R,G,B > 210`** (Figure 3 Row 3). Local `reg/` lacks `keypoints/*.txt` (only `crop`/`mask_aligned`/`result`/`roi` downloaded). | **PARTIALLY RESOLVED** | Do NOT apply naive global `R,G,B > 210` inpainting in Phase 4! Must constrain white-mark suppression to neutral chroma (`max-min < 25`), outer margin edge-bands (`>=80%` dots sit in top/bottom `22%` band), or compact component size/YOLO keypoints, and validate visually in Phase 4. |
| **Issue 4:** `data_leaf_aug.rds` & `data_lesions_aug.rds` unreadable in Python (`LibrdataError`) | `pyreadr.read_r()` fails on `*_aug.rds` (`dataset_2023` & `2024`). | `data/raw/longitudinal/eth_739194/processed/res/*/*_aug.rds` | Parsed gzipped R XDR headers (`format=v3`, `writer=0x40402` R 4.4.2, `top_SEXP=19` `tbl_df`): failure caused by **nested tibble list-column `'design'`** (`exp_UID`, `range_lot`, `row_lot`, `plot`, `sow_nr`, `harvest_year`, `block`, `treatment`, `genotype_name`, `gen_id`, `check`, `fungicide_treatment`, `inoculation_treatment`), plus `lag/first/last_timestamp_leaf` & `batch` (`30` cols in `data_leaf_aug`, `49` cols in `data_lesions_aug`). Corrects v1.0 `"non-DataFrame"` note. | **RESOLVED** | Every biological/experimental column needed by PhytoQ is already reconstructed cleanly via `data_leaf.rds` + `experimental_design.csv`; `_aug.rds` files are redundant for Phase 4. |
| **Issue 5:** Sequence counts `1,032` (paper) vs. `1,031` (`reg/`) vs. `1,029` (`data_leaf.rds`) | Origin of `3`-sequence (`0.29%`) discrepancy across ETH artifacts. | ETH WebDAV `processed/reg/`, `processed/ts/`, `data_leaf.rds`, `RoiAligner.py` | Live WebDAV `PROPFIND` confirmed `processed/reg = 1,031` and `processed/ts = 1,029`, isolating the **exact 2 failed sequences**: `ESWW0090084_18` (`27` files) and `ESWW0090124_2` (`33` files) — both stopped at `crop/`+`overlay/` with zero aligned `result/` or `mask_aligned/`. `dataset_2023` and `dataset_2024` `data_leaf.rds` are SHA-identical (`2769ebd4...`, `1,029` UIDs = `385 + 644`). The `1,032 -> 1,031` 1-leaf delta cannot be directly counted locally without all `240.4 GB` of `raw/`. | **PARTIALLY RESOLVED** | `1,031 -> 1,029` (`0.19%`) is 100% resolved and never affected PhytoQ (`select_sequences.py` operates on `1,029` tracked leaves); `1`-sequence `1,032 -> 1,031` difference (`0.10%`) has negligible impact. |
| **Issue 6:** External `leaf-toolkit` dependency in `04_predict.py` | Cannot re-run symptom inference locally. | `sympathique-wheat/04_predict.py`, GitHub `RadekZenkl/leaf-toolkit` | Audited upstream source (`flattened_leaves.yaml`, `models.py`, `inference.py`, `metrics.py`, `visualization.py`), confirming architecture, patch size, scaling, and exact `PredictionIds`. PhytoQ consumes ETH's published aligned masks directly. | **RESOLVED** | No local re-inference required in Phase 4; `sympathique-wheat` stays isolated from PhytoQ runtime. |

---

## 7. Comparison of Alternative Mask-Handling Strategies & Preprocessing Decision (Task 4)

Without mutating any raw or processed files, we evaluated the impact of five scientifically meaningful strategies on dataset geometry, split counts, class balance, and anti-leakage validity:

| Strategy | Description & Mechanism | Total `N` (Leaves / Plots) | Splits (`Train / Val / Test`) | `H3+` (`Test H3+` Count) | Scientific & Leakage Assessment |
|---|---|---:|---:|---:|---|
| **S0 / S2 (Recommended Primary): Full `mask > 0` Leaf-Masked RGB** | Keep all `mask > 0` tissue intact (background `0` zeroed); never pass class IDs to models; add **constrained edge/chroma white-mark mask** in Phase 4 loader. | **`1,628`** (`260 / 72`) | `1,142 / 244 / 242` | `36.9%` (`89 / 238`) | **Zero mask-to-feature leakage.** Maximizes training & weather-sequence statistical power while preserving natural leaf appearance. Evaluated with stratified slices (`S3a`–`S3c`). |
| **S1 (REJECTED): Mask-Out `mask == 85` Pixels in RGB (`RGB[m==85]=0`)** | Black out or blur RGB pixels where `mask == 85`. | `1,628` (`260 / 72`) | `1,142 / 244 / 242` | `36.9%` (`89 / 238`) | **SEVERE GEOMETRIC HOLE LEAKAGE & TEST-TIME DEPENDENCY.** Zeroing `85`-pixels encodes exact spatial cutouts of excluded lesions (`H3+ = 75.8%` when large hole present), directly leaking segmentation outputs to CNNs. |
| **S3a (Stratified Slice): Exclude `n85_max_cc >= 500`** | Drop samples containing single `85`-components `>= 500 px` (removes out-of-polygon margin & largest incipient lesions). | `1,398` (`259 / 71`) | `987 / 209 / 202` | `31.1%` (`61 / 199`) | **High-value Phase 4 clean evaluation slice.** Eliminates all `33` out-of-polygon `>= 1,000 px` margin lesions and major incipient spots while preserving `86%` of samples and `71/72` plots. |
| **S3b (Evaluation Slice): Strict `n85 == 0` Only** | Retain only samples with zero `85`-pixels. | `670` (`186 / 56`) | `469 / 133 / 68` | `21.1%` (`15 / 68`) | **Too noisy as sole test set; strong spectrum bias.** Drops `58.8%` of samples and cuts test set to `68` (`15` `H3+`), censoring trajectories nearing onset (`med_dt` shifts `3.95 d -> 5.02 d`). Essential as an evaluation slice, unsuitable as sole dataset. |
| **`sym0` (`S0` Stratum): `n_rust == 0 & n_pycn == 0`** | Keep samples with zero keypoint rust/pycnidia symptoms at `t0`. | `598` (`260 / 72`) | `455 / 82 / 61` | `14.5%` (`9 / 61`) | Covers all `260` leaves; isolates models from rust/pycnidia early diagnosis, though retains `36` `n85 >= 1,000` samples (`H3+=47.2%`). |
| **S3c (Ultra-Pure Sensitivity Slice): `la_damaged == 0` (`sym0 & n85 == 0 & n127 == 0`)** | Retain only zero-rust, zero-pycnidia, zero-`85`, zero-insect (`42`-only) frames. | `326` (`160 / 49`) | `245 / 54 / 27` | `8.7%` (`3 / 27`) | **Critically underpowered for standalone training/testing (`27` test samples, only `3` `H3` positives).** Useful strictly as an exploratory zero-damage reporting slice alongside `S3a` and `S3b`. |

**Recommended Preprocessing Decision:**
1. **Preserve `data/processed/rgb/` and `data/processed/metadata/samples.csv` immutably (`Strategy S0 / S2`).** Do NOT rebuild the dataset by excluding `n85 > 0` samples globally and do NOT zero out `mask == 85` regions in RGB tensors.
2. **Add Constrained White-Mark Suppression (`Strategy S4`) in Phase 4 DataLoader (On-the-Fly):** Because global `R,G,B > 210` catches sunlit specular vein glare (`2.28%` in `ESWW0090110_10`), constrain white-ink masking to neutral chroma (`max(R,G,B) - min(R,G,B) < 25`) AND spatial edge-band / compact dot morphology (`top/bottom 22% leaf foreground` and compact marker connected components), with an explicit Phase 4 ablation (`white-marks suppressed` vs. `unsuppressed`).

---

## 8. Required Changes to the Forecasting Methodology (Phase 4)

Before any model training in Phase 4, the following four methodological updates are mandatory:

### 8.1 Multi-Stratum Evaluation Matrix (Correction to v1.0 `N=326`-Only Plan)
Do NOT evaluate clean pre-symptomatic performance solely on `N=326` (`test=27`, `3` `H3+`). Phase 4 evaluation must report PR-AUC, ROC-AUC, Brier, ECE, and Lead Time across:
- **`S0` Full Benchmark:** `N = 1,628` (`test = 242`)
- **`S3a` Out-of-Polygon / Major Incipient Excluded:** `n85_max_cc < 500` (`N = 1,398`, `test = 202`)
- **`S3b` Zero Necrotic Pixel Slice:** `n85 == 0` (`N = 670`, `test = 68`)
- **`sym0` Zero-Rust/Zero-Pycnidia Slice:** `N = 598` (`test = 61`)
- **`S3c` Zero-Any-Damage Slice (`la_damaged == 0`):** `N = 326` (`test = 27`, descriptive aggregate / pooled CV sensitivity check)

### 8.2 Sub-Day Boundary Sensitivity Check
Report Phase 4 validation/test metrics with and without the `11` ultra-short (`days_until_first_lesion < 0.5 d`) samples — especially `ESWW0070180_5__20230527_175435` (`dt = 60 s`) — to confirm near-simultaneous threshold flips do not bias lead-time claims.

### 8.3 Attribution & Margin-Artifact Audit (Grad-CAM)
For any RGB or multimodal model achieving above-chance `H3` PR-AUC on `S0`, inspect Grad-CAM heatmaps across `n85 >= 1,000` outer-margin samples (`ESWW0070105_7`, `ESWW0070087_8`) and `127` insect-scar borders (`ESWW0070250_2`) to verify predictions do not rely purely on margin necrosis or feeding scars.

### 8.4 Updated Phase 4 DataLoader Spec
Enforce runtime unit assertions guaranteeing `(a)` `mask_path` is never passed to any model forward pass or zeroed per-class in RGB crops, `(b)` `plot_UID` overlap across splits equals `0`, and `(c)` optional white-mark masking uses neutral chroma + spatial edge constraints rather than raw `R,G,B > 210`.

---

## 9. Remaining Limitations

Even after resolving the semantics and leakage questions, five intrinsic limitations remain documented in PhytoQ:
1. **Constrained Test Power in Ultra-Pure Pre-Symptomatic Slices:** Purest subsets (`n85 == 0`: `68` test; `la_damaged == 0`: `27` test) limit precision on sub-stratum comparisons compared to pooled `N=1,628` (`242` test). *(Mitigated in future work only by selectively downloading additional sequences from ETH's `321` eligible pool or full `461` pre-lesion leaves if disk storage permits).*
2. **White-Mark vs. Specular Glare Tradeoff (`Issue 3`):** Without `keypoints/*.txt` downloaded locally for all `260` sequences, marker suppression relies on color/spatial heuristics until Phase 4 ablation validates recall/precision.
3. **Boundary-Threshold Noise Near `n_lesion == 1` (`11` pairs `< 0.5 d`, `1` at `60 s`):** Discrete morphological/watershed cutoff (`size_th=1000 px`) induces binary label flips between back-to-back images.
4. **Upstream Alignment Loss (`Issue 5`):** `1` sequence missing between `1,032` (paper) and `1,031` (`processed/reg/`) remains uninspected without raw files (`0.10%` of cohort).
5. **Domain Bounds Previously Established in v1.0:** No `qPCR` molecular inoculation ground truth (`symptomatic vs latent` ambiguity), no co-located ETH soil/leaf-wetness IoT sensors (`Track B` isolated), and single field site (`Lindau-Eschikon, Switzerland`, `2023–2024`, `15` winter wheat cultivars).

---

## 10. Explicit Phase 4 Readiness Decision & Reproducibility Record

**Decision:** **`READY FOR PHASE 4 WITH DOCUMENTED LIMITATIONS`**

**Evidence-Based Justification:**
1. **Data Integrity & Causal Pipeline Verified:** `validate_dataset.py` (`overall_passed: True`, `1,628/1,628` samples) and `pytest` (`5/5` passed) confirm `0` corrupt files, `0` dimension mismatches, `0` future weather leakage (`547,008` `14d` rows, `0` NaNs), and `0` `plot_UID`/`leaf_UID` split overlap (`1,142 / 244 / 242`).
2. **Mask Semantics & Target Integrity Proven:** Every pixel across all `1,628` masks (`7.656 × 10^9` px) is strictly accounted for by the `leaf-toolkit` + `MaskAligner.py` class dictionary `{0, 42, 85, 127, 212, 255}`. Pixel value `85` is proven to represent real internal `LESION`/`LeafDamage` chlorotic-necrotic pixels excluded from `n_lesion` by `SymptomTracker.py`'s `<500/1000 px` and white-dot polygon gates — not background contamination or target-label leakage into model features.
3. **Why "With Documented Limitations" (Not Unconditional):** The discovered `958/1,628` `mask == 85` visual symptom gradient (`H3+`: `21.1%` -> `75.8%`), `33` out-of-polygon margin lesions `>= 1,000 px`, `11` sub-day (`<0.5 d`) boundary pairs, and `R,G,B > 210` solar glare specificity (`2.28%` worst case) require explicit Phase 4 stratified evaluation (`S0`, `S3a`, `S3b`, `sym0`, `S3c`), constrained marker masking, and Grad-CAM verification to support valid publishable claims.

### Input Checksums & Audit Trail (Immutable Record)
| Verified Artifact | Size (Bytes) | SHA-256 Prefix (`16 hex`) / Full |
|---|---:|---|
| `docs/PHYTOQ_Phase_3_Technical_Research_and_Documentation_v1.0.pdf` *(Preserved)* | `5,716,308` | `0750e7ed41530ab528216beb649d35cf0db7bfea4c005092405e5048fb2ce526` |
| `docs/PHYTOQ_Phase_3_Technical_Research_and_Documentation_v1.0.md` *(Preserved)* | `77,681` | `ef1dac13c3011db096f17f99ec83aacb07733a49b87d7fcfa0ba1a1bdce8383e` |
| `data/processed/metadata/samples.csv` *(Immutable)* | `1,455,863` | `69bead687bd54fad9095b11a5fbca9434a80ffd7bf608970691de871cd39a3ab` |
| `data/processed/metadata/validation_report.json` | `1,110` | `e7cd9372102cd94be0f8194ae1653d750e16020cbc844596e05e6e8f98da8229` |
| `data/processed/splits/split_summary.json` | `1,525` | `294840fa6bb2d195d032c481d9ded5aa8a0894f50652286b126844034c134884` |
| `docs/figures/audit_fig1_mask85_comparison.png` | `4,083,010` | `956da11de524cf71...` |
| `docs/figures/audit_fig2_zoom_crops_detail.png` | `3,746,250` | `fe305782322554cf...` |
| `docs/figures/audit_fig3_issues_2_3_qc.png` | `7,011,060` | `89a8b29bbcfbd38e...` |
| `docs/figures/audit_fig4_leakage_and_strategies.png` | `217,566` | `63899eb7d1cd7dc7...` |
