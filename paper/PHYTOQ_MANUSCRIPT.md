# PhytoQ: A Hybrid Quantum-Classical Multimodal Temporal Framework for Pre-Lesion-Threshold Foliar Disease Emergence Forecasting from Longitudinal Leaf Imagery and Meteorological Dynamics

**Authors:** `[Author Names Placeholder — To Be Verified]`  
**Affiliations:** `[Institutional Affiliation Placeholder — To Be Verified]`  
**Corresponding Author:** `[Corresponding Author Email Placeholder]`  
**Software & Reproducibility Scope:** 100% Software-Only Computational Study (No physical IoT sensors, field trials, qPCR assays, or quantum hardware executed)

---

## Abstract
Early forecasting of wheat foliar disease emergence before visible necrotic lesions cross an established severity threshold is critical for timely crop management. While prior plant-disease computer vision studies focus predominantly on static single-frame classification of visible symptoms, longitudinal leaf phenotyping combined with causal meteorological time series offers a pathway toward pre-lesion-threshold forecasting. Here we present **PhytoQ**, a reproducible, strictly causal multimodal temporal framework evaluated on the ETH Zürich *SympAtique* longitudinal winter wheat leaf imagery dataset paired with MeteoSwiss KLO and ETH station meteorological dynamics (`1,628` pre-lesion forecast origins across `260` leaves and `72` plots over `2023–2024`). Under plot-grouped train/validation/test isolation across `H3` (`+3 d`), `H5` (`+5 d`), and `H7` (`+7 d`) horizons, we systematically benchmark classical tabular baselines (Logistic Regression, Random Forest, LightGBM), deep temporal and vision models (ResNet-18 sequence models, 14-day Weather GRU), multimodal fusion architectures, and parameter-matched hybrid quantum-classical attention circuits simulated via PennyLane `default.qubit`. On the primary plot-grouped test split (`S0`), multimodal and longitudinal RGB models achieve `PR-AUC` `0.60–0.65` (`ROC-AUC` `0.73–0.76`, `n = 238`, prevalence `0.3739`) at `H3`, `0.81–0.85` (`ROC-AUC` `0.74–0.78`, `n = 236`, prevalence `0.6186`) at `H5`, and `0.89–0.92` (`ROC-AUC` `0.73–0.76`, `n = 234`, prevalence `0.7821`) at `H7`, while regularized classical baselines on handcrafted RGB/weather features remain highly competitive (`H3` `E2_rgb_handcrafted_supp` Logistic Regression `PR-AUC = 0.6402`, `ROC-AUC = 0.7914`). On a strict pre-lesion subset (`Cohort_B`, zero prior `class 85` lesion pixels, `n = 68`, `15` positives), dropping RGB at inference reduces `E4_concat` `H3` `PR-AUC` from `0.5406` to `0.4162` (with `ROC-AUC` `0.7736` vs. `0.7824`). Crucially, across `12` paired plot-cluster bootstrap comparisons (`1,000` resamples), the evaluated quantum-classical models (`E6`) did not demonstrate a statistically significant predictive performance advantage over their parameter-matched classical comparators (`E5`; `H3` `4q` vs `4d` `delta PR-AUC = -0.0029`, `95% CI [-0.0480, +0.0541]`, raw `p = 0.857`, Holm-Bonferroni `p = 1.000`), while incurring `1.7–2.7×` higher CPU simulation training runtime (`36.9 s` vs. `21.9 s` at `4q/4d`; `139.4 s` vs. `52.2 s` at `6q/6d` at `H5`). We further report honest interpretability limitations (Grad-CAM background activation `0.2448` exceeding leaf activation `0.2001`; near-uniform attention entropy `~1.384`) and cross-year threshold sensitivity (`2023 -> 2024`).

**Keywords:** Wheat foliar disease forecasting; *Zymoseptoria tritici*; Longitudinal phenotyping; Multimodal deep learning; Variational quantum circuits; Causal time series; Reproducibility.

---

## 1. Introduction
Foliar diseases of winter wheat (*Triticum aestivum*), notably Septoria tritici blotch (*Zymoseptoria tritici*), cause substantial yield losses worldwide. Conventional image-based plant pathology benchmarks such as PlantVillage (Mohanty et al., 2016) and PlantDoc (Singh et al., 2020) formulate disease recognition as static classification of already-manifested lesions. For actionable crop protection, however, forecasting **before** a visible necrotic lesion threshold is crossed—using non-destructive longitudinal leaf imagery paired with antecedent meteorological drivers—is substantially more valuable.

