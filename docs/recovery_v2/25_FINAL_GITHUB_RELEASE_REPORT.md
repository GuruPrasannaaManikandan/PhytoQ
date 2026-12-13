# 25 — Final GitHub Release Report

**Date:** 2026-12-13.

**Authorisation:** the user's explicit instruction "PhytoQ — Final GitHub Branch Consolidation and Main-Branch Release". The plan is in doc 24, with the ancestry audit in doc 26.

**Repository:** `https://github.com/GuruPrasannaaManikandan/PhytoQ` (private; default branch `main`).

## 1. Original branch inventory (before any change)

| Branch | SHA | On GitHub | Commits not on `main` |
|---|---|---|---|
| `main` | `b15e11f895e68f258a5c206cc2ee17301dd43e27` | yes (in sync) | — |
| `audit/investigation-and-fixes` | `11f303eb6d9b930944d938352656949458d07927` | yes (in sync) | 3 |
| `recovery/full-scientific-remediation` | `3fcb0a1a14fbca11578979a5bbfd5bd8f9fa05cf` | no (local only) | 7 |

- **History:** strictly linear (`main` ⊂ `audit` ⊂ `recovery`).
- **Other refs:** no tags, no stashes, and one detached scratch worktree at `cc73955`.

## 2. Integration strategy and decisions

1. **Protection.**
   - The existing backups `pre_stageG_20261213_114717` and `pre_G10_20261213_134430` were verified (checksums and bundles).
   - A new incremental backup was made: `A:\PhytoQ_backups\pre_consolidation_20261213_141216`. It holds an all-refs bundle, a SHA-256 manifest of the full tree (17,582 files), and copies of the 29 files changed since `pre_G10` (checksums verified).
   - A second full 8 GB copy was not possible with 8.4 GB of free disk; `pre_G10` together with `pre_consolidation` reconstructs the tree exactly.
2. **Hygiene commit `17c8fa2`, on the recovery line:**
   - a README repository-status notice; the original description is retained below it;
   - `paper/SUPERSEDED.md`;
   - `docs/recovery_v2/ARTIFACTS_AND_DATA_LOCATIONS.md`;
   - `docs/recovery_v2/artifacts/`: the SHA-256 manifest of `runs/recovery_v2/` and copies of the verification records;
   - docs 24 and 26 and the tracker.

   No scientific content was changed.
3. **Fast-forward.** Local `main` was fast-forwarded `b15e11f` → `17c8fa2` (`git fetch . <recovery>:main`, fast-forward only), then checked out.
4. **Push.** `git push origin main`: fast-forward `b15e11f..17c8fa2`. **No force-push; no history rewritten.**

No merge commit, rebase, squash or cherry-pick was used, so every existing SHA is unchanged.

## 3. Commit history preserved (`main`, 18 commits; newest first)

| SHA | Subject |
|---|---|
| `17c8fa2` | docs: consolidation plan, repository status notice, superseded-materials map and artifact checksum manifest |
| `3fcb0a1` | paper: G10 manuscript and supplement revision against Stage G evidence; Stage F drafts archived |
| `3180064` | research: recovery_v2 Stage G — segmenter-target audit, healthy-pixel RGB, forward chaining, heading and event-definition sensitivity, inference rule, docs 16–23 |
| `7e083fa` | research: recovery_v2 Stages A–F — quantum architecture audit (B), final classical model (C), robustness (D), reproducibility audit (E), Stage F manuscript draft |
| `cc73955` | research: recovery_v2 survival reformulation, multimodal, quantum and lambda re-validation |
| `11f303e` | research: add scientific validity recovery audit (R1, R2 tabular, R2 deep/quantum) |
| `30c4339` | docs: add repository investigation, quantum audit, lessons and v2 manuscript draft |
| `0b6754d` | fix: store comparison p-values properly, remove CV test-fold fallback, seed E5/E6 shuffling |
| `b15e11f` … `d217caa` | the 10 earlier commits of the original `main`, unchanged |

This report itself is added in one further commit on top of `17c8fa2`, pushed the same way. Its SHA is recorded in the chat report and on GitHub, since a file cannot contain the hash of the commit that adds it.

## 4. Conflicts

None. `main` had no commits absent from the recovery line, and `git merge-tree` was clean.
- Files already on `main` that were modified: 8 (7 legacy bug fixes from `0b6754d` / `11f303e`; one `.gitignore` line).
- Plus the README notice in `17c8fa2`.
- Files deleted: 0.

**Document precedence:**
- G10 manuscript and supplement: authoritative.
- Stage F drafts: archived in `paper/archive_preG10/`.
- Pre-recovery materials: tracked and listed in `paper/SUPERSEDED.md`.

## 5. Final repository inventory

