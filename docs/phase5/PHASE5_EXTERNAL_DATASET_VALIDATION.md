# PHYTOQ — PHASE 5 EXTERNAL DATASET VALIDATION & SUITABILITY AUDIT (PART 6)

> **Scope:** Rigorous audit of all external longitudinal, static image, and agricultural IoT datasets stored locally under [`data/raw/`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/raw/), combined with **zero-leakage 5-fold spatial cross-validation (`P5-EXT-01`)** on an independent longitudinal wheat stripe rust dataset (**Zenodo `10.5281/zenodo.22769969`**) and verified **Track B IoT** benchmarking (**AgriDataValue** vineyard mildew & **Lecce** tomato soil moisture).

---

## 1. Comprehensive 5-Tier Suitability Audit Across Local Candidate Datasets

Each external asset in `data/raw/` was independently inspected at schema, label, timestamp, and file level against Phase 5 inclusion standards:

| Dataset (Local Directory) | Modality & Crop / Domain | Scale (`N`) | Biological / Task Framing | Local Verification Status | Phase 5 Suitability Classification |
|---|---|---:|---|---|---|
| **ETH Zürich SympAtique** (`eth_739194`) | Tracked wheat leaves (RGB + mask) + hourly weather (`ETH+KLO`) | `1,628` origins (`260` leaves, `72` plots) | Pre-lesion-threshold STB emergence (`H3/H5/H7`) | Full image, mask & hourly weather verified (`0` missing splits) | **Track A Primary Benchmark** (`Pre-lesion-threshold`) |
| **UAV Wheat Stripe Rust** (`zenodo_22769969` `Plant_Phenomics_Data_and_Models.zip`) | Longitudinal multi-date UAV canopy multispectral/thermal bands (`9` indices) | `240` spatial tiles (`718` DAI `20/26/27` obs; `5` spatial folds) | Longitudinal early-date (`DAI 20–27`) prediction of later **`DAI >= 33`** high-disease threshold | Full ZIP verified; reproduced & extended in **`P5-EXT-01`** | **`SUITABLE FOR LONGITUDINAL FORECASTING VALIDATION`** (`Real External Longitudinal Crop`) |
| **AgriDataValue Vineyard** (`agridatavalue_14989522`) | Daily agrometeorological telemetry (`temp`, `RH`, `wind`, `rain`) + disease labels | `2020–2024` daily series (`464 / 462 / 458` test days) | Strictly chronological `1d / 3d / 7d` `down_mildew` & `powdery_mildew` forecasting | Audited & benchmarked across 3 seeds in Phase 4 (`TB-1`) | **`SUITABLE FOR IOT/WEATHER VALIDATION ONLY`** |
| **Lecce Tomato IoT** (`mendeley_c837v6p8ph_lecce`) | `5` field sectors multi-depth soil moisture, EC, soil/air `T/RH`, irrigation | `44,898` hourly sector-rows (`31,879 / 6,412 / 6,607`) | `24h`-ahead soil moisture (`SM1`) forecasting across Sectors `1, 2, 4, 5` | Audited & benchmarked in Phase 4 (`TB-2`) | **`SUITABLE FOR IOT/WEATHER VALIDATION ONLY`** |
| **Pomegranate Multi-Week** (`mendeley_8mcz3w2wxd_pomegranate`) | `14` weekly `.xlsx` weather logs (`2024-10-13`–`2025-01-12`) + `diseased.docx` / `healthy.docx` | `1,681` diseased + `1,192` healthy refs listed in `.docx` | Fruit defects present **even at Week 1**: `scratch` (`14` wks), `sunburn` (`14`), `thrips` (`14`), `crack` (`5`); raw JPGs absent locally; later `.xlsx` `date` cells corrupted as Excel `timedelta` | Directly inspected all `14` `.xlsx` & both `.docx` files | **`NOT SUITABLE`** *(No raw JPG images locally + abiotic/pest appearance labels from Week 1, not pre-symptomatic infection)* |
| **PlantDoc** (`rgb/PlantDoc-Dataset.zip`) | Crowdsourced single-frame leaf photos across `17` crop/disease folders | `2,639` zip entries (`0` time metadata, `0` wheat folder) | Static post-symptomatic species/disease classification; only `1` misfiled wheat leaf found inside `Corn rust leaf` | Directly inspected zip namelist & Phase 3 audit | **`UNSUITABLE WITHOUT LONGITUDINAL / TEMPORAL METADATA`** |
| **Parma Tomato LoRaWAN** (`mendeley_35wh56287y_tomato_lorawan`) | `10`-min `CO2/T/RH/P`, `20cm` soil `EC/T/SM`, water meter, daily `GDD` | `4` CSVs (`stuard_*.csv`, `indicators.csv`) | Environmental + irrigation monitoring; **zero disease or stress outcome labels** | Inspected `README.TXT` & CSV headers | **`SUITABLE FOR IOT/WEATHER VALIDATION ONLY`** *(No disease target)* |
| **Greenhouse Environmental** (`mendeley_2tvpsht4s4_greenhouse`) | `;`-delimited soil %, soil raw, soil/air `T`, `RH` + binary `Label` | `95,669` rows (`53,001` `0.0`, `208` `1.0`, ~`44%` unlabeled) | Heavy unlabeled/imbalanced telemetry (`0.2%` positive); **zero longitudinal plant disease onset** | Inspected CSV schema & label counts | **`SUITABLE FOR IOT/WEATHER VALIDATION ONLY`** *(Unlabeled gaps / non-foliar target)* |
| **SKILIKET IoT** (`zenodo_17398551`) | `AQI`, `CO2_e`, `RH`, `Soil Moisture`, `TVOC`, `Ambient Temp` | `8,897` data rows (`SKILIKET IoT Dataset`) | General environmental telemetry; **zero disease labels** | Inspected `.xlsx` sheet columns | **`NOT SUITABLE`** *(No disease/stress labels)* |
| **HRZSI Oil Palm Soil** (`zenodo_20092399`) | Daily multidepth soil moisture & hydrothermal stress regime (`Spodosol`) | `Feb–Sep 2023` daily monitoring (`README_Metadata`) | Soil moisture regime stability in tropical oil palm; **zero foliar disease labels** | Inspected workbook sheets & metadata | **`SUITABLE FOR IOT/WEATHER VALIDATION ONLY`** *(Hydrothermal physics only)* |