Recent high-resolution longitudinal phenotyping datasets, including ETH Zürich *SympAtique* (Anderegg & McDonald, 2026) and FIP 1.0 (Roth et al., 2025), enable tracking individual wheat leaves across multiple days alongside weather records. At the same time, data-reuploading Variational Quantum Circuits (VQCs) (Pérez-Salinas et al., 2020) implemented in differentiable frameworks like PennyLane (Bergholm et al., 2018) have been proposed as compact parameterized layers inside hybrid neural architectures. Yet rigorous, leakage-free comparisons of classical baselines, multimodal deep models, and parameter-matched quantum-classical circuits under grouped field splits remain rare.

**Contributions.** (1) We establish a strictly causal, plot-grouped forecasting benchmark (`H3`, `H5`, `H7`) on `1,628` longitudinal wheat origins (`260` leaves, `72` plots) with explicit exclusion of future timestamps and mask-derived target leakage; (2) we quantify the predictive contributions of RGB sequences and 14-day weather dynamics, including a strict zero-lesion cohort (`Cohort_B`) and `2023 -> 2024` cross-year evaluation; (3) we conduct a fair, parameter-matched ablation of data-reuploading VQC attention (`E6`) versus classical attention (`E5`) using plot-cluster bootstrap tests with multiplicity adjustment; and (4) we report null and negative findings transparently, including the absence of significant quantum advantage, simulation overhead, cross-year threshold miscalibration, and Grad-CAM background sensitivity.

---

## 2. Related Work
Image-based plant disease classification progressed rapidly with deep convolutional networks such as ResNet (He et al., 2016), evaluated on laboratory and field datasets (Mohanty et al., 2016; Singh et al., 2020). Dynamic phenotyping frameworks (Anderegg & McDonald, 2026; Roth et al., 2025) shifted focus toward geometrically aligned leaf time series capable of capturing symptom emergence trajectories. Regularized linear models and ensemble learners—including Random Forests (Breiman, 2001) and LightGBM (Ke et al., 2017)—remain strong baselines on tabular weather and handcrafted visual features. For temporal modeling, Gated Recurrent Units (GRUs) (Cho et al., 2014) summarize sequential meteorological windows, while attention mechanisms (Vaswani et al., 2017) enable cross-stream weighting in multimodal fusion. Post-hoc attribution methods such as Grad-CAM (Selvaraju et al., 2017) are widely used for visual inspection, though they require quantitative leaf-mask overlap verification. In quantum machine learning, data-reuploading VQCs (Pérez-Salinas et al., 2020; Bergholm et al., 2018) offer expressive low-qubit nonlinear maps, which require parameter-matched classical controls to isolate genuine inductive-bias differences.

---

## 3. Materials and Methods

### 3.1 Datasets and Strict Scientific Boundaries
- **Primary Track A Foundation:** ETH Zürich *SympAtique* longitudinal wheat leaf RGB crops and 7-class segmentation masks (`0` background, `42` healthy, `85` lesion/damage, `127` insect, `170` mildew, `212` pycnidia, `255` rust) paired with MeteoSwiss KLO and ETH station hourly meteorology (`9` core weather variables + `2` missingness flags over `336 h` / `14 d` causal windows `hours_before_t0 < 0`). Total: `1,628` origins (`2023`: `936`, `2024`: `692`) across `260` leaves and `72` plots.
- **External & Isolated Benchmarks:** External Zenodo wheat stripe rust imagery (`5`-fold CV, `n = 240` unique OOF samples across `3` seeds / `9` model entries totaling `2,160` prediction rows, `182` positives, `58` negatives, `base_rate = 0.7583`) and isolated Track B IoT benchmarks (AgriDataValue, Lecce). Track A and Track B are **never merged**.
- **Explicit Scientific Boundaries:** Track A provides **visible lesion-threshold emergence** labels (`class 85`), not molecular qPCR infection timestamps; zero `class 85` pixels does not establish biological absence of infection (subthreshold or latent infection, as well as rust `class 255` or pycnidia `class 212`, may still be present). No plot-level soil IoT or physical hardware experiments were executed.

