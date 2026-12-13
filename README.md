# PhytoQ

> **Repository status (2026-12-13): read this first.**
> This repository went through a full scientific recovery (`docs/recovery_v2/`). The authoritative results are the recovery_v2 analyses, and the current manuscript is `paper/PHYTOQ_MANUSCRIPT_DRAFT.md`, with the supplement `paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md`.
> - **Outcome:** time to the *first segmenter-counted lesion object (size- and area-gated)* on field wheat leaves. It is not infection onset or the first biological symptom.
> - **Main findings:** hand-crafted colour features give a within-season estimate of +0.15 nats per leaf, which is not statistically supported under the pre-specified inference rule and is consistent with tracking damage already present. Forward forecasting was not established; cross-season transfer failed; simulated quantum circuits gave no advantage.
> - **Evidence and claims:** docs 16–23, with the claim-to-evidence matrix in doc 22. Reproduction: docs 13 and 23 and `requirements-recovery_v2.txt`. Data and artifact locations: `docs/recovery_v2/ARTIFACTS_AND_DATA_LOCATIONS.md`.
> - **Below this box** is the original pre-recovery project description, retained for history. Several of its claims, including the forecasting framing, the strict pre-lesion cohort interpretation and "external" validation, were withdrawn or revised. Superseded materials are listed in `paper/SUPERSEDED.md`.


**Hybrid Quantum-Classical Multimodal Temporal Framework for Pre-Lesion-Threshold Foliar Disease Emergence Forecasting**

PhytoQ is a **100% software-only computational research framework** investigating whether longitudinal wheat leaf RGB imagery and strictly causal meteorological dynamics can forecast future foliar disease lesion emergence (`H3`: `+3 d`, `H5`: `+5 d`, `H7`: `+7 d`) before visible necrotic lesions cross an established severity threshold (`class 85`).

> **Scientific Scope & Boundaries:**
> - **Software-Only Study:** No physical IoT sensors, cameras, gateways, field trials, qPCR assays, or physical quantum hardware (QPUs) were executed.
> - **Primary Track A Data:** ETH Zürich *SympAtique* longitudinal wheat leaf RGB imagery paired with MeteoSwiss KLO & ETH station hourly meteorology (`1,628` origins across `260` leaves and `72` plots over `2023–2024`).
> - **Visible Threshold vs. Biological Infection:** Labels reflect visible lesion-threshold emergence (`class 85`), **not** molecular qPCR pre-infection timing (`t_inf`); `mask85_px == 0` does not prove biological absence of infection.
> - **Track B Isolation:** External Zenodo wheat stripe rust imagery (`n = 240`, `base_rate = 0.7583`) and Track B IoT benchmarks (`AgriDataValue`, `Lecce`) remain strictly isolated and are **never** merged with Track A.
> - **Quantum Simulation Finding:** Variational quantum-classical attention (`E6`, simulated on PennyLane `default.qubit`) **did not demonstrate a statistically significant predictive performance advantage** over parameter-matched classical attention (`E5`) across `12` paired plot-cluster comparisons (Holm-Bonferroni `p = 1.000`), while incurring `1.7–2.7×` higher CPU training runtime.

---

## Headline Verified Findings (`S0` Plot-Grouped Test & Strict Cohorts)

- **Classical Baselines (`E0–E4`):** Regularized Logistic Regression on `E2_rgb_handcrafted_supp` achieves `H3 PR-AUC = 0.6402` (`ROC-AUC = 0.7914`, `n = 238`, `prev = 0.3739`), `H5 PR-AUC = 0.8177` (`ROC-AUC = 0.7523`, `n = 236`, `prev = 0.6186`), and `H7 PR-AUC = 0.9047` (`ROC-AUC = 0.7320`, `n = 234`, `prev = 0.7821`).
- **Deep & Multimodal (`E1–E6`):** `E2_rgb_resnet_seq4_unsupp` reaches `PR-AUC = 0.6464` (`H3`), `0.8420` (`H5`), and `0.9095` (`H7`; `E2_rgb_resnet_seq4` `0.9191`, `ROC-AUC = 0.7587`). `ROC-AUC` remains stable (`~0.73–0.76`) across horizons while `PR-AUC` rises with cumulative positive prevalence (`0.3739 -> 0.7821`).
- **Strict Pre-Lesion `Cohort_B` (`mask85_px == 0`):** `E4_multimodal_concat` reaches `H3 OOF PR-AUC = 0.4078` (`ROC-AUC = 0.7363`, `n = 663`, `prev = 0.2112`). On `Cohort_B` `S0` (`n = 68`, `15` pos), zeroing RGB at inference lowers `E4_concat` `PR-AUC` from `0.5406` to `0.4162`.
- **Limitations:** Grad-CAM (`N = 71`) shows higher background activation (`0.2448`) than leaf activation (`0.2001`), multimodal attention entropy (`1.382–1.385`) is near-uniform, and `2023 -> 2024` shifts require target-year threshold recalibration.

