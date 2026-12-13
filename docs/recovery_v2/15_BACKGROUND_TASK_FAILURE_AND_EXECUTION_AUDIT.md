# 15 — Background-Task Failure and Execution-Integrity Audit

Date: 2026-12-12. Read-only investigation; nothing was rerun, modified or deleted. Stage B was not interrupted.

The only computation performed was an in-memory recomputation of 25 RGB feature rows (§4.1); it wrote no files.

## Sources of evidence and their limits

| Source | What it gives | Limit |
|---|---|---|
| Session transcript `<user-home>\.claude\projects\A--PhytoQ\191e67f7-f606-420a-87e8-6e3578e070a5.jsonl` | Every background command (exact script, ID, launch time), every task-completion notification (status, exit code) and every follow-up command and its output. Times in UTC; local time (IST) = UTC + 5:30. | — |
| Task output files `<user-home>\AppData\Local\Temp\claude\aa2a6d37eb619cac\191e67f7-...\tasks\<id>.output` | Preserved for all tasks | Most commands redirected stdout/stderr to `runs/recovery_v2/*.log`, so these files often contain only `[exited with code N]` |
| Run logs `runs/recovery_v2/*.log` | Script output | A rerun overwrote its own log, so for those scripts only the rerun's log survives. Exception: `image_features.log`, which keeps the failed run's traceback. |
| Output files | Contents, row counts, mtimes, SHA-256 (Stage A manifest) | mtimes are second-resolution local times |
| Process start/end times | — | **Not available** beyond notification times and file mtimes. The task UI's duration display cannot be inspected from here. |

The earlier session file `51a64fea-….jsonl` contains no background-task notifications.

## 1. Executive summary

- **28 background tasks** are recorded for this session: **24 completed with exit code 0 and 4 failed with exit code 1.**
- A fifth failure was a **foreground** command ("Check reproduction of reference and time each head") that exited with code 1.
- **Every failure has a recorded traceback and a recorded follow-up.**
  - Two failures were crashes *before any results were produced* (Stage 5; Stage 6e).
  - One was a crash in a *post-hoc verification step* after the outputs had been written (RGB features).
  - One was a dependent *wait-then-analyse* wrapper that correctly refused to run the analysis on a failed input (Stage 6f).
  - One was a scratch timing script with a path error.
- In each case a later execution completed with exit code 0 and an `ok` line. **All final Stage 5–8 outputs are complete and were written by the successful executions; no partial output was consumed.**
- **No reported result is invalidated, and nothing needs regeneration.**
- **Stage B is progressing with no errors.** It is much slower than estimated: ≈ 3–3.5 h in total rather than 1–1.5 h.

## 2. Inventory of failed tasks

| # | Task (exact name) | ID | Launched (UTC) | Notified (UTC) | Exit | Command | Error, verbatim (from log) |
|---|---|---|---|---|---|---|---|
| F1 | Preprocess images and compute RGB features in background | b39ujgi76 | 06:19:47 | 06:21:32 | 1 | `python scripts/recovery_v2/run_image_features.py > runs/recovery_v2/image_features.log 2>&1` | `KeyError: 'X is not a file in the archive'` at line 23 (`vX = z["X"]`); the v1 cache key is lowercase `x` |
| F2 | Run Stage 5 survival experiments in background | bbwkiuwpl | 06:34:42 | 06:34:48 | 1 | `python scripts/recovery_v2/run_stage5_baselines.py > runs/recovery_v2/stage5.log 2>&1` | `pandas.errors.InvalidIndexError: Reindexing only valid with uniquely valued Index objects` (origin key not unique: 7 leaves have duplicate images seconds apart, and `frac_doy` dropped seconds) |
| F3 | Run Stage 6e confounding ablations in background | boczidvoi | 07:29:29 | 07:32:20 | 1 | `python scripts/recovery_v2/run_stage6e_confounding.py > runs/recovery_v2/stage6e.log 2>&1` | `ValueError: This solver needs samples of at least 2 classes in the data, but the data contains only one class: np.False_` (year classifier of the image-predicted calendar, on single-season LOYO training) |
| F4 | Wait for 6e then run 6f analysis | bl9n0zdss | 07:30:20 | 07:32:24 | 1 | `until grep -qE "^ok$\|Traceback" stage6e.log; …; grep -q "^ok$" stage6e.log && python run_stage6f_confounding_analysis.py` | Printed F3's ValueError (tail of the 6e log); `grep -q "^ok$"` returned 1, **so 6f was not started** |
| F5 | Check reproduction of reference and time each head (foreground, not background) | — | 08:48:56 | 08:49:03 (result) | 1 | Scratch script `…\scratchpad\t7.py` | `FileNotFoundError` in `read_csv` (relative path resolved against the scratch directory) |

