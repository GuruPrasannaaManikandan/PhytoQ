# Multimodal Fusion Audit (`docs/ultimate_audit/MODEL_AUDIT/MULTIMODAL_FUSION_AUDIT.md`)

- **Validated Primary Fusion:** Track A fuses `336h` causal meteorology (`11` channels), `<= 4`-frame RGB sequence (`512`-d ResNet-18 embeddings), `t0` RGB embedding, and train-only encoded metadata.
- **No Fabricated Third Modality:** No plot-level IoT or soil measurements exist in Track A; Track B IoT benchmarks (`TrackBSequenceAttentionNet`) run in strict isolation.
- **Attention Diagnostics:** Across `H3/H5/H7`, `attn_entropy` is `1.382–1.385` (`~ln(4) = 1.3863`), showing near-uniform weighting across the 4 tokens.
