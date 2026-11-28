"""Phase 6 Part A (`P6-A-01`): Independent Artifact Integrity, Checksum & Manuscript Traceability Audit.

Does NOT modify any Phase 2-5 artifact. Writes audit outputs exclusively under `docs/phase6/`.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
P6_RES = ROOT / "docs/phase6/results"
P6_LOG = ROOT / "docs/phase6/logs"


def sha256_prefix(path: Path, n: int = 16) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()[:n]


def run_part_a_audit() -> dict:
    P6_RES.mkdir(parents=True, exist_ok=True)
    P6_LOG.mkdir(parents=True, exist_ok=True)

    # 1. Verify recorded hashes in Phase 4 & Phase 5 audit docs against disk
    p5_final_md = (ROOT / "docs/phase5/PHASE5_FINAL_RESEARCH_AUDIT.md").read_text(encoding="utf-8")
    recorded_prefixes = {
        "data/processed/metadata/samples.csv": "69bead687bd54fad",
        "docs/phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.md": "a1f03126d62e4d30",
        "docs/phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.pdf": "6c7435649f71c410",
        "docs/phase5/PHASE5_EXPERIMENT_REGISTRY.md": "431484ccba4da053",
        "docs/phase5/PHASE5_INITIAL_AUDIT.md": "f30f3f73d40529c5",
        "docs/phase5/PHASE5_TEMPORAL_AND_BIOLOGICAL_VALIDITY.md": "735434867bbf9101",
        "docs/phase5/PHASE5_STRICT_LESION_FREE_EVALUATION.md": "7ec77bc38736210a",
        "docs/phase5/PHASE5_GENERALIZATION_AND_ROBUSTNESS.md": "b18cf68e66022218",
        "docs/phase5/PHASE5_QUANTUM_CLASSICAL_CRITICAL_ANALYSIS.md": "dd2a0abbbe698c66",
        "docs/phase5/PHASE5_EXTERNAL_DATASET_VALIDATION.md": "fe270425d9146222",
        "docs/phase5/PHASE5_INTERPRETABILITY_AND_ERROR_ANALYSIS.md": "471e83088c0fab9e",
        "docs/phase5/PHASE5_REPRODUCIBILITY_PACKAGE.md": "c01a3c744e236f50",
    }

    hash_checks = []
    for rel, exp_prefix in recorded_prefixes.items():
        p = ROOT / rel
        exists = p.exists()
        actual = sha256_prefix(p, 16) if exists else None
        sz = p.stat().st_size if exists else None
        hash_checks.append({
            "path": rel,
            "exists": exists,
            "bytes": sz,
            "expected_sha256_16": exp_prefix,
            "actual_sha256_16": actual,
            "match": actual == exp_prefix,
        })

    # 2. Check all 69 Phase 4 checkpoints load cleanly with torch
    import torch
    ckpt_files = sorted((ROOT / "runs/phase4").glob("*.pt"))
    bad_ckpts = []
    for ck in ckpt_files:
        try:
            sd = torch.load(ck, map_location="cpu", weights_only=True)
            if not isinstance(sd, dict) or len(sd) == 0:
                bad_ckpts.append((ck.name, "empty state_dict"))
        except Exception as exc:
            bad_ckpts.append((ck.name, str(exc)))

    p5_ckpts = sorted((ROOT / "runs/phase5").rglob("*")) if (ROOT / "runs/phase5").exists() else []
    p5_ckpts = [f.as_posix() for f in p5_ckpts if f.is_file()]

    # 3. Verify 12 figures & 19 source CSVs + exact correspondence
    figs = sorted((ROOT / "docs/phase5/figures").glob("*.png"))
    src_csvs = sorted((ROOT / "data/processed/phase5/figure_source_data").glob("*.csv"))
    p5_res = sorted((ROOT / "data/processed/phase5/results").glob("p5_*"))

    gen_py = (ROOT / "src/phase5/generate_publication_figures.py").read_text(encoding="utf-8")
    strict_py = (ROOT / "src/phase5/strict_cohorts.py").read_text(encoding="utf-8")
    combined_fig_code = gen_py + "\n" + strict_py
    fig_trace = []
    for f in figs:
        mentioned = f.name in combined_fig_code
        fig_trace.append({
            "figure": f.name,
            "bytes": f.stat().st_size,
            "sha256_16": sha256_prefix(f, 16),
            "referenced_in_generator": mentioned,
        })
    src_trace = []
    for sc in src_csvs:
        src_trace.append({
            "source_csv": sc.name,
            "bytes": sc.stat().st_size,
            "rows": len(pd.read_csv(sc)),
            "sha256_16": sha256_prefix(sc, 16),
            "referenced_in_generator": sc.name in gen_py,
        })

    # 4. Check PDF integrity (header, EOF, page count via raw /Type /Page count)
    pdf_path = ROOT / "docs/phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.pdf"
    pdf_bytes = pdf_path.read_bytes()
    pdf_header = pdf_bytes[:10].decode("latin1", errors="replace")
    pdf_eof = b"%%EOF" in pdf_bytes[-256:]
    # ReportLab writes /Type /Page (not /Pages)
    page_objs = len(re.findall(rb"/Type\s*/Page(?![sA-Za-z])", pdf_bytes))

    # 5. Programmatic cross-check of Table 2 & key numbers in PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.md vs Phase 4 & Phase 5 CSVs
    dq = pd.read_csv(ROOT / "data/processed/phase4/results/deep_and_quantum_summary.csv")
    tb = pd.read_csv(ROOT / "data/processed/phase4/results/tabular_baselines_summary.csv")
    zoof = pd.read_csv(ROOT / "data/processed/phase5/results/p5_ext01_zenodo_wheat_oof.csv")
    qml = pd.read_csv(ROOT / "data/processed/phase5/results/p5_qml_ablations.csv")
    str02 = pd.read_csv(ROOT / "data/processed/phase5/results/p5_str02_03_strict_retrained_cv.csv")
    gen01 = pd.read_csv(ROOT / "data/processed/phase5/results/p5_gen01_calibration_recheck.csv")

    dq_s0 = dq[(dq["stratum"] == "S0") & (dq["split"] == "test")]
    tb_s0 = tb[(tb["stratum"] == "S0") & (tb["split"] == "test")]

    ms_md = (ROOT / "docs/phase5/paper/PHYTOQ_RESEARCH_MANUSCRIPT_DRAFT.md").read_text(encoding="utf-8")

    # Verify Table 2 cells against actual CSV means
    table2_checks = []
    targets_t2 = [
        ("E0_dummy", tb_s0[tb_s0["experiment"] == "E0_prevalence_dummy"], ["0.3739", "0.6186", "0.7821", "0.4321", "0.6515", "0.7372"]),
        ("E1_weather_gru_14d", dq_s0[dq_s0["experiment"] == "E1_weather_gru_14d"], ["0.4949", "0.6840", "0.8586", "0.7180", "0.9024", "0.9480"]),
        ("E2_rgb_resnet_t0", dq_s0[dq_s0["experiment"] == "E2_rgb_resnet_t0"], ["0.6263", "0.8256", "0.8660", "0.6368", "0.7653", "0.8646"]),
        ("E2_rgb_resnet_seq4", dq_s0[dq_s0["experiment"] == "E2_rgb_resnet_seq4"], ["0.6185", "0.8193", "0.9191", "0.6117", "0.8555", "0.8500"]),
        ("E4_multimodal_concat", dq_s0[dq_s0["experiment"] == "E4_multimodal_concat"], ["0.5999", "0.8176", "0.9089", "0.6510", "0.8478", "0.8928"]),
        ("E5_matched_cattn_4d", dq_s0[dq_s0["experiment"] == "E5_matched_cattn_4d"], ["0.5877", "0.8120", "0.8974", "0.6820", "0.8426", "0.9017"]),
        ("E6_quantum_attn_4q", dq_s0[dq_s0["experiment"] == "E6_quantum_attn_4q"], ["0.6033", "0.7946", "0.8907", "0.6874", "0.8583", "0.8833"]),
    ]
    combos = [
        ("primary_plot_grouped", "H3"), ("primary_plot_grouped", "H5"), ("primary_plot_grouped", "H7"),
        ("year_generalization", "H3"), ("year_generalization", "H5"), ("year_generalization", "H7"),
    ]
    for name, df_sub, expected_strs in targets_t2:
        for (proto, hor), exp_s in zip(combos, expected_strs):
            vals = df_sub[(df_sub["protocol"] == proto) & (df_sub["horizon"] == hor)]["pr_auc"]
            mean_v = float(vals.mean()) if len(vals) else float("nan")
            exp_v = float(exp_s)
            in_md = exp_s in ms_md
            table2_checks.append({
                "model": name, "protocol": proto, "horizon": hor,
                "manuscript_str": exp_s, "csv_mean": round(mean_v, 4),
                "diff": round(abs(mean_v - exp_v), 6),
                "present_in_md": in_md,
                "match": in_md and abs(mean_v - exp_v) <= 0.00015,
            })

    # Check specific note in Table 2 footnote: E1_weather RF H7 primary = 0.8586? Let's test!
    rf_h7_prim = tb_s0[(tb_s0["experiment"] == "E1_weather") & (tb_s0["model"] == "rf") & (tb_s0["protocol"] == "primary_plot_grouped") & (tb_s0["horizon"] == "H7")]
    rf_h7_pr = float(rf_h7_prim["pr_auc"].iloc[0])
    rf_h7_roc = float(rf_h7_prim["roc_auc"].iloc[0])

    # Check tests count in tests/
    test_files = sorted((ROOT / "tests").rglob("test_*.py"))

    payload = {
        "hash_checks": hash_checks,
        "all_recorded_hashes_match": all(h["match"] for h in hash_checks),
        "phase4_checkpoints_count": len(ckpt_files),
        "phase4_checkpoints_bad": bad_ckpts,
        "phase5_checkpoints_on_disk": p5_ckpts,
        "figures_count": len(figs),
        "figure_source_csvs_count": len(src_csvs),
        "phase5_result_files_count": len(p5_res),
        "figure_trace": fig_trace,
        "source_csv_trace": src_trace,
        "pdf_audit": {
            "exists": pdf_path.exists(),
            "bytes": pdf_path.stat().st_size,
            "header": pdf_header,
            "has_eof": pdf_eof,
            "page_count_regex": page_objs,
        },
        "table2_trace_checks": table2_checks,
        "table2_all_match": all(c["match"] for c in table2_checks),
        "footnote_rf_h7_primary": {"pr_auc": rf_h7_pr, "roc_auc": rf_h7_roc, "reported_in_md": "0.8586 / 0.624*"},
        "test_files": [t.relative_to(ROOT).as_posix() for t in test_files],
    }

    (P6_RES / "p6_a01_integrity_audit.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Hash checks: {sum(h['match'] for h in hash_checks)}/{len(hash_checks)} matched")
    print(f"Phase 4 ckpts: {len(ckpt_files)} loaded OK (bad={len(bad_ckpts)}), Phase 5 ckpts={len(p5_ckpts)}")
    print(f"Figures={len(figs)}, SourceCSVs={len(src_csvs)}, P5ResultFiles={len(p5_res)}, PDF pages={page_objs}")
    print(f"Table 2 trace checks: {sum(c['match'] for c in table2_checks)}/{len(table2_checks)} matched")
    print(f"Table 2 E1_weather_rf H7 primary actual PR={rf_h7_pr:.4f}, ROC={rf_h7_roc:.4f}")
    return payload


if __name__ == "__main__":
    run_part_a_audit()