- `main` at `17c8fa2` tracks **817 files** (`git ls-tree -r`).
- Integrated relative to the original `main` (`git diff --name-status b15e11f 17c8fa2`): **191 files, 182 added and 9 modified, 0 deleted** (+35,182 / −11 lines). The 9 modifications are the 8 listed in §4 plus `README.md`.
- Notable additions:
  - `src/recovery_v2/` (survival, images, inference and quantum modules);
  - `scripts/recovery_v2/` (all runners, analyses, verifiers, generators);
  - `tests/recovery_v2/` (67 tests);
  - `docs/recovery_v2/` 00–26, `audit/`, `artifacts/`;
  - `paper/PHYTOQ_MANUSCRIPT_DRAFT.md` and `PHYTOQ_SUPPLEMENTARY_DRAFT.md` (G10, authoritative), `figures_recovery_v2/`, `REFERENCES_VERIFIED_recovery_v2.md`, `G10_CHANGE_SUMMARY.md`, `SUPERSEDED.md`, `archive_preG10/`;
  - `requirements-recovery_v2.txt`.

## 6. Test results (on `main`, before the push)

| Suite | Tests | Passed | Failed | Notes |
|---|---|---|---|---|
| recovery_v2 | 67 | 67 | 0 | — |
| Legacy | 105 | 95 | 10 | **Identical to the documented known failures** (doc 23 §5): 3 Float/Double dtype errors in the legacy deep/quantum models; 7 missing legacy artifacts (Phase 4 bundles, vine sensor CSV, Zenodo zip) |
| Total | 172 | 162 | 10 | log: `runs/recovery_v2/stageG/integrity/pytest_all_main_consolidation.{log,xml}` |

Additional checks:
- `py_compile`: 203 files, 0 errors.
- Import of all 11 recovery modules: OK.
- `check_manuscript_numbers_g10.py`: 96 / 96 numbers verbatim; 5 / 5 figures; 37 / 37 references in the verified record.
- `check_stageG_docs.py`: 90 / 90 numbers in docs 17–23.

## 7. Artifact and checksum verification

- `runs/recovery_v2/` against the committed manifest `docs/recovery_v2/artifacts/runs_recovery_v2_SHA256.tsv`: **4,170 / 4,170 identical**, including all 977 Stage G experiment outputs. The two files added afterwards are this validation's test logs.
- Pre-Stage-G baseline (16,567 files): 0 missing. The only changed files are the documented doc, paper, figure and README edits, caches, and the legacy by-product (§12).
- The committed G10 manuscript and supplement are byte-identical to the approved copies in the backup.
- The remote tree at `17c8fa2`, read through the GitHub API (not truncated), has **817 blobs, identical in path and blob hash to local `main`**.

## 8. Final local `main` SHA

`17c8fa24214e2c30209a8de08cd31b8c59eb6148`, before this report's own commit.

## 9. Final GitHub `main` SHA

`17c8fa24214e2c30209a8de08cd31b8c59eb6148`, verified by `git ls-remote` and the GitHub API (`repos/.../commits/main`). After this report is pushed, the new tip is verified the same way.

## 10. All approved work is available in `main`

**Confirmed.**
- Every commit from both other branches is an ancestor of `origin/main` (`git merge-base --is-ancestor`; 0 unique commits on either).
- All numbered recovery docs (00–26) and the tracker, the authoritative manuscript, supplement, figures and reference record, the requirements file, and the Stage G code and tests are tracked and present on GitHub.

## 11. Final branch structure

- **Local:** `main` only, tracking `origin/main`.
- **GitHub:** `main` only; default branch `main`; no open pull requests.
- **Retired refs:**
  - local `audit/investigation-and-fixes` (`11f303e`) and `recovery/full-scientific-remediation` (`17c8fa2`), deleted with the safe `git branch -d`;
  - remote `audit/investigation-and-fixes`, deleted with `git push origin --delete` (the recovery branch never existed remotely).

  Each was deleted only after it was confirmed to be contained in `origin/main`.
- **Recovery copy:** all three former refs are preserved in the bundle `A:\PhytoQ_backups\pre_consolidation_20261213_141216\final_all_refs_after_push.bundle` (verified; checksum recorded).
- **Not removed (not requested):** the scratch worktree `<user-home>\…\scratchpad\wt_cc73955`. It is detached at `cc73955`, an ancestor of `main`, and holds no branch or unique work.

## 12. Files intentionally kept outside Git

| Item | Reason | Where it is preserved |
|---|---|---|
| `runs/recovery_v2/` (353 MB, 4,170 files) | Large intermediate experiment outputs; regenerable from code plus public data | Local; the `pre_G10` and `pre_consolidation` backups; checksums committed. **Recommended:** a citable deposit before submission (author decision). |
| `data/raw/` (2.8 GB) | Public third-party datasets (ETH CC BY 4.0, MeteoSwiss) | Re-downloadable; raw checksum record committed |
| `data/processed/recovery_v2/`, `rgb/`, `weather/`, `images/` | Regenerable derived data | Local and backups |
| `runs/recovery_v1/feature_cache/` | Small v1 cache used for cross-checks | Local and backups |
| `.pytest_cache/`, `__pycache__/` | Caches | — |
| Local modification of `data/processed/phase4/predictions/smoke_workflow_report.json` | Legacy-test by-product. Committing it would overwrite a historical artifact; discarding it was not authorised. | Left uncommitted in the working tree. The committed historical version is unchanged on `main`. |
