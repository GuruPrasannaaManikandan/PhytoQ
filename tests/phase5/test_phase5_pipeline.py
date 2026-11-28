"""Automated tests for Phase 5 strict cohorts, VQC entanglement ablations, and Zenodo loader."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import torch

from src.models.deep_models import MultimodalTokenAttentionNet
from src.models.quantum_layers import VariationalQuantumTransform
from src.phase5.run_external_zenodo_wheat import load_zenodo_longitudinal
from src.phase5.strict_cohorts import build_strict_cohorts_and_temporal_audit

BASE = Path(__file__).resolve().parents[2]


def test_strict_cohort_definitions_and_counts():
    df = pd.read_csv(
        BASE / "data/processed/phase5/phase5_cohort_manifest.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    assert len(df) == 1628
    assert df["cohort_A"].sum() == 1628
    assert int(df["cohort_B"].sum()) == 670
    assert int(df["cohort_D"].sum()) == 958
    assert int(df["cohort_B"].sum() + df["cohort_D"].sum()) == 1628
    # Verify exact partition of D = D1 + D2 + D3
    assert int(df["cohort_D1_small_lt500"].sum() + df["cohort_D2_incip_500_999"].sum() + df["cohort_D3_margin_ge1000"].sum()) == 958
    # Strict Cohort B has strictly zero 85 pixels and C1 is strictly fungal-free inside B
    assert (df.loc[df["cohort_B"], "n85"] == 0).all()
    assert (df.loc[df["cohort_C1_no_fungal"], "n_rust_at_t0"] == 0).all()
    assert (df.loc[df["cohort_C1_no_fungal"], "n_pycn_at_t0"] == 0).all()
    assert int(df["cohort_C1_no_fungal"].sum()) == 326
    assert int(df["cohort_C2_zero_damage"].sum()) == 326


def test_vqc_entanglement_and_backprop_variants():
    for ent in ("ring", "linear", "none"):
        vqc = VariationalQuantumTransform(n_qubits=4, n_layers=2, reupload=True, entanglement=ent)
        x = torch.randn(3, 4, requires_grad=True)
        out = vqc(x)
        assert out.shape == (3, 4)
        assert torch.isfinite(out).all()
        out.sum().backward()
        assert x.grad is not None and torch.isfinite(x.grad).all()

    mod = MultimodalTokenAttentionNet(
        weather_channels=11,
        rgb_dim=16,
        meta_dim=8,
        enc_hidden=16,
        d_bot=4,
        n_layers=1,
        use_quantum=True,
        reupload=False,
        entanglement="linear",
        dropout=0.1,
    )
    logits, attn = mod(
        torch.randn(2, 24, 11),
        torch.randn(2, 4, 16),
        torch.zeros(2, 4),
        torch.ones(2, 4),
        torch.randn(2, 8),
    )
    assert logits.shape == (2,)
    assert attn.shape == (2, 4, 4)
    assert torch.allclose(attn.sum(dim=-1), torch.ones(2, 4), atol=1e-4)


def test_zenodo_longitudinal_causal_bounds_and_folds():
    seq, tab, y, folds, tab_names, meta = load_zenodo_longitudinal(base=BASE)
    assert seq.shape == (240, 3, 10)
    assert tab.shape[0] == 240 and len(tab_names) == tab.shape[1]
    assert len(np.unique(folds)) == 5
    # Verify normalized DAI inputs stay strictly in DAI 20, 26, 27 ([0.0, 0.6, 0.7]) -> no DAI>=33 leakage
    dai_norm = seq[:, :, -1]
    assert float(dai_norm.max()) <= 0.71
    assert set(np.unique(y).tolist()) == {0, 1}


def test_phase5_artifacts_and_figure_sources_exist():
    fig_dir = BASE / "docs/phase5/figures"
    src_dir = BASE / "data/processed/phase5/figure_source_data"
    expected_figs = [
        "p5_fig01_architecture_and_pipeline.png",
        "p5_fig02_strict_cohort_examples.png",
        "p5_fig03_cohort_funnel_and_intervals.png",
        "p5_fig04_main_model_benchmark_cis.png",
        "p5_fig05_strict_lesion_free_cv.png",
        "p5_fig06_year_shift_and_calibration.png",
        "p5_fig07_robustness_window_noise_geom.png",
        "p5_fig08_quantum_classical_ablations.png",
        "p5_fig09_external_zenodo_and_track_b.png",
        "p5_fig10_gradcam_and_weather_saliency.png",
        "p5_fig11_modality_drop_and_attention.png",
        "p5_fig12_subgroup_and_failure_modes.png",
    ]
    for fn in expected_figs:
        fp = fig_dir / fn
        assert fp.exists() and fp.stat().st_size > 1000, f"Missing/empty figure {fn}"

    csvs = list(src_dir.glob("*.csv"))
    assert len(csvs) >= 12
    for c in csvs:
        assert len(pd.read_csv(c)) > 0, f"Empty source CSV {c}"
