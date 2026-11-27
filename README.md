# PhytoQ

**Hybrid Quantum-Classical Multimodal Temporal Framework for Pre-Symptomatic Plant Disease Risk Forecasting**

PhytoQ constructs and validates a reproducible, leak-free multimodal longitudinal dataset for **future visible lesion emergence prediction** in winter wheat (*Triticum aestivum*), combining pre-lesion leaf RGB imagery and segmentation masks with strictly causal 7-day and 14-day hourly meteorological histories.

---

## Scientific Scope & Key Terminology

- **Prediction Target (Observed Visible Lesion Emergence):** Labels (`H3`, `H5`, `H7`) represent **future first visible necrotic lesion detection** (`n_lesion > 0`, watershed contour area `>= 1000 px` in `SymptomTracker.py`), **not** molecular inoculation timing or biological latent infection.
- **Pre-Lesion vs. Symptom-Free Subset:** All **1,628** prediction origins satisfy `n_lesion_at_t0 == 0` and `t0 < first_lesion_timestamp`. Of these, **598** origins have `n_lesion == n_rust == n_pycn == 0`, while **999** have `n_rust_at_t0 > 0` and **261** have `n_pycn_at_t0 > 0` (preserved in [`data/processed/metadata/samples.csv`](data/processed/metadata/samples.csv) for stratified ablation).
- **No Invalid Cross-Site IoT Fusion:** Public agricultural IoT soil/sensor datasets audited during discovery (Parma, Lecce, Greenhouse IoT, HRZSI) come from different crops, years, or locations (`318–1,091 km` from ETH Lindau-Eschikon) and are **not** merged with ETH wheat leaf samples. See [`reports/research_gap_implications.md`](reports/research_gap_implications.md).

---

## Primary Data Sources, Licenses & Citations

1. **Primary Longitudinal Leaf RGB & Masks:** ETH Zurich Leaf Image Sequences (`10.3929/ethz-b-000739194`, **CC BY 4.0**)
   - **Citation:** Anderegg, J., & McDonald, B. A. (2026). *High-Resolution Leaf Image Sequences with Geometric Alignment for Dynamic Phenotyping of Foliar Diseases.* **Scientific Data**, 13, 247. DOI: `10.1038/s41597-026-06567-y` (`PMC12913674`).
   - **Companion Upstream Code:** [`and-jonas/sympathique-wheat`](https://github.com/and-jonas/sympathique-wheat) (referenced locally outside Git tracking in `research/source_links/sympathique-wheat/`).
2. **Meteorological Covariates:**
   - On-site ETH canopy station (`weather_covariates.csv`: hourly `mean_tmp`, `mean_rh` in UTC).
   - **MeteoSwiss OGD-SMN** Station `KLO` (Zürich/Kloten, `11.49 km` from Eschikon, Swiss Open Government Data — attribution required: *"Source: MeteoSwiss"*).

Full source links, DOIs, and verified licenses are documented in [`research/source_links/source_registry.md`](research/source_links/source_registry.md), [`research/licenses/licenses_summary.md`](research/licenses/licenses_summary.md), and [`research/publications/publications_verified.md`](research/publications/publications_verified.md).

---

## Constructed Dataset Summary

| Metric | Value | Source |
|---|---:|---|
| Selected longitudinal leaf sequences | **260** (`72` unique `plot_UID`s) | [`data/processed/metadata/sequence_metadata.csv`](data/processed/metadata/sequence_metadata.csv) |
| Eligible pre-lesion prediction origins (`t0`) | **1,628** (`1,695` post-onset frames excluded) | [`data/processed/metadata/samples.csv`](data/processed/metadata/samples.csv) |
| Horizons & censoring | `H3` (`596` pos / `1,018` neg / `14` cens), `H5` (`998` / `609` / `21`), `H7` (`1,224` / `378` / `26`) | [`data/processed/statistics/class_distribution.csv`](data/processed/statistics/class_distribution.csv) |
| Causal weather windows | `168` h (`7d`) & `336` h (`14d`), `0` missing ETH cells, `0` future leaks | [`data/processed/metadata/weather_alignment.csv`](data/processed/metadata/weather_alignment.csv) |
| Plot-grouped splits (`train` / `validation` / `test`) | **1,142** (`44` plots) / **244** (`10` plots) / **242** (`18` plots), `0` plot/leaf overlap | [`data/processed/splits/split_summary.json`](data/processed/splits/split_summary.json) |

---

## Repository Structure

Raw datasets, extracted archives, and heavy processed RGB/mask/weather tensors are excluded via [`.gitignore`](.gitignore) so the repository remains lightweight and license-compliant.

```text
PhytoQ/
├── data/processed/
│   ├── metadata/        # Sequence selection, exclusions, sample manifests, validation JSON
│   ├── splits/          # Plot-grouped train/validation/test CSVs and split_summary.json
│   └── statistics/      # Summary CSVs and real-data QC figures
├── logs/                # Download manifests (JSON)
├── reports/             # Phase 1 & Phase 2 audit, schema, quality, alignment, split reports
├── research/            # Dataset inventory, license audits, publication metadata, source registry
├── scripts/             # End-to-end acquisition, construction, alignment, QC, and validation
├── tests/               # Automated pytest suite for integrity, labels, splits, and causality
├── .gitignore
├── LICENSE
├── requirements.txt
└── README.md
```

---

## Reproducing the Dataset Pipeline

### 1. Environment Setup

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Data Acquisition & Pipeline Execution

Run scripts from the repository root (all scripts default `--project-dir` to the repository root):

```bash
python scripts/download_datasets.py
python scripts/inspect_metadata.py
python scripts/inspect_timeseries.py
python scripts/dataset_statistics.py
python scripts/select_sequences.py --target-n 260
python scripts/download_selected_sequences.py
python scripts/construct_samples.py
python scripts/align_weather.py
python scripts/generate_labels.py
python scripts/preprocess_images.py
python scripts/create_splits.py
python scripts/generate_statistics.py
python scripts/generate_visualizations.py
```

*Note:* [`scripts/align_weather.py`](scripts/align_weather.py) expects `data/processed/weather/meteoswiss_klo_2022_2024.csv` produced by [`scripts/inspect_timeseries.py`](scripts/inspect_timeseries.py) from the MeteoSwiss OGD `KLO` hourly CSV in `data/raw/weather/meteoswiss/` (downloadable from the MeteoSwiss STAC collection listed in [`research/source_links/source_registry.md`](research/source_links/source_registry.md)).

### 3. Validation & Automated Tests

```bash
python scripts/validate_dataset.py
python -m pytest -v
```

---

## Repository Code License

The repository code and documentation are licensed under the **MIT License** (see [`LICENSE`](LICENSE)). Third-party datasets retain their respective upstream licenses (principally **CC BY 4.0** and Swiss OGD) as documented in [`research/licenses/licenses_summary.md`](research/licenses/licenses_summary.md).
