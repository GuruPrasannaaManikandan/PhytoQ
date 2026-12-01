# Phase 16 — Computational Robustness Analysis

**Source:** `runs/final_phase16/robustness/window_and_noise.csv` (`36` configurations)

All perturbations below are **computational robustness experiments**, not physical sensor validation:
- **Weather Lookback Window (`H3`, `WeatherGRU`, `noise_sigma=0.0`):** `72h` (`3d`) PR-AUC `0.4923–0.5394`; `168h` (`7d`) drops to `0.3906–0.4074`; `336h` (`14d`) stabilizes at `0.4949–0.5005` with lower ECE (`0.1657`).
- **Gaussian Sensor Noise & Missingness:** Increasing Gaussian noise on meteorological inputs and missing-modality drops (`modality_drop_ablations.csv`) degrade `Cohort_B` PR-AUC from `0.5406` (`Full`) to `0.4976` (`Drop_Weather`) and `0.4162` (`Drop_RGB`), demonstrating complementary resilience when both modalities are present.
