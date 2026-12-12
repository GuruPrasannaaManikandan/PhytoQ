"""Synthetic-data checks for src/recovery_v2/survival.py (data here are SYNTHETIC, generated in the test)."""
import numpy as np, pandas as pd
from src.recovery_v2.survival import SurvModel, Design, T0


def _synthetic(n=400, seed=0):
    rng = np.random.default_rng(seed)
    x = rng.integers(0, 2, n)
    k, lam, beta = 3.0, 15.0, 0.8
    u = rng.uniform(size=n)
    T = T0 + lam * (-np.log(u) / np.exp(beta * x)) ** (1 / k)  # Weibull PH event times
    E = T0 + 5 + rng.uniform(0, 1, n)
    rows = []
    for i in range(n):
        if T[i] <= E[i]:
            continue  # delayed entry: only leaves event-free at entry are observed
        imgs = E[i] + np.cumsum(rng.choice([0.9, 1.0, 1.1, 3.0], 40))
        imgs = np.concatenate([[E[i]], imgs[imgs < T0 + 45]])
        after = imgs[imgs >= T[i]]
        if len(after):
            R = after[0]; L = imgs[imgs < T[i]][-1]; t_img = imgs[imgs <= R]; ev = True
        else:
            R = np.inf; L = imgs[-1]; t_img = imgs; ev = False
        rows.append(dict(E=E[i], L=L, R=R, event=ev, img_t=t_img, grp=str(x[i])))
    return pd.DataFrame(rows)


def test_interval_censored_weibull_recovers_parameters():
    iv = _synthetic()
    d = Design(["grp"], l2=1e-4)
    m = SurvModel("B_ic_weibull", d).fit(iv, iv)
    assert abs(float(np.exp(m.lk.detach())) - 3.0) < 0.6
    assert abs(m.coefs()["grp=1"] - 0.8) < 0.3


def test_all_designs_fit_and_risk_is_monotone_in_horizon():
    iv = _synthetic(300, 1)
    for kind in ["A0_naive_logit", "A1_interval_cll", "B_ic_spline", "B_ic_weibull"]:
        m = SurvModel(kind, Design(["grp"])).fit(iv, iv)
        assert np.isfinite(m.train_nll)
        t0 = np.full(len(iv), T0 + 10.0)
        r3, r7 = m.risk(t0, 3, iv), m.risk(t0, 7, iv)
        assert np.all((r3 >= 0) & (r3 <= 1)) and np.all(r7 >= r3 - 1e-12)
        assert np.all(np.isfinite(m.leaf_loglik(iv, iv)))


def test_tv_models_recover_time_varying_effect():
    """SYNTHETIC: hazard multiplied by exp(0.7*z) with z changing per interval; TV models should recover ~0.7."""
    from src.recovery_v2.survival import TVModel, interval_rows
    rng = np.random.default_rng(3)
    rows, zs = [], []
    for i in range(500):
        t, E = T0 + 5 + rng.uniform(), None
        E = t
        while t < T0 + 40:
            z = rng.normal(); dt = rng.choice([1.0, 1.0, 2.0])
            lam = 0.08 * np.exp(0.7 * z) * dt
            ev = rng.uniform() < 1 - np.exp(-lam)
            rows.append((f"l{i}", t, t + dt, int(ev))); zs.append([z]); t += dt
            if ev:
                break
    R = pd.DataFrame(rows, columns=["leaf_UID", "ta", "tb", "y"]); Z = np.array(zs)
    meta = pd.DataFrame(index=range(len(R)))
    for kind in ["B1_tv", "A1_tv"]:
        m = TVModel(kind, Design([]), l2=1e-4).fit(R, Z, meta)
        assert abs(float(m.dz.detach()[0]) / Z.std() - 0.7) < 0.2  # coefficient is on the standardised scale
        r = m.risk(np.full(5, T0 + 10.0), 3, Z[:5], meta.iloc[:5])
        assert np.all((r > 0) & (r < 1))