**Not a failure:** "Run Stage 6b complete model comparison in background" (bbwqeeq8i) is recorded as **completed, exit code 0**. Launched 07:17:16, notified 07:21:47, i.e. the 4 m 31 s run. `stage6b.log` ends `ok`. If the task UI shows it as failed, that conflicts with the recorded notification. I cannot inspect the UI state.

**Other task files:**

| File | Status |
|---|---|
| `a81c7b67da2eadf43.output` (empty) | A subagent from 2026-12-11 that reported completion (usage record in the transcript) |
| `b8cvugywi.output` (empty, created 17:23 local) | Origin not identifiable from the records. Not a PhytoQ computation: no script or output is associated with it. |

## 3. Individual investigations

### F1 — RGB features

- **Order inside the script:**
  1. preprocess (writes `preprocess_manifest.csv`);
  2. compute features;
  3. `np.savez` the cache;
  4. *then* compare with v1 — this step crashed.
- **The computation completed. The failing step was verification only.**
- **Recovery (foreground, 06:21:49 UTC):**
  - The key was fixed (`z["x"]`), and the script was changed to load the existing cache instead of recomputing.
  - The rerun loaded the failed run's cache and saved it again unchanged (mtime 11:52:04 local).
  - It verified 2,023 preprocessed images, 29 features and 0 NaN/inf, and found the features identical to v1 on all 1,628 overlapping origins (max abs diff 0.0) → `runs/recovery_v2/data_quality/rgb_feature_verification.json`.
  - `image_features.log` still holds the failed run's traceback (it was not overwritten).
- **Gap closed by this audit:**
  - The 395 origins not in v1 had no external check.
  - Independent in-memory recomputation of 25 randomly chosen new origins (seed 20261212) from the preprocessed images gives max |recomputed − cached| = **0.0**.
  - The cache's `sample_id` order equals the cohort order.

### F2 — Stage 5

- The crash happened while building the interval→origin map, **before any model fit or file write**. The `stage5/` folder holds only files written later.
- **Recovery:**
  - `frac_doy` was fixed to include seconds (`src/recovery_v2/survival.py` L33) and the tests passed.
  - The survival-design validation was re-run; the pre-fix summary was kept as `survival_design/_pre_seconds_fix_loglik_summary.csv`.
  - Stage 5 was re-run as a detached process, tracked by the waiter task b97aa1npf (completed, exit 0). Its output shows `loyo_2324 fixed`, `loyo_2423 fixed`, `ok` and the survival_design file list.
- **Outputs:** every `stage5_survival_*` file has an mtime of 12:16–12:28 local, after the fix (≈12:05:34 local). `stage5.log` ends `ok` with no traceback.
- **Side issue:** the Stage 5b binary run (beg67q3zt) started 31 s *before* the fix. It does not use `frac_doy` (it executes the Stage 4 script, which has no `frac_doy` reference), so it was unaffected. It completed with exit 0.

### F3 / F4 — Stage 6e and 6f

- F3 crashed in the image-predicted-calendar step, which runs before the model fits.
- **The failed run wrote no Stage 6e outputs.** All `stage6e_*` files have an mtime of 13:05:54 local, the rerun's end; the failure was at 13:02:20.
- **Recovery:**
  - Fix: in single-season training, the year probability is set to 0 (code `run_stage6e_confounding.py` L60–62).
  - Rerun b2r23m30w completed, exit 0; `stage6e.log` ends `ok`.
