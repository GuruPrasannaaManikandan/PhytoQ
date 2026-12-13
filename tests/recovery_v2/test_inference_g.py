"""Checks for src/recovery_v2/inference_g.py. All data here are SYNTHETIC, generated in the test."""
import numpy as np
from src.recovery_v2.inference_g import (pigeonhole_weights, pigeonhole_bootstrap, oneway_bootstrap, multiplicities,
                                         weighted_mean, holm, corrected_t, _codes)


def _grid(P=20, D=15, rep=2):
    p = np.repeat(np.arange(P), D * rep); d = np.tile(np.repeat(np.arange(D), rep), P)
    return p, d


def test_weights_are_product_of_marginal_multiplicities():
    p, d = _grid(); rng = np.random.default_rng(1)
    wp, wd = multiplicities(20, rng), multiplicities(15, rng)
    w = pigeonhole_weights(p, d, wp, wd)
    assert np.array_equal(w, wp[p] * wd[d])
    assert wp.sum() == 20 and wd.sum() == 15


def test_plot_only_statistic_equals_plot_bootstrap_given_same_plot_draws():
    # Fully crossed balanced design: a plot-only statistic is unaffected by the date weights.
    p, d = _grid(); a = np.random.default_rng(2).normal(size=20); v = a[p]
    rng = np.random.default_rng(3)
    for _ in range(50):
        wp, wd = multiplicities(20, rng), multiplicities(15, rng)
        assert np.isclose(weighted_mean(v, pigeonhole_weights(p, d, wp, wd)), weighted_mean(v, wp[p]))


def test_date_only_statistic_equals_date_bootstrap_given_same_date_draws():
    p, d = _grid(); c = np.random.default_rng(4).normal(size=15); v = c[d]
    rng = np.random.default_rng(5)
    for _ in range(50):
        wp, wd = multiplicities(20, rng), multiplicities(15, rng)
        assert np.isclose(weighted_mean(v, pigeonhole_weights(p, d, wp, wd)), weighted_mean(v, wd[d]))


def test_crossed_effects_variance_exceeds_each_oneway_scheme():
    p, d = _grid(30, 25, 2); rng = np.random.default_rng(6)
    v = rng.normal(size=30)[p] + rng.normal(size=25)[d] + 0.5 * rng.normal(size=len(p))
    pig = pigeonhole_bootstrap(v, p, d, B=1500, seed=7)
    vp, vd = oneway_bootstrap(v, p, 1500, 8).var(), oneway_bootstrap(v, d, 1500, 9).var()
    assert pig["stats"].var() > vp and pig["stats"].var() > vd
    assert pig["n_degenerate"] == 0
    assert 0.5 < np.median(pig["n_unique_dates"]) / 25 < 0.75  # ~63% unique levels expected
    assert pig["n_plots"] == 30 and pig["n_dates"] == 25


def test_codes_do_not_merge_plot_and_date_levels():
    plots = np.array(["A", "A", "B"]); dates = np.array(["A", "B", "B"])  # same labels, different factors
    pc, P = _codes(plots); dc, D = _codes(dates)
    assert P == 2 and D == 2


def test_holm_and_corrected_t():
    adj = holm([0.01, 0.04, 0.03])
    assert np.allclose(adj, [0.03, 0.06, 0.06])
    t, pv, df = corrected_t(np.full(25, 0.1) + np.linspace(-0.01, 0.01, 25), 360, 90)
    assert df == 24 and t > 0 and pv < 0.05
