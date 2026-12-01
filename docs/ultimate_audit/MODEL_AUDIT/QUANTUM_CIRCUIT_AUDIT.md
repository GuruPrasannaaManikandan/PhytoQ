# Quantum Circuit Audit (`docs/ultimate_audit/MODEL_AUDIT/QUANTUM_CIRCUIT_AUDIT.md`)

- **Implementation:** `VariationalQuantumTransform` (`src/models/quantum_layers.py`).
- **Device & Differentiation:** PennyLane `qml.device("default.qubit", wires=n_qubits)` with `diff_method="backprop"` and `interface="torch"` (classical statevector simulation, **no physical QPU**).
- **Mathematical Form:** Given input token $x \in \mathbb{R}^d$, angle encoding computes $\theta = \pi \tanh(x \odot s + b)$. For $L = 2$ layers: data re-uploading applies $R_X(\theta_i)$ on wire $i$, followed by trainable $R_Y(\phi_{l,i,0}) R_Z(\phi_{l,i,1})$ and `CNOT` entanglement (`ring`, `linear`, or `none`), returning $\langle Z_i \rangle \in [-1, 1]$.
- **Matched Classical Control (`MatchedClassicalTransform`):** Matches parameter count (`68,507` vs. `68,475` at `4d`/`4q`) using residual `tanh(W x + x)` layers.
- **Quantum Advantage Status:** **Not demonstrated.** Across `12` paired comparisons, `E6` showed no statistically significant advantage over `E5` while incurring `1.7–2.7×` higher CPU simulation runtime.
