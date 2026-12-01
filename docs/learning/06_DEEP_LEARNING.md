# 06 — Deep Learning in PhytoQ

All deep architectures live in `src/models/deep_models.py`:

- **`WeatherSequenceEncoder` (`26,978` params in `WeatherOnlyNet`):** Takes `(B, 336, 11)` hourly weather -> two causal `Conv1d` layers (`stride 4`, then `stride 2`) -> 1-layer `GRU(hidden=48)` -> learned softmax attention pooling -> `(B, 48)`.
- **`LightLeafCNN` (`61,697` params in `RGBEndToEndCNNNet`):** 4 `Conv2d+BatchNorm+GELU` blocks over `(B, 3, 96, 384)` -> spatial feature map `(B, 64, 6, 24)` (used for Grad-CAM) -> mean+max pooling -> `(B, 64)`.
- **`RGBPrecomputedNet` (`58,306` params):** Projects cached ResNet-18 embeddings `(B, 4, 512)` and aggregates across time via `TemporalSequenceHead` using `dt_days` embeddings and `valid_mask`.
- **Checkpoints & Inference:** Saved as `.pt` weights + `.bundle.json` (`phytoq_torch_v1`), loaded by `src/inference/predict.py`.
