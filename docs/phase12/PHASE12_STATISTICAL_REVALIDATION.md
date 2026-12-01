# PhytoQ Phase 12 — Independent Statistical Power Revalidation

**Audited Code:** [power_revalidation.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/statistics/power_revalidation.py)  
**Audited Table:** [POWER_SIMULATION_RESULTS.csv](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase11/POWER_SIMULATION_RESULTS.csv)

---

## 1. Critical Methodological Defect Found in Phase 11 Simulation (**P12-D6**)

Independent inspection and re-simulation (`n_sim = 1,000` per cell, AR(1) spatial correlation `rho = 0.30` within blocks, `sigma_season = 0.25`, `sigma_block = 0.20`, `sigma_eps = 0.50`, `alpha = 0.05`) uncovered a major discrepancy in `simulate_power_suite`:
1. **Interaction Contrast Mis-Specification:** Phase 11's `power_interaction_contrast` tested `y_arr[m_t2 & (c_arr >= 3)]` vs. `y_arr[m_t2 & (c_arr < 3)]` — a **two-group simple cultivar effect within `t == 2`**, NOT the **2×2 cultivar × treatment interaction** `(t2 - t0)_{cul>=3} - (t2 - t0)_{cul<3}`. Because a 2×2 interaction contrast has variance $4\sigma^2/n_{\text{cell}}$ (twice that of a two-group difference), Phase 11 **overestimated interaction power by ~25 percentage points**.
2. **Unadjusted Block/Season Pooling:** Although commented `# one-way adjusted within-block via OLS residuals`, `simulate_power_suite` ran unadjusted `stats.ttest_ind(g_t2, g_t0, equal_var=False)` without removing block or season effects, slightly underestimating main treatment power.

---

## 2. Side-by-Side Comparison: Phase 11 Claimed vs. Independent Block-Adjusted OLS (`n_sim = 1,000`)

*(Experimental unit: `plot` within `block × season`; observational unit: plot-level mean across 6 focal leaves; model: OLS with `(seasons*blocks - 1)` block-season fixed effects + cultivar-group + treatment + 2×2 interaction; `eff_trt = 0.40 SD`, `eff_int = 0.50 SD`)*

| Blocks | Seasons | Missing Rate | Phase 11 `trt_unadj` | Independent `trt_unadj` | Phase 11 `power_interaction_contrast` | Independent `true_2x2_int` (± MC SE) |
|---:|---:|---:|---:|---:|---:|---|
| 3 | 1 | 0.0 | 0.9325 | **1.0000** (int=0: 0.7020) | 0.3925 | **0.2580 ± 0.0138** |
| 3 | 2 | 0.0 | 1.0000 | **1.0000** (int=0: 0.9580) | 0.7225 | **0.4560 ± 0.0158** |
| 3 | 2 | 0.1 | 0.9950 | **1.0000** (int=0: 0.9370) | 0.6400 | **0.4460 ± 0.0157** |
| 4 | 1 | 0.0 | 0.9900 | **1.0000** (int=0: 0.8260) | 0.5075 | **0.3140 ± 0.0147** |
| 4 | 2 | 0.0 | 1.0000 | **1.0000** (int=0: 0.9910) | **0.8400** | **0.5860 ± 0.0156** |
| 4 | 2 | 0.1 | 1.0000 | **1.0000** (int=0: 0.9720) | **0.8000** | **0.5400 ± 0.0158** |

*(When `eff_int = 0.0`, Type I error for `true_2x2_int` remained controlled at `0.0310–0.0440` across all cells.)*

---

## 3. Revised Statistical Conclusion
1. **Main Treatment Effects (`0.40 SD`, `eff_int = 0.0`):** `3` blocks × `2` seasons (`54` plots/season) already achieves `0.9580` unadjusted (`0.8840` Holm-3) power, and `4` blocks × `2` seasons achieves `0.9910` (`0.9620` Holm-3), even under AR(1) spatial correlation.
2. **True 2×2 Cultivar × Treatment Interactions (`0.50 SD`):** **Neither 3 blocks (`0.4560`) nor 4 blocks (`0.5860`) over 2 seasons achieves `0.80` power** for a `0.50 SD` 2×2 interaction. Phase 11's claim that 4 blocks × 2 seasons achieves `0.84` interaction power is **refuted** by independent block-adjusted OLS simulation.
