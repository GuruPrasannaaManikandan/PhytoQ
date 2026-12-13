# 26 — Main Branch Integration Plan

**Status:** read-only audit, 2026-12-13. **Proposal for approval.**

Nothing was merged, rebased, cherry-picked, pushed or deleted, and no worktree was removed. Every command used is read-only: `git log`, `rev-list`, `merge-base`, `diff`, `merge-tree --write-tree` (which writes to the object database only, not to refs or the worktree), `status --ignored` and `du`.

## 1. Branch heads

| Ref | SHA | On remote? |
|---|---|---|
| `main` | `b15e11f` | yes, `origin/main` = `b15e11f` (in sync) |
| `audit/investigation-and-fixes` | `11f303e` | yes, `origin/audit/investigation-and-fixes` = `11f303e` (in sync) |
| `recovery/full-scientific-remediation` | `3fcb0a1` | **no**; local only, no upstream |

## 2. Ancestry

The history is **strictly linear**:

```
main (b15e11f) ── 0b6754d ── 30c4339 ── 11f303e [audit] ── cc73955 ── 7e083fa ── 3180064 ── 3fcb0a1 [recovery]
```

| Pair | Merge base | Unique to left | Unique to right |
|---|---|---|---|
| main / audit | `b15e11f` (= main) | 0 | 3 |
| main / recovery | `b15e11f` (= main) | 0 | 7 |
| audit / recovery | `11f303e` (= audit) | 0 | 4 |

- `main` is an ancestor of both other branches, and `audit` is an ancestor of `recovery`.
- `main` has **no unique commits**.
- **All of the audit branch's work is already in `recovery`.**

## 3. Unique commits

| SHA | Branch where first introduced | Subject | Size | Already on a remote? |
|---|---|---|---|---|
| `0b6754d` | audit | fix: store comparison p-values properly, remove CV test-fold fallback, seed E5/E6 shuffling | 7 files, +95 / −10 | yes (origin/audit) |
| `30c4339` | audit | docs: repository investigation, quantum audit, lessons and v2 manuscript draft | 9 files, +1,264 | yes |
| `11f303e` | audit | research: scientific validity recovery audit (R1, R2 tabular, R2 deep/quantum) | 31 files, +4,500 / −1 | yes |
| `cc73955` | recovery | research: recovery_v2 survival reformulation, multimodal, quantum and λ re-validation | 41 files, +4,330 | **no** |
| `7e083fa` | recovery | C1: Stages A–F | 45 files, +8,065 | **no** |
| `3180064` | recovery | C2: Stage G | 24 files, +3,459 / −1 | **no** |
| `3fcb0a1` | recovery | C3: G10 manuscript revision | 29 files, +4,601 | **no** |

**The three checkpoint commits are preserved:** `7e083fa`, `3180064` and `3fcb0a1` are the top of `recovery/full-scientific-remediation`, and their file lists were verified against the plan (45 / 24 / 29). They, and `cc73955`, exist **only in this local repository** (plus the git bundle in the pre-G10 backup, which predates C1–C3). Until the branch is pushed or bundled again, this clone holds the only copy of those commits.

## 4. Overlap and conflicts

- `main..recovery`: 179 files changed, +26,313 / −11 lines. **171 files are added, 8 modified, 0 deleted.**
- The 8 modified files already exist on `main`:

| File | Changed by | Nature |
|---|---|---|
| `src/phase5/run_external_zenodo_wheat.py`, `run_quantum_critical_ablations.py`, `run_strict_cohort_eval.py`; `src/training/run_deep_and_quantum.py`, `run_track_b_iot.py`, `run_year_gen_multiseed.py` | `0b6754d` (audit) | legacy bug fixes (p-value storage, CV fallback, seeding) |
| `src/models/quantum_layers.py` | `11f303e` (audit) | legacy fix |
| `.gitignore` | `cc73955` | adds `data/processed/recovery_v2/` (regenerable derived images) |

- **Conflicts: none possible.** `main` has no commits that `recovery` lacks. `git merge-tree --write-tree main recovery` reports a clean result.

## 5. The legacy by-product `smoke_workflow_report.json`

- The file is **identical in `main` and `recovery`** (no diff between the two commits).
- Its only change is an **uncommitted working-tree modification**: a legacy smoke test overwrites it (doc 23 §5).
- Integration moves commits, not working-tree changes. The file can enter history only through an explicit `git add` or `git commit -a`/`-A`.
- **Safeguards in this plan:**
  - (a) update `main` by a ref-only fast-forward that does not check out or touch the worktree (§7);
  - (b) never use `commit -a` or `add -A`;
  - (c) re-check `git status` before and after;
  - (d) optionally, with your approval, restore it from git first (doc 23 §9).

## 6. Uncommitted and ignored work

Untracked but not ignored: none. Modified and uncommitted: only the by-product above.

Ignored paths (never in git):

