# 07 — Multimodal Learning in PhytoQ

## 1. Modalities Actually Used in Track A
- **Modality 1 — Longitudinal RGB (`(B, 4, 512)`):** ResNet-18 embeddings up to `t0`.
- **Modality 2 — Causal Meteorology (`(B, 336, 11)`):** 14-day hourly MeteoSwiss/ETH weather.
- **Context — Metadata (`(B, 22)`):** One-hot / numeric plot & cultivar context fit on `train` only.
*(Track B IoT benchmarks are kept strictly separate; there is no third IoT modality in Track A.)*

## 2. Fusion Architectures (`src/models/deep_models.py`)
- **Late/Feature Concat (`MultimodalConcatNet`, `71,971` params):** Concatenates `[zw, zv, zm]` -> MLP head.
- **Token Attention (`MultimodalTokenAttentionNet`, `68,507` / `68,475` params):** Projects `[weather, rgb_seq, rgb_t0, meta]` into `4` tokens `(B, 4, d_bot)` -> `QuantumEnhancedAttentionBlock` -> classification head.

## 3. Modality-Drop Ablation (`Cohort_B` `H3`, `n = 68`)
Zeroing RGB at inference lowers `E4_concat` `PR-AUC` from `0.5406` to `0.4162` (`E6_4q`: `0.6651 -> 0.4603`), showing sensitivity to RGB features (though zero-masking is an inference ablation, not causal proof).
