# 04 — External data pipeline (Phase D)

**Status: not applicable.** Phase C (doc 03) classified the candidate as the same underlying cohort (doc 01), so no
external-validation pipeline was carried out. Nothing in this document is a result.

* No external data were downloaded, so `data/external/` was not created. Creating a second copy of ETH 739194 under an
  "external" path would mislabel the training cohort as external data.
* The only new code is `scripts/external_validation/check_candidate_provenance.py`, which reads public bibliographic
  metadata (Crossref, DataCite) and the tracked normalised tables; it writes
  `docs/external_validation/artifacts/provenance_check.json`. It does not touch the original pipeline.
* Requirements a future external pipeline must meet (kept from the prompt, for the next data set): separate storage,
  manifests and checksums, no raw data in Git, preprocessing (PCA, scaling, feature selection) fitted on PhytoQ training
  data only when transferring frozen models, leaf-, plot- and date-level de-duplication against ETH 739194 by image hash.