---

## 2. Primary External Longitudinal Validation (`P5-EXT-01` — Zenodo `22769969`)

### 2.1 Experimental Design & Anti-Leakage Discipline
- **Dataset:** [`data/raw/longitudinal/zenodo_22769969/Plant_Phenomics_Data_and_Models.zip`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/raw/longitudinal/zenodo_22769969/Plant_Phenomics_Data_and_Models.zip), implemented in [`src/phase5/run_external_zenodo_wheat.py`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/phase5/run_external_zenodo_wheat.py).
- **Cohort & Temporal Boundary:** `N = 240` spatial wheat micro-plot tiles with `718` early-season UAV canopy observations restricted strictly to **`DAI in {20, 26, 27}`** (up to `3` longitudinal visits per tile), predicting future high-disease threshold crossing at **`DAI >= 33`** (`182` positive / `58` negative; base prevalence = **`0.7583`**).
- **Zero-Leakage Protocol:** Uses the upstream `5` spatial `GroupKFold` tile splits (`48` tiles/fold). Inside each outer test fold `f`, fold `(f+1) mod 5` acts strictly as the nested validation fold for hyperparameter tuning / early stopping / threshold selection, while `TrainOnlyScaler` is fitted **only** on the remaining `3` training folds (`144` tiles).
- **Inputs:** Causal `3`-step trajectory `(T=3, F=10)` over `TIR_mean`, `Blue444_mean`, `NDVI`, `NDRE`, `GNDVI`, `SAVI`, `PSRI`, `NPCI`, `ExG`, plus normalized `DAI`; classical tabular baselines use strictly causal `mean`, `last`, and `delta` (`t_last - t_first`) summaries (`28` features).
- **Output Artifacts:** [`p5_ext01_zenodo_wheat_oof.csv`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/processed/phase5/results/p5_ext01_zenodo_wheat_oof.csv) & [`p5_ext01_zenodo_wheat_folds.csv`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/processed/phase5/results/p5_ext01_zenodo_wheat_folds.csv).

### 2.2 Results (`5`-Fold Pooled Out-of-Fold vs. Published Reference Benchmarks)

| Model | Params (`seq`) | Seed Scope | PR-AUC | ROC-AUC | Brier | ECE | Bal Acc | F1 |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| `dummy_rate` | — | OOF pooled | `0.7355` | `0.4500` | `0.1848` | `0.0000` | `0.5000` | `0.8626` |
| **Upstream Zenodo Ref (`LogReg`, `tbdi`)** | `—` | `5`-fold mean ROC | `—` | `0.9009±0.008` | `—` | `—` | `—` | `—` |
| **Causal `LogReg` (`mean+last+delta`, `28d`)** | `—` | `5`-fold OOF | **`0.9875`** | **`0.9588`** | **`0.0825`** | `0.0747` | **`0.8965`** | **`0.9222`** |
| **Causal `LightGBM`** | `—` | `5`-fold OOF | `0.9826` | `0.9443` | `0.0907` | `0.0724` | `0.8299` | `0.9111` |
| **Causal `RandomForest`** | `—` | `5`-fold OOF | `0.9814` | `0.9396` | `0.0924` | **`0.0700`** | `0.8737` | `0.9107` |
| **`E5_ClassicalAttn_4d` (Mean 3s OOF)** | `4,417` | `s42 / 1337 / 2026` | `0.9724` | `0.9163` | `0.1255` | `0.1219` | `0.8591` | `0.8536` |
| — Seed `42 / 1337 / 2026` individual OOF | `4,417` | Per seed | `0.9741 / 0.9684 / 0.9650` | `0.9164 / 0.9039 / 0.8929` | — | — | — | — |
| **`E6_QuantumAttn_4q` (Mean 3s OOF)** | `4,385` | `s42 / 1337 / 2026` | `0.9826` | `0.9442` | `0.1181` | `0.1529` | `0.8639` | `0.8761` |
| — Seed `42 / 1337 / 2026` individual OOF | `4,385` | Per seed | `0.9751 / 0.9745 / 0.9215` | `0.9213 / 0.9170 / 0.7888` | — | — | — | — |

