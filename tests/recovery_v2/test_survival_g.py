"""Checks for src/recovery_v2/survival_g.py. All interval data here are SYNTHETIC, generated in the test."""
import numpy as np, pandas as pd, pytest
from src.recovery_v2.survival import Design, GRID, _idx
from src.recovery_v2.survival_c import TVModelC
from src.recovery_v2.survival_g import TVModelG, train_window_rows, window_labels, train_base_rate


def _synthetic(n=150, seed=0):
    rng = np.random.default_rng(seed); rows, orig = [], []
    for i in range(n):
        leaf = f"L{i}"; T = 150 + rng.gamma(4, 2.5)
        imgs = 145 + np.cumsum(rng.choice([1.0, 2.0, 3.0], 20)) + rng.uniform(0, 0.3)
        imgs = imgs[imgs < 185]
        if T <= imgs[0]:
            continue
        j = np.searchsorted(imgs, T); upto = imgs[:j + 1] if j < len(imgs) else imgs
        for a, b in zip(upto[:-1], upto[1:]):
            rows.append(dict(leaf_UID=leaf, ta=a, tb=b, y=int(j < len(imgs) and b == imgs[j]), grp=str(i % 2)))
        for t in upto[:-1] if j < len(imgs) else upto:
            orig.append(dict(leaf_UID=leaf, t0f=t, grp=str(i % 2)))
    IR = pd.DataFrame(rows); O = pd.DataFrame(orig)
    return IR, O


def _fit(cls, IR, cutoff=None):
    tr = IR if cutoff is None else IR[IR.tb <= cutoff].reset_index(drop=True)
    Z = (tr.grp == "1").to_numpy(float)[:, None]
    return cls("B1_tv", Design([]), lam_cov=1.0, lam_spl=1.0).fit(tr, Z, tr), tr


def test_identical_to_tvmodelc_before_cutoff_and_constant_beyond():
    IR, _ = _synthetic()
    mc, tr = _fit(TVModelC, IR, 160.0); mg, _ = _fit(TVModelG, IR, 160.0)
    assert np.allclose(mc.b.detach().numpy(), mg.b.detach().numpy())
    k = _idx(mg.t_last); lc = (mc._B @ mc.b).detach().numpy(); lg = mg.log_hazard_grid()
    assert mg.t_last <= 160.0
    assert np.allclose(lg[:k + 1], lc[:k + 1])                  # before and at t_last: unchanged
    assert np.allclose(lg[k:], lg[k])                          # beyond: constant at the value at t_last
    Z = (tr.grp == "1").to_numpy(float)[:, None]
    assert np.allclose(mc.interval_loglik(tr, Z, tr), mg.interval_loglik(tr, Z, tr))  # training rows unaffected


@pytest.mark.parametrize("t0", [150.0, 159.9, 160.0, 170.0, 185.0, 189.0])
def test_predictions_finite_and_bounded_before_at_and_beyond_cutoff(t0):
    IR, _ = _synthetic(); mg, _ = _fit(TVModelG, IR, 160.0)
    for z in (0.0, 1.0, 1e6):  # including an extreme covariate value
        for k in (3, 5, 7):
            r = mg.risk(np.array([t0]), k, np.array([[z]]), pd.DataFrame(index=[0]))
            assert np.isfinite(r).all() and (r >= 0).all() and (r <= 1).all()


def test_tail_risk_rate_constant_beyond_cutoff():
    IR, _ = _synthetic(); mg, _ = _fit(TVModelG, IR, 160.0)
    z = np.array([[0.0]]); m = pd.DataFrame(index=[0])
    r1 = mg.risk(np.array([170.0]), 3, z, m); r2 = mg.risk(np.array([180.0]), 3, z, m)
    assert np.allclose(r1, r2)


def test_only_b1_supported():
    with pytest.raises(ValueError):
        TVModelG("A1_tv", Design([]))


def test_window_labels_with_no_cutoff_match_certain_label_rule():
    IR, O = _synthetic()
    lab = window_labels(IR, O, 3.0)
    ev = IR[IR.y == 1].groupby("leaf_UID").tb.min(); L = pd.concat([IR.ta, IR.tb[IR.y == 0]]).groupby(pd.concat([IR.leaf_UID, IR.leaf_UID[IR.y == 0]])).max()
    R = O.leaf_UID.map(ev); Lm = O.leaf_UID.map(L)
    exp = np.where(R - O.t0f <= 3, 1.0, np.where(Lm - O.t0f >= 3, 0.0, np.nan))
    assert np.array_equal(np.nan_to_num(lab.to_numpy(), nan=-1), np.nan_to_num(exp, nan=-1))


def test_no_future_information_in_training_window_and_base_rate():
    IR, O = _synthetic(); cut = 160.0
    leaves = sorted(IR.leaf_UID.unique()); trL = set(leaves[::2])
    tr = train_window_rows(IR, trL, cut)
    assert (tr.tb <= cut).all() and set(tr.leaf_UID) <= trL
    b1, n1 = train_base_rate(IR, O, trL, 3.0, cut)
    # Alter everything after the cutoff and everything about test leaves: the baseline must not change.
    IR2 = IR.copy(); late = IR2.tb > cut; IR2.loc[late, "y"] = 1 - IR2.loc[late, "y"]
    IR2.loc[~IR2.leaf_UID.isin(trL), "y"] = 1
    b2, n2 = train_base_rate(IR2, O, trL, 3.0, cut)
    assert (b1, n1) == (b2, n2) and n1 > 0
    lab = window_labels(IR[IR.leaf_UID.isin(trL)], O[O.leaf_UID.isin(trL) & (O.t0f <= cut)], 3.0, cut).dropna()
    oo = O.loc[lab.index]; assert ((oo.t0f + 3 <= cut + 1e-9) | (lab == 1)).all()
