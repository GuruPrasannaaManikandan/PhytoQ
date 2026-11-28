# PHYTOQ — PHASE 5 FINAL RESEARCH AUDIT & SYNTHESIS REPORT

**Audit Completion Date:** 2026-11-28  
**Repository & Branch:** `C:\Users\CH.SC.U4CSE24138\PhytoQ` (`main`, base commit `e45cc70`, no commits or pushes performed in Phase 5)  
**Immutable Upstream Dataset (`samples.csv`) SHA-256 Prefix:** `69bead687bd54fad` (`1,455,863` bytes — verified unchanged)  
**Automated Verification Suite:** `25 / 25` tests passing (`.venv\Scripts\python.exe -m pytest tests -v`, `45.77s`, `0` failures, `0` skipped)  
**Final Phase 5 Classification:** **`PHYTOQ MANUSCRIPT READY WITH DOCUMENTED LIMITATIONS`**

---

## 1. Scientific Synthesis: Answers to the 12 Core Phase 5 Research Questions

1. **What exact biological / operational phenomenon does PhytoQ forecast?**  
   On the ETH Zürich *SympAtique* Track A benchmark (`N = 1,628` pre-threshold origins across `260` flag leaves and `72` plots), source inspection of `SymptomTracker.py` (`get_lesion_mask`) and `MaskAligner.py` establishes that `n_lesion > 0` indicates **confirmed macro-lesion area emergence** passing a `500`-pixel connected-component gate, morphological `dilate(2)->erode(2)->erode(1)->dilate(1)`, a `1,000`-pixel second size gate, and central leaf-ROI polygon cropping. Because molecular inoculation times (`t_inf`) are absent and discrete monitoring intervals span median `22.81 h` (`p10 = 7.02 h`, `p90 = 43.55 h`), with a final-zero-to-first-lesion gap of median `24.34 h` (`p90 = 45.47 h`, min `60 s`), PhytoQ forecasts **pre-lesion-threshold STB emergence (`3–7` days before crossing the `1,000`-pixel central-ROI threshold)** rather than purely biological pre-infection latency. On the external longitudinal wheat benchmark (`P5-EXT-01`, Zenodo `22769969`), PhytoQ forecasts **canopy-scale stripe rust high-disease threshold crossing (`DAI >= 33`)** strictly from pre-threshold optical/thermal trajectories at `DAI in {20, 26, 27}`.

2. **How much forecasting performance remains when sub-threshold `mask == 85` pixels and fungal co-infections are strictly excluded?**  
   Across all `1,628` origins, `958` (`58.8%`) already carry sub-threshold or ROI-margin-excluded `mask == 85` necrosis (`Cohort D`: `728` in `D1 <500 px`, `197` in `D2 500–999 px` at `72.02% H3+`, `33` in `D3 >=1,000 px` margin-excluded at `75.76% H3+`). Yet removing every `85`-pixel frame (`Cohort B`, `N = 670`, `H3+ = 21.12%`) and retraining all models de novo via `5`-fold plot-grouped CV confirms **real pre-emergence forecasting signal** above both `dummy_rate` (`0.2088 H3`, `0.4808 H5`, `0.6599 H7`) and plot/cultivar/treatment metadata `E3` (`0.2870 H3`, `0.5771 H5`, `0.7451 H7`): `E1_weather_logreg` reaches **`0.4074 PR-AUC (ROC 0.756)` on `H3`**, `LGBM` / `E1_GRU` reach **`0.6800 (0.729)` on `H5`**, and `E1_weather_gru` reaches **`0.8438 (0.770)` on `H7`** (`E4` `0.8098 H7`). In the strictest fungal- and damage-free cohort (`Cohort C1 == C2`, `N = 326`, `n85 == 0 & rust == 0 & pycn == 0`, `H3+ = 8.67%`), `5`-fold CV still yields above-chance signal (`H3 E2_seq4 PR 0.2184, ROC 0.748` vs `0.0742` dummy; `H5 E4 0.4231 / E6 0.4209` vs `0.3165`; `H7 E6 0.6788 / E1 0.6138` vs `0.5078`).

