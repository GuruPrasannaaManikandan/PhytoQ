# Model Architecture Catalog (`docs/ultimate_audit/MODEL_AUDIT/MODEL_ARCHITECTURE_CATALOG.md`)

- **Classical Models (`src/models/classical_tabular.py`):** `DummyClassifier`, `LogisticRegression`, `RandomForestClassifier`, `LGBMClassifier`, and `RidgeClassifier` / `Ridge` (Lecce regression), wrapped with `TrainOnlyScaler` + `MetadataEncoder`.
- **Weather Sequence Branch (`WeatherSequenceEncoder`):** Two causal `Conv1d` downsampling layers (`k=6, s=4` -> `k=4, s=2`) -> single-layer `GRU(hidden_dim=48)` -> learned additive temporal attention pooling -> `LayerNorm` + `Dropout`.
- **RGB Branches:** `RGBPrecomputedNet` projects `512`-d ResNet-18 embeddings via `TemporalSequenceHead` (`dt_days` embedding + valid-frame mask); `RGBEndToEndCNNNet` applies 4-block `LightLeafCNN` directly to `(B, 3, 96, 384)` crops.
- **Multimodal Fusion (`MultimodalConcatNet` & `MultimodalTokenAttentionNet`):** Tokenizes 4 domain streams (`weather_summary`, `rgb_temporal_summary`, `rgb_t0_latest`, `metadata_context`) into `(B, 4, d_bot)` and passes them through `QuantumEnhancedAttentionBlock`.
