# PHYTOQ PHASE 10 — FUTURE THREE-MODALITY ARCHITECTURE SPECIFICATION

**Status:** **DESIGN SPECIFICATION ONLY — DO NOT IMPLEMENT OR TRAIN UNTIL STRATEGY B DATA IS COLLECTED**  
**Preservation Guarantee:** Existing Track A (`E0..E6` two-modality) and Track B (`AgriDataValue` & `Lecce`) pipelines remain completely untouched.

---

## 1. Proposed Five-Token Multimodal Architecture

Building directly on [`MultimodalTokenAttentionNet`](../../src/models/deep_models.py), adding co-located plot-level IoT introduces a **5th aligned domain token** (`tok_iot`):

```text
Inputs at origin t0_utc:
  1. Longitudinal RGB:      X_rgb  (B, K<=4, 512)  + dt_days (B, 4) + mask (B, 4)   [t <= t0_utc]
  2. Site Weather (14d):    X_wx   (B, 336, C_wx)  hourly [t0 - 336h, t0 - 1h]       [t <  t0_utc]
  3. Plot IoT (14d, 1h):    X_iot  (B, 336, 7)     hourly agg from 15-min UTC        [t <  t0_utc]
     Channels: [vwc_m3m3, soil_temp_c, soil_ec_dsm, lwd_frac_hr, canopy_temp_c, canopy_rh_pct, is_missing_iot]
  4. Observable Metadata:   X_meta (B, D_meta)     [cultivar, trt, DOY/HOD sin/cos, obs_idx, fg_pct]

Domain Encoders -> 48-d latent summaries:
  - WeatherSequenceEncoder(X_wx)        -> z_wx   (B, 48)
  - IoTSequenceEncoder(X_iot)           -> z_iot  (B, 48)   [Conv1d(k=6,s=4) -> Conv1d(k=4,s=2) -> GRU(48) -> Attn]
  - TemporalSequenceHead(X_rgb, dt, mk) -> z_vseq (B, 48)
  - Latest RGB frame projection         -> z_vt0  (B, 48)
  - Metadata MLP                        -> z_meta (B, 48)

Tokenization (d_bot = 4 or 6):
  T = stack([tok_wx(z_wx), tok_iot(z_iot), tok_vseq(z_vseq), tok_vt0(z_vt0), tok_meta(z_meta)], dim=1)  -> (B, 5, d_bot)

Attention & Fusion (with token_mask (B, 5) for missing-modality tolerance):
  - E5_3M (Classical): MatchedClassicalTransform + Self-Attention + FFN -> (B, 5, d_bot), attn (B, 5, 5)
  - E6_3M (Quantum):   VariationalQuantumTransform (4q/6q ring reupload) -> (B, 5, d_bot), attn (B, 5, 5)

Forecasting Heads:
  - Binary Emergence Heads: H3, H5, H7 (visual threshold AND qPCR-verified t_inf targets separately)
  - Head input: flatten(updated_tokens) (B, 5 * d_bot) -> Linear(5*d_bot, 16) -> GELU -> Dropout -> Linear(16, 1)
```

---

## 2. Missing-Modality Handling & Training Protocol

- **Missing-Modality Robustness:** `QuantumEnhancedAttentionBlock` already supports `token_mask: (B, M)` (setting padded/missing token attention logits to `-1e9` before softmax). During training, random modality-token dropout (`p = 0.10` on `tok_iot` or `tok_wx` independently) ensures graceful fallback if a plot IoT node experiences a temporary field outage.
- **Train-Only Scaling:** `TrainOnlyScaler` fitted strictly on training-split plots for `X_wx`, `X_iot`, and `X_rgb` separately; `MetadataEncoder` fitted strictly on training plots.
- **Group-Aware Splits:**
  - **Primary:** Plot-grouped stratified split (`36` train / `8` val / `10` test plots per season; `0` shared `plot_uid` or `leaf_uid`).
  - **Cross-Season:** Train Season 1 (`54` plots) $\rightarrow$ Test Season 2 (`54` plots).

---

## 3. Mandatory Baselines & Ablation Matrix

1. **Unimodal Baselines:** `E1_WeatherOnly`, `E1b_IoTOnly`, `E2_RGBOnly`, `E3_MetadataOnly`.
2. **Two-Modality Baseline (Preserves Track A Continuity):** `W + RGB + Meta` (`E4/E5/E6`).
3. **Three-Modality Models:** `W + IoT + RGB + Meta` (`Tabular LGBM`, `Concat MLP`, `E5_3M ClassicalAttn`, `E6_3M QuantumAttn`).
4. **Target Stratification:** Evaluate all models separately on (a) `qPCR-verified latent infection (t_inf)` and (b) `visual lesion-threshold emergence (n_lesion > 0)` across `Cohort B` (`mask_85 == 0`) and `Cohort A` (`all`).
