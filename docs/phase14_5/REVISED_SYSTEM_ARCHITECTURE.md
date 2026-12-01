# Phase 14.5 — Revised Software-Only System Architecture

```mermaid
flowchart LR
    A["Track A: ETH SympAtique RGB + Masks (72 plots, 260 leaves, 1,628 origins)"] --> C["Causal Sequence & Feature Pipeline (t < t0 for weather, t <= t0 for RGB)"]
    B["Track A: MeteoSwiss KLO + ETH Weather (336h / 14d causal windows)"] --> C
    C --> D["Classical ML Baselines (LogReg, Ridge, RF, GBDT)"]
    C --> E["Deep Temporal & Multimodal Fusion (ResNet18, GRU, LSTM, CrossAttn)"]
    C --> F["Hybrid Quantum-Classical (PennyLane default.qubit VQC / QuantumAttn)"]
    D --> G["Evaluation, Calibration, Bootstrap CIs, Robustness & Interpretability"]
    E --> G
    F --> G
    H["Track B: Isolated IoT Benchmarks (AgriDataValue, Lecce)"] --> G
```
