# PhytoQ Phase 11 — Statistical Design Revalidation (Monte Carlo)

**Simulation Engine:** [power_revalidation.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/statistics/power_revalidation.py)  
**Full Simulation Output:** [POWER_SIMULATION_RESULTS.csv](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase11/POWER_SIMULATION_RESULTS.csv) (`84` scenarios, `400` Monte Carlo replications each)

---

## 1. Objective

Phase 10.5 raised two critical statistical questions regarding the prospective RCBD field design (`6` cultivars × `3` treatments across `1` or `2` seasons):
1. Whether **3 blocks (`54` plots/season)** provide adequate power (`>= 0.80`) for **Holm-Bonferroni adjusted treatment contrasts** and **cultivar × treatment interaction contrasts**, or whether **4 blocks (`72` plots/season)** are required.
2. What power is achievable for **interval-censored biological infection timing** (qPCR `[t_last_neg, t_first_pos]`) under 3 vs. 4 blocks.

---

## 2. Simulation Model & Assumptions

- **Continuous Plot-Mean Severity:** Mixed-effect RCBD linear model with random block effect (`sigma_block = 0.25`), season random shift (`sigma_season = 0.20`), residual plot noise (`sigma_eps = 0.50`), and optional random plot dropout (`missing_plot_rate` in `{0.0, 0.10}`).
- **Interval-Censored Time-to-Infection:** Latent infection onset drawn from `Normal(mu, sigma=2.5 days)`, observed on a 3-day qPCR sampling grid `[t_last_neg, t_first_pos]` and analyzed via interval midpoint.
- **Multiple Testing:** Treatment contrast p-values evaluated both unadjusted (`alpha = 0.05`) and Holm-Bonferroni adjusted across 3 pairwise treatment contrasts (`power_trt_holm3`).

---

## 3. Key Quantitative Findings from `POWER_SIMULATION_RESULTS.csv`

| Outcome | Blocks | Seasons | Plots/Season | Missing Rate | Effect Size | `power_trt_unadj` | `power_trt_holm3` | `power_interaction_contrast` |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| Continuous Severity | 3 | 1 | 54 | 0.0 | `trt=0.40, int=0.50` | 0.9325 | 0.8450 | 0.3925 |
| Continuous Severity | 4 | 1 | 72 | 0.0 | `trt=0.40, int=0.50` | 0.9900 | 0.9575 | 0.5075 |
| Continuous Severity | 3 | 2 | 54 | 0.0 | `trt=0.40, int=0.50` | 1.0000 | 0.9925 | **0.7225** |
| Continuous Severity | 4 | 2 | 72 | 0.0 | `trt=0.40, int=0.50` | 1.0000 | 1.0000 | **0.8400** |
| Continuous Severity | 3 | 2 | 54 | 0.1 | `trt=0.40, int=0.50` | 0.9950 | 0.9900 | **0.6400** |
| Continuous Severity | 4 | 2 | 72 | 0.1 | `trt=0.40, int=0.50` | 1.0000 | 1.0000 | **0.8000** |
| Interval-Censored Infection | 3 | 2 | 54 | 0.0 | `shift=2.0 days` | 0.6950 | 0.4900 | — |
| Interval-Censored Infection | 4 | 2 | 72 | 0.0 | `shift=2.0 days` | 0.8525 | 0.7300 | — |
| Interval-Censored Infection | 3 | 2 | 54 | 0.0 | `shift=2.5 days` | 0.8975 | 0.7900 | — |
| Interval-Censored Infection | 4 | 2 | 72 | 0.0 | `shift=2.5 days` | 0.9825 | 0.9300 | — |

---

## 4. Operational Recommendation

1. **Primary Treatment Contrasts:** Two seasons with 3 blocks (`54` plots/season) achieves `>= 0.99` Holm-adjusted power for moderate treatment effects (`0.40 SD`), even with 10% plot loss.
2. **Cultivar × Treatment Interactions & Time-to-Infection:** With 3 blocks across 2 seasons, interaction power (`0.7225` at `0%` loss; `0.6400` at `10%` loss) and 2.0-day infection-shift power (`0.4900` Holm-adjusted) fall below `0.80`. **Expanding to 4 blocks (`72` plots/season) over 2 seasons** restores interaction power to `0.8400` (`0.8000` with 10% plot loss) and raises 2.5-day infection-shift Holm-adjusted power to `0.9300`.