3. **Do longitudinal RGB sequences carry genuine pre-lesion signal beyond single frames and confounding metadata once `mask == 85` is absent?**  
   **Yes, within season and across strictly zero-`85` cohorts, though not across severe cross-year acquisition drift without weather anchoring.** In `5`-fold CV inside `Cohort B` (`N=670`), `4`-frame longitudinal `E2_rgb_resnet_seq4` consistently outperforms single-frame `E2_rgb_resnet_t0` across every horizon (`0.3580` vs `0.3245 H3`; `0.6531` vs `0.6418 H5`; `0.7839` vs `0.7733 H7`), and leads on `Cohort C H3` (`0.2184` vs `0.1372`) and `P5-STR-03` (`0.5010` vs `0.4456 H3`; `0.7872` vs `0.7502 H5`). Raising aspect-preserving resolution from `96x384` to **`128x512 HD`** (`P5-GEN-03`) lifts `ResNet18 Seq4 H3` by `+0.066` on `Cohort A` (`0.6537` vs `0.5876`) and `+0.068` on `Cohort B` (`0.6090` vs `0.5412`), whereas squashing to `224x224` degrades `Cohort B` (`0.5369`). Conversely, on `2024 Cohort C1` (`year_generalization`, `N = 80`), saved `2023` RGB models fail (`PR 0.120–0.188`), demonstrating that raw RGB embeddings overfit season-specific leaf framing and rust density unless paired with weather sequences.

4. **What fails across years (`2023 -> 2024`) and which modality rescues out-of-year generalization?**  
   Kolmogorov-Smirnov (`KS`) diagnostics (`P5-GEN-01`) expose massive `2023 -> 2024` shifts: `7.4x` higher `7`-day rainfall (`w_7d_precip_sum`: `6.72 -> 49.49 mm`, `KS = 0.9861`), severe framing shrinkage (`leaf_foreground_pct`: `90.88% -> 66.85%`, `KS = 0.9400`), darker overcast skies (`w_7d_solar_mean`: `268.5 -> 178.4 W/m2`, `KS = 0.7611`), and `7.5x` heavier background rust (`4.90 -> 36.86`, `KS = 0.4958`), while sub-threshold `n85` remains statistically unchanged (`KS = 0.0478, p = 0.311`). Under this drift, **`E1_weather_gru_14d` achieves the highest `PR-AUC` and `ROC-AUC` across all horizons on `2024`** (`0.7180 / 0.813 H3`, `0.9024 / 0.865 H5`, `0.9480 / 0.928 H7`) and preserves strong skill on clean `2024 Cohort C1` (`0.6667 H5 / 0.7000 H7`, `ROC 0.973–0.980`).

5. **Can validation Platt scaling repair high raw `ECE`, and does it generalize across seasons?**  
   Within-season (`primary_plot_grouped`), fitting logistic Platt calibration on validation logits repairs raw `pos_weight` miscalibration across all `6` comparisons (`H3 E6 ECE 0.2252 -> 0.0828`, `-63%`; `H5 E5 0.1181 -> 0.0395`, `-67%`; `H5 E6 0.2662 -> 0.0940`, `-65%`; `H7 E6 0.1357 -> 0.0769`, `-43%`). Across seasons (`2023 -> 2024`), `2023`-fitted Platt scaling fails to generalize cleanly (`H3 E6 ECE 0.146 -> 0.214`, `H5 E6 0.093 -> 0.139`), proving target-season recalibration is required after inter-annual weather/framing shifts.

6. **How sensitive is meteorology modeling to lookback window (`3d`, `7d`, `14d`) and telemetry noise (`sigma <= 1.0`)?**  
   Two-seed `WeatherGRU` ablations (`P5-GEN-02`) show `14`-day (`336h`) history stabilizes `H3` (`0.4977` vs `0.3990` at `168h`) and achieves the strongest `H5` discrimination (`0.6980` vs `0.6666` `72h` and `0.6542` `168h`, lowest `ECE 0.1550`). Corrupting all `9` standardized continuous weather features with zero-mean Gaussian noise up to `sigma = 1.0` SD causes **zero degradation** on within-season `Primary S0` (`H3 E1 0.4949 -> 0.5154`, `E5 0.5660 -> 0.5766`), confirming resilience to real-world station sensor noise.

7. **Does `VariationalQuantumTransform` (`E6`) outperform parameter-matched (`E5`) or wider classical attention (`16d`, `32d`) on Track A wheat?**  
   **No.** Across all `12` multi-seed (`42, 1337, 2026`) paired plot-cluster bootstrap tests (`P5-QML-01/02`), `E6` shows zero statistically significant `PR-AUC` (`p = 0.100–0.950`) or `ROC-AUC` (`p = 0.070–0.853`) advantage over classical baselines. On `H3`, classical `E5_cattn_6d` (`0.6378 ± 0.021`, `4.2s`) outperforms `6q` (`0.6158 ± 0.015`, `65.0s`), while wider `16d` (`0.6115 A / 0.5616 B`, `4.5s`) and `32d` (`0.5989 A / 0.8102 H5`, `5.4s`) tie `E6` at `6–15x` lower training wall-clock time and zero QNode evaluations (`86k–150k` QNode evals in `E6`). Inside the VQC family on `H5`, removing `CNOT` entanglers (`E6_noent`, `0.7626`) or data re-uploading (`noreup`, `0.7926`) measurably lowers point performance (`delta PR = +0.0605, p = 0.100` and `delta ROC = +0.0372, p = 0.070` vs ring+reupload), showing circuit topology adds real non-linear mixing that nevertheless fails to surpass classical attention on Track A wheat.