- **F4 behaved as designed.** It ran 6f only if the 6e log contained `ok`. 6f was then run by bbkx0or7s (completed, exit 0; output `ok`).
- **All `stage6f_*` outputs** (13:06:36–14:03:22) postdate the 6e outputs (13:05:54).
- **Disclosure:** doc 05 (status line) discloses the failed first 6e attempt. This audit adds that the fix changes the DC/DCR covariate in LOYO: year information is absent there by construction.

### F5 — scratch timing check

- The same command was re-run at 08:49:07 with the correct working directory and succeeded: the head=None model equals TVModel (max |Δll| = 0.0).
- The script wrote nothing to the repository. Its pilot results (heads learning their own projection overfit) motivated the switch to PCA4 inputs, which doc 06 reports.

## 4. Expected vs actual outputs (final artifacts; SHA-256 in `audit/ARTIFACT_MANIFEST_runs_recovery_v2.csv`, all 109 unchanged as of this audit)

| Stage | File(s) | Expected structure | Found | Producer execution |
|---|---|---|---|---|
| RGB | `feature_cache/rgb_handcrafted_supp_full_cohort.npz` | 2,023 × 29, finite, cohort order | 2,023 × 29; 0 NaN; order OK; 1,628 equal to v1; 25/25 new rows equal to recomputation | F1 (written), re-saved by recovery |
| 5 | `stage5/stage5_survival_predictions.csv.gz`, `_leaf_loglik.csv` | 12 model×set combos × 27 folds × 3 horizons; 460 leaves per CV repeat | 972 groups; 25 + 1 + 1 folds; 460 leaves per repeat; non-finite cells = 4,608 = 12 × 64 censored labels × 6 | Recovery run (after fix) |
| 6b | `stage6/stage6b_*` | 26 combos × 27 folds | 26 / 26 complete; 460 leaves per repeat; 0 NaN log-likelihoods | bbwqeeq8i (exit 0) |
| 6d | `stage6d_*` (6 files) | From the complete 6b output | Written 12:51:59–14:02:48, after 6b (12:51:46) | ba5pkc7on (exit 0, `ok`) |
| 6e | `stage6/stage6e_*` | 21 combos × 27 folds; PLACL=0 = 755 origins | 21 / 21 complete; PLACL=0 = 755 (evaluable at H3: CV 750 of the pooled origins, 2023→2024 352, 2024→2023 398); censored count 8,064 = 21 × 384 | Rerun b2r23m30w |
| 6f | `stage6f_*` (6 files) | From the complete 6e output | Written after 6e | bbkx0or7s (exit 0) |
| 7 | `stage7/stage7_*` | 3,780 fits = 28 configs × 27 folds × 5 seeds | 3,780 rows; 135 per config; 5 seeds per head fit; 0 duplicate selected leaves; 460 leaves per repeat. Non-finite cells are structural (θ fields empty for non-circuit heads; RGB gradient empty in replace mode). Log: `27 out of 27 finished`, `ok 977`, `exit 0`. | b0j0fakxh (exit 0) |
| 8 | `stage8/stage8_*` | 621 selections = 23 tasks × 27 folds | 621, no duplicates, no NaN inner scores. **Every selected λ equals the inner argmax (ties → larger)**, and **every tuned outer fit used the selected λ** (621/621). 460 leaves per repeat. Log: `621 out of 621 finished`, `exit 0`. Inner-split cleanliness (135 splits) verified in Stage A §C4. | b368dglsm (exit 0) |

## 5. Stage 5–8 reconciliation

