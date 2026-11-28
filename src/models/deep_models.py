"""Deep temporal, visual, and multimodal fusion models for PhytoQ Track A & Track B."""

from __future__ import annotations

from typing import Optional

import torch
import torch.nn as nn
import torch.nn.functional as F

from src.models.quantum_layers import QuantumEnhancedAttentionBlock


class WeatherSequenceEncoder(nn.Module):
    """Causal 1D-Conv downsampling + GRU + temporal attention pooling over hourly meteorology."""

    def __init__(self, in_channels: int = 11, hidden_dim: int = 48, dropout: float = 0.25) -> None:
        super().__init__()
        self.stem = nn.Sequential(
            nn.Conv1d(in_channels, hidden_dim, kernel_size=6, stride=4, padding=2),
            nn.BatchNorm1d(hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout * 0.5),
            nn.Conv1d(hidden_dim, hidden_dim, kernel_size=4, stride=2, padding=1),
            nn.BatchNorm1d(hidden_dim),
            nn.GELU(),
        )
        self.gru = nn.GRU(
            input_size=hidden_dim,
            hidden_size=hidden_dim,
            num_layers=1,
            batch_first=True,
            bidirectional=False,
        )
        self.attn_score = nn.Linear(hidden_dim, 1)
        self.norm = nn.LayerNorm(hidden_dim)
        self.drop = nn.Dropout(dropout)

    def forward(self, w_seq: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """w_seq: `(B, T, C)` -> returns `(summary_vec (B, H), attn_weights (B, T'))`."""
        x = w_seq.transpose(1, 2)  # (B, C, T)
        h = self.stem(x).transpose(1, 2)  # (B, T', H)
        h_seq, _ = self.gru(h)
        scores = self.attn_score(h_seq).squeeze(-1)  # (B, T')
        weights = F.softmax(scores, dim=-1)
        pooled = torch.sum(h_seq * weights.unsqueeze(-1), dim=1)
        return self.drop(self.norm(pooled)), weights


class LightLeafCNN(nn.Module):
    """Compact aspect-preserving CNN for elongated `(96, 384)` leaf-masked RGB crops.

    Keeps spatial feature maps in `last_feat_map` for downstream Grad-CAM inspection.
    """

    def __init__(self, out_dim: int = 64, dropout: float = 0.2) -> None:
        super().__init__()
        self.block1 = nn.Sequential(
            nn.Conv2d(3, 16, kernel_size=5, stride=2, padding=2),
            nn.BatchNorm2d(16),
            nn.GELU(),
        )
        self.block2 = nn.Sequential(
            nn.Conv2d(16, 32, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(32),
            nn.GELU(),
        )
        self.block3 = nn.Sequential(
            nn.Conv2d(32, 64, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(64),
            nn.GELU(),
        )
        self.block4 = nn.Sequential(
            nn.Conv2d(64, out_dim, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm2d(out_dim),
            nn.GELU(),
        )
        self.drop = nn.Dropout(dropout)

    def forward_features(self, img: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        h = self.block1(img)
        h = self.block2(h)
        h = self.block3(h)
        fmap = self.block4(h)  # (B, D, 6, 24)
        pooled_mean = fmap.mean(dim=(-2, -1))
        pooled_max = fmap.amax(dim=(-2, -1))
        emb = self.drop(0.5 * (pooled_mean + pooled_max))
        return emb, fmap

    def forward(self, img: torch.Tensor) -> torch.Tensor:
        emb, _ = self.forward_features(img)
        return emb


class TemporalSequenceHead(nn.Module):
    """Aggregates K causal frame embeddings `(B, K, D)` with dt_days & valid mask."""

    def __init__(self, feat_dim: int = 64, dropout: float = 0.2) -> None:
        super().__init__()
        self.dt_embed = nn.Linear(1, feat_dim)
        self.gru = nn.GRU(feat_dim, feat_dim, num_layers=1, batch_first=True)
        self.attn = nn.Linear(feat_dim, 1)
        self.norm = nn.LayerNorm(feat_dim)
        self.drop = nn.Dropout(dropout)

    def forward(
        self,
        frame_feats: torch.Tensor,
        dt_days: torch.Tensor,
        valid_mask: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        # dt_days: (B, K) <= 0.0; valid_mask: (B, K)
        h = frame_feats + self.dt_embed(dt_days.unsqueeze(-1))
        h_seq, _ = self.gru(h)
        scores = self.attn(h_seq).squeeze(-1)
        scores = scores.masked_fill(valid_mask <= 0.0, -1e9)
        w = F.softmax(scores, dim=-1)
        pooled = torch.sum(h_seq * w.unsqueeze(-1), dim=1)
        # Concatenate residual with final t0 frame representation
        t0_feat = frame_feats[:, -1, :]
        out = self.drop(self.norm(0.5 * (pooled + t0_feat)))
        return out, w


class WeatherOnlyNet(nn.Module):
    """E1 Weather-only deep temporal network."""

    def __init__(self, in_channels: int = 11, hidden_dim: int = 48, dropout: float = 0.25) -> None:
        super().__init__()
        self.encoder = WeatherSequenceEncoder(in_channels=in_channels, hidden_dim=hidden_dim, dropout=dropout)
        self.head = nn.Linear(hidden_dim, 1)

    def forward(self, w_seq: torch.Tensor) -> torch.Tensor:
        h, _ = self.encoder(w_seq)
        return self.head(h).squeeze(-1)


class RGBPrecomputedNet(nn.Module):
    """E2 Visual baseline operating on frozen multi-scale RGB or ResNet-18 sequence embeddings."""

    def __init__(self, in_dim: int = 512, hidden_dim: int = 64, use_sequence: bool = True, dropout: float = 0.25) -> None:
        super().__init__()
        self.use_sequence = use_sequence
        self.proj = nn.Sequential(
            nn.Linear(in_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
        )
        if use_sequence:
            self.seq_agg = TemporalSequenceHead(feat_dim=hidden_dim, dropout=dropout)
        self.head = nn.Linear(hidden_dim, 1)

    def forward(
        self,
        rgb_seq: torch.Tensor,
        dt_days: torch.Tensor,
        valid_mask: torch.Tensor,
    ) -> torch.Tensor:
        # rgb_seq: (B, K, D_raw)
        b, k, d = rgb_seq.shape
        h = self.proj(rgb_seq.reshape(b * k, d)).reshape(b, k, -1)
        if self.use_sequence:
            z, _ = self.seq_agg(h, dt_days, valid_mask)
        else:
            z = h[:, -1, :]
        return self.head(z).squeeze(-1)


class RGBEndToEndCNNNet(nn.Module):
    """End-to-end LightLeafCNN on `(B, 3, 96, 384)` t0 leaf images (+ optional grad-cam)."""

    def __init__(self, hidden_dim: int = 64, dropout: float = 0.25) -> None:
        super().__init__()
        self.cnn = LightLeafCNN(out_dim=hidden_dim, dropout=dropout)
        self.head = nn.Linear(hidden_dim, 1)

    def forward(self, img_t0: torch.Tensor) -> torch.Tensor:
        z = self.cnn(img_t0)
        return self.head(z).squeeze(-1)


class MultimodalConcatNet(nn.Module):
    """E4 Classical concatenation / gated MLP fusion over weather seq + RGB seq + metadata."""

    def __init__(
        self,
        weather_channels: int = 11,
        rgb_dim: int = 512,
        meta_dim: int = 20,
        hidden_dim: int = 48,
        dropout: float = 0.25,
    ) -> None:
        super().__init__()
        self.w_enc = WeatherSequenceEncoder(weather_channels, hidden_dim=hidden_dim, dropout=dropout)
        self.v_proj = nn.Sequential(nn.Linear(rgb_dim, hidden_dim), nn.LayerNorm(hidden_dim), nn.GELU())
        self.v_seq = TemporalSequenceHead(feat_dim=hidden_dim, dropout=dropout)
        self.m_proj = nn.Sequential(nn.Linear(meta_dim, 16), nn.LayerNorm(16), nn.GELU())
        self.fusion = nn.Sequential(
            nn.Linear(hidden_dim * 2 + 16, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, 1),
        )

    def forward(
        self,
        w_seq: torch.Tensor,
        rgb_seq: torch.Tensor,
        dt_days: torch.Tensor,
        valid_mask: torch.Tensor,
        meta: torch.Tensor,
    ) -> torch.Tensor:
        zw, _ = self.w_enc(w_seq)
        b, k, d = rgb_seq.shape
        zv_frames = self.v_proj(rgb_seq.reshape(b * k, d)).reshape(b, k, -1)
        zv, _ = self.v_seq(zv_frames, dt_days, valid_mask)
        zm = self.m_proj(meta)
        return self.fusion(torch.cat([zw, zv, zm], dim=-1)).squeeze(-1)


class MultimodalTokenAttentionNet(nn.Module):
    """Shared architecture for E5 (Classical Attention) vs E6 (Quantum Variational Attention).

    Projects Weather, Visual Sequence, Visual-t0-Delta, and Metadata into exact bottleneck
    tokens of dimension `d_bot = n_qubits`, runs either Classical or Quantum Attention
    over the multimodal tokens, and classifies disease emergence risk cleanly.
    """

    def __init__(
        self,
        weather_channels: int = 11,
        rgb_dim: int = 512,
        meta_dim: int = 20,
        enc_hidden: int = 48,
        d_bot: int = 4,
        n_layers: int = 2,
        use_quantum: bool = False,
        reupload: bool = True,
        dropout: float = 0.25,
        entanglement: str = "ring",
    ) -> None:
        super().__init__()
        self.d_bot = d_bot
        self.use_quantum = use_quantum

        self.w_enc = WeatherSequenceEncoder(weather_channels, hidden_dim=enc_hidden, dropout=dropout)
        self.v_proj = nn.Sequential(nn.Linear(rgb_dim, enc_hidden), nn.LayerNorm(enc_hidden), nn.GELU())
        self.v_seq = TemporalSequenceHead(feat_dim=enc_hidden, dropout=dropout)
        self.m_proj = nn.Sequential(nn.Linear(meta_dim, enc_hidden), nn.LayerNorm(enc_hidden), nn.GELU())

        # Tokenize into 4 aligned domain tokens of exact bottleneck width d_bot:
        # [weather_summary, rgb_temporal_summary, rgb_t0_latest, metadata_context]
        self.tok_w = nn.Linear(enc_hidden, d_bot)
        self.tok_v_seq = nn.Linear(enc_hidden, d_bot)
        self.tok_v_t0 = nn.Linear(enc_hidden, d_bot)
        self.tok_meta = nn.Linear(enc_hidden, d_bot)

        self.attn_block = QuantumEnhancedAttentionBlock(
            d_model=d_bot,
            n_layers=n_layers,
            dropout=dropout * 0.5,
            use_quantum=use_quantum,
            reupload=reupload,
            entanglement=entanglement,
        )
        self.head = nn.Sequential(
            nn.Linear(d_bot * 4, 16),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(16, 1),
        )

    def forward(
        self,
        w_seq: torch.Tensor,
        rgb_seq: torch.Tensor,
        dt_days: torch.Tensor,
        valid_mask: torch.Tensor,
        meta: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        zw, _ = self.w_enc(w_seq)
        b, k, d = rgb_seq.shape
        zv_frames = self.v_proj(rgb_seq.reshape(b * k, d)).reshape(b, k, -1)
        zv, _ = self.v_seq(zv_frames, dt_days, valid_mask)
        zv_t0 = zv_frames[:, -1, :]
        zm = self.m_proj(meta)

        tokens = torch.stack(
            [
                self.tok_w(zw),
                self.tok_v_seq(zv),
                self.tok_v_t0(zv_t0),
                self.tok_meta(zm),
            ],
            dim=1,
        )  # (B, 4, d_bot)
        updated, attn = self.attn_block(tokens)
        logits = self.head(updated.reshape(b, -1)).squeeze(-1)
        return logits, attn


class TrackBSequenceAttentionNet(nn.Module):
    """Matched temporal E5 (Classical) vs E6 (Quantum) attention network for Track B IoT."""

    def __init__(
        self,
        in_channels: int,
        seq_len: int,
        d_bot: int = 4,
        n_layers: int = 2,
        use_quantum: bool = False,
        dropout: float = 0.2,
        token_stride: int = 1,
    ) -> None:
        super().__init__()
        self.token_stride = max(1, int(token_stride))
        n_tok = max(1, seq_len // self.token_stride)
        self.stem = nn.Sequential(
            nn.Linear(in_channels, 24),
            nn.LayerNorm(24),
            nn.GELU(),
            nn.Dropout(dropout),
        )
        self.gru = nn.GRU(24, 24, num_layers=1, batch_first=True)
        self.to_tokens = nn.Linear(24, d_bot)
        self.pos_emb = nn.Parameter(0.05 * torch.randn(1, n_tok, d_bot))
        self.attn_block = QuantumEnhancedAttentionBlock(
            d_model=d_bot,
            n_layers=n_layers,
            dropout=dropout * 0.5,
            use_quantum=use_quantum,
            reupload=True,
        )
        self.head = nn.Sequential(
            nn.Linear(d_bot * 2, 16),
            nn.GELU(),
            nn.Linear(16, 1),
        )

    def forward(self, x_seq: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        h, _ = self.gru(self.stem(x_seq))
        toks = self.to_tokens(h)
        if self.token_stride > 1:
            # Pool non-overlapping temporal blocks (e.g. 24h -> 4 x 6h diurnal tokens)
            toks = F.avg_pool1d(toks.transpose(1, 2), kernel_size=self.token_stride, stride=self.token_stride).transpose(1, 2)
        toks = toks + self.pos_emb[:, : toks.size(1), :]
        updated, attn = self.attn_block(toks)
        pooled = torch.cat([updated.mean(dim=1), updated[:, -1, :]], dim=-1)
        return self.head(pooled).squeeze(-1), attn
