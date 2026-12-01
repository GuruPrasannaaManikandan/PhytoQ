# PhytoQ Phase 14 — RGB Imaging Standard Operating Procedure

- **Camera & Lens:** `>= 24 MP` APS-C mirrorless/DSLR (e.g., Canon EOS R10 + RF 50mm macro) mounted on rigid diffused-light hood (`~0.03–0.05 mm/px` GSD, `30 cm` nadir working distance, `5500K` CRI `>= 95` LED strip).
- **Scale & Color Calibration:** Every frame includes a **24-patch ColorChecker Nano** and matte-black backing plate; outer leaf margins carry `2–3` matte-white fiducial dots (`< 1.5%` area) for longitudinal registration.
- **Identification:** Plot QR stake + color-coded leaf tag (`plot_id`, `plant_id`, `leaf_id`); deterministic naming `<season>_<plot_id>_<plant_id>_<leaf_id>_<YYYYMMDDTHHMMSSZ>.jpg` (`JPG Q=95`, EXIF UTC).
- **Quality Checks & Deduplication:** Automated ingestion (`rgb.py`) verifies image decode integrity via `PIL`, rejects unsupported/zero-byte/corrupt files, and deduplicates via raw `sha256` without modifying source bytes.
- **Storage & Backup:** `~38,880–64,800` frames/season (`~450–750 GB/season` at `JPG Q=95` for `90` plots); stored on `>= 4 TB` RAID-1 local NAS + daily off-site/cloud sync.
