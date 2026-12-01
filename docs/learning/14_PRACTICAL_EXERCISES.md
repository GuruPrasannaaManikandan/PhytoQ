# 14 — Practical Exercises (Levels 1–10)

1. **Level 1 (Python):** Write a Python snippet using `pathlib.Path` to count `.py` files in `src/`.
2. **Level 2 (Dataset):** Load `data/processed/phase4/phase4_sample_manifest.csv` with `pandas` and print `split` counts and `H3`/`H5`/`H7` prevalences.
3. **Level 3 (Images):** Load one RGB crop and its mask; verify unique mask classes match `MASK_CLASSES` in `src/data/config.py`.
4. **Level 4 (Weather):** Load one `weather_14d_path` CSV and assert `hours_before_t0.max() < 0`.
5. **Level 5 (Inference):** Call `predict_from_manifest_sample_ids` on 1 test sample using `E5` and `E6` bundles.
6. **Level 6 (Evaluation):** Recompute `average_precision_score` on `H3 E2_rgb_handcrafted_supp logreg` from `phase4_tabular_predictions.csv`.
7. **Level 7 (Multimodal):** Compare `Full_Multimodal` vs. `Drop_RGB` in `paper/TABLES/table04_modality_drop_ablations.csv`.
8. **Level 8 (Quantum):** Instantiate `VariationalQuantumTransform(n_qubits=4, n_layers=2)` and check output bounds `[-1, 1]`.
9. **Level 9 (Statistics):** Apply Holm-Bonferroni correction to `pr_p_value` in `paper/TABLES/table03_qml_paired_comparisons.csv`.
10. **Level 10 (End-to-End):** Run `src.pipeline --stage smoke` and verify `smoke_workflow_report.json`.
