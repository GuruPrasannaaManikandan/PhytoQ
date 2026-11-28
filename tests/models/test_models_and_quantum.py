"""Automated tests for deep neural models, PennyLane VQC gradients, and determinism."""

import torch
import numpy as np

from src.models.deep_models import (
    MultimodalConcatNet,
    MultimodalTokenAttentionNet,
    RGBEndToEndCNNNet,
    RGBPrecomputedNet,
    TrackBSequenceAttentionNet,
    WeatherOnlyNet,
)
from src.models.quantum_layers import VariationalQuantumTransform, count_trainable_params


def test_vqc_forward_and_gradient_flow():
    torch.manual_seed(42)
    vqc = VariationalQuantumTransform(n_qubits=4, n_layers=2, reupload=True)
    x = torch.randn(6, 4, requires_grad=True)
    out = vqc(x)
    assert out.shape == (6, 4)
    assert torch.isfinite(out).all()
    assert float(out.detach().min()) >= -1.0001 and float(out.detach().max()) <= 1.0001

    loss = out.pow(2).sum()
    loss.backward()
    assert vqc.theta.grad is not None
    assert float(vqc.theta.grad.abs().sum()) > 1e-6


def test_matched_e5_vs_e6_parameter_budget():
    e5 = MultimodalTokenAttentionNet(weather_channels=11, rgb_dim=512, meta_dim=18, d_bot=4, use_quantum=False)
    e6 = MultimodalTokenAttentionNet(weather_channels=11, rgb_dim=512, meta_dim=18, d_bot=4, use_quantum=True)
    p5 = count_trainable_params(e5)
    p6 = count_trainable_params(e6)
    # Parameter counts must stay very close (within ~1% of total model size)
    assert abs(p5 - p6) <= 60, f"Parameter mismatch E5={p5} vs E6={p6}"


def test_track_a_deep_and_quantum_forward_shapes_and_determinism():
    b = 5
    w_seq = torch.randn(b, 336, 11)
    rgb_seq = torch.randn(b, 4, 512)
    dt_days = torch.tensor([[-3.0, -2.0, -1.0, 0.0]] * b, dtype=torch.float32)
    mask = torch.ones(b, 4)
    meta = torch.randn(b, 18)
    img = torch.randn(b, 3, 96, 384)

    w_net = WeatherOnlyNet(in_channels=11, hidden_dim=32)
    assert w_net(w_seq).shape == (b,)

    r_net = RGBPrecomputedNet(in_dim=512, hidden_dim=32, use_sequence=True)
    assert r_net(rgb_seq, dt_days, mask).shape == (b,)

    cnn = RGBEndToEndCNNNet(hidden_dim=32)
    assert cnn(img).shape == (b,)

    cat = MultimodalConcatNet(weather_channels=11, rgb_dim=512, meta_dim=18, hidden_dim=32)
    assert cat(w_seq, rgb_seq, dt_days, mask, meta).shape == (b,)

    torch.manual_seed(42)
    q_a = MultimodalTokenAttentionNet(weather_channels=11, rgb_dim=512, meta_dim=18, d_bot=4, use_quantum=True)
    q_a.eval()
    torch.manual_seed(42)
    q_b = MultimodalTokenAttentionNet(weather_channels=11, rgb_dim=512, meta_dim=18, d_bot=4, use_quantum=True)
    q_b.eval()
    with torch.no_grad():
        la, attn_a = q_a(w_seq, rgb_seq, dt_days, mask, meta)
        lb, _ = q_b(w_seq, rgb_seq, dt_days, mask, meta)
    assert la.shape == (b,) and attn_a.shape == (b, 4, 4)
    assert torch.allclose(la, lb, atol=1e-6)


def test_track_b_quantum_attention_shapes():
    mod = TrackBSequenceAttentionNet(in_channels=9, seq_len=14, d_bot=4, use_quantum=True)
    x = torch.randn(4, 14, 9)
    logits, attn = mod(x)
    assert logits.shape == (4,) and attn.shape == (4, 14, 14)
    assert torch.allclose(attn.sum(dim=-1), torch.ones(4, 14), atol=1e-5)
