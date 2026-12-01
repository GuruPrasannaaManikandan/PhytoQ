# PhytoQ Phase 13.5 — Final Statistical Design Reconciliation

**Reconciled Documents:**
- Phase 10: [FIELD_EXPERIMENT_PROTOCOL.md](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase10/FIELD_EXPERIMENT_PROTOCOL.md)
- Phase 10.5: [REVISED_FIELD_PROTOCOL.md](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase10_5/REVISED_FIELD_PROTOCOL.md) & [EXPERIMENTAL_DESIGN_AUDIT.md](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase10_5/EXPERIMENTAL_DESIGN_AUDIT.md)
- Phase 13: [PHASE13_STATISTICAL_CORRECTION_REPORT.md](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase13/PHASE13_STATISTICAL_CORRECTION_REPORT.md)
- Phase 13.5 Factorial Simulation: [FACTORIAL_POWER_RESULTS.csv](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/docs/phase13_5/FACTORIAL_POWER_RESULTS.csv)

---

## 1. Reconciliation of Intended Design vs. Phase 13 Simulation
1. **Intended Prospective Field Design (Phase 10 & 10.5):** A two-factor **`6 × 3` factorial RCBD** (`6` winter wheat cultivars [`5 df`] × `3` treatments `T0_F0I`, `T1_0F0I`, `T2_0FI1` [`2 df`] × `Cultivar × Treatment` interaction [`10 df`]) across `3–6` blocks and `2` growing seasons.
2. **Phase 13 Simulation Scope (`power_revalidation.py`):** Simulated a `6×3` layout, **but** collapsed the `6` cultivars into a binary indicator (`cult_hi = c >= 3`) to test a **`1-df` `2×2` contrast**. That was a simplified `1-df` illustration, **not** an omnibus `6×3` (`10-df`) factorial validation.
3. **Phase 13.5 Full `6×3` Factorial Model:** Evaluates exact effect-coded Type-III partial F-tests for `Cultivar` (`5 df`), `Treatment` (`2 df`), and `Cultivar × Treatment` (`10 df`) across `3, 4, 5, 6` blocks (`54, 72, 90, 108` plots/season), `1–2` seasons, `0%–10%` missing plots, `icc_leaf = 0.30` (`6` leaves/plot, $\sigma_{\text{eff}} = 0.50$), spatial AR(1) $\rho = 0.30$, `sigma_season = 0.25`, `sigma_block = 0.20`, and `sigma_sxtrt = 0.08` (`n_sim = 400`), cross-checked against analytical non-central $F$ (`scipy.stats.ncf`).

---

## 2. Two-Season `6 × 3` Factorial Power Results (`0%` missing, `f_cul=0.35`, `f_trt=0.40`)

| Season Design | Blocks | `f_int` | `power_cultivar_5df` | `power_treatment_2df` | `power_interaction_10df` (± MC SE) | Analytical `ncf` (`10 df`) |
|---|---:|---:|---:|---:|---|---:|
| `rerandomized_seasons` | 3 | 0.00 | 0.8300 | 0.9600 | 0.0300 (±0.0085) | 0.0500 |
| `rerandomized_seasons` | 3 | 0.25 | 0.7850 | 0.9700 | 0.2425 (±0.0214) | 0.3278 |
| `rerandomized_seasons` | 3 | 0.35 | 0.7950 | 0.9475 | **0.5450 (±0.0249)** | 0.6362 |
| `rerandomized_seasons` | 4 | 0.00 | 0.9025 | 0.9850 | 0.0225 (±0.0074) | 0.0500 |
| `rerandomized_seasons` | 4 | 0.25 | 0.9000 | 0.9775 | 0.3100 (±0.0231) | 0.4543 |
| `rerandomized_seasons` | 4 | 0.35 | 0.8825 | 0.9850 | **0.7000 (±0.0229)** | 0.8036 |
| `rerandomized_seasons` | 5 | 0.00 | 0.9525 | 0.9900 | 0.0275 (±0.0082) | 0.0500 |
| `rerandomized_seasons` | 5 | 0.25 | 0.9575 | 0.9950 | 0.4875 (±0.0250) | 0.5734 |
| `rerandomized_seasons` | 5 | 0.35 | 0.9600 | 0.9950 | **0.8725 (±0.0167)** | 0.9043 |
| `rerandomized_seasons` | 6 | 0.00 | 0.9800 | 0.9975 | 0.0275 (±0.0082) | 0.0500 |
| `rerandomized_seasons` | 6 | 0.25 | 0.9775 | 0.9975 | 0.5675 (±0.0248) | 0.6777 |
| `rerandomized_seasons` | 6 | 0.35 | 0.9725 | 0.9950 | **0.8950 (±0.0153)** | 0.9572 |
| `reused_plot_locations` | 4 | 0.00 | 0.9000 | 0.9675 | **0.1150 (±0.0160)** *(Type I inflation)* | 0.0500 |

---

## 3. Design Decision Required Before Prospective Field Launch
1. **Re-randomization vs. Plot Reuse:** Reusing plot locations without a `plot` random effect inflates Type I error to `11.5%–16.0%`. Annual wheat RCBD trials **must independently re-randomize plots in Season 2** (or fit a plot-level mixed model).
2. **Block Count (`4` vs. `5` Blocks):** Under spatial AR(1) correlation and `Season × Treatment` variance, `4` blocks × `2` seasons (`72` plots/season) achieves `> 0.88` power for `Cultivar` (`5 df`) and `> 0.97` power for `Treatment` (`2 df`), **but** achieves **`0.7000 ± 0.0229`** power for the omnibus `10-df` interaction at `Cohen's f = 0.35` (compared to `0.8036` under idealized IID analytical `ncf`). Achieving `>= 0.80` omnibus interaction power under spatial noise requires **`5` blocks (`90` plots/season)** (`0.8725 ± 0.0167`), or explicitly scoping `4` blocks to main-effect comparisons (`RGB+Weather+IoT` vs `RGB+Weather` and `Treatment`/`Cultivar` main effects) with `Cultivar × Treatment` as secondary/exploratory.
