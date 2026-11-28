# PHYTOQ — PHASE 5 GENERALIZATION, DOMAIN SHIFT, CALIBRATION & ROBUSTNESS AUDIT (PART 4)

> **Scope:** Rigorous stress testing across cross-year seasonal/acquisition drift (`P5-GEN-01`: `2023 -> 2024` distribution shift & validation-fitted Platt calibration), meteorological lookback windows and sensor Gaussian noise (`P5-GEN-02`), leaf image resolution & aspect-ratio preservation (`P5-GEN-03`), and cultivar / treatment / visit-stage subgroup robustness (`P5-GEN-04`).  
> **Result CSVs:** [`p5_gen01_year_distribution_shift.csv`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/processed/phase5/results/p5_gen01_year_distribution_shift.csv), [`p5_gen01_calibration_recheck.csv`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/processed/phase5/results/p5_gen01_calibration_recheck.csv), [`p5_gen02_window_and_noise.csv`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/processed/phase5/results/p5_gen02_window_and_noise.csv), [`p5_gen03_image_geometry.csv`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/processed/phase5/results/p5_gen03_image_geometry.csv), [`p5_gen04_subgroups.csv`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/processed/phase5/results/p5_gen04_subgroups.csv).

---

## 1. Cross-Year Distribution Shift (`2023` vs `2024`, `N = 936` vs `N = 692`, `P5-GEN-01`)

Two-sample Kolmogorov-Smirnov (`KS`) tests establish massive acquisition, climatic, and background-pathogen drift between the `2023` training season and the `2024` out-of-year test season:

| Feature / Domain Variable | `2023` Mean ± SD (`N=936`) | `2024` Mean ± SD (`N=692`) | KS Statistic | KS `p`-value | Scientific Diagnosis |
|---|---:|---:|---:|---:|---|
| **`w_7d_precip_sum` (mm)** | `6.72 ± 5.09` | **`49.49 ± 16.93`** | **`0.9861`** | `< 1e-100` | `7.4x` wetter season in `2024` (splash/epidemic shift) |
| **`leaf_foreground_pct` (%)** | **`90.88 ± 5.56`** | **`66.85 ± 5.82`** | **`0.9400`** | `< 1e-100` | Severe acquisition / segmentation foreground framing shift |
| **`w_7d_solar_mean` (W/m2)** | `268.5 ± 50.4` | `178.4 ± 36.5` | `0.7611` | `< 1e-100` | Overcast `2024` irradiance drop |
| **`w_14d_dew_dep_mean` (°C)** | `4.92 ± 1.76` | `3.01 ± 0.58` | `0.6228` | `< 1e-100` | Persistent high dew wetness in `2024` |
| **`w_7d_temp_mean` (°C)** | `15.67 ± 1.45` | `14.25 ± 1.21` | `0.5588` | `< 1e-100` | Cooler epidemic window (`-1.42 °C`) |
| **`n_rust_at_t0`** | `4.90 ± 17.03` | **`36.86 ± 89.13`** | **`0.4958`** | `2.0e-89` | `7.5x` heavier background stripe/brown rust in `2024` |
| **`w_7d_rh_mean` (%)** | `84.88 ± 6.81` | `91.22 ± 3.22` | `0.4314` | `< 1e-100` | `+6.3%` RH shift |
| **`supp_rgb_exg_mean`** | `0.2084 ± 0.050` | `0.1771 ± 0.044` | `0.2938` | `8.5e-31` | Canopy greenness decline |
| **`supp_rgb_fg_canvas_frac`** | `0.4421 ± 0.062` | `0.4091 ± 0.066` | `0.2680` | `1.2e-25` | Aligned leaf width/area shift |
| `n85` (raw pixels) | `431.96 ± 819.8` | `341.98 ± 614.0` | `0.0478` | `0.311` | **Sub-threshold `85` distribution is year-invariant** |

**Why Weather Transfers Across Years Better Than Raw RGB:** In `2024`, leaves fill only `66.85%` of segmented ROI boxes (vs `90.88%` in `2023`) under darker overcast skies with `7.5x` higher co-occurring rust counts. Consequently, ResNet-18 RGB embeddings degrade under `year_generalization` (and collapse on `2024 Cohort C1 H5/H7` to `PR-AUC 0.12–0.19`), whereas meteorological dynamics capture season-invariant epidemiological favorability (`E1_weather_gru_14d` `PR-AUC 0.7180 H3 / 0.9024 H5 / 0.9480 H7`).

---

## 2. Post-Hoc Probability Calibration Audit (`P5-GEN-01`)

Fitting logistic Platt scaling strictly on validation logits dramatically repairs within-season (`primary_plot_grouped`) calibration error (`ECE`), but **cannot** fix out-of-year calibration shift when fit only on `2023` validation plots:

