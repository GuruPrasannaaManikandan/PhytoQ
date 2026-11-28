"""Unit tests for PhytoQ evaluation metrics, ECE calibration, thresholds, and cluster CIs."""

import numpy as np
import pandas as pd

from src.evaluation.metrics import (
    cluster_bootstrap_ci,
    compute_binary_metrics,
    compute_ece,
    paired_cluster_bootstrap_test,
    select_validation_threshold,
)


def test_metrics_and_ece_perfect_vs_noisy():
    y = np.array([0, 0, 1, 1, 0, 1, 0, 1])
    p_good = np.array([0.05, 0.1, 0.9, 0.85, 0.15, 0.95, 0.2, 0.88])
    m = compute_binary_metrics(y, p_good, threshold=0.5, days_until_lesion=np.array([np.nan, np.nan, 2.0, 1.5, np.nan, 2.5, np.nan, 1.0]))
    assert m["pr_auc"] > 0.99
    assert m["roc_auc"] > 0.99
    assert m["ece"] < 0.20
    assert m["tp_median_lead_days"] == 1.75


def test_select_validation_threshold_finds_separation():
    y = np.array([0, 0, 0, 1, 1, 1])
    p = np.array([0.1, 0.2, 0.25, 0.35, 0.4, 0.8])
    th = select_validation_threshold(y, p)
    assert 0.25 < th <= 0.36


def test_cluster_bootstrap_and_paired_test():
    rng = np.random.default_rng(123)
    clusters = np.repeat(np.arange(20), 6)
    y = (rng.random(120) > 0.6).astype(int)
    p_a = np.clip(0.3 + 0.4 * y + 0.1 * rng.standard_normal(120), 0.01, 0.99)
    p_b = np.clip(0.5 + 0.05 * rng.standard_normal(120), 0.01, 0.99)

    ci = cluster_bootstrap_ci(y, p_a, clusters=clusters, n_boot=100, seed=42)
    assert ci["pr_auc_ci95"][0] < ci["pr_auc_ci95"][1]

    tst = paired_cluster_bootstrap_test(y, p_a, p_b, clusters=clusters, n_boot=100, seed=42)
    assert tst["delta_pr_auc"] > 0.1
    assert 0.0 <= tst["pr_p_value"] <= 1.0
