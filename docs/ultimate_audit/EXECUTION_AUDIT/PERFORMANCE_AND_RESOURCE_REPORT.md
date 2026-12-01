# Performance and Resource Report (`docs/ultimate_audit/EXECUTION_AUDIT/PERFORMANCE_AND_RESOURCE_REPORT.md`)

- **CPU Simulation Overhead:** On `default.qubit` (`diff_method="backprop"`), `E6_4q` averages `36.9 s` training (`0.79 ms/sample` inference at `H3`) vs. `21.9 s` (`0.47 ms/sample`) for `E5_4d`; at `H5`, `E6_6q` requires `139.4 s` vs. `52.2 s` for `E5_6d` (`1.7–2.7×` overhead).
- **Smoke Pipeline:** `7.89 s` total wall-clock.
- **Full `pytest` Suite (`97` tests):** `~150–230 s` on 20-core CPU (`CUDA: False`).