| Protocol | Horizon | Model (`s42`) | Raw PR-AUC | Raw Brier -> Platt Brier | Raw ECE -> Platt ECE | Outcome |
|---|---|---|---:|---:|---:|---|
| **`primary_plot_grouped`** | `H3` | `E5_matched_cattn_4d` | `0.5660` | `0.2218 -> 0.2004` | `0.1396 ->` **`0.0738`** | `-47%` ECE reduction |
| **`primary_plot_grouped`** | `H3` | `E6_quantum_attn_4q` | `0.6084` | `0.2673 -> 0.1981` | `0.2252 ->` **`0.0828`** | `-63%` ECE reduction |
| **`primary_plot_grouped`** | `H5` | `E5_matched_cattn_4d` | `0.7842` | `0.2060 -> 0.1975` | `0.1181 ->` **`0.0395`** | `-67%` ECE reduction |
| **`primary_plot_grouped`** | `H5` | `E6_quantum_attn_4q` | `0.7609` | `0.2702 -> 0.2063` | `0.2662 ->` **`0.0940`** | `-65%` ECE reduction |
| **`primary_plot_grouped`** | `H7` | `E5_matched_cattn_4d` | `0.8504` | `0.1799 -> 0.1555` | `0.1740 -> 0.1484` | `-15%` ECE reduction |
| **`primary_plot_grouped`** | `H7` | `E6_quantum_attn_4q` | `0.8981` | `0.1648 -> 0.1458` | `0.1357 ->` **`0.0769`** | `-43%` ECE reduction |
| `year_generalization` | `H3` | `E5` / `E6` | `0.6746 / 0.6948` | `0.211->0.209` / `0.207->0.232` | `0.137->0.142` / `0.146->0.214` | Fails under `2023->2024` drift |
| `year_generalization` | `H5` | `E5` / `E6` | `0.8358 / 0.8884` | `0.191->0.197` / `0.170->0.190` | `0.101->0.112` / `0.093->0.139` | Fails under `2023->2024` drift |
| `year_generalization` | `H7` | `E5` / `E6` | `0.9034 / 0.8712` | `0.211->0.191` / `0.156->0.191` | `0.210->0.083` / `0.081->0.095` | Mixed (`E5` improves, `E6` worsens) |

**Implication:** High `ECE` (`0.22–0.27`) observed on raw `pos_weight`-trained `E6` logits is a trivial logit-scale artifact within seasons (repaired to `0.077–0.094` by validation Platt scaling), whereas cross-year deployment requires target-season recalibration.

---

## 3. Meteorological Lookback Window & Sensor Noise Stress (`P5-GEN-02`)

### 3.1 `3`-Day (`72h`) vs `7`-Day (`168h`) vs `14`-Day (`336h`) `WeatherGRU` (`2`-Seed Mean)
- **`H3`:** `72h` = `PR-AUC 0.5159 / ROC 0.6575` (`ECE 0.2307`), `168h` dips to **`0.3990 / 0.4941`** (`ECE 0.2841`), and `336h` stabilizes at `0.4977 / 0.6515` (`ECE 0.2007`).
- **`H5`:** **`336h` (`14d`) dominates** at **`PR-AUC 0.6980 / ROC 0.5916`** (`ECE 0.1550`) over `72h` (`0.6666 / 0.5497`) and `168h` (`0.6542 / 0.5467`). Multi-week incubation history suppresses single-storm spurious correlations.

### 3.2 Gaussian Meteorological Sensor Perturbation (`sigma in {0, 0.25, 0.5, 1.0}` SD)
Adding zero-mean Gaussian noise across all `9` continuous weather channels (`sigma` up to `1.0` standardized SD) causes **zero catastrophic collapse** across `E1_weather_gru_14d`, `E5`, and `E6`:
- `H3` `sigma = 0.0 -> 1.0`: `E1` `PR-AUC 0.4949 -> 0.5154`, `E5` `0.5660 -> 0.5766` (noise acts as mild smoothing on `E1/E5` `WeatherEncoder`, since within-season `S0` relies predominantly on RGB). Note: noise curves verify robustness to real-world weather telemetry inaccuracy up to `±1.0` SD.

---

## 4. Leaf Image Geometry & Aspect-Ratio Sensitivity (`P5-GEN-03`)