![Figure 1: PhytoQ software-only multimodal temporal forecasting architecture](FIGURES/fig01_architecture_overview.png)

### 3.2 Forecast Horizons, Cohorts, and Anti-Leakage Controls
Binary emergence targets are defined at `H3` (`+3 d`: `1,018` neg / `596` pos / `14` censored), `H5` (`+5 d`: `609` / `998` / `21`), and `H7` (`+7 d`: `378` / `1,224` / `26`). `Cohort_B` (`strict_mask85_zero`, `n = 663` OOF at `H3`, `140` pos, `base_rate = 0.2112`) restricts origins to zero prior `class 85` pixels; `Cohort_C` additionally excludes prior `class 212`/`255` symptoms. All preprocessing (`TrainOnlyScaler`, `MetadataEncoder`) fits strictly on `train` splits; `FORBIDDEN_FEATURE_COLS` blocks identifiers, targets, and `t0` mask statistics.

### 3.3 Model Families and Hybrid Quantum-Classical Attention
1. **Classical Baselines (`E0–E4`):** Prevalence dummy (`E0`), Logistic Regression, Random Forest (Breiman, 2001), and LightGBM (Ke et al., 2017) on weather summaries (`E1`), handcrafted RGB features (`E2`), metadata (`E3`), and concatenated tabular features (`E4`).
2. **Deep & Multimodal (`E1–E5`):** 14-day/7-day Weather GRU (Cho et al., 2014), ResNet-18 (He et al., 2016) `t0` and 4-frame sequence models (`96×384` aspect ratio), LightCNN E2E, `E4_multimodal_concat`, and `E5_matched_cattn` (`4d`/`6d`/`16d`/`32d`).
3. **Hybrid Quantum-Classical (`E6`):** `VariationalQuantumTransform` (`src/models/quantum_layers.py`) using PennyLane `default.qubit` (`diff_method="backprop"`) with `4` or `6` qubits, `2` layers, `pi * tanh` scaled `RX` data-reuploading, trainable `RY`/`RZ` rotations, `ring`/`linear`/`none` `CNOT` entanglement, and Pauli-Z expectations (`68,475` total params vs. `68,507` in `E5_matched_cattn_4d`).

---

## 4. Experimental Design
Models are evaluated under `primary_plot_grouped` (zero plot/leaf overlap; `S0` test `n = 238` at `H3` with `89` pos / `base_rate = 0.3739`, `n = 236` at `H5` with `146` pos / `base_rate = 0.6186`, and `n = 234` at `H7` with `183` pos / `base_rate = 0.7821` across `18` plots and `41` leaves), `year_generalization` (`2023 -> 2024`, `n = 685` at `H3`), `Cohort_B` 5-fold CV, modality-drop ablations, Gaussian weather noise / lookback-window perturbations, and `3`-seed QML ablations (`42`, `1337`, `2026`). Because multiple longitudinal observations share a leaf and plot, uncertainty is quantified via `1,000` plot-cluster bootstrap resamples grouped by `plot_UID`, with Holm-Bonferroni and Benjamini-Hochberg FDR multiplicity adjustments across all `12` QML paired comparisons.

---

## 5. Results

