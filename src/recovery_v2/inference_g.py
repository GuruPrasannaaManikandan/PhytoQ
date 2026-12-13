"""Stage G inference helpers (doc 16 P3 / P9.2): plot-cluster bootstrap, two-way plot x imaging-date pigeonhole
bootstrap, Nadeau-Bengio corrected resampled t, and Holm.

Pigeonhole bootstrap (crossed random effects): in every resample, plots are drawn with replacement from the plot
levels (multiplicities w_p) and, INDEPENDENTLY, imaging dates are drawn with replacement from the date levels
(multiplicities w_d). Observation i (one plot p(i), one start date d(i)) gets weight w_p(i) * w_d(i). The statistic is
the weighted mean sum(w v) / sum(w). Plot and date are never merged into one factor, and observations are never
resampled individually. A resample with sum(w) == 0 is degenerate; it is counted and excluded (reported).
"""
from __future__ import annotations
import numpy as np
from scipy import stats


def _codes(x):
    u, c = np.unique(np.asarray(x), return_inverse=True)
    return c, len(u)


def multiplicities(n_levels: int, rng: np.random.Generator) -> np.ndarray:
    return np.bincount(rng.integers(0, n_levels, n_levels), minlength=n_levels).astype(float)


def weighted_mean(v, w):
    s = w.sum()
    return np.nan if s == 0 else float((w * v).sum() / s)


def pigeonhole_weights(p_codes, d_codes, wp, wd):
    return wp[p_codes] * wd[d_codes]


def pigeonhole_bootstrap(v, plots, dates, B: int = 2000, seed: int = 0):
    """Returns dict(stats, n_unique_plots, n_unique_dates, n_degenerate)."""
    v = np.asarray(v, float); pc, P = _codes(plots); dc, D = _codes(dates)
    rng = np.random.default_rng(seed)
    out = np.empty(B); up = np.empty(B, int); ud = np.empty(B, int); deg = 0
    for b in range(B):
        wp, wd = multiplicities(P, rng), multiplicities(D, rng)
        up[b], ud[b] = int((wp > 0).sum()), int((wd > 0).sum())
        out[b] = weighted_mean(v, pigeonhole_weights(pc, dc, wp, wd))
        deg += int(np.isnan(out[b]))
    return dict(stats=out[~np.isnan(out)], n_unique_plots=up, n_unique_dates=ud, n_degenerate=deg, n_plots=P, n_dates=D)


def oneway_bootstrap(v, groups, B: int = 2000, seed: int = 0):
    v = np.asarray(v, float); gc, G = _codes(groups); rng = np.random.default_rng(seed)
    return np.array([weighted_mean(v, multiplicities(G, rng)[gc]) for _ in range(B)])


def cluster_bootstrap_mean(values_by_cluster_sum, counts_by_cluster, B: int = 2000, seed: int = 0):
    """Ratio estimator sum(cluster sums) / sum(cluster counts) with clusters resampled (plot-cluster bootstrap)."""
    s = np.asarray(values_by_cluster_sum, float); n = np.asarray(counts_by_cluster, float); G = len(s)
    rng = np.random.default_rng(seed); out = np.empty(B)
    for b in range(B):
        w = multiplicities(G, rng); out[b] = (w * s).sum() / (w * n).sum()
    return out


def boot_ci_p(est: float, boots: np.ndarray, level: float = 0.95):
    """Percentile CI and two-sided p (proportion of resamples on the far side of 0, doubled; floor 1/(B+1))."""
    a = (1 - level) / 2
    lo, hi = np.quantile(boots, [a, 1 - a])
    B = len(boots)
    p = 2 * min((boots <= 0).sum() + 1, (boots >= 0).sum() + 1) / (B + 1)
    return float(lo), float(hi), float(min(p, 1.0))


def corrected_t(deltas, n_train: float, n_test: float):
    """Nadeau & Bengio (2003) corrected resampled t over J fold-level differences; df = J - 1."""
    d = np.asarray(deltas, float); J = len(d)
    var = d.var(ddof=1) * (1 / J + n_test / n_train)
    t = d.mean() / np.sqrt(var) if var > 0 else np.inf * np.sign(d.mean())
    return float(t), float(2 * stats.t.sf(abs(t), J - 1)), J - 1


def holm(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p); adj = np.empty(m)
    run = 0.0
    for r, i in enumerate(o):
        run = max(run, (m - r) * p[i]); adj[i] = min(run, 1.0)
    return adj