---

## Repository Structure

```
PhytoQ/
├── config/ & configs/          # Pipeline & hyperparameter configurations (phase4_base.yaml)
├── data/processed/             # Manifests, causal splits, raw OOF/test predictions (raw archives git-ignored)
├── docs/
│   ├── PHYTOQ_COMPLETE_LEARNING_GUIDE.md   # Master knowledge-transfer guide
│   ├── learning/               # 16 structured guides (architecture, Python, math, ML/DL/QML, stats, exercises)
│   ├── ultimate_audit/         # Complete repository, code, data, model, experiment & 20-chapter master report
│   ├── final_audit/ & github/  # Publication & GitHub release audit documentation
│   └── phase7/ .. phase17/     # Complete phase provenance & reproducibility manifests
├── paper/                      # Final manuscript (MD, PDF, DOCX), 5 figures, 7 tables, BibTeX, supplementary
├── runs/final_phase16/         # Curated Phase 16 summary CSVs (large .pt/.joblib checkpoints git-ignored)
├── scripts/                    # Experiment, recomputation audit, figure/table & PDF/DOCX build scripts
├── src/                        # Core data, models, training, inference, evaluation, validation & field_data CLI
└── tests/                      # 97 automated tests (data, models, quantum, integration, field_data)
```

---

## Installation & Quick Reproduction (Windows PowerShell)

```powershell
# 1. Create and activate Python 3.13+ virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-phase4.txt

# 2. Validate dataset integrity, split isolation & causality (1,628 origins)
.venv\Scripts\python.exe -m src.pipeline --stage validate

# 3. Run fast end-to-end Track A + Track B smoke inference (~8s)
.venv\Scripts\python.exe -m src.pipeline --stage smoke

# 4. Run full automated regression suite (97 tests)
.venv\Scripts\python.exe -m pytest tests -v

# 5. Rebuild publication figures, tables, PDF, and DOCX
.venv\Scripts\python.exe scripts\generate_phase17_artifacts.py
.venv\Scripts\python.exe scripts\build_phase17_docs.py
```

---

## Key Documentation & Publication Links

- **Manuscript:** [`paper/PHYTOQ_MANUSCRIPT.md`](paper/PHYTOQ_MANUSCRIPT.md) | [`PHYTOQ_MANUSCRIPT.pdf`](paper/PHYTOQ_MANUSCRIPT.pdf) | [`PHYTOQ_MANUSCRIPT.docx`](paper/PHYTOQ_MANUSCRIPT.docx) | [`SUPPLEMENTARY_MATERIAL.md`](paper/SUPPLEMENTARY_MATERIAL.md)
- **Master Technical Report (20 Chapters):** [`docs/ultimate_audit/PHYTOQ_COMPLETE_MASTER_TECHNICAL_REPORT.md`](docs/ultimate_audit/PHYTOQ_COMPLETE_MASTER_TECHNICAL_REPORT.md)
- **Learning & Knowledge Transfer:** [`docs/PHYTOQ_COMPLETE_LEARNING_GUIDE.md`](docs/PHYTOQ_COMPLETE_LEARNING_GUIDE.md) and [`docs/learning/`](docs/learning/)
- **GitHub Storage & Reproducibility Guides:** [`docs/github/GITHUB_STORAGE_POLICY.md`](docs/github/GITHUB_STORAGE_POLICY.md) | [`docs/github/GITHUB_REPRODUCIBILITY_GUIDE.md`](docs/github/GITHUB_REPRODUCIBILITY_GUIDE.md)

---

## Primary Data Attribution & Licenses

- **ETH Zürich *SympAtique* Wheat Dataset (Track A):** Anderegg & McDonald (2026), *Scientific Data*, `DOI: 10.1038/s41597-026-06567-y`, dataset `DOI: 10.3929/ethz-b-000739194` (CC BY 4.0).
- **MeteoSwiss OGD-SMN Weather Covariates (KLO):** Federal Office of Meteorology and Climatology MeteoSwiss.
- **AgriDataValue Vineyard IoT (Track B-1):** Zenodo `10.5281/zenodo.14989522` (CC BY 4.0).
- **Lecce Multi-Sector Irrigation IoT (Track B-2):** Mendeley Data `10.17632/c837v6p8ph.2` (CC BY 4.0).
- **External Wheat Stripe Rust Benchmark (`P5-EXT-01`):** Zenodo record `22769969`.
- **Source Code License:** MIT ([`LICENSE`](LICENSE)).
