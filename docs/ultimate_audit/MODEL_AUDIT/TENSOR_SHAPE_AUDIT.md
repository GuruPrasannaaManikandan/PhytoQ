# Tensor Shape Audit (`docs/ultimate_audit/MODEL_AUDIT/TENSOR_SHAPE_AUDIT.md`)

Verified by live PyTorch execution (`B = 2`, `w = (2, 336, 11)`, `r = (2, 4, 512)`, `img = (2, 3, 96, 384)`, `dt = (2, 4)`, `mk = (2, 4)`, `meta = (2, 22)`):
- `WeatherOnlyNet`: `(2,)` (`26,978` params)
- `RGBPrecomputedNet`: `(2,)` (`58,306` params)
- `RGBEndToEndCNNNet`: `(2,)` (`61,697` params)
- `MultimodalConcatNet`: `(2,)` (`71,971` params)
- `MultimodalTokenAttentionNet` (`E5_4d`): `logits=(2,)`, `attn=(2, 4, 4)` (`68,507` params)
- `MultimodalTokenAttentionNet` (`E6_4q`): `logits=(2,)`, `attn=(2, 4, 4)` (`68,475` params)
- `TrackBSequenceAttentionNet` (`4q`): `logits=(2,)`, `attn=(2, 4, 4)` (`4,341` params)