8. **Does PhytoQ generalize to an independent external longitudinal crop disease dataset?**  
   **Yes, confirmed on `P5-EXT-01` (`Zenodo 10.5281/zenodo.22769969`).** Across `240` spatially grouped wheat plots (`718` UAV optical/thermal observations strictly at `DAI 20, 26, 27` -> predicting `DAI >= 33` high stripe rust threshold crossing, `75.8%` positive), zero-leakage `5`-fold spatial GroupKFold yields `PR-AUC = 0.9875 / ROC-AUC = 0.9588` (`LogReg`, exceeding the `0.9009` upstream reference), `0.9826 / 0.9443` (`LightGBM`), `0.9826 / 0.9442` (`E6_4q 3-seed ens.`), and `0.9724 / 0.9163` (`E5_4d 3-seed ens.`). While `E6_mean3s` edges `E5_mean3s` (`+0.0279 ROC, p = 0.010`), individual-seed diagnostics expose `seed 2026` instability in `E6` (`ROC = 0.7888` vs `E5 0.8929`), and linear `LogReg` wins outright. Across remaining local archives, `AgriDataValue` (`TB-1`) and `Lecce` (`TB-2`) validate isolated weather/IoT pipelines (where `LogReg`/`Ridge` still beat deep models overall despite `E6 > E5` on `AgriDataValue 1d`), whereas `Pomegranate` (`Week 1` surface defects, missing local JPGs) and `PlantDoc` (`static, 1 misfiled wheat leaf`) fail suitability criteria.

9. **What physical/environmental signals drive model predictions, and are there spurious shortcuts?**  
   Quantitative `LightLeafCNN` Grad-CAM across `71` held-out test images (`P5-INT-01`) reveals **two dual truths**: CAM activation rises monotonically on true `mask == 85` tissue over healthy `42` tissue (`0.2073` vs `0.1511` in `D2`; `0.3020` vs `0.2153` in `D3`) and tracks predicted logit probability (`r = +0.675` vs raw `n85 r = -0.029`), **yet mean background activation (`0.2169–0.2708`) slightly exceeds mean leaf activation (`0.1512–0.2274`, `hot20_in_leaf = 28.2%–38.9%`)**, showing sensitivity to leaf silhouette edges and black-canvas boundaries. In contrast, `WeatherGRU` saliency peaks coherently at `-168..-72 h` (`3–7` days prior to `t0`), matching fungal spore infection latency, with **`DewPoint (KLO)`** (`+0.0912 H3`) and **`Wind (KLO)`** (`+0.0437 H5`) as top permutation drivers and **`0.0000`** reliance on imputation flags. Inside `d_bot = 4` fusion (`E5/E6`), Shannon attention entropy sits at `1.382–1.385` (`~99.8%` of `ln(4) = 1.3863`), behaving as near-uniform token mixing; zeroing `RGB` causes steep `Cohort A/B` losses while cold-start `obs_0` first-visit leaves (`N=41 primary H3`, `N=127 year_gen H5`) rely heavily on `E1 Weather` (`PR 0.7255 / 0.7046` vs `0.2455 / 0.2922` `RGB Seq4`).

10. **What drives false positives, false negatives, and cultivar/treatment failures?**  
    Top `H3` false positives (`p >= 0.80`) carry substantial existing damage (`n85 = 70..1,726`, `n_rust = 4..64`) and actually cross `1,000` px just past the `72h` window (`dt = 3.03–7.05` days — horizon-boundary timing misses rather than clean-leaf errors). Top false negatives (`p <= 0.25`) arise on rapid `DIAVEL`/`KOBRA PLUS` transitions from `n85 = 0` (`dt = 2.83 d` in `ESWW0070141`). Cultivar performance varies markedly (`ARINA`, `DIAVEL`, `RAISON`, `FORNO` `0.81–0.99 H5` vs `POTENZIAL` `0.52–0.63 H3` and `BRANDO` `0.34–0.60 H3`).