| Stage | Original run failed? | Later successful run | Complete outputs? | Partial output consumed? |
|---|---|---|---|---|
| 5 | Yes (F2), before writing | Yes (detached rerun, tracked by waiter) | Yes | No |
| 6b | No | — | Yes | No |
| 6d | No | — | Yes | No (started only after 6b finished) |
| 6e | Yes (F3), before writing | Yes (b2r23m30w) | Yes, all ablations present (P, Q, S, N, X, C, CR, RP, RS, RN, XR, RQ, plus D and DR) | No |
| 6f | Wrapper refused (F4) | Yes (bbkx0or7s) | Yes | No |
| 7 | No | — | Yes (3,780 / 3,780) | No |
| 8 | No | — | Yes (621 / 621) | No |

## 6. Stage A reconciliation

- **Which failure outputs did Stage A recompute?** Stage A's 132 recomputed values were computed from the *final* artifacts listed in §4, all of which are outputs of the successful executions: Stage 5/6 log-likelihoods and predictions, 6e PLACL=0 values, Stage 7 deltas and Stage 8 values. None came from a failed execution, because none of the failed executions left result files.
- **What a recomputation proves:** it shows the *tables* are consistent with the *predictions*. It does not prove the predictions were produced correctly. The provenance of the predictions themselves rests on:
  - exit-0 logs ending `ok`;
  - mtimes after the relevant fixes;
  - complete row structure (this audit);
  - the Stage 6b references reproducing in Stage 7 (7.5e-8) and in Stage 8 (λ=1 refits within 2.2e-4).
- **Qualifications added:**
  1. The RGB cache was produced by the run that failed (F1). Its verification now covers all 2,023 rows (1,628 against v1 and 25 recomputed independently), not only the v1 overlap.
  2. The 6e DC/DCR LOYO covariate differs from the grouped-CV version (no year signal); this must be stated wherever DC results across seasons are used.
  3. Stage A's statement "every script blob equals `cc73955`" holds for the *final* executions. The failed executions F1–F3 ran earlier, pre-fix code; this is irrelevant because they produced no surviving results, except F1's cache, which is verified.

## 7. Stage B status (read-only, 17:27 local)

| Item | Value |
|---|---|
| Expected tasks | 1,014 = 18 configs × 2 modes × 27 folds (972) + 3 diagnostic configs × 2 × 7 (42). This matrix is generated by `all_jobs()` and matches. |
| Completed | 63 (all quantum, as scheduled: heaviest first) |
| Failed / interrupted / retried | 0 / 0 / 0. Log has no traceback or error; 20 workers alive (22 python processes). |
| Duplicates | Impossible by construction (one file per task key; existing files are skipped). 0 unexpected keys. |
| Integrity of completed tasks | All readable; all use the 6-value λ grid; 0 non-finite log-likelihoods; 0 diagnostic errors |
| Progress | First task 17:06:27, latest 17:27:44. Throughput ≈ 2.7 tasks/min on circuit tasks, about 7 min per task under full load (single-process smoke test: 62 s with 4 λ values). |
| Revised estimate | ≈ 474 circuit tasks ≈ 2.9 h, plus classical tasks (fast) → **total ≈ 3–3.5 h**, versus the 1–1.5 h proposed. The cause is CPU contention: 20 workers on 22 logical CPUs. No intervention made. |

**Detection gaps in the Stage B pipeline (to be fixed before analysis, not during the run):**
1. `assemble()` concatenates whatever task files exist and does not check completeness.
2. The analysis averages grouped-CV leaves over the repeats present, so a missing fold would silently shrink the average.
3. `run_task` does not catch exceptions: a crashing task would stop the whole joblib run. It would be visible as a traceback, and the run is resumable; no silent loss.

**Corrective action, required before results are drawn:** a separate verification step must assert all 1,014 keys, 460 leaves per repeat, finite values, 6 λ values per task and seeds as specified, and fail loudly otherwise. It is planned as part of Stage B's step 6 and of requirement 10 ("independently verify the result tables").

## 8. Failure classification

