# PhytoQ — Complete Learning Guide

Welcome to **PhytoQ**, a 100% software-only computational research framework for **pre-lesion-threshold wheat foliar disease emergence forecasting** using longitudinal leaf RGB imagery and causal meteorological dynamics.

## 1. What Problem Does PhytoQ Solve?
Most plant-disease AI systems (like PlantVillage or PlantDoc) classify **already visible lesions** on single photos. In real agriculture, farmers need an **early warning** (`+3`, `+5`, or `+7` days ahead) *before* visible necrotic lesions (`class 85`) cross a severity threshold.

## 2. What Data Does PhytoQ Actually Use?
- **Primary Track A:** `1,628` longitudinal origins across `260` leaves and `72` winter wheat plots (`2023`: `936`, `2024`: `692`) from ETH Zürich *SympAtique*, paired with `336`-hour (`14`-day) hourly MeteoSwiss KLO & ETH station weather (`9` core variables + `2` missingness flags).
- **External & Track B Benchmarks:** External Zenodo stripe rust imagery (`n = 240`, `base_rate = 0.7583`) and isolated Track B IoT benchmarks (AgriDataValue, Lecce). **Track A and Track B are never merged.**

## 3. Why Longitudinal Imagery, Weather, Multimodal Fusion, and Quantum Layers?
- **Longitudinal RGB (`<= 4` frames per leaf):** Captures subtle visual progression up to `t0` without leaking future images (`src/data/sequence_builder.py`).
- **Causal Weather (`hours_before_t0 < 0`):** Captures temperature, humidity, dewpoint, rainfall, solar radiation, wind, and pressure driving fungal germination.
- **Multimodal Fusion:** Tests whether combining RGB + weather + metadata improves early prediction (`Cohort_B` `H3` modality-drop shows RGB carries the strongest `PR-AUC` signal: `0.5406` full vs. `0.4162` without RGB).
- **Quantum-Classical Circuits (`E6`):** Tests whether a 4- or 6-qubit data-reuploading Variational Quantum Circuit (`VariationalQuantumTransform` on PennyLane `default.qubit`) outperforms a parameter-matched classical network (`E5`). **Finding:** It did not show a statistically significant advantage (`p > 0.10`, Holm `p = 1.000`) while running `1.7–2.7×` slower on CPU.

## 4. What PhytoQ Does NOT Establish
- No molecular qPCR pre-infection forecasting (`class 85 = 0` means below segmentation lesion threshold, not zero biological infection).
- No physical IoT sensor, field trial, or physical QPU execution.
- No quantum advantage and no formal statistical equivalence.

## 5. How to Study This Repository
Start with [01_SYSTEM_ARCHITECTURE.md](file:///c:/Users/CH.SC.U4CSE24138/PhytoQ/docs/learning/01_SYSTEM_ARCHITECTURE.md), progress through Python (`02`), Data (`03`), Math (`04`), ML/DL/Multimodal/QML/Stats (`05`–`09`), Code Walkthrough (`10`), Experiments & Paper (`11`–`12`), Reproduction & Exercises (`13`–`14`), Glossary (`15`), and the Study Roadmap (`16`).
