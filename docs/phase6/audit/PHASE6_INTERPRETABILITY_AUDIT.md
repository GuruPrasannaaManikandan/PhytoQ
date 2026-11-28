# PHYTOQ — PHASE 6 PART G: MODEL INTERPRETABILITY & EXPLANATION AUDIT

**Audit Date:** 2026-11-28  
**Audited Code & Outputs:** [`src/phase5/run_interpretability_suite.py`](../../../src/phase5/run_interpretability_suite.py), `data/processed/phase5/results/p5_int01_*.csv`, [`data/processed/phase4/results/error_analysis_fp_fn.json`](../../../data/processed/phase4/results/error_analysis_fp_fn.json), [`docs/phase6/results/p6_g_weather_perm_seed_stability.csv`](../results/p6_g_weather_perm_seed_stability.csv).

---

## 1. Evaluation of Interpretability Methods & Biological Fidelity

1. **Cohort-Wide `LightLeafCNN` Grad-CAM (`N = 71` Test Frames):**
   - **Implementation Correctness:** `run_interpretability_suite.py` (`L33-104`) retains gradients on `block4` (`6 x 24` spatial map), weights by global mean gradient (`GAP`), applies `ReLU`, upsamples bilinearly to `(96, 384)`, and compares against `NEAREST`-resized masks (`0, 42, 85, 127`) without integer-mask interpolation artifacts.
   - **Critical Limitation Confirmed:** Mean Grad-CAM activation on black background padding (`cam_mean_bg = 0.2169–0.2708`) consistently **exceeds** mean activation inside leaf tissue (`cam_mean_leaf = 0.1512–0.2274`), with only `28.2%–38.9%` of top-20% saliency pixels falling inside the leaf mask (`hot20_in_leaf_frac`). While CAM intensity increases when `mask == 85` necrosis appears (`0.2073` in `D2`, `0.3020` in `D3`), **visual attribution mixes true lesion texture with outer leaf silhouette / padding boundary contrast**, precluding claims that `LightLeafCNN` attends purely to interior leaf physiology.

2. **Weather Permutation Importance Multi-Seed Stability (`P6-G-01`):**
   - Phase 5 tested `WeatherGRU` permutation drops using **only seed `42`** (`Primary test`). Re-running `10`-repeat channel-group permutation across **`3` independent initializations (`saved s42`, `fresh s1337`, `fresh s2026`)** on `H3` confirms:
     - **`DewPoint (KLO)` is stably ranked `#1` across all 3 seeds** (`+0.0912`, `+0.0842`, `+0.0750` PR-AUC drop).
     - `Pressure`, `Temperature`, and `Wind` remain consistently positive (`+0.012` to `+0.045`), whereas `Humidity` (`+0.0171 / +0.0358 / -0.0064`) and `Precipitation` (`-0.0044 / +0.0004 / +0.0079`) show high collinear variance / instability across seeds.
     - **`MissingFlags` = `0.0000` drop across all 3 seeds** (verified zero missing-flag shortcut).
   - *(Note: `WeatherGRU` temporal saliency `|d logit / d x_t|` peaking at `-168..-72h` is an input-sensitivity profile consistent with latent wetness periods, NOT direct causal proof.)*

3. **Attention Weights vs. Modality-Drop Ablation Divergence (Causal Misinterpretation Warning):**
   - In `E5` and `E6`, Shannon attention entropy is `1.382–1.385` vs maximum uniform entropy `ln(4) = 1.3863`, allocating `~25% ± 1.5%` attention mass uniformly across `[Weather, RGB_seq, RGB_t0, Meta]`.
   - **Yet test-time modality-drop ablations directly contradict naive equal-importance reading of attention weights:** zeroing `RGB` causes steep `Primary H3` PR-AUC drops (`E5: -0.083`, `E6: -0.074`; `Cohort B E6: 0.665 -> 0.460`), whereas zeroing `Weather` slightly *raises* `Primary S0` PR-AUC (`E5: 0.566 -> 0.610`, `E6: 0.608 -> 0.642`). Conversely, on `obs_0` first-visit leaves (`P5-GEN-04`) and `2024` out-of-year testing, `WeatherGRU` carries dominant signal.
   - **Strict Audit Requirement:** Attention weights (`~0.25` uniform) inside `MultimodalTokenAttentionNet` **must never be interpreted as causal modality importance**; downstream linear/nonlinear mixing and residual connections bypass softmax attention weights.

4. **Subgroup & Error Analysis (`error_analysis_fp_fn.json`, `p5_gen04_subgroups.csv`):**
   - Inspecting error records verifies that top `H3` false positives (`p >= 0.80`) carry existing co-infection/damage (`n85 <= 1,726`, `n_rust <= 64`) crossing `1,000` px just past `72h` (`dt = 3.03–7.05` days), while top false negatives occur in rapid transitions from `n85 = 0` (`ESWW0070141`, `dt = 2.83 d`) and harder cultivars (`POTENZIAL`, `BRANDO`), though single-seed (`s42`) subgroup slicing warrants caution on low-`N` cells.
