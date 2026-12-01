# PhytoQ Phase 11 — Data Quality Dashboard Specification

**Module:** [report.py](file:///C:/Users/CH.SC.U4CSE24138/PhytoQ/src/field_data/dashboard/report.py)  
**CLI Trigger:** `python -m src.field_data.cli report --season 2027 --out-dir data/field_store/dashboard`

## Outputs Generated
1. `dashboard_plot_completeness.csv`: Per-plot summary of expected vs. received RGB images, image completeness percentage, IoT observation counts, flagged IoT counts, and biological qPCR sample counts.
2. `dashboard_summary.json`: Season-level totals (`n_plots`, `n_plants`, `n_leaves`, `missing_plants_plots`, `missing_leaves_plots`, `received_images`, `iot_total_observations`, `iot_missing_count`, `iot_out_of_range_count`, `iot_expired_calibration_count`, `weather_total_observations`).
3. `dashboard_report.html`: Standalone human-readable operational report for field technicians.
4. `plots/plot_completeness.png` & `plots/qc_flags_summary.png`: Diagnostic PNG charts for visual completeness and QC flag monitoring.