### 5.1 Primary Plot-Grouped Benchmarks (`H3`, `H5`, `H7`, `S0` Test)
- **Classical Baselines:** At `H3` (`base_rate = 0.3739`), `E2_rgb_handcrafted_supp` Logistic Regression achieves `PR-AUC = 0.6402`, `ROC-AUC = 0.7914`, `F1 = 0.6508` (`ECE = 0.1136`), outperforming `E1_weather` Random Forest (`PR-AUC = 0.5622`, `ROC-AUC = 0.7470`). At `H5` (`base_rate = 0.6186`), `E2_rgb_handcrafted_supp` Logistic Regression reaches `PR-AUC = 0.8177` (`ROC-AUC = 0.7523`; unsuppressed `0.8219`, `ROC-AUC = 0.7505`), and at `H7` (`base_rate = 0.7821`) it reaches `PR-AUC = 0.9047` (`ROC-AUC = 0.7320`).
- **Deep & Multimodal:** `E2_rgb_resnet_seq4_unsupp` reaches `PR-AUC = 0.6464` (`H3`), `0.8420` (`H5`), and `0.9095` (`H7`), while `E2_rgb_resnet_seq4` reaches `PR-AUC = 0.9191` (`ROC-AUC = 0.7587`, `Brier = 0.1952`, `ECE = 0.2088`) at `H7`. Crucially, `ROC-AUC` remains stable across horizons (`~0.73–0.76`), whereas `PR-AUC` increases primarily because cumulative positive prevalence rises from `0.3739` (`H3`) to `0.6186` (`H5`) and `0.7821` (`H7`), raising the no-skill `PR-AUC` baseline (`+0.1370` lift above baseline at `H7` vs. `+0.2446` at `H3`). `E4_multimodal_concat` achieves `PR-AUC = 0.5999` (`H3`), `0.8176` (`H5`), and `0.9089` (`H7`).
- **Strict `Cohort_B` (`H3`, `n = 663` OOF, `base_rate = 0.2112`):** `E4_multimodal_concat` achieves `PR-AUC = 0.4078` (`ROC-AUC = 0.7363`), `E1_weather_logreg` `0.4074` (`0.7559`), and `E6_quantum_attn_4q` `0.3505` (`0.6852`). In the `Cohort_B` `S0` modality-drop sensitivity test (`n = 68`, `15` positives, `base_rate = 0.2206`), zeroing RGB at inference lowers `E4_concat` `PR-AUC` from `0.5406` to `0.4162` (`ROC-AUC`: `0.7736` vs. `0.7824`) and `E6_quantum_attn_4q` from `0.6651` to `0.4603` (`ROC-AUC`: `0.8327` vs. `0.7925`).

| Horizon (Prev.) | Experiment | PR-AUC | ROC-AUC | F1 | ECE | Brier |
|---|---|---:|---:|---:|---:|---:|
| H3 (0.3739) | `E2_rgb_handcrafted_supp` (LogReg) | 0.6402 | 0.7914 | 0.6508 | 0.1136 | 0.1961 |
| H3 (0.3739) | `E2_rgb_resnet_seq4_unsupp` | 0.6464 | 0.7559 | 0.6532 | 0.1222 | 0.2035 |
| H3 (0.3739) | `E4_multimodal_concat` | 0.5999 | 0.7421 | 0.6457 | 0.1503 | 0.2218 |
| H3 (0.3739) | `E5_matched_cattn_4d` (3-seed) | 0.5877 | 0.7270 | 0.6107 | 0.1557 | 0.2222 |
| H3 (0.3739) | `E6_quantum_attn_4q` (3-seed) | 0.6033 | 0.7340 | 0.6102 | 0.1950 | 0.2436 |
| H5 (0.6186) | `E5_matched_cattn_6d` (s42) | 0.8159 | 0.7577 | 0.7713 | 0.1304 | 0.2091 |
| H5 (0.6186) | `E6_quantum_attn_6q` (s42) | 0.8471 | 0.7762 | 0.7912 | 0.1074 | 0.1966 |
| H7 (0.7821) | `E2_rgb_resnet_seq4` (s42) | 0.9191 | 0.7587 | 0.8459 | 0.2088 | 0.1952 |
| H7 (0.7821) | `E4_multimodal_concat` (s42) | 0.9089 | 0.7447 | 0.7931 | 0.1819 | 0.1997 |

![Figure 2: Primary S0 model benchmarks and prevalence baselines across H3, H5, and H7](FIGURES/fig02_model_benchmark_horizons.png)

### 5.2 Quantum-Classical Comparison and Computational Cost
Across all `12` paired plot-cluster comparisons (`table03_qml_paired_comparisons.csv`), the evaluated quantum-classical models (`E6`) did not demonstrate a statistically significant predictive performance advantage over their classical comparators (`E5`) under the tested experimental conditions, while incurring greater computational cost. At `H3`, `E6_qattn_4q_L2_ring_reup` vs. `E5_cattn_4d` yields `delta PR-AUC = -0.0029` (`95% CI [-0.0480, +0.0541]`, raw `p = 0.857`, Holm-Bonferroni `p = 1.000`, BH-FDR `p = 0.950`), and `6q` vs. `6d` yields `delta PR-AUC = -0.0104` (`95% CI [-0.0583, +0.0433]`, raw `p = 0.920`, Holm-Bonferroni `p = 1.000`). Across all `12` comparisons, raw `p`-values range from `0.100` to `0.950`, all Holm-Bonferroni adjusted `p`-values equal `1.000` for PR-AUC (`>= 0.840` for ROC-AUC), and wide confidence intervals preclude claiming formal statistical equivalence. On CPU `default.qubit`, `E6_4q` requires `36.9 s` mean training time (`0.79 ms/sample` mean inference at `H3`) versus `21.9 s` (`0.47 ms/sample`) for `E5_4d`, and `E6_6q` requires `139.4 s` versus `52.2 s` for `E5_6d` at `H5`.

