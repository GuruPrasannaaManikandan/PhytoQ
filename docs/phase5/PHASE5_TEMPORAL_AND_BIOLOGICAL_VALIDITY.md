# PHYTOQ — PHASE 5 TEMPORAL ALIGNMENT & BIOLOGICAL VALIDITY AUDIT

> **Scope:** Independent verification of the temporal label semantics, discrete imaging sampling uncertainty, right censoring, and biological scope (`pre-lesion emergence / pre-detection forecasting` vs `asymptomatic pre-infection detection`) in the ETH Zürich SympAtique Wheat Track A dataset (`N = 1,628` origins across `260` leaves and `72` plots).  
> **Machine-Readable Audit Artifact:** [`data/processed/phase5/results/p5_temporal_and_cohort_audit.json`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/processed/phase5/results/p5_temporal_and_cohort_audit.json)

---

## 1. Exact Definition of "Lesion Onset" in SympAtique

Source-code inspection of [`Processors/SymptomTracker.py`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/research/source_links/sympathique-wheat/Processors/SymptomTracker.py) (`get_lesion_mask`), [`Processors/MaskAligner.py`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/research/source_links/sympathique-wheat/Processors/MaskAligner.py), and `05_align_msk.py` establishes the exact upstream operational rule separating pre-lesion observations from lesion-onset events:

1. **Multi-Class Leaf-Mask Encoding (`uint8`, `0..255`):**
   - `0`: outside the segmented leaf blade (`background`).
   - `42`: healthy green leaf tissue (`class 1 * 255 / 6 ≈ 42`).
   - `85`: necrotic / STB-lesion-associated semantic class (`class 2 * 255 / 6 ≈ 85`).
   - `127`: insect-damage semantic class (`class 3 * 255 / 6 ≈ 127`).
   - `255` (white paint marker strip, verified visually): alignmentfiducial excluded via mark suppression.
2. **Post-Processing Threshold for Confirmed `n_lesion > 0`:**
   - Raw pixels with `frame_ == 85` undergo initial object size filtering at **`min_size = 500` pixels**, morphological `dilate(2) -> erode(2) -> erode(1) -> dilate(1)`, a second size filter at **`min_size = 1,000` pixels**, and multiplication by the polygon leaf-region mask (`leaf_mask`, derived from user-defined keypoint ROIs).
   - Consequently, a leaf frame enters the `n_lesion == 0` dataset if and only if **no contiguous connected component inside the valid central leaf ROI exceeds 1,000 pixels**, NOT because the leaf is free of necrotizing (`mask == 85`) pixels or fungal reproductive structures (`rust`, `pycn`).

> [!IMPORTANT]
> **Biological Reality Established:** What SympAtique labels as `t_first_lesion` is **confirmed macro-lesion area emergence exceeding the 1,000-pixel morphological threshold inside the leaf ROI**, **not** biological pathogen infection time or absence of visible symptoms.

---

## 2. Sampling Frequency, Interval Censoring & Temporal Uncertainty

The time-series audit across all `260` leaves (`1,628` pre-lesion frames plus post-onset continuations) quantifies exact temporal discreteness:

| Temporal Quantity | Sample Size | Minimum | p10 | Median | Mean | p90 | Maximum |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Consecutive inter-observation interval (hours)** | All transitions (`260` leaves) | — | **7.02 h** (`0.29 d`) | **22.81 h** (`0.95 d`) | **32.22 h** (`1.34 d`) | **43.55 h** (`1.81 d`) | **172.00 h** (`7.17 d`) |
| **Final `n_lesion == 0` frame to first `n_lesion > 0` frame (hours)** | `256` uncensored leaves | **0.017 h** (`60 s`) | **19.85 h** (`0.83 d`) | **24.34 h** (`1.01 d`) | **28.34 h** (`1.18 d`) | **45.47 h** (`1.89 d`) | **119.69 h** (`4.99 d`) |

Key structural findings from `p5_temporal_and_cohort_audit.json`:
- **Uncensored vs. Right-Censored Leaves:** `256 / 260` leaves (`98.5%`) eventually cross `n_lesion > 0`; **`4 / 260` leaves (`1.5%`) are right-censored** without a recorded lesion event before monitoring ended.
- **Horizon-Specific Missingness (`label == NaN`):** `14` observations are excluded from `H3` (`1,614` valid / `1,628` total), `21` from `H5` (`1,607` valid), and `26` from `H7` (`1,602` valid) due to horizon censoring where observation follow-up ends prior to `t0 + H`.
- **Interval Censoring Uncertainty:** True lesion threshold crossing occurs within `(t_last_zero, t_first_lesion]`. The median bracket width is **24.34 hours (`~1.01` days)**, with a **90th percentile of 45.47 hours (`~1.89` days)** and **11 transitions separated by `< 12 h`** (including `1` within **`60 seconds`**). At short horizon `H3` (`72 h`), observation discretization alone introduces up to `~1–1.9` days of label-boundary indeterminacy.
- **Weather Sequence Alignment Check:** All weather windows (`weather_14d_path`, `336` hourly steps ending strictly at the floored observation hour before `t0`) are strictly causal, using historical ETH site telemetry (`eth_temp`, `eth_rh`) and Kloten (`KLO`) synoptic data prior to `t0`.

