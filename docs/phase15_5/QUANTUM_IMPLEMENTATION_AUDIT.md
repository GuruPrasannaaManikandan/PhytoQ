# Phase 15.5 — Quantum Implementation Audit

**Audited Code:** [quantum_layers.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/models/quantum_layers.py) (`VariationalQuantumTransform` vs `MatchedClassicalTransform`)

- **Simulator & Device:** Uses PennyLane `default.qubit` (`diff_method="backprop"`), a **classical statevector simulator**, not physical quantum hardware.
- **Circuit Specification:** Configurable `n_qubits` (`4` or `6`), `n_layers` (`2`), `reupload=True/False` (`RX` angle encoding scaled via `pi * tanh(x * in_scale + in_shift)`), trainable `RY` + `RZ` rotations (`2 * n_qubits * n_layers` parameters), `ring` / `linear` / `none` `CNOT` entanglement, and `[qml.expval(qml.PauliZ(q))]` measurement.
- **Fairness & Parameter Parity:** Compared directly against parameter-matched `MatchedClassicalTransform` (`4d`, `6d`) and wider classical attention (`16d`, `32d`) under identical inputs, splits, and seeds.
- **Verdict:** Differentiable, deterministic under fixed seeds, and scientifically fair; shows **no predictive advantage** over parameter-matched classical attention.