| Task | Original status | Actual cause | Expected outputs | Actual outputs | Recovery execution | Final verification | Classification |
|---|---|---|---|---|---|---|---|
| F1 RGB features | failed, exit 1 | Wrong key name in the post-hoc v1 comparison | Preprocessed images, manifest, feature cache, verification JSON | Images, manifest and cache written by F1; JSON missing | Foreground rerun 06:21:49 (loads cache, verifies) | 2,023 rows finite; 1,628 equal to v1; 25 of 395 new rows recomputed exactly | **Harmless orchestration failure** (computation complete; verification step failed and was redone) |
| F2 Stage 5 | failed, exit 1 | Data bug: non-unique origin key (seconds dropped in `frac_doy`) | `stage5_survival_*` | None from F2 | Fix + detached rerun, waiter b97aa1npf exit 0 | Complete structure; log `ok`; post-fix mtimes | **Recovered execution failure** (genuine code defect, fixed) |
| F3 Stage 6e | failed, exit 1 | Implementation gap: classifier on single-class LOYO training | `stage6e_*` | None from F3 | b2r23m30w exit 0 | 21 / 21 sets × 27 folds; 755 PLACL=0 | **Recovered execution failure** (code defect, fixed; LOYO DC definition changed and disclosed) |
| F4 6e→6f wrapper | failed, exit 1 | Dependency guard tripped by F3 | (none on failure) | None (correctly) | bbkx0or7s exit 0 | 6f outputs after the 6e outputs | **Harmless orchestration failure** |
| F5 timing check | failed, exit 1 (foreground) | Relative path in a scratch script | Printed timings only | None | Immediate rerun, success | Not a reported result | **Harmless orchestration failure** |

No event is classified as partial, as a genuine unresolved implementation/data failure, or as unresolved.

## 9. Scientific consequences

| Aspect | Effect of the failures |
|---|---|
| Dataset integrity | None (cohort table verified byte-identical from a clean checkout in Stage A) |
| Image preprocessing / feature extraction | None. F1 outputs verified. |
| Training / prediction generation | None. All final predictions are from successful runs. |
| Statistical evaluation, calibration | None (6d and 6f ran only on complete inputs) |
| Quantum comparisons, λ selection | None (Stages 7 and 8 had no failures) |
| Definitions | The F2 fix changed time resolution (seconds), with negligible effect on the design validation; the pre-fix summary is kept. The F3 fix defines the LOYO DC covariate without year. |
| Reproducibility | The F1 recovery script now *loads* a cache when present, so a fresh regeneration needs the cache absent. This is a reproducibility caveat (D4 of Stage A), not a validity problem. The `data_quality` cohort summaries from 10:54 predate the F2 fix (Stage A D3). |

### Claim-level trust

| Scientific claim | Relevant experiment | Output provenance | Execution status | Independent verification | Final trust status |
|---|---|---|---|---|---|
| Cohort 461 / 456 / 2,023 / 755 PLACL=0 | Stage 3, 6e | Cohort table, 6e predictions | Clean | Stage A recomputation; clean-checkout regeneration | **Verified** |
| RGB features correct for all origins | Feature extraction | Cache from F1 | F1 failed after writing; verified | v1 equality (1,628); 25 recomputed | **Verified with qualification** (25 of 395 new rows spot-checked) |
| Interval-survival design and Stage 5 baselines | Stage 5 | Recovery run | Recovered | Structure complete; Stage A partially (doc 14 tables not recomputed) | **Verified with qualification** |
| Within-season pooled RGB gain; no independent RGB effect after matching | 6b, 6d, 6e, 6f, 8 | Successful runs | Clean / recovered | Stage A (131/132) | **Verified** |
| PLACL dominance, PLACL=0 vanishing | 6e, 6f | Rerun | Recovered | Stage A | **Verified** |
| Image-predicted calendar explains about half the gain (grouped CV) | 6e DC/DCR | Rerun | Recovered | Stage A | **Verified**; across seasons, **verified with qualification** (DC has no year signal in LOYO) |
| Images encode season/day | 6c | Output table | Clean | Partial (not refitted) | **Partially verified** |
| VQC no better than matched classical heads | 7 | Complete 3,780 fits | Clean | Stage A; counts corrected | **Verified with qualification** (corrected counts) |
| Nested-λ results, tuned reference | 8 | Complete 621 selections | Clean | Stage A + this audit (argmax, tuned fit = selected λ) | **Verified with qualification** (boundary, coupled λ) |
| Pycnidia share | Data | Observation table | Clean | Stage A | **Verified as corrected** (76.3%) |