**Paired Bootstrap Comparisons (`P5-EXT-01`, `600` resamples):**
- **`E6_QuantumAttn_4q (mean3s)` vs. `E5_ClassicalAttn_4d (mean3s)`:** `Delta PR-AUC = +0.0102`, `Delta ROC-AUC = +0.0279` (`p = 0.0100`).
- **`E6_QuantumAttn_4q (mean3s)` vs. `LightGBM`:** `Delta PR-AUC = -0.000005`, `Delta ROC-AUC = -0.000095` (`p = 0.9967`).

**Critical Scientific Interpretation of `P5-EXT-01`:**
1. **Cross-Dataset Longitudinal Generalizability Confirmed:** Multi-date pre-threshold optical/thermal trajectories (`DAI 20, 26, 27`) strongly predict later wheat stripe rust threshold crossing (`DAI >= 33`) on an unseen German/Chinese UAV field trial (`ROC-AUC = 0.944–0.959`), validating PhytoQ's core longitudinal forecasting hypothesis beyond ETH Zürich wheat STB.
2. **Honest Quantum & Neural Qualification:** While the 3-seed ensemble of `E6` beats the 3-seed ensemble of `E5` (`+0.0279` ROC-AUC, `p = 0.010`), inspection of individual seeds exposes **VQC optimization instability on small sample splits** (`seed 2026` `E6` drops to `ROC-AUC = 0.7888` vs `E5` `0.8929`), AND regularized linear logistic regression on causal trajectory summaries (`ROC-AUC = 0.9588`, `PR-AUC = 0.9875`, `Brier = 0.0825`) outperforms **every** deep neural and quantum sequence architecture on `N = 240` tiles.

---

## 3. Track B Isolated Environmental / IoT Validation (`TB-1` & `TB-2`)

Re-verifying Phase 4 Track B tables under Phase 5 interpretation rules confirms a clean boundary between foliar crop validation (`Track A` & `P5-EXT-01`) and **non-matched IoT telemetry (`Track B`)**:
1. **`AgriDataValue` Vineyard Mildew (`TB-1`, `2023–2024` chronological test, `E5` `4,409` vs `E6` `4,377` params):**
   - On `1`-day horizon (`N = 464`, `75` pos, base rate `0.1616`), `E6` outperforms `E5` across all `3` seeds for both `down_mildew` (`0.5251` vs `0.4276` mean PR-AUC; 3-seed ens. `+0.1824, p < 0.001`) and `powdery_mildew` (`0.5185` vs `0.4205`; ens. `+0.1408, p = 0.005`), **yet simple `logreg` achieves `0.6193 / 0.5938` PR-AUC** (higher than both sequence models). At `3d` and `7d`, `E5` and `E6` tie statistically (`p = 0.45–0.56`).
2. **`Lecce` Tomato `24h` Soil Moisture (`TB-2`, Sectors `1,2,4,5`, `6,607` test hours):**
   - `Ridge` regression achieves `RMSE = 4.016, R2 = 0.9646`, substantially outperforming `E5` (`11.270, R2 = 0.7212`) and `E6` (`12.062, R2 = 0.6806`).

---

## 4. Reproducible Acquisition Commands (External Assets)

- **Zenodo `22769969` (longitudinal UAV wheat stripe rust):**  
  Archived at [`data/raw/longitudinal/zenodo_22769969/Plant_Phenomics_Data_and_Models.zip`](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/data/raw/longitudinal/zenodo_22769969/Plant_Phenomics_Data_and_Models.zip); reproduce `P5-EXT-01` end-to-end via `.venv\Scripts\python.exe -m src.phase5.run_external_zenodo_wheat`.
- **AgriDataValue & Lecce:** Reproduce via `.venv\Scripts\python.exe -m src.training.run_track_b_benchmarks` (reads local archives under `data/raw/iot/`).
- **PlantDoc / Pomegranate / LoRaWAN / SKILIKET / HRZSI:** Retained untouched under `data/raw/` for provenance; explicitly excluded from pre-symptomatic wheat forecasting claims for the documented biological/label reasons above.