| Path | Size | Unique research output? | Protection |
|---|---|---|---|
| `runs/recovery_v2/` | 347 MB | **Yes.** All recovery_v2 fits, predictions, verification records and Stage G outputs. Regenerable only by hours of compute. | Backups `pre_stageG_20261213_114717` (before Stage G) and `pre_G10_20261213_134430` (includes the 977 Stage G files); SHA-256 manifests in `runs/recovery_v2/stageE/` and `stageG/integrity/` |
| `runs/recovery_v1/feature_cache/` | 3.4 MB | Yes, small: v1 feature cache used to cross-check v2 features | in both backups |
| `data/raw/` | 2.8 GB | No; public ETH and MeteoSwiss data, re-downloadable and checksum-verified | backups; download scripts |
| `data/processed/recovery_v2/` | 2.6 GB | No; derived crops, regenerable | backups |
| `data/processed/rgb/` | 2.1 GB | No; legacy derived crops | backups |
| `data/processed/weather/` | 80 MB | No; derived from MeteoSwiss | backups |
| `data/processed/images/` | 1.1 MB | No | backups |
| `.pytest_cache/`, `__pycache__/` | < 1 MB | No | — |

**Recommendation:** archive `runs/recovery_v2/` (347 MB) outside git before any manuscript submission (for example as a release asset or data deposit with its manifest), because it is the evidence base for every reported number. This needs your decision; it is not part of the merge.

## 7. Integration strategy

**Recommended: a fast-forward of `main` to `3fcb0a1`, with the recovery branch published first.**

Reasons:
- History is linear and `main` has no unique work, so a fast-forward keeps every commit and SHA unchanged.
- It creates no merge commit and needs no conflict resolution, and it preserves the audit → recovery progression exactly.
- The alternatives are worse here:
  - **Squash** would erase the staged audit trail, which is evidence for the recovery;
  - **rebase or cherry-pick** would change SHAs that the docs and run metadata cite;
  - **a `--no-ff` merge commit** would add only a marker, which a tag provides more cleanly.

**Proposed steps (each needs your approval; none has been run)**

| Step | Command (proposed) | Effect | Reversible? |
|---|---|---|---|
| 0 | `git status`; confirm the only change is the by-product | check | — |
| 1 | `git bundle create A:\PhytoQ_backups\post_G10_<ts>.bundle --all`, then `git bundle verify` | offline copy of all refs, including C1–C3 | yes (adds a file) |
| 2 | `git push -u origin recovery/full-scientific-remediation` | publishes the recovery branch (new remote branch) | yes (the remote branch can be removed) |
| 3 | `git fetch . recovery/full-scientific-remediation:main` | **fast-forward-only** update of local `main`; refuses anything that is not a fast-forward; does not touch the worktree or the current branch | yes (`git branch -f main b15e11f`) |
| 4 | `git push origin main` | fast-forwards `origin/main` `b15e11f` → `3fcb0a1`; the server rejects a non-fast-forward | revert needs a force-push; avoid |
| 5 | `git tag -a recovery-v2-g10 3fcb0a1 -m "..."`, then `git push origin recovery-v2-g10` (optional) | citable marker for the manuscript's code availability | yes |
| 6 | Verify: `git rev-parse main origin/main` = `3fcb0a1`; `git status`; branch list unchanged | — | — |

Branches `audit/investigation-and-fixes` and `recovery/full-scientific-remediation` are **kept**. Deleting them is not proposed.

## 8. Issue to address with the integration: the front page of `main`

After the fast-forward, `main` will contain the recovery work, but its **README still opens with the withdrawn framing**:

> "Hybrid Quantum-Classical Multimodal Temporal Framework for Pre-Lesion-Threshold Foliar Disease Emergence Forecasting"

It also still tracks the superseded `paper/PHYTOQ_MANUSCRIPT.{md,pdf,docx}`, `paper/COVER_LETTER.md`, `paper/PHYTOQ_MANUSCRIPT_v2_DRAFT.md` and `docs/phase5/paper/*`. These contain withdrawn claims (doc 13 E1).

**Proposal (separate, small commit; needs your approval):**
- add a "Status of this repository" section at the top of `README.md`, stating the remediated scope and pointing to `paper/PHYTOQ_MANUSCRIPT_DRAFT.md`, docs 16–23 and doc 22;
- add a short `paper/SUPERSEDED.md` listing the superseded manuscripts, their withdrawn claims and their replacements.

Nothing is deleted. This commit would be made on the recovery branch **before** steps 2–4, so that `main` never presents the old claims as current.

## 9. Approvals requested

1. The integration strategy: fast-forward plus publishing the recovery branch, steps 0–6.
2. The README / SUPERSEDED commit (§8) before the push.
3. Optional: tag `recovery-v2-g10`.
4. Optional, before or after: restore `smoke_workflow_report.json` from git.
5. Separate decision: archive `runs/recovery_v2/` outside git (§6).
