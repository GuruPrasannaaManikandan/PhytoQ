"""recovery_v2 Stage B1: numerical audit of the v1 quantum attention block and the v2 survival VQC head (no data, no training).
  1. dead parameters: zero-gradient / zero-Jacobian parameter directions (local identifiability = Jacobian rank)
  2. input degrees of freedom reaching the v1 circuit after LayerNorm (Jacobian rank of circuit angles w.r.t. tokens)
  3. gate counts and depth of each circuit
Output: runs/recovery_v2/stageB1/stageB1_circuit_audit.json
"""
from pathlib import Path
import sys, json
import numpy as np, torch
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
torch.set_default_dtype(torch.float64)
from src.models.quantum_layers import QuantumEnhancedAttentionBlock, VariationalQuantumTransform, count_trainable_params
from src.recovery_v2.quantum_surv import Head, vqc_expz
OUT = ROOT / "runs/recovery_v2/stageB1"; OUT.mkdir(parents=True, exist_ok=True)
res = {}
g = torch.Generator().manual_seed(20261211)

def jac_rank(f, params, n=256, tol=1e-8):
    """Rank of d f(x_i) / d params stacked over n inputs (local number of identifiable parameter directions)."""
    flat = torch.cat([p.detach().reshape(-1) for p in params]); sizes = [p.numel() for p in params]
    def F(v):
        chunks = torch.split(v, sizes); return f([c.reshape(p.shape) for c, p in zip(chunks, params)]).reshape(-1)
    J = torch.autograd.functional.jacobian(F, flat)
    s = torch.linalg.svdvals(J); return int((s > tol * s[0]).sum()), int(flat.numel()), s.numpy()

# --- v2 survival VQC head: parameters s, c (4+4), theta (2x4x2), readout w (4)
h = Head("vqc", 4, seed=20261211); x = torch.randn(512, 4, generator=g); w = torch.randn(4, generator=g)
def f_head(ps):
    s, c, th, ww = ps
    a = np.pi * torch.tanh(x * s + c); return vqc_expz(a, th) @ ww
r, n, sv = jac_rank(f_head, [h.s, h.c, h.theta, w])
res["v2_head_scalar_output"] = dict(n_params_created=n, jacobian_rank=r, note="s,c,theta(16 incl. 4 last-layer RZ),readout")
def f_theta(ps):
    return vqc_expz(np.pi * torch.tanh(x), ps[0])
r, n, sv = jac_rank(f_theta, [h.theta])
res["v2_circuit_theta_only_vector_output"] = dict(n_params=n, jacobian_rank=r)
# which theta directions are dead
th = h.theta.detach().clone().requires_grad_(True); vqc_expz(np.pi * torch.tanh(x), th).sum().backward()
res["v2_theta_grad_abs_by_entry"] = th.grad.abs().numpy().round(8).tolist()

# --- v1 attention block (E6): LayerNorm(4) -> VQC on each token
torch.manual_seed(20261211)
blk = QuantumEnhancedAttentionBlock(d_model=4, n_layers=2, use_quantum=True).double().eval()
tok = torch.randn(64, 4, 4, generator=g)
xn = blk.norm1(tok)
res["v1_block"] = dict(trainable_params=count_trainable_params(blk),
                       q_transform_params=count_trainable_params(blk.q_transform), v_transform_params=count_trainable_params(blk.v_transform))
res["v1_layernorm_output_row_sum_max_abs"] = float(xn.sum(-1).abs().max())
res["v1_layernorm_output_row_var_mean"] = float(xn.var(-1, unbiased=False).mean())
# input DOF: Jacobian rank of LayerNorm output (per token) w.r.t. token input
J = torch.autograd.functional.jacobian(lambda t: blk.norm1(t), tok[0, 0])
res["v1_layernorm_jacobian_rank_per_token"] = int(torch.linalg.matrix_rank(J))
# dead parameters in v1 VQC (final-layer RZ) via gradient
vq = blk.q_transform; vq.zero_grad(); vq(xn.reshape(-1, 4)).sum().backward()
res["v1_vqc_theta_grad_abs"] = vq.theta.grad.abs().numpy().round(8).tolist()
# redundancy: LayerNorm affine (gamma,beta) followed by VQC in_scale/in_shift = two consecutive elementwise affine maps
res["v1_redundant_affine_note"] = "norm1 gamma/beta (8) precede per-transform in_scale/in_shift (8 each): consecutive elementwise affines; only one is identifiable per path"

# --- gate counts / depth (per circuit, n=4, L=2)
def counts(L=2, n=4, reupload=True, final_rz=False, ring=True):
    rx = n * (L if reupload else 1); ry = n * L; rz = n * L - (0 if final_rz else n); cnot = L * ((n - 1) + (1 if ring and n > 2 else 0))
    depth = L * (3 + n) - (0 if final_rz else 1)   # RX,RY,RZ single-qubit layers + sequential CNOT ring (n gates in series)
    return dict(RX=rx, RY=ry, RZ=rz, CNOT=cnot, total=rx + ry + rz + cnot, depth_upper_bound=depth)
res["gate_counts_v1_final_rz_true"] = counts(final_rz=True); res["gate_counts_v2_no_final_rz"] = counts()
json.dump(res, open(OUT / "stageB1_circuit_audit.json", "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if "grad_abs" not in k}, indent=1))
