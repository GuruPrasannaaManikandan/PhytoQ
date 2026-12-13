# 24 — Final Git Consolidation Plan

**Status:** written 2026-12-13 under the user's explicit authorisation, "PhytoQ — Final GitHub Branch Consolidation and Main-Branch Release". It supersedes the proposal status of doc 26; doc 26 holds the detailed ancestry audit.

The outcome is recorded in doc 25.

## 1. Inventory (Phase 1, recorded before any change)

**Repository:** remote `origin` = `https://github.com/GuruPrasannaaManikandan/PhytoQ.git` (HTTPS; `gh` authenticated as the repository owner).

**Current branch:** `recovery/full-scientific-remediation`.

| Branch | Local SHA | Remote SHA (`git ls-remote`) | Upstream | Commits not on `main` | Uncommitted work |
|---|---|---|---|---|---|
| `main` | `b15e11f895e68f258a5c206cc2ee17301dd43e27` | `b15e11f` (in sync) | `origin/main` | — | — |
| `audit/investigation-and-fixes` | `11f303eb6d9b930944d938352656949458d07927` | `11f303e` (in sync) | none set (remote branch exists) | 3: `0b6754d`, `30c4339`, `11f303e` | none (no separate worktree) |
| `recovery/full-scientific-remediation` | `3fcb0a1a14fbca11578979a5bbfd5bd8f9fa05cf` | **absent** | none | 7: the 3 above plus `cc73955`, `7e083fa`, `3180064`, `3fcb0a1` | the working tree (below) |

**Other refs:** `origin/HEAD` → `origin/main`. No tags. No stashes. One extra worktree: `<user-home>\…\scratchpad\wt_cc73955` (detached at `cc73955`, no local changes; it contains no branch).

**Working tree on the recovery branch:**
- modified: `data/processed/phase4/predictions/smoke_workflow_report.json` (legacy-test by-product; identical in all three branch tips; see doc 23 §5);
- untracked: `docs/recovery_v2/26_MAIN_BRANCH_INTEGRATION_PLAN.md`;
- staged: none.

**Ignored:** `runs/recovery_v2/` (347 MB, 4,170 files), `runs/recovery_v1/feature_cache/`, `data/raw/` (2.8 GB), `data/processed/{recovery_v2, rgb, weather, images}/`, caches. See §4.

**Merge bases:**
- `merge-base(main, audit)` = `merge-base(main, recovery)` = `b15e11f`;
- `merge-base(audit, recovery)` = `11f303e`.

**Conflicts:** none possible. The history is linear (`main` ⊂ `audit` ⊂ `recovery`), and `git merge-tree` is clean. Integration modifies 8 files that exist on `main` (7 legacy bug fixes from the audit branch, plus one `.gitignore` line) and deletes nothing.

**Backups verified before integration:**
- `A:\PhytoQ_backups\pre_stageG_20261213_114717` and `pre_G10_20261213_134430`: meta checksums OK; bundles verify; each bundle's recovery head is `cc73955`.

## 2. Branch-by-branch integration table

| Branch | Unique work | Already in another branch? | Decision |
|---|---|---|---|
| `main` | none (0 commits not in recovery) | — | Destination. Fast-forward to the recovery tip plus the consolidation commits. |
| `audit/investigation-and-fixes` | 3 commits (legacy bug fixes; repository investigation; scientific-validity audit R1 / R2) | **yes**, all 3 are ancestors of `recovery` | Integrated through the fast-forward. The branch ref can be retired once `origin/main` contains `11f303e`. |
| `recovery/full-scientific-remediation` | 4 commits (recovery_v2; C1 Stages A–F; C2 Stage G; C3 G10 manuscript) | no (local only) | Integrated through the fast-forward. The ref can be retired once `origin/main` contains `3fcb0a1`. |

**Conflict resolution policy (not needed in practice; recorded for completeness):**
- the G10 manuscript and supplement are authoritative;
- the Stage F drafts stay archived in `paper/archive_preG10/`;
- the pre-recovery manuscripts stay tracked and are marked superseded (`paper/SUPERSEDED.md`);
- historical experiment outputs are never replaced.

## 3. Steps (Phases 2–7)

1. **Protect (Phase 2).** Incremental backup `A:\PhytoQ_backups\pre_consolidation_<ts>`:
   - an all-refs bundle (includes C1–C3);
   - a SHA-256 manifest of the full current tree (17,582 files);
   - copies of the 29 files that are new or changed since the verified `pre_G10` backup, with their checksums.

   A second full copy (8 GB) was not made: only 8.4 GB of disk was free. `pre_G10` + `pre_consolidation` together reconstruct the current tree exactly.
2. **Hygiene commit (Phases 3–4), on the recovery branch:**
   - `README.md` gains a repository-status notice. The original description is retained and marked as pre-recovery.
   - `paper/SUPERSEDED.md` maps superseded manuscripts to their replacements.
   - `docs/recovery_v2/ARTIFACTS_AND_DATA_LOCATIONS.md` states which files are tracked, which are hosted externally, and which are local-only or archived.
   - `docs/recovery_v2/artifacts/` gets a committed SHA-256 manifest of `runs/recovery_v2/` and copies of the Stage G integrity records.
   - docs 24 and 26 and the tracker.

   **Not committed:** the legacy by-product, and anything under `runs/` or `data/`.
3. **Fast-forward** local `main` to the recovery tip with `git fetch . <recovery>:main` (fast-forward only), then switch the working tree to `main`. The by-product modification carries over untouched.
4. **Validate on `main` (Phase 5):**
   - recovery_v2 tests; legacy tests, with known failures listed;
   - compile and import checks;
   - manuscript, supplement, figures and references;
   - claim matrix;
   - historical-output checksums against the baselines.
5. **Push (Phase 6):** `git push origin main` (fast-forward `b15e11f` → new tip; no force). Then verify `git ls-remote` against the local SHA, and the presence of the expected files through the GitHub API.
6. **Retire branches (Phase 7), only after step 5 verifies:**
   - write a final all-refs bundle;
   - confirm `git merge-base --is-ancestor <branch> origin/main` for both branches;
   - delete the local branches, then delete the remote `audit/investigation-and-fixes`;
   - stop instead if any check fails.

   The scratch worktree is detached and holds no unique commit. It is left in place and reported, not removed, because removing worktrees was not requested.
7. **Report:** doc 25 records the outcome. It is committed and pushed as the final fast-forward commit and verified the same way.

## 4. Tracked, external, local-only and archived files

See `docs/recovery_v2/ARTIFACTS_AND_DATA_LOCATIONS.md` (committed in step 2).
