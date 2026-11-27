# Future Lesion Emergence Label Generation Report

**Project:** Hybrid Quantum Multimodal Framework for Pre-Symptomatic Plant Disease Prediction  
**Date:** 2026-11-26  
**Scripts:** [`construct_samples.py`](../scripts/construct_samples.py), [`generate_labels.py`](../scripts/generate_labels.py)

---

## 1. Operational Definition of Targets (`H3`, `H5`, `H7`)

All prediction origins (`t0`) satisfy strictly `n_lesion_at_t0 == 0` and `t0 < first_lesion_timestamp` (for transitioning leaves). Let $t_{\text{lesion}}$ be the timestamp of the first observation where `n_lesion > 0` (`contour area >= 1000 px`), and let $t_{\text{end}}$ be the final observed timestamp of the leaf sequence. For horizon $H \in \{3, 5, 7\}$ days:

- **Positive (`1`, `observed_positive`):** Sequence develops a visible lesion and $0 < (t_{\text{lesion}} - t_0) \le H\text{ days}$.
- **Negative (`0`):** Either:
  1. `observed_negative_future_lesion_after_horizon`: sequence later develops a lesion at $(t_{\text{lesion}} - t_0) > H\text{ days}$, OR
  2. `observed_negative_no_lesion_full_followup`: sequence remains completely lesion-free through $t_{\text{end}}$ AND $(t_{\text{end}} - t_0) \ge H\text{ days}$.
- **Censored (`<NA>`, `censored_insufficient_followup`):** Sequence never develops a lesion within observed follow-up AND $(t_{\text{end}} - t_0) < H\text{ days}$. These rows are explicitly left `NaN` rather than falsely coded `0` so horizon-specific training/evaluation filters can drop censored origins cleanly.

---

## 2. Constructed Label & Censoring Counts (`N = 1,628` Origins)

| Horizon | Positive (`1`) | Negative (`0`) | Censored (`NaN`) | Total Valid | Positive Rate (%) | Neg (Future After H) | Neg (Full Follow-Up Lesion-Free) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **H3 (3-day)** | 596 | 1,018 | 14 | 1,614 | 36.93% | 997 | 21 |
| **H5 (5-day)** | 998 | 609 | 21 | 1,607 | 62.10% | 595 | 14 |
| **H7 (7-day)** | 1,224 | 378 | 26 | 1,602 | 76.40% | 369 | 9 |

Source: [`class_distribution.csv`](../data/processed/statistics/class_distribution.csv).

---

## 3. Time-to-First-Lesion Distribution & Interval Censoring

Across the **1,593** pre-lesion origins from the **256** transitioning sequences (`35` origins belong to the **4** right-censored lesion-free control sequences):
- **Mean:** `4.8804` days (`SD = 3.5121` days)
- **Min / Median / P75 / Max:** `0.0007` d / `3.9527` d / `6.8185` d / `18.5581` d (from [`horizon_statistics.csv`](../data/processed/statistics/horizon_statistics.csv)).

### Interval-Censoring Methodological Limitation
Because leaves are imaged discreetly (not continuously), $t_{\text{lesion}}$ marks the **first captured frame showing a lesion**, meaning true morphological lesion emergence occurred somewhere in the interval $(t_{\text{last\_zero}}, t_{\text{lesion}}]$. Across the **256** selected transitioning sequences:
- **Median inter-visit gap immediately preceding first lesion detection:** `24.34` hours (`mean = 28.34` h, `p90 = 45.47` h, `max = 119.69` h).
- Consequently, borderline cases within `~1–2` days of horizon thresholds (`H3`, `H5`, `H7`) carry discrete sampling uncertainty, and all models must be reported as predicting **future observed lesion emergence** rather than exact biological emergence times.

![Time Until First Visible Lesion](../data/processed/statistics/figures/days_until_lesion_dist.png)
