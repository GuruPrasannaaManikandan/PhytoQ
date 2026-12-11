# Lesson 1: From a bit to one qubit of the PhytoQ circuit

Goal: by the end of this lesson you can explain what happens to **one number** on **one qubit** in `VariationalQuantumTransform` (src/models/quantum_layers.py:23). Entanglement (CNOT) is Lesson 2.

## 1. Bit vs qubit
- A classical bit is 0 or 1.
- A qubit's state is a 2-entry vector of complex numbers, |ψ⟩ = α|0⟩ + β|1⟩, with |α|² + |β|² = 1.
- **Measurement** gives 0 with probability |α|² and 1 with probability |β|². After measurement you only get a 0 or a 1. The amplitudes are never observed directly.
- **Superposition** just means both α and β are non-zero. It does **not** mean "computes both answers at once" in any way you can read out.
- **n qubits** have 2ⁿ amplitudes. PhytoQ's 4 qubits have 16 complex numbers. A laptop simulates that instantly. Simulation only becomes hard at roughly 40–50 qubits.

## 2. Gates are rotations
A gate is a 2×2 unitary matrix (it preserves length). Picture the qubit as an arrow on a sphere (the Bloch sphere): |0⟩ at the north pole, |1⟩ at the south pole.
- RX(a) rotates by angle a around the X axis:
  RX(a) = [[cos(a/2), −i·sin(a/2)], [−i·sin(a/2), cos(a/2)]]
- RY(θ) rotates around Y. RZ(φ) rotates around Z.
- A **parameterized** gate is one whose angle is a number we choose. If we *learn* that angle by gradient descent, it is a **trainable weight**, exactly like a neural-network weight.

## 3. Measurement → a number: the expectation value ⟨Z⟩
PauliZ assigns +1 to outcome 0 and −1 to outcome 1. Its average is
⟨Z⟩ = (+1)·P(0) + (−1)·P(1) = P(0) − P(1), which always lies in [−1, +1].

For a qubit starting in |0⟩ and rotated by RX(a):
P(0) = cos²(a/2), P(1) = sin²(a/2), so **⟨Z⟩ = cos(a)**.

Verified by running PennyLane in this repo:

| a | ⟨Z⟩ | P(0) | P(1) |
|---|---|---|---|
| 0 | +1.000 | 1.00 | 0.00 |
| π/3 | +0.500 | 0.75 | 0.25 |
| π/2 | 0.000 | 0.50 | 0.50 |
| 2π/3 | −0.500 | 0.25 | 0.75 |
| π | −1.000 | 0.00 | 1.00 |

On real hardware ⟨Z⟩ is *estimated* from many repeated runs ("shots"). PhytoQ uses `default.qubit`, an exact state-vector simulator, so ⟨Z⟩ is computed exactly with no shot noise. **This is simulation, not quantum hardware.**

## 4. The PhytoQ pipeline for one number on one qubit
Code: quantum_layers.py:77 and :55-69.
1. Feature x (one coordinate of a 4-d token).
2. Angle encoding: a = π · tanh(s·x + b). s and b are trainable, and the angle lands in (−π, π).
3. RX(a): the data enters the circuit (**angle encoding**).
4. RY(θ₁), RZ(θ₂): trainable rotations (the "variational" part).
5. CNOT ring: mixes the qubits (Lesson 2).
6. Repeat steps 3–5 a second time. Re-applying RX(a) is called **data re-uploading**, and it lets the output depend on cos(2a)-type frequencies, not just cos(a).
7. Read out ⟨Z⟩ ∈ [−1, 1]. That number goes back into PyTorch as an ordinary feature.

The real circuit, drawn by PennyLane for the token x = [0.8, −1.2, 0.1, 2.5]:
```
0: ──RX(2.1)───RY(-0.1)──RZ(-0.1)─╭●───────╭X──RX(2.1)───RY(0.0)──RZ(-0.1)─╭●───────╭X─┤  <Z>
1: ──RX(-2.6)──RY(-0.0)──RZ(-0.0)─╰X─╭●────│───RX(-2.6)──RY(0.0)──RZ(0.0)──╰X─╭●────│──┤  <Z>
2: ──RX(0.3)───RY(0.1)───RZ(0.1)─────╰X─╭●─│───RX(0.3)───RY(0.0)──RZ(0.1)─────╰X─╭●─│──┤  <Z>
3: ──RX(3.1)───RY(-0.0)──RZ(-0.2)───────╰X─╰●──RX(3.1)───RY(0.1)──RZ(-0.0)───────╰X─╰●─┤  <Z>
```
Output: ⟨Z⟩ = [−0.337, 0.293, 0.318, 0.292]. The tensor shape goes (1, 4) → (1, 4).

## 5. Vocabulary map
| Term | Meaning in PhytoQ |
|---|---|
| Parameterized quantum circuit (PQC) | the `_circuit` function, whose gate angles are numbers |
| Variational quantum circuit (VQC) | a PQC whose angles θ are trained by gradient descent |
| Quantum neural network / hybrid layer | the VQC used as one layer inside a PyTorch model |
| Simulator | `default.qubit`: exact linear algebra on the 16-amplitude state |
| backprop diff method | PyTorch autograd differentiates through the simulator's matrix math (only possible in simulation; hardware would need parameter-shift) |

## 6. Observation for the audit
Feature x = 2.5 gives angle 3.10 ≈ π. Here tanh is **saturated**: its slope is near 0, so the gradient through the encoding almost vanishes. Inputs come from a LayerNorm, so most values are around ±2. This is one candidate cause for the E6 seed-2026 collapse (F16), to test in Batch 4.

## Quiz (answer before reading on)
1. A qubit gives P(0) = 0.9. What is ⟨Z⟩?
2. In PhytoQ, which gate puts the *data* into the circuit, and which gates hold the *trainable weights*?
3. Why can the circuit's output never be 5.0?
4. Is "the quantum model explores all possibilities at once thanks to superposition" a correct description of why E6 could help? Explain.
5. Why does `diff_method="backprop"` work here, but would not work on a real quantum computer?

## Answer key (read after trying)
1. ⟨Z⟩ = P(0) − P(1) = 0.9 − 0.1 = **0.8**.
2. **RX(a)** carries the data (a = π·tanh(s·x + b)). **RY(θ) and RZ(θ)** carry the trainable weights. s and b are also trainable, but they act on the classical side before the circuit.
3. Each output is an expectation of Z, whose eigenvalues are ±1. An average of ±1 values always lies in [−1, 1]. The layer after it (W_q, W_k, W_o) can rescale it, though.
4. **No.** Measurement gives a single outcome. ⟨Z⟩ is a smooth trigonometric function of the inputs, and any 4-qubit circuit like this is computed exactly by a classical simulator (16 amplitudes). Any benefit would have to come from the *inductive bias* (the kind of function the circuit represents), not from "exploring all possibilities". The experiments found no such benefit.
5. In simulation, every amplitude is an ordinary complex number held in PyTorch tensors, so autograd can differentiate the matrix products. A real device only returns measurement samples, so there is no computation graph to differentiate. You estimate gradients with the **parameter-shift rule**: ∂⟨Z⟩/∂θ = ½[⟨Z⟩(θ + π/2) − ⟨Z⟩(θ − π/2)] for rotation gates (Mitarai et al., 2018). That costs 2 extra circuit runs per parameter, each with many shots.
