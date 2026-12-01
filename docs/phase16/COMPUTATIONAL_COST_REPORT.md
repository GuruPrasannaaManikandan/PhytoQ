# Phase 16 — Computational Cost Report

**Source:** `runs/final_phase16/deep_learning/deep_quantum_primary_s0_test.csv` & `qml_ablations.csv` (CPU: `Intel64 Family 6 Model 151 Stepping 2`, PyTorch `2.15.0+cpu`, PennyLane `0.45.1` `default.qubit`)

| Model | Horizon | Params | Training Time (s) | Inference (ms/sample) |
|---|---|---:|---:|---:|
| `E2_rgb_resnet_t0` | H3 | Cached head | 0.85 | — |
| `E2_rgb_resnet_seq4` | H3 | Cached seq head | 2.42 | — |
| `E5_matched_cattn_4d` | H3 | 68,507 | 21.90 (`16.4–17.2` in QML bench) | 0.28–0.32 |
| `E6_quantum_attn_4q` | H3 | 68,475 | 36.90 (`29.2–37.4` in QML bench) | 0.68–0.70 |
| `E5_matched_cattn_6d` | H5 | — | 52.22 | — |
| `E6_quantum_attn_6q` | H5 | — | 139.40 | — |
| `E2_rgb_lightcnn_e2e` | H3 | E2E CNN | 67.72 | — |

**Finding:** Classical simulation of `4`-qubit and `6`-qubit VQCs (`90,560–117,728` QNode token evaluations) increases training runtime `~1.7–2.7×` and per-sample inference latency `~2.4×` relative to parameter-matched classical attention with equivalent accuracy.
