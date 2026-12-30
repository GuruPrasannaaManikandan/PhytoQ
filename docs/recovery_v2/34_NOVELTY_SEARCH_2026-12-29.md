# 34 — Novelty search (2026-12-29)

**Scope.** Web search (8 broad queries + follow-ups) plus full-text reading of the closest papers.
**Limit.** A search can show overlap; it cannot prove absence. No Scopus/WoS/Google Scholar citation sweep was run, and two paywalled items were not read in full.

## 1. Verdict per claim

| # | Claim | Verdict | Evidence |
|---|---|---|---|
| 1 | Time to the *first* segmenter-counted lesion object, as an interval-censored survival problem on field leaf image sequences | **No direct match found.** Strongest claim. | Survival analysis in plant pathology is long established (Scherm & Ojiambo 2004; PDIS 2008; grape downy mildew 2018; Chiang et al. 2023) but uses visual/manual scoring, not image-derived events. Image-sequence work models *growth* or *severity*, not time to first detection. |
| 2 | "No counted lesion" origins already carry detected damage (80.1%), so an apparent early-warning signal can track existing damage; tested by subsets, healthy-pixel features and an alternative event threshold | **No direct match found.** Reviews name shortcut learning / confounding as a risk; none quantifies it this way on a time-to-event target. | MDPI Agriculture 2026 review; Sensors 2026 hyperspectral review; wheat stem rust pre-symptomatic study (leakage-aware splits only). |
| 3 | Three-part inference rule (plot cluster + plot×date pigeonhole + corrected resampled t) applied to a plant-phenotyping image contrast | **No direct match found**, but components are standard (Owen 2007; Nadeau & Bengio 2003; Roberts et al. 2017). Methodological rigour, not a new method. | — |
| 4 | Simulated VQC vs frequency-matched classical control on a survival/hazard objective | **Near-neighbours exist; no exact match found.** | JCM 2026 (6-qubit VQC on Cox-LASSO residuals, C-index 0.556 vs RSF 0.615); arXiv 2506.19973 (QNN propensity scores + Cox). Neither uses a frequency-matched trigonometric control. |
| 5 | Quantum ML for plant/leaf disease | **NOT novel.** Several exist (hybrid QCNN, rice ResNet18+VQC, 4-qubit MobileNetV2, quantum kernels). | Do not claim. |
| 6 | Survival analysis in plant disease | **NOT novel.** ~20+ years of use. | Do not claim. |

## 2. Closest related work (to cite)

| Work | Overlap | Difference from PhytoQ |
|---|---|---|
| Anderegg, Roth, Zenkl & McDonald, *Phytopathology* 116(1):88–101, 2026 (preprint 10.1101/2025.05.20.655031) | **Same group, same imaging programme.** 6,889 tracked lesions, 27,218 growth measurements; random-forest predictability of lesion growth; 392 of 1,032 leaves retained | Models **growth rate of existing lesions**, STB-only after filtering, RF regression. PhytoQ models **time to the first counted lesion** on leaves with none, all causes, survival likelihood. |
| Anderegg et al., *Plant Methods* 20:170, 2024 (SYMPATHIQUE) | Imaging/tracking method behind the data | Method paper, no time-to-event modelling |
| Anderegg & McDonald, *Sci. Data* 13:247, 2026 | The dataset | Dataset descriptor. Notes the data mainly capture **brown rust, yellow rust and STB** |
| Yao, Lin & Bai, *Information* 15:411, 2024 (DPP, ginkgo) | Forecasting future symptoms from image sequences | Spatiotemporal image forecasting, not time-to-event; different crop |
| Scherm & Ojiambo, *Phytopathology* 94:1022, 2004; Chiang et al. 2023 | Survival/interval censoring in plant disease | Visual scoring, not automated image events |
| JCM 15:5387, 2026; arXiv 2506.19973 | Quantum + survival | Clinical data; no frequency-matched control |

## 3. Finding that needs the author's attention

**`github.com/sakshid455/Quantum-LSTM-for-plant-disease-prediction`** (public, MIT, created 2026-08-18, last push 2026-10-11, author "Sakshi Datir"). Uses **the same ETH 739194 dataset and the same leaf IDs** (e.g. `ESWW0070020_9`), with ViT-B/16 + 4-qubit QLSTM on 4-day sequences, multimodal fusion with 23 metadata features, leaf-level leakage-free splits, and metadata-only / image-only ablations. It **claims** QLSTM beats LSTM/GRU (disease severity R² 0.93 at 100 leaves), i.e. the opposite conclusion to PhytoQ's.

This repository predates the PhytoQ repository (created 2026-11-26) and overlaps in dataset, modality design and quantum framing, though the prediction target differs (continuous severity/lesion-area regression vs time-to-event). **The authors must state the relationship, if any, before submission.** Its results are self-reported, unpublished and not independently verified; its classical baselines collapse (R² < 0), which suggests undertrained controls rather than a quantum advantage.

## 4. Manuscript gaps found

1. The closest related work (rows in §2) is **not cited**. The Related Work section should place PhytoQ against lesion-growth modelling and against plant-pathology survival analysis.
2. §I and §II-A lead with Septoria tritici blotch, but at the 456 modelled events **90.1% of origin images carry rust pixels** and 76.3% pycnidia; the dataset descriptor names brown rust, yellow rust and STB. The framing should name rust as well.
