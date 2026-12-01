# Dataset Provenance Report (`docs/ultimate_audit/DATA_AUDIT/DATASET_PROVENANCE_REPORT.md`)

- **Primary Track A:** ETH Zürich *SympAtique* (`DOI: 10.1038/s41597-026-06567-y`, dataset `DOI: 10.3929/ethz-b-000739194`, CC BY 4.0) paired with MeteoSwiss KLO and ETH station hourly meteorology.
- **Upstream Checksum (`data/processed/metadata/samples.csv`):** SHA-256 `69bead687bd54fad9095b11a5fbca9434a80ffd7bf608970691de871cd39a3ab` (verified via `src.pipeline --stage validate`).
- **Track B Isolation:** AgriDataValue and Lecce IoT datasets remain strictly isolated benchmarks (`src/data/track_b_iot.py`) and are never merged with Track A.
