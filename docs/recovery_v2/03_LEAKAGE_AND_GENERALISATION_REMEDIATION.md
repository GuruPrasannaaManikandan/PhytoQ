# 03 — Leakage and Generalisation Remediation (recovery_v2, Part 4)

**Code:**
- `scripts/recovery_v2/run_stage4_leakage.py`
- `scripts/recovery_v2/run_stage4_forward_chaining.py`
- `src/recovery_v2/weather.py`

**Outputs:** in `runs/recovery_v2/stage4/`.

**Run verification:** exit code 0; seeds, splits and sample counts are listed in doc 14 §4.1.

**Cohort:** 461 at-risk leaves, 2,023 origins, 81 plots.

**Models:** logistic regression with fixed C=1 (reference models, no tuning).

**Approved decisions applied** (doc 14, approved 2026-12-12):
- D3: banned features.
- D4: weather is exploratory only.
- D5: cross-year results are a two-season stress test.

## 1. Feature-level audit

| Feature | 1. Available at t0? | 2. Encodes target? | 3. Position relative to onset? | 4. Calendar proxy? | 5. Train–test dependence? | 6. Deployable? | Decision |
|---|---|---|---|---|---|---|---|
| `n_obs_total_in_seq`, `n_pre_lesion_obs` | No | Yes | Yes (fewer pre-lesion images ⇒ earlier onset) | No | — | No | **Banned** (leak confirmed: +0.18 PR-AUC at H3 in grouped CV) |
| `days_until_seq_end`, `days_until_first_lesion`, `has_future_lesion`, `first_lesion_timestamp` | No | Yes (they *are* the target or its timing) | Yes | — | — | No | **Banned.** Already excluded through `FORBIDDEN_FEATURE_COLS`; re-verified. |
| `obs_index_in_seq` (origin index) | Yes | Weakly | Indirectly (time since entry) | Partly | No | Yes | Dropped as redundant (Δ +0.002–0.006 in CV) |
| Days since entry | Yes, if tagging is recorded | Through delayed entry | Partly | Partly | No | Protocol-dependent | Not a free feature; enters the survival model as entry time E |
| Day of year, hour | Yes | Seasonal hazard | No | Is calendar | Shared across plots on a day | Within season only | Baseline time scale; not transferable across seasons |
| Plot ID | Yes | Plot effect | No | No | **Yes** (would memorise plots) | No | Never a feature; used as the grouping and resampling unit |
| Treatment, genotype | Yes (fixed at sowing) | Design effect | No | No | Plots nested in treatment | Yes | Design covariates; effects unstable across years (doc 14 §1.3) |
| Weather (76 causal 14-day summaries) | Yes | — | No | **Yes**: within a year it is a function of time alone | **Yes**: one record shared by all plots | Unproven | Exploratory ablation only (D4) |
| RGB features at t0 and delta to the previous origin | Yes | Visual state | Possibly (pre-onset appearance) | Partly (phenology) | No | Yes | Tested in Part 5 |

## 2. Evaluation protocols implemented

| Protocol | Independence | What it estimates | Limitation |
|---|---|---|---|
| Plot-grouped 5×5 CV (StratifiedGroupKFold) | Plot-disjoint; same seasons and calendar days | Interpolation to new plots within observed seasons | Test plots share days, and therefore weather and calendar, with training plots. **Not** temporal or external validation. |
| Leave-one-year-out (2023→2024, 2024→2023) | Year- and plot-disjoint | Transfer to the other season | Only 2 seasons and 1 site; a stress test, not general cross-year validity (D5) |
| Within-season forward chaining (cutoffs doy 154/157/160) | Plot-disjoint; training uses only outcomes observable before the cutoff | Real-time use within a season | Small test sets (33–328 origins) |
| Reverse year direction (2024→2023) | As LOYO | Asymmetry check | Same |

A plot-and-year-disjoint grouped temporal split is equivalent to LOYO here, because plots are year-specific.

## 3. Results (PR-AUC; Δ vs DT = date + year + treatment + genotype)

### Grouped CV, all origins (mean over 25 folds)

| Model | H3 | H5 | H7 |
|---|---|---|---|
| Base rate | 0.413 | 0.628 | 0.756 |
| Date | 0.572 | 0.791 | 0.892 |
| Design (treatment + genotype) | 0.464 | 0.679 | 0.777 |
| **DT (reference)** | **0.620** | **0.814** | **0.902** |
| Flexible day indicator | 0.660 | 0.852 | 0.936 |
| Weather only | 0.644 | 0.852 | 0.934 |
| DT + weather | 0.650 | 0.856 | 0.928 |
| LEAK: DT + n_obs_total | 0.801 | 0.915 | 0.954 |

### LOYO (Δ vs DT, plot-cluster bootstrap, Holm)

| Model | 2023→2024 H3 / H5 / H7 | 2024→2023 H3 / H5 / H7 |
|---|---|---|
| Date only | −0.113* / −0.230* / −0.183* | −0.055* / −0.032 / −0.013 |
| Weather only | −0.141* / +0.095* / +0.088* | −0.148* / −0.022 / −0.002 |
| DT + weather | −0.058 / +0.176* / +0.098* | −0.139* / −0.016 / +0.012 |
| LEAK: DT + n_obs_total | −0.025 / −0.016 / −0.058 | +0.126* / +0.162* / +0.098* |

\* Holm-adjusted p < 0.05.

### Forward chaining

No model beats the base rate consistently. Details are in doc 14 §4.3 and `recovery_v2_stage4b_forward_chaining.csv`.

## 4. Weather confounding: verdict

1. **Calendar proxy within a season: confirmed.**
   - All plots share one weather record, so weather varies only with time.
   - Weather-only (0.644 / 0.852 / 0.934) matches a model with one indicator per day (0.660 / 0.852 / 0.936).
   - Weather adds nothing that a flexible date cannot.
2. **Pseudo-replication: confirmed.**
   - The 2,023 origins contain only **181 distinct weather vectors**, so the effective sample size for any weather effect is the number of distinct days, not the number of origins.
   - Any weather-effect inference must resample days or seasons, not leaves.
3. **Year identifier and transfer: unstable.**
   - H3 is significantly worse than DT in both directions.
   - H5/H7 is better only for 2023→2024.
   - With 2 seasons, a weather effect cannot be separated from a season effect.
4. **Treatment correlation: not applicable.** Weather is identical across treatments on a given day.
5. **Station signal:** the on-site ETH logger plus MeteoSwiss KLO. With one site, station-specific bias cannot be assessed.

**Decision (D4, approved):** weather is excluded from the primary model and reported as an exploratory ablation. It is not claimed to be a transferable biological predictor.

## 5. Residual risks

- Calendar time still dominates every model. Image gains must be measured *over* a model that already includes the date (Part 5).
- Grouped-CV gains are within-season interpolation and must not be called generalisation.
- Two seasons are insufficient to estimate between-season variance. Any statement about other seasons or sites is out of scope.