Comparing aspect-preserving elongated crops (`96x384` baseline vs `128x512 HD` matching wheat leaves' `~1:4` morphology) against naive aspect-destroying `224x224` squashing (`2`-seed mean, ResNet-18 features):

| Horizon | Input Type | Aspect Geometry | `Cohort_A` PR-AUC (`ROC`) | `Cohort_B` (`n85==0`) PR-AUC (`ROC`) | Key Observation |
|---|---|---|---:|---:|---|
| **`H3`** | Static `t0` (`False`) | `96x384` (`1:4`) | `0.6155` (`0.7305`) | **`0.5162`** (`0.7767`) | Compact `t0` representation |
| **`H3`** | Static `t0` (`False`) | `128x512` (`1:4 HD`) | `0.6159` (`0.7286`) | `0.4149` (`0.7377`) | `t0` alone overfits HD background noise |
| **`H3`** | Static `t0` (`False`) | `224x224` (`1:1 squashed`) | `0.6348` (`0.7420`) | `0.4651` (`0.7723`) | Distorts leaf aspect ratio on `Cohort_B` |
| **`H3`** | **Seq4 (`True`)** | **`128x512` (`1:4 HD`)** | **`0.6537` (`0.7786`)** | **`0.6090` (`0.8164`)** | **`+0.066 A / +0.068 B` over `96x384 Seq4`** |
| **`H3`** | Seq4 (`True`) | `96x384` (`1:4`) | `0.5876` (`0.7333`) | `0.5412` (`0.8038`) | Phase 4 baseline misses fine chlorosis |
| **`H3`** | Seq4 (`True`) | `224x224` (`1:1 squashed`) | `0.6276` (`0.7574`) | `0.5369` (`0.8019`) | Aspect squashing loses `-0.072 PR` on `Cohort_B` |
| **`H5`** | **Seq4 (`True`)** | **`128x512` (`1:4 HD`)** | **`0.8572` (`0.7799`)** | `0.8298` (`0.7754`) | Highest `H5 Cohort A` discrimination |
| **`H5`** | Seq4 (`True`) | `96x384` (`1:4`) | `0.8293` (`0.7499`) | **`0.8675` (`0.8276`)** | Strongest on `H5 Cohort_B` |
| **`H5`** | Seq4 (`True`) | `224x224` (`1:1 squashed`) | `0.8023` (`0.7557`) | `0.8445` (`0.8061`) | Consistently trails `1:4` HD on `Cohort_A` |

**Engineering Takeaway:** Combining higher aspect-preserving resolution (`128x512`) with temporal `4`-frame sequences (`Seq4`) yields substantial `H3` gains on **both** `Cohort A` (`+0.066` PR-AUC, `+0.045` ROC-AUC) and strictly zero-`85` `Cohort B` (`+0.068` PR-AUC) over `96x384`, demonstrating that early pre-lesion cues reside in fine longitudinal surface changes blurred out at `96x384`.

---

## 5. Subgroup Generalization: Cultivars, Treatments & Visit-Stage Index (`P5-GEN-04`)

Stratifying `primary_plot_grouped` and `year_generalization` test sets (`s42`) by genotype, fungicide/insecticide regime, and leaf observation history index (`obs_index_in_seq`):

1. **First-Visit Leaves (`obs_0`, Zero Imaging History) vs. Tracked Leaves (`obs >= 3`):**
   - On **`primary H3 obs_0`** (`N=41, 3` pos), `E1_weather_gru_14d` achieves **`PR-AUC = 0.7255`**, crushing `E2_rgb_resnet_seq4` (`0.2455`), `E5` (`0.1776`), and `E6` (`0.2130`).
   - On **`year_generalization H5 obs_0`** (`N=127, 21` pos), `E1_weather_gru_14d` achieves **`0.7046`** vs `E6 0.5084`, `E5 0.3494`, and `E2_seq4 0.2922`.
   - Once `>= 3` serial visits exist (`obs_ge3`), RGB and multimodal models surge (`primary H3`: `E6 0.6551`, `E2 0.6526`; `year_gen H5`: `0.905–0.943`).
2. **Treatment Regimes (`0F0I` vs `0FI1` vs `F0I` vs `FI2`):** Across fungicide/insecticide plots (`FI2`), both `E2_seq4` (`0.7826 H3 / 0.8396 H5` primary; `0.8702 H3 / 0.9865 H5` out-of-year) and `E6` (`0.7226 / 0.8815` primary; `0.8585 / 0.9848` out-of-year) excel, whereas untreated-for-both (`0F0I`) in `2024` contains `0` `H3` positives (`N=21`) and only `6` `H5` positives (`0.43–0.48` PR-AUC).
3. **Cultivar Heterogeneity:** High predictability in `ARINA`, `DIAVEL`, `RAISON`, `FORNO` (`0.81–0.99` `H5` out-of-year), whereas `POTENZIAL` (`0.52–0.63 H3`, `0.68–0.77 H5` out-of-year) and `BRANDO` (`0.34–0.60 H3`) exhibit weaker visual-weather predictability.