| Horizon | Comparison (`Model A` vs. `Model B`) | Delta PR-AUC [95% CI] | Raw p | Holm p | BH-FDR p |
|---|---|---|---:|---:|---:|
| H3 | `E6_qattn_4q_L2_ring_reup` vs. `E5_cattn_4d` | -0.0029 [-0.0480, +0.0541] | 0.857 | 1.000 | 0.950 |
| H3 | `E6_qattn_6q_L2_ring_reup` vs. `E5_cattn_6d` | -0.0104 [-0.0583, +0.0433] | 0.920 | 1.000 | 0.950 |
| H5 | `E6_qattn_4q_L2_ring_reup` vs. `E5_cattn_4d` | -0.0051 [-0.0423, +0.0334] | 0.760 | 1.000 | 0.950 |
| H5 | `E6_qattn_6q_L2_ring_reup` vs. `E5_cattn_6d` | +0.0368 [-0.0045, +0.0791] | 0.137 | 1.000 | 0.573 |

![Figure 3: H3 paired quantum vs. classical comparison and CPU simulation runtime overhead](FIGURES/fig03_quantum_vs_classical_comparison.png)

### 5.3 Cross-Year (`2023 -> 2024`) and External Zenodo Generalization
Under `2023 -> 2024` distribution shift (`H3`, `n = 685`), `E1_weather_gru_14d` achieves `PR-AUC = 0.7180` (`ROC-AUC = 0.8130`) but `F1 = 0.0000` at the fixed `2023` threshold (`ECE = 0.2420`), whereas `E4_multimodal_concat` maintains `F1 = 0.7301` (`PR-AUC = 0.6510`, `ECE = 0.1272`) and `E6_quantum_attn_4q` achieves `PR-AUC = 0.6874` (`ECE = 0.1091`). On external Zenodo wheat stripe rust imagery (`5`-fold CV, `n = 240`, `base_rate = 0.7583`), `logreg` (`PR-AUC = 0.9875`, `ROC-AUC = 0.9588`) outperforms both single-seed/pooled `E6_QuantumAttn_4q` (`0.9591` pooled across 3 seeds; 3-seed probability ensemble `0.9826`) and `E5_ClassicalAttn_4d` (`0.9724` ensemble).

![Figure 4: Cross-year 2023->2024 generalization and Cohort B modality-drop ablation](FIGURES/fig04_cross_year_and_modality_drop.png)

---

## 6. Discussion
Our results support three disciplined scientific conclusions. First, longitudinal RGB leaf imagery and causal 14-day weather dynamics carry genuine pre-threshold predictive signal (`ROC-AUC ~0.73–0.79` at `H3`), including above-baseline discrimination on strict zero-lesion origins (`Cohort_B`, `base_rate = 0.2112`). Second, strong regularized classical baselines (`Logistic Regression` on handcrafted RGB/weather features) remain highly competitive with deep multimodal networks on `1,628` samples, underscoring that dataset scale—not architectural complexity—currently limits deep fusion gains. Third, under fair parameter-matched controls, simulated VQC attention (`E6`) did not demonstrate a statistically significant predictive advantage over classical attention (`E5`) while increasing CPU training runtime by `1.7–2.7×`.

---