---

## 3. Co-Occurring Damage, Sub-Threshold `85` Pixels, and Rust/Pycnidia at `t0`

Audit of all `1,628` `n_lesion == 0` origins reveals four overlapping physical states at `t0`:

| Cohort ID | Physical Inclusion Rule (`t0` state) | Origins (`N`) | Leaves | Plots | Mean `rust` | Mean `pycn` | Median `dt` to Onset (days) | `H3+` Rate (`n_pos / valid`) | `H5+` Rate (`n_pos / valid`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`Cohort_A` (`S0` Full)** | All `n_lesion == 0` frames | `1,628` | `260` | `72` | `18.48` | `0.74` | `3.953` | `36.93%` (`596 / 1,614`) | `62.10%` (`998 / 1,607`) |
| **`Cohort_B` (`n85 == 0`)** | Strictly zero `mask == 85` pixels | `670` | `186` | `56` | `11.97` | `0.13` | `5.015` | **`21.12%` (`140 / 663`)** | `48.79%` (`322 / 660`) |
| **`Cohort_C1 == C2` (`Strict Clean`)** | `n85 == 0` AND `rust == 0` AND `pycn == 0` | `326` | `160` | `49` | `0.00` | `0.00` | `6.916` | **`8.67%` (`28 / 323`)** | `32.81%` (`105 / 320`) |
| **`Cohort_D` (`n85 > 0`)** | Contains sub-threshold `85` pixels | `958` | `246` | `72` | `23.04` | `1.17` | `3.066` | `47.95%` (`456 / 951`) | `71.38%` (`676 / 947`) |
| **`Cohort_D1` (`<500 px`)** | `0 < n85 < 500` pixels | `728` | `226` | `68` | `17.63` | `0.56` | `3.770` | `40.28%` (`292 / 725`) | `66.48%` (`480 / 722`) |
| **`Cohort_D2` (`500–999 px`)** | `500 <= n85 < 1,000` pixels (incipient) | `197` | `139` | `62` | `41.06` | `2.76` | `1.258` | **`72.02%` (`139 / 193`)** | `86.46%` (`166 / 192`) |
| **`Cohort_D3` (`>=1,000 px`)** | Margin/keypoint-excluded `n85 >= 1,000` px | `33` | `21` | `17` | `34.79` | `5.15` | `1.904` | **`75.76%` (`25 / 33`)** | `90.91%` (`30 / 33`) |

Three critical empirical facts emerge:
1. **`Cohort_C1` and `Cohort_C2` are identical (`N = 326`):** Zero samples across the entire `1,628`-frame dataset satisfy `n85 == 0 & n127 > 0`, because insect-feeding scars (`127`) invariably carry small adjacent `85` necrosis collars in `MaskAligner`.
2. **Sharp Incipient Gradient Inside `"Pre-Lesion"` Data:** Moving from `Cohort_C` (`8.67%` `H3+`, median `6.92 d` to onset) to `Cohort_B` (`21.12%` `H3+`, `5.02 d`) to `Cohort_D1` (`40.28%` `H3+`, `3.77 d`) to `Cohort_D2` (`72.02%` `H3+`, `1.26 d`) and `Cohort_D3` (`75.76%` `H3+`) shows that `58.8%` (`958 / 1,628`) of `"pre-lesion"` samples already contain visible micro-necrotic `85` regions (`Cohort_D`). In particular, `33` frames (`Cohort_D3`) even have `n85 >= 1,000` pixels cropped only by ROI margins (`0.4%` false-negative threshold gating), and **`197` frames (`Cohort_D2`) lie right below the `1,000`-pixel morphological cutoff** with `72%` transitioning within `3` days.
3. **ROI Verification Scope:** Local storage contains `17` `roi/*.json` files (`rotation_matrix`, `bounding_box`) and `0` `keypoints/*.txt` files, confirming that `frame_ > 0` (the entire aligned segmented leaf blade) is the strictest locally reproducible pixel domain across all `1,628` masks.

---

## 4. Scientific Terminology Mandate & Updated Paper Framing

Because `41.5%` (`670 / 1,628`) of origins are free of any `mask == 85` pixels (`Cohort B`) while `58.5%` already exhibit incipient micro-necrosis, rust uredinia (`mean_rust = 18.48`), or pycnidia (`mean_pycn = 0.74`) prior to reaching the `1,000`-pixel central-ROI STB lesion threshold:

1. **Rejected Claim:** PhytoQ on SympAtique does **NOT** demonstrate biological *"pre-infection"* or *"strictly asymptomatic leaf"* forecasting across all `1,628` samples.
2. **Accurate Scientific Claim (Adopted in Manuscript):** PhytoQ evaluates **pre-lesion-threshold STB emergence forecasting** (predicting future crossing of the operational `1,000`-pixel lesion-area threshold within `3–7` days) across longitudinal plot/leaf imagery and meteorological telemetry, paired with **stratified validation strictly inside sub-threshold `85`-free (`Cohort B`, `N=670`) and zero-fungal/zero-damage (`Cohort C`, `N=326`) leaves** and **re-labeled incipient `>=500`-pixel onset (`P5-STR-03`)**.
