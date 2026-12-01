# Gradient and Differentiability Audit (`docs/ultimate_audit/MODEL_AUDIT/GRADIENT_AND_DIFFERENTIABILITY_AUDIT.md`)

All 7 PyTorch/PennyLane architectures (`WeatherOnlyNet`, `RGBPrecomputedNet`, `RGBEndToEndCNNNet`, `MultimodalConcatNet`, `E5_MatchedCAttn_4d`, `E6_QuantumAttn_4q`, `TrackB_QAttn_4q`) passed forward + `loss.backward()` execution with non-zero, finite gradients (`grad_nonzero_finite = True`) on CPU `default.qubit` (`diff_method="backprop"`).
