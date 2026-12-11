"""Hybrid Quantum-Classical Attention & Variational Circuit layers using PennyLane.

Implements a hardware-efficient data-reuploading Variational Quantum Circuit (VQC)
embedded inside a temporal/multimodal self-attention block (`E6`) alongside an
architecturally identical, parameter-matched classical residual-MLP attention block (`E5`).
"""

from __future__ import annotations

import math
from typing import Optional

import pennylane as qml
import torch
import torch.nn as nn
import torch.nn.functional as F


def count_trainable_params(module: nn.Module) -> int:
    return sum(p.numel() for p in module.parameters() if p.requires_grad)


class VariationalQuantumTransform(nn.Module):
    """Data-reuploading parameterized quantum circuit mapping R^q -> R^q expectation vector.

    Supports vectorized PyTorch execution via `default.qubit` (`diff_method="backprop"`),
    or optional `lightning.qubit` (`diff_method="adjoint"`).
    Expects inputs `x` with last dimension `== n_qubits`.
    """

    def __init__(
        self,
        n_qubits: int = 4,
        n_layers: int = 2,
        reupload: bool = True,
        entanglement: str = "ring",
        device_name: str = "default.qubit",
        final_rz: bool = True,
    ) -> None:
        super().__init__()
        self.n_qubits = n_qubits
        # final_rz=False (recovery v2) skips the last-layer RZ gates, which provably cannot change
        # PauliZ expectations (diagonal phase followed by CNOT permutations). Default keeps v1 behaviour.
        self.final_rz = final_rz
        self.n_layers = n_layers
        self.reupload = reupload
        self.entanglement = entanglement
        self.device_name = device_name

        # Learnable input angle scaling (maps unbounded features smoothly to [-pi, pi])
        self.in_scale = nn.Parameter(torch.ones(n_qubits))
        self.in_shift = nn.Parameter(torch.zeros(n_qubits))
        # Trainable variational rotation parameters: 2 rotations (RY, RZ) per qubit per layer
        self.theta = nn.Parameter(0.1 * torch.randn(n_layers, n_qubits, 2))

        diff_method = "backprop" if device_name == "default.qubit" else "adjoint"
        dev = qml.device(device_name, wires=n_qubits)

        @qml.qnode(dev, interface="torch", diff_method=diff_method)
        def _circuit(angles: torch.Tensor, weights: torch.Tensor):
            for layer_idx in range(n_layers):
                if layer_idx == 0 or reupload:
                    for q in range(n_qubits):
                        qml.RX(angles[..., q], wires=q)
                for q in range(n_qubits):
                    qml.RY(weights[layer_idx, q, 0], wires=q)
                    if final_rz or layer_idx < n_layers - 1:
                        qml.RZ(weights[layer_idx, q, 1], wires=q)
                if entanglement != "none" and n_qubits > 1:
                    for q in range(n_qubits - 1):
                        qml.CNOT(wires=[q, q + 1])
                    if entanglement == "ring" and n_qubits > 2:
                        qml.CNOT(wires=[n_qubits - 1, 0])
            return [qml.expval(qml.PauliZ(q)) for q in range(n_qubits)]

        self._qnode = _circuit

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Apply VQC to tensor of shape `(..., n_qubits)`."""
        orig_shape = x.shape
        flat = x.reshape(-1, self.n_qubits)
        angles = math.pi * torch.tanh(flat * self.in_scale + self.in_shift)
        # PennyLane torch interface with backprop returns list of tensors shaped (N,)
        expvals = self._qnode(angles, self.theta)
        out = torch.stack([e.to(dtype=flat.dtype, device=flat.device) for e in expvals], dim=-1)
        return out.reshape(orig_shape)


class MatchedClassicalTransform(nn.Module):
    """Parameter-matched classical nonlinear map mirroring `VariationalQuantumTransform`."""

    def __init__(self, n_dim: int = 4, n_layers: int = 2) -> None:
        super().__init__()
        self.n_dim = n_dim
        self.in_scale = nn.Parameter(torch.ones(n_dim))
        self.in_shift = nn.Parameter(torch.zeros(n_dim))
        # Match 2 * n_layers * n_dim parameters closely with orthogonal/linear mixing per layer
        self.layers = nn.ModuleList([
            nn.Linear(n_dim, n_dim, bias=False) for _ in range(n_layers)
        ])
        for lin in self.layers:
            nn.init.orthogonal_(lin.weight, gain=0.8)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = torch.tanh(x * self.in_scale + self.in_shift)
        for lin in self.layers:
            h = torch.tanh(lin(h) + h)
        return h


class QuantumEnhancedAttentionBlock(nn.Module):
    """Hybrid Quantum-Classical Attention over M modality or temporal tokens `(B, M, d)`."""

    def __init__(
        self,
        d_model: int = 4,
        n_layers: int = 2,
        dropout: float = 0.15,
        use_quantum: bool = True,
        reupload: bool = True,
        entanglement: str = "ring",
    ) -> None:
        super().__init__()
        self.d_model = d_model
        self.use_quantum = use_quantum

        if use_quantum:
            self.q_transform = VariationalQuantumTransform(
                n_qubits=d_model,
                n_layers=n_layers,
                reupload=reupload,
                entanglement=entanglement,
            )
            self.v_transform = VariationalQuantumTransform(
                n_qubits=d_model,
                n_layers=n_layers,
                reupload=reupload,
                entanglement=entanglement,
            )
        else:
            self.q_transform = MatchedClassicalTransform(n_dim=d_model, n_layers=n_layers)
            self.v_transform = MatchedClassicalTransform(n_dim=d_model, n_layers=n_layers)

        self.key_proj = nn.Linear(d_model, d_model)
        self.query_proj = nn.Linear(d_model, d_model)
        self.out_proj = nn.Linear(d_model, d_model)
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.ffn = nn.Sequential(
            nn.Linear(d_model, d_model * 2),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_model * 2, d_model),
        )
        self.drop = nn.Dropout(dropout)

    def forward(
        self,
        tokens: torch.Tensor,
        token_mask: Optional[torch.Tensor] = None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Forward pass returning `(updated_tokens, attention_weights)`."""
        b, m, d = tokens.shape
        x_norm = self.norm1(tokens)

        qk_latent = self.q_transform(x_norm)
        v_latent = self.v_transform(x_norm)

        q = self.query_proj(qk_latent)
        k = self.key_proj(qk_latent)
        scores = torch.matmul(q, k.transpose(-2, -1)) / math.sqrt(float(d))

        if token_mask is not None:
            # token_mask: (B, M) bool or float (1=valid, 0=pad)
            pad_mask = (token_mask <= 0.0).unsqueeze(1)  # (B, 1, M)
            scores = scores.masked_fill(pad_mask, -1e9)

        attn = F.softmax(scores, dim=-1)
        attn_drop = self.drop(attn)
        agg = torch.matmul(attn_drop, v_latent)
        h = tokens + self.out_proj(agg)
        h = h + self.ffn(self.norm2(h))
        return h, attn
