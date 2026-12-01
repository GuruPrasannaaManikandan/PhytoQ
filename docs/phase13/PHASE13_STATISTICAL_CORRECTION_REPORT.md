# PhytoQ Phase 13 — Statistical Power Correction Report (**P12-D6**)

**Corrected Module:** [power_revalidation.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/statistics/power_revalidation.py)  
**Phase 13 Simulation Output:** [PHASE13_POWER_SIMULATION_RESULTS.csv](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase13/PHASE13_POWER_SIMULATION_RESULTS.csv) (`84` scenarios, `n_sim = 500`)  
**Historical Phase 11 Output (Preserved Untouched):** [POWER_SIMULATION_RESULTS.csv](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase11/POWER_SIMULATION_RESULTS.csv)

---

## 1. Statistical Model & Definitions
- **Experimental Unit:** `plot` within `(season × block)` (`18` plots per block = `6` cultivars × `3` treatments). `108` or `144` plot-seasons are never treated as independent units.
- **Observational Unit:** Plot-level mean across `n_leaves = 6` focal leaves with intraclass correlation `icc = 0.30` ($\sigma_{\text{plot}}^2 + \sigma_{\text{leaf}}^2/6 = 0.50^2$), AR(1) spatial correlation $\rho_{\text{spatial}} = 0.30$ within blocks, random `season_eff ~ N(0, 0.25)`, and random `blk_eff ~ N(0, 0.20)`.
- **Linear Model:** Block-season-adjusted OLS `y ~ block_season_dummies + cult_hi + t1 + t2 + cult_hi*t1 + cult_hi*t2`, testing:
  1. Main treatment contrast `(t2 - t0)` averaged across cultivar groups (`power_trt_unadj`, `power_trt_holm3`).
  2. **True 2×2 cultivar × treatment interaction contrast** `(t2 - t0)_{cul>=3} - (t2 - t0)_{cul<3}` (`power_interaction_2x2`, with `mc_se_interaction` and analytical `analytical_interaction_2x2`).

## 2. Corrected Power Results & Analytical Cross-Check (`eff_trt=0.40`, `eff_int=0.50`, `n_sim=500`)

| Blocks | Seasons | Missing | `power_trt_unadj` | `power_trt_holm3` | `power_interaction_2x2` (± MC SE) | `analytical_interaction_2x2` | Phase 11 Claimed |
|---:|---:|---:|---:|---:|---|---:|---:|
| 3 | 1 | 0.0 | 0.9820 | 0.9480 | **0.2520 ± 0.0194** | 0.3119 | 0.3925 |
| 3 | 2 | 0.0 | 1.0000 | 1.0000 | **0.4460 ± 0.0222** | 0.5558 | 0.7225 |
| 3 | 2 | 0.1 | 1.0000 | 0.9980 | **0.4320 ± 0.0222** | 0.5120 | 0.6400 |
| 4 | 1 | 0.0 | 1.0000 | 0.9880 | **0.2840 ± 0.0202** | 0.3997 | 0.5075 |
| 4 | 2 | 0.0 | 1.0000 | 1.0000 | **0.5900 ± 0.0220** | 0.6814 | **0.8400** |
| 4 | 2 | 0.1 | 1.0000 | 1.0000 | **0.5360 ± 0.0223** | 0.6349 | **0.8000** |

*(When `eff_int = 0.0`, Type I error across all scenarios is `0.0260–0.0600`, centered near `0.05`. Interval-censored time-to-infection for `HR=2.0`, 2 seasons gives `0.7040` unadjusted / `0.5260` Holm-3 for 3 blocks vs. `0.7880` / `0.6580` for 4 blocks.)*

## 3. Scientific Interpretation
- **Main treatment effects (`0.40 SD`, `eff_int=0.0`):** `3` blocks × `2` seasons achieves `0.9580` unadjusted (`0.8660` Holm-3), and `4` blocks × `2` seasons achieves `0.9840` (`0.9520` Holm-3).
- **2×2 Cultivar × Treatment Interactions (`0.50 SD`):** Even `4` blocks × `2` seasons (`72` plots/season) achieves **`0.5900 ± 0.0220`** power (`0.5360` at 10% plot loss), **not** `0.8400` as Phase 11 reported. Detecting a `0.50 SD` 2×2 interaction at `>= 0.80` power would require `>= 6` blocks over `2` seasons or restricting confirmatory interaction testing to pre-specified high-contrast cultivar pairs (`>= 0.65–0.70 SD`).