## 7. Limitations
1. **No Molecular Infection Timestamps:** Labels reflect visible lesion-threshold emergence (`class 85`), not qPCR-confirmed biological infection (`t_inf`).
2. **Absence of Plot-Level IoT Telemetry:** Weather is site-level (MeteoSwiss KLO / ETH), not plot-level soil/canopy microclimate; Track B IoT datasets are incompatible and kept isolated.
3. **Interpretability Limitations:** Across `71` audited samples (`p5_int01_gradcam_cohort_stats.csv`), Grad-CAM background/padding activation (`0.2448`) exceeds leaf activation (`0.2001`, `hot20_in_leaf_frac = 0.3034`), and multimodal attention entropy (`1.382–1.385` vs. $\ln 4 = 1.3863$) is near-uniform; neither provides causal biological attribution or confirms biological localization.
4. **Modality-Drop & Simulator Scope:** Zeroing a modality at test time induces out-of-distribution masking rather than causal proof; all quantum circuits ran on classical `default.qubit`; cross-year shifts require target-year threshold recalibration.

![Figure 5: Grad-CAM leaf vs. background attribution and near-uniform multimodal attention](FIGURES/fig05_interpretability_audit.png)

---

## 8. Conclusion
PhytoQ establishes a rigorous, leakage-free, software-only multimodal forecasting benchmark for pre-lesion-threshold wheat foliar disease emergence. Longitudinal RGB and causal meteorological signals provide consistent pre-threshold discrimination (`ROC-AUC ~0.73–0.79`), regularized classical baselines remain highly competitive on `1,628` origins, and parameter-matched hybrid quantum-classical attention yields no statistically significant predictive advantage over classical comparators while incurring `1.7–2.7×` higher CPU simulation cost.

---

## Data and Code Availability
All code, configurations, manifests, and publication scripts are archived in the PhytoQ repository (`src/`, `configs/`, `runs/final_phase16/`, `paper/`). Primary Track A imagery originates from ETH Zürich *SympAtique* (`DOI: 10.3929/ethz-b-000739194`, CC BY 4.0).

## Ethics and Declarations
- **Conflicts of Interest:** `[To Be Declared by Authors]`
- **Funding:** `[To Be Declared by Authors]`
- **Simulation Disclosure:** Quantum layers were executed exclusively on PennyLane's classical `default.qubit` simulator.

## References
1. Anderegg, J., & McDonald, B. A. (2026). High-Resolution Leaf Image Sequences with Geometric Alignment for Dynamic Phenotyping of Foliar Diseases. *Scientific Data*. `DOI: 10.1038/s41597-026-06567-y`
2. Bergholm, V., et al. (2018). PennyLane: Automatic differentiation of hybrid quantum-classical computations. `arXiv:1811.04968`
3. Breiman, L. (2001). Random Forests. *Machine Learning*, 45(1), 5–32. `DOI: 10.1023/A:1010933404324`
4. Cho, K., et al. (2014). Learning Phrase Representations using RNN Encoder–Decoder for Statistical Machine Translation. *EMNLP*, pp. 1724–1734. `DOI: 10.3115/v1/D14-1179`
5. He, K., et al. (2016). Deep Residual Learning for Image Recognition. *CVPR*, pp. 770–778. `DOI: 10.1109/CVPR.2016.90`
6. Ke, G., et al. (2017). LightGBM: A Highly Efficient Gradient Boosting Decision Tree. *NeurIPS 30*.
7. Mohanty, S. P., et al. (2016). Using Deep Learning for Image-Based Plant Disease Detection. *Frontiers in Plant Science*, 7, 1419. `DOI: 10.3389/fpls.2016.01419`
8. Pérez-Salinas, A., et al. (2020). Data re-uploading for a universal quantum classifier. *Quantum*, 4, 226. `DOI: 10.22331/q-2020-02-06-226`
9. Roth, L., et al. (2025). The FIP 1.0 Data Set: Highly resolved annotated image time series of 4,000 wheat plots grown in 6 years. *GigaScience*. `DOI: 10.1093/gigascience/giaf051`
10. Selvaraju, R. R., et al. (2017). Grad-CAM: Visual Explanations from Deep Networks via Gradient-Based Localization. *ICCV*, pp. 618–626. `DOI: 10.1109/ICCV.2017.74`
11. Singh, D., et al. (2020). PlantDoc: A Dataset for Visual Plant Disease Detection. *ACM IKDD CoDS-COMAD*. `DOI: 10.1145/3371158.3371196`
12. Vaswani, A., et al. (2017). Attention Is All You Need. *NeurIPS 30*, pp. 5998–6008.
