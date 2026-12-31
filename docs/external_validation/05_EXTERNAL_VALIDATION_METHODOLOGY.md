# 05 — External-validation methodology (Phase E)

**Status: not applicable.** Phase C (doc 03) classified the candidate as the same underlying cohort (doc 01), so no
external-validation experiment was carried out. Nothing in this document is a result.

None of Experiments 1–5 of the prompt was run: each needs a cohort other than the training cohort.

Protocol to pre-register when an independent data set exists (recorded so that it is fixed before seeing such data):
1. **Eligibility:** different site or seasons, or a different experimental programme; tagged leaves imaged at most
   2 days apart; lesion segmentation compatible with the `sympathique-wheat` detector, or re-segmented with it, so that the
   endpoint (first automated lesion-threshold crossing) is identical; otherwise the endpoint is declared different.
2. **Transfer test (Experiments 1–2):** frozen PhytoQ models (B1_tv calendar baseline, lin, trig, trig_full, q1, q4_none)
   with the ETH-fitted colour PCA and scaling; outcome: held-out interval log-likelihood per leaf, calibration of the 3-day
   risk; no refitting.
3. **Methodological replication (Experiments 3–4):** refit on the new cohort with its own plot-grouped folds; the same
   three-test rule (plot bootstrap, two-way plot × date bootstrap, corrected t; Holm; B = 20,000).
4. **Power gate:** run the Stage J Monte Carlo study (`run_stageJ_mc.py`) calibrated to the new cohort first; claim
   equivalence at ±0.03 only if the date-aware 90% intervals are narrow enough; otherwise report "underpowered".
