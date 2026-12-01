# Robustness Audit (`docs/ultimate_audit/EXPERIMENT_AUDIT/ROBUSTNESS_AUDIT.md`)

Evaluated via `runs/final_phase16/robustness/window_and_noise.csv` (`36` rows) and `runs/final_phase16/ablations/image_geometry.csv` (`48` rows) covering Gaussian weather noise perturbations, lookback window variations (`7 d` vs. `14 d`), and image aspect-ratio/geometry ablations. Preserves all negative sensitivity findings transparently.
