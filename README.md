# PhytoQ

**Hybrid Quantum-Classical Multimodal Temporal Framework for Pre-Lesion Plant Disease Risk Forecasting**

PhytoQ investigates whether longitudinal RGB leaf imagery, strictly causal meteorological time series, and isolated IoT environmental telemetry can forecast future foliar disease lesion emergence before visible lesions (`n_lesion > 0`) are tracked.

> **Scientific Scope Statement:** The primary ETH Zurich *SympAtique* dataset records visual symptom emergence timestamps rather than molecular inoculation (`t_inf`) ground truth. All Track A models perform **pre-lesion emergence forecasting** (`H3`, `H5`, `H7`) across rigorously plot-grouped (`1,142 / 244 / 242`) and cross-year (`2023 -> 2024`) splits, stratified against `mask == 85` incipient necrosis (`S0`, `S3a`, `S3b`, `sym0`, `S3c`) without mask-ID leakage. Track B benchmarks (`AgriDataValue` real-only vineyard mildew & `Lecce` 5-sector soil IoT) remain strictly isolated.

---

## Repository Structure

```
PhytoQ/
├── configs/
│   └── phase4_base.yaml                    # Centralized Phase 4 experiment configuration
├── data/
│   ├── raw/                                # Immutable raw source archives (git-ignored)
│   └── processed/
│       ├── metadata/samples.csv            # Immutable Phase 2 master manifest (1,628 rows)
│       ├── splits/{train,validation,test}.csv
│       ├── sensors/                        # Track B cleaned real-only IoT datasets
│       └── phase4/                         # Phase 4 manifests, validation reports, results/
├── docs/
│   ├── PHYTOQ_Phase_3_*.{md,pdf}           # Phase 3 foundational research & mask-85 audit
│   └── phase4/                             # Phase 4 audits, logs, figures, full report & PDF
├── scripts/                                # Phase 2 upstream data acquisition & preparation
├── src/
│   ├── data/                               # Causal weather, RGB (96x384 + S4 mark mask), sequences, Track B
│   ├── validation/                         # Immutable checksum, censoring, leakage & split checks
│   ├── models/                             # Classical tabular, GRU/ResNet/LightLeafCNN, PennyLane VQC Attn
│   ├── training/                           # Track A tabular, deep/quantum & Track B runners
│   └── evaluation/                         # Metrics, ECE, cluster bootstrap, Grad-CAM, PDF & plots
└── tests/                                  # 21 automated tests (Phase 2 invariants + Phase 4 unit/smoke)
```

---

## Phase 4 Reproducible Execution Guide

### 1. Environment Setup

Create/activate `.venv` on Python 3.13+ and install Phase 4 dependencies:

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements-phase4.txt
```

### 2. Data Manifests & Anti-Leakage Verification

```powershell
.venv\Scripts\python.exe -m src.data.audit_strata
.venv\Scripts\python.exe -m src.validation.integrity
```

### 3. Run Track A & Track B Experiments

```powershell
# Track A Classical Tabular Baselines (E0-E4 across H3/H5/H7 & both protocols)
.venv\Scripts\python.exe -m src.training.run_tabular_baselines

# Track A Deep Neural & Matched PennyLane Quantum Attention (E1, E2, E4, E5 vs E6 + ablations)
.venv\Scripts\python.exe -m src.training.run_deep_and_quantum

# Track B Isolated Real-Only IoT Forecasting (AgriDataValue mildew + Lecce soil moisture)
.venv\Scripts\python.exe -m src.training.run_track_b_iot
```

### 4. Error Analysis, Figures & Full Automated Test Suite

```powershell
.venv\Scripts\python.exe -m src.evaluation.error_and_interpretability
.venv\Scripts\python.exe -m src.evaluation.subgroup_and_error_analysis
.venv\Scripts\python.exe -m src.evaluation.plotting_and_audit
.venv\Scripts\python.exe -m pytest tests -v
```

---

## Primary Data Attribution & Licenses

- **ETH Zurich SympAtique Wheat Dataset (Track A):** Anderegg & McDonald (2026), *Scientific Data*, DOI `10.1038/s41597-026-06567-y`, ETH Research Collection `10.3929/ethz-b-000739194` (CC BY 4.0).
- **MeteoSwiss OGD-SMN Weather Covariates (KLO):** Federal Office of Meteorology and Climatology MeteoSwiss (Swiss OGD Attribution).
- **AgriDataValue Vineyard IoT (Track B-1):** Zenodo `10.5281/zenodo.14989522` (real-only split, CC BY 4.0).
- **Lecce Multi-Sector Irrigation IoT (Track B-2):** Mendeley Data `10.17632/c837v6p8ph.2` (CC BY 4.0).
- Source code license: MIT ([`LICENSE`](LICENSE)).
