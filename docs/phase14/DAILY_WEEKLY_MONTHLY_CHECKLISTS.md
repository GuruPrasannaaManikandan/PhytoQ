# PhytoQ Phase 14 — Daily, Weekly & Monthly Operational Checklists

## Daily Checklist (During Active Growing Season)
- [ ] Check LoRaWAN gateway online status and `dashboard_summary.json` overnight packet completeness.
- [ ] Walk blocks in biosecurity order (`T0_F0I` -> `T1_0F0I` -> `T2_0FI1`).
- [ ] Capture scheduled RGB frames (`48 h` baseline or `< 12 h` post-rain `>= 1.0 mm` or daily `4–14 dpi`).
- [ ] Collect `0/2/4/7/10/14 dpi` sibling-leaf qPCR samples on ice when scheduled.
- [ ] Copy raw RGB files to read-only NAS; run `cli.py import-rgb`, `import-weather`, `import-iot`, `import-biology`.
- [ ] Run `cli.py validate`, `cli.py qc`, `cli.py report`; resolve or log any `ERROR` QC events.

## Weekly Checklist
- [ ] Clean weather-station rain-gauge funnel & radiation shield; verify clock drift `< 30 s`.
- [ ] Inspect plot stakes, leaf alignment dots, and canopy radiation shields.
- [ ] Verify off-site backup sync and generate weekly `cli.py manifest`.

## Monthly / Bi-Weekly Checklist
- [ ] Perform bi-weekly 2-point `pH 4.01 / 7.00` buffer calibration on block soil pH probes and register `calibration_record`.
- [ ] Audit battery voltages across all `90` plot nodes and replace cells `< 3.2V` from spare pool.
- [ ] Review cumulative plot exclusion/deviation log with Principal Investigator.
