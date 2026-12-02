# Final GitHub Release Report (`docs/github/FINAL_GITHUB_RELEASE_REPORT.md`)

- **Repository URL:** `https://github.com/GuruPrasannaaManikandan/PhytoQ.git`
- **Branch:** `main`
- **Previous Remote Commit:** `236b99b`
- **New Release Commits:** `c3bd9a0`, `d26c61e`, `d37794a`, `7383329`, `44e2a1b` (+ final `docs/github/` release report commit)
- **Large-File Decisions & Git LFS:** `0` blobs >= 50 MB in Git history; `data/raw/rgb/PlantDoc-Dataset.zip` (`938.81 MB`) and `rgb_supp_96x384_f16.npy` (`343.41 MB`) excluded via `.gitignore`; `runs/` binary checkpoints (`.pt`/`.joblib`) excluded; `runs/final_phase16/` (`15` CSVs, `161.4 KB`) included; Git LFS not installed and not required.
- **Test Results:** `.venv\Scripts\python.exe -m pytest tests -v` -> `97 passed in 129.00s (0 warnings)`; `--stage validate` -> `overall_passed: true` (`1,628` samples).
- **Remaining Issues:** Manual author/affiliation/email/funding/COI metadata placeholders in `paper/PHYTOQ_MANUSCRIPT.md` and `paper/COVER_LETTER.md` (`FINAL_METADATA_CHECKLIST.md`).
- **Final Acceptance Classification:** **A — Successfully published and independently verified on GitHub.**
