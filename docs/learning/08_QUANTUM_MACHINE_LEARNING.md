# 08 — Quantum Machine Learning in PhytoQ

## 1. Classical Bits vs. Qubits & Statevectors
A classical bit is `0` or `1`. An $n$-qubit quantum state $|\psi\rangle \in \mathbb{C}^{2^n}$ is a complex unit vector in superposition across $2^n$ basis states (`16` amplitudes for `4` qubits, `64` for `6` qubits).

## 2. PhytoQ's Actual Circuit (`src/models/quantum_layers.py`)
`VariationalQuantumTransform` runs on PennyLane's **classical statevector simulator** (`qml.device("default.qubit", wires=n_qubits)` with `diff_method="backprop"` and `interface="torch"`):
1. **Input Encoding:** $\theta_i = \pi \tanh(x_i \cdot s_i + b_i)$.
2. **Data Re-Uploading (`n_layers = 2`):** Applies $R_X(\theta_i)$ on each wire $i$ in every layer.
3. **Trainable Rotations & Entanglement:** Applies $R_Y(\phi_{l,i,0}) R_Z(\phi_{l,i,1})$ followed by `CNOT` gates (`ring`, `linear`, or `none`).
4. **Measurement:** Returns Pauli-Z expectation values $\langle Z_i \rangle \in [-1, 1]$.

## 3. Why No Quantum Advantage Is Claimed
Matched against `MatchedClassicalTransform` (`68,507` vs. `68,475` params), `E6` showed **no statistically significant improvement** across `12` paired comparisons (raw `p = 0.10–0.95`, Holm `p = 1.000`) while taking `1.7–2.7×` longer on CPU.