No claim is invalidated or documentation-only because of a task failure.

## 10. Answers

1. **Trustworthy:** all Stage 5–8 results listed in §9 as verified.
2. **Need qualification:**
   - RGB cache provenance (F1);
   - 6e DC in LOYO;
   - Stage 5 tables only partially recomputed;
   - the earlier Stage A qualifications (boundary λ, coupled penalty, corrected counts and pycnidia).
3. **Cannot currently be defended because of a failure:** none. Full clean-checkout regeneration remains *undemonstrated* (Stage A), independent of the failures.
4. **Need regeneration:** none on the evidence.
5. **Does any failure invalidate Stage B?** No. Stage B uses the RGB cache (verified), the cohort table, the reference fold map and `survival.py` after the F2 fix.
6. **Is Stage B safe to continue?** Yes. It is running without errors. The completeness verification (§7) must run before any result is interpreted.

## 11. Corrective actions

| # | Action | Status |
|---|---|---|
| 1 | Add a completeness/integrity verifier for Stage B before assembling results | Required; planned (no change to the running job) |
| 2 | State the LOYO DC definition in doc 05 | Appended note (this audit) |
| 3 | Optional: full RGB regeneration from raw images in a clean environment, with the cache absent, to confirm all 395 new rows | Needs approval; not necessary on current evidence |
| 4 | Record commit, environment and start/end time in future run logs | Recommended (Stage A D5) |

## 12. Unresolved questions and limitations

- The task UI's own failure displays and durations cannot be read. This audit relies on the transcript's notifications, which give status and exit code but not process runtime.
- Logs of rerun scripts were overwritten by the reruns (except `image_features.log`). Failure details for F2 and F3 survive only as the transcript's `tail` of the failed logs, which is quoted above.
- `b8cvugywi.output` is empty and of unknown origin.
- Process-level evidence (PIDs, CPU time) for completed runs is not retained.


---

## Addendum (2026-12-12): clarifications requested after review

Read-only; Stage B was not interrupted.

### C1. Why cross-validation covers 460 leaves, not 461

The cohort has 461 at-risk leaves. **Leaf `ESWW0090129_8`** (plot ESWW0090129, 2024) has a single image (2024-05-28 13:06:53, `n_lesion = 0`) and no later image. Consequences:

- **No survival intervals.** It is right-censored at its entry time (E = L = 149.546, R = ∞, event = False). `src/recovery_v2/survival.py::interval_rows` builds intervals only from *consecutive image pairs* (`zip(img_t[:-1], img_t[1:])`), so a one-image leaf yields none and adds nothing to the survival likelihood. Hence 2,018 intervals over **460 leaves**.
- **No binary labels.** Its one origin (`ESWW0090129_8_20240528T130653`) is censored at every horizon: `label_H3/H5/H7` = NaN, `interval_H3` = `no_event`. It is therefore excluded from every binary metric.
- **Still counted where expected.** It remains one of the 461 leaves, one of the 5 censored leaves and one of the 2,023 origins. It has a fold assignment in the frozen fold map (built on all 461 leaves), but it contributes no held-out interval or labelled origin in any fold.

**Exclusion criterion:** fewer than two images, so no observable interval. This is a property of the data, not a filtering choice. The statement "460 leaves per repeat" in §4 is complete coverage of all leaves that have an interval.

### C2. RGB feature verification: extent

Of the 2,023 RGB feature rows:

| Rows | Evidence |
|---|---|
| 1,628 (in v1) | Identical to the independently produced v1 cache (max abs diff 0.0, all 29 features) |
| 25 of the 395 new rows | Recomputed independently from the preprocessed images in this audit (t0 features; max abs diff 0.0) |
| **The other 370 new rows** | **Not individually recomputed.** Supported by cache provenance only: written by the F1 run with the same function that reproduced the 1,653 checked rows exactly; finite; correct `sample_id` order |

A full recomputation would read 395 images (cheap). It has not been done and would need your approval.

### C3. `b8cvugywi.output`: explained, and no longer present

- **Observation 1:** the file was seen once, in a directory listing made at 17:23:21–26 local by my own foreground command ("Read preserved outputs of the failed tasks", tool call `toolu_012ib69h3…`). Its creation time was 17:23:24 and its size 0.
- **Observation 2:** at 17:34 the file **no longer existed**. No command in this session deleted it. The only file operation was the earlier `mv` of the Stage B smoke-test files, and none of the session's commands targets this directory.
- **Observation 3 (direct test, 17:34:27):** I listed the same directory from inside a new foreground command. That listing showed two new files:
  - `buvazzego.output` (17:34:27, being written: the listing command's own output capture);
  - `bqo5mosx1.output` (17:34:20, 0 bytes).

  A minute later both were gone.
- **Conclusion (inference from direct observation):** the app creates a temporary `<id>.output` file for each running foreground command and removes it when the command ends. `b8cvugywi.output` was the temporary capture file of the 17:23 listing command, which caught itself in its own listing. It was not a PhytoQ computation, not a background task and not a lost result. It was not deleted by me.
- **Limit:** this rests on file-system observation. The app's internal behaviour is not documented to me. I cannot prove which command owned the ID `b8cvugywi`, because foreground commands' IDs are not recorded in the transcript.

### C4. Stage 5: recomputed vs verified from outputs only

Stage A's 132 recomputed values include **no Stage 5 (doc 04) values**. The correct classification:

| Stage 5 result | Evidence | Classification |
|---|---|---|
| Held-out log-likelihood per leaf for B1_tv and A1_tv, sets cal, cal_D, cal_R, cal_D_R, EXPL_cal_D_R_W (10 of 12 combos; all 27 folds) | Reproduced **exactly** (max \|Δ\| = 0, 5,520 rows each) by the separate Stage 6b execution of the same model code (6b sets cal, D, R, DR, EXPL_DRW). Stage A recomputed 6b-derived values from those files. | **Verified by an independent execution** (same code, separate run). This is a reproduction, not an independent re-implementation. |
| Doc 04 §2.1 table (means, SDs, LOYO values) | Matches `stage5_survival_loglik_summary.csv` to the rounding shown (checked in this addendum) | **Verified against existing outputs**; the summary was not independently recomputed |
| EXPL_cal_D_W (D + weather) | No counterpart in 6b (6b's EXPL_W has no design term) | **Verified only from existing outputs** |
| Doc 04 §2.2–2.3: Δ PR-AUC, fold shares, bootstrap CIs, Holm p, BSS/calibration (`stage5_survival_paired_comparisons.csv`, `_summary.csv`) | Output files exist with complete structure (§4); not recomputed | **Verified only from existing outputs and documentation** |
| Stage 5b binary logistic readout (`stage5b_*`) | Exit 0, `ok`; not recomputed | **Verified only from existing outputs and documentation** |
| Survival-design validation (doc 14) | Not recomputed (Stage A) | **Verified only from existing outputs and documentation** |

This replaces the shorthand "Stage A partially" in §9 for Stage 5. The Stage 5 trust status stays **verified with qualification**: log-likelihoods reproduced; discrimination, bootstrap and binary-readout statistics output-only.

### C5. Stage B

Uninterrupted. The post-run verification checklist (1,014 tasks; every architecture, control, fold, seed and λ; missing, duplicate, failed, partial and non-finite results; matched observations per comparison; task counts reconciled against files; stop on any missing result; independent recomputation of the primary metrics from saved predictions; originals preserved) is adopted as a gate before any performance is interpreted.