11. **Which scientific claims must be revised compared to Phase 4, and what negative results are established?**  
    - **Revise "pre-symptomatic / lesion-free forecasting" -> "pre-lesion-threshold (`1,000`-px STB) emergence forecasting with strict lesion-free (`Cohort B`) and fungal-free (`Cohort C`) controls."**  
    - **Reject Track A universal quantum utility:** `E6` offers zero significant benefit across `12` controlled ablations (`p >= 0.10`) at `6–15x` simulation cost; even where `E6` beats `E5` (`Zenodo` ensemble, `AgriDataValue 1d`), regularized `LogReg` wins overall.  
    - **Expose `2024` RGB clean-leaf collapse & background CAM leak:** Pure RGB predictors fail cross-year clean leaves (`PR 0.12–0.19`) without weather inputs, and static `2023` Platt scaling breaks under seasonal shift.

12. **What concrete engineering and experimental blueprint follows for deployment or future work?**  
    Operational pre-emergence warning systems should combine `336h` (`14d`) meteorological trajectories (`DewPoint`, `Wind`, `T/RH`) for cold-start/cross-year resilience with `128x512` aspect-preserving `>=4`-frame longitudinal leaf sequences (`Seq4`), recalibrate probability thresholds per growing season, enforce strict ROI/leaf-interior masking in CNN attribution, and benchmark any future QML module directly against regularized `LogReg`/`LightGBM` and unconstrained `d >= 16` classical bottlenecks on genuinely entangled/non-classical feature spaces.

---

## 2. Complete Phase 5 Verified Artifact & Checksum Inventory

| Artifact Category | File Path (Relative to Repo Root) | Size (Bytes) | SHA-256 Prefix (`16` hex) |
|---|---|---:|---|
| **Immutable Data Anchor** | `data/processed/metadata/samples.csv` | `1,455,863` | `69bead687bd54fad` |
| **Manuscript Draft (MD)** | `docs/phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.md` | `31,514` | `a1f03126d62e4d30` |
| **Manuscript PDF** | `docs/phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.pdf` | `11,157,809` | `6c7435649f71c410` |
| **Phase 5 Registry** | `docs/phase5/PHASE5_EXPERIMENT_REGISTRY.md` | `3,990` | `431484ccba4da053` |
| **Initial Audit** | `docs/phase5/PHASE5_INITIAL_AUDIT.md` | `6,768` | `f30f3f73d40529c5` |
| **Temporal & Biological** | `docs/phase5/PHASE5_TEMPORAL_AND_BIOLOGICAL_VALIDITY.md` | `8,682` | `735434867bbf9101` |
| **Strict Cohorts Report** | `docs/phase5/PHASE5_STRICT_LESION_FREE_EVALUATION.md` | `9,641` | `7ec77bc38736210a` |
| **Generalization & Shift** | `docs/phase5/PHASE5_GENERALIZATION_AND_ROBUSTNESS.md` | `10,424` | `b18cf68e66022218` |
| **Quantum Critical Audit** | `docs/phase5/PHASE5_QUANTUM_CLASSICAL_CRITICAL_ANALYSIS.md` | `9,764` | `dd2a0abbbe698c66` |
| **External Datasets Audit** | `docs/phase5/PHASE5_EXTERNAL_DATASET_VALIDATION.md` | `11,475` | `fe270425d9146222` |
| **Interpretability Report** | `docs/phase5/PHASE5_INTERPRETABILITY_AND_ERROR_ANALYSIS.md` | `10,584` | `471e83088c0fab9e` |
| **Reproducibility Guide** | `docs/phase5/PHASE5_REPRODUCIBILITY_PACKAGE.md` | `7,165` | `c01a3c744e236f50` |
| **Publication Figures (`12`)** | `docs/phase5/figures/p5_fig01..p5_fig12_*.png` | `88 KB – 5.9 MB` | All `12` verified (`ba5603..` to `d19e36..`) |
| **Phase 5 Result CSVs/JSON** | `data/processed/phase5/results/p5_*` (`15` files + `2` HD/224 ResNet caches) | `804 B – 3.33 MB` | All `17` verified (`881473..` to `d9913c..`) |
| **Figure Source Data CSVs** | `data/processed/phase5/figure_source_data/fig01..fig12_*.csv` (`19` files) | `483 B – 93.0 KB` | All `19` verified (`acb228..` to `bb7447..`) |

---

## 3. Final Phase 5 Verdict

- Every Phase 5 requirement (Parts 1–11) has been executed end-to-end on real workspace datasets, visually verified across all `12` publication figures, cross-checked across `15` experimental result files and `19` figure source tables, and validated via **`25 / 25` passing automated tests (`45.77s`, `0` skips)**.
- Upstream protected assets (`data/raw/`, `data/processed/metadata/samples.csv`, `data/processed/splits/*.csv`, `docs/PHYTOQ_Phase_3_*`, and `docs/phase4/` + `data/processed/phase4/`) remain untouched, and no Git commit or push has been executed.

**PHYTOQ MANUSCRIPT READY WITH DOCUMENTED LIMITATIONS**
