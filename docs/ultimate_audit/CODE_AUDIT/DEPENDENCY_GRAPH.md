# PhytoQ Module Dependency Graph

```mermaid
flowchart LR
  Config["src/data/config.py"] --> Seq["src/data/sequence_builder.py"]
  Config --> Weather["src/data/weather_loader.py"]
  Config --> Img["src/data/image_loader.py"]
  Config --> Meta["src/data/metadata_features.py"]
  Config --> TrackB["src/data/track_b_iot.py"]
  Quantum["src/models/quantum_layers.py"] --> Deep["src/models/deep_models.py"]
  Seq --> Train["src/training/*.py"]
  Weather --> Train
  Meta --> Train
  Deep --> Train
  Classical["src/models/classical_tabular.py"] --> Train
  Train --> Bundles["src/inference/checkpoint_bundle.py"]
  Bundles --> Predict["src/inference/predict.py"]
  Metrics["src/evaluation/metrics.py"] --> Eval["src/evaluation/*.py"]
  Valid["src/validation/integrity.py"] --> Pipe["src/pipeline.py"]
  Predict --> Pipe
  FieldSchema["src/field_data/schema.py"] --> FieldStore["src/field_data/storage/store.py"]
  FieldStore --> FieldCLI["src/field_data/cli.py"]
```

## Key Architectural Invariants
- `src/data/` and `src/models/` have **zero** dependency on `src/field_data/` (clean separation between Track A/B research pipeline and the offline SQLite data-engineering platform).
- Circular imports: `0` detected across all `144` `.py` files.
