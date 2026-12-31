"""recovery_v2 Stage J (POST HOC, doc 39 / directive 5.4): tree-ensemble survival baselines that respect interval censoring.

Discrete-time hazard on the interval rows: P(event in (t_a, t_b] | at risk at t_a) = p(features), fitted by a probabilistic
classifier with log loss. The per-interval log-likelihood y log p + (1 - y) log(1 - p) is exactly the interval likelihood of
the paper's survival model (p = 1 - exp(-Lambda)), so held-out scores are directly comparable; nothing about the outcome,
the cohort or the censoring changes. Features: calendar time t_a, interval length t_b - t_a, the design covariates (year,
treatment, genotype, one-hot) and the image covariates (the 29 standardised colour features in additive mode, or the first
four fold-fitted principal components in replacement mode, as for the heads). Right-censored random survival forests are not
used: they would treat the interval-censored event as exactly observed.
  gbm : sklearn HistGradientBoostingClassifier; rf : sklearn RandomForestClassifier (probabilities clipped to [1e-4, 1-1e-4]).
"""
from __future__ import annotations
import numpy as np, pandas as pd

# grids widened after a one-fold smoke test selected a corner of the first grids (doc 40, D7)
GRIDS = {"gbm": [dict(learning_rate=lr, max_leaf_nodes=ln, max_iter=it, l2_regularization=1.0) for lr in (0.01, 0.03, 0.1) for ln in (4, 8) for it in (50, 100, 300)],
         "rf": [dict(min_samples_leaf=ml, max_features=mf) for ml in (5, 10, 20, 50, 100) for mf in ("sqrt", 0.5)]}


class TreeSurv:
    def __init__(self, kind, params, mode="add", k=4, design_cols=("year", "trt", "genotype_name"), seed=20261211, synthetic=False):
        self.kind, self.params, self.mode, self.k, self.cols, self.seed, self.synthetic = kind, params, mode, k, list(design_cols), seed, synthetic

    def _X(self, rows, Z, meta):
        parts = [rows.ta.to_numpy()[:, None], (rows.tb - rows.ta).to_numpy()[:, None]]
        if not self.synthetic and self.cols:
            D = pd.get_dummies(meta[self.cols].astype(str)).reindex(columns=self.dcols, fill_value=0).to_numpy(float); parts.append(D)
        Zs = (Z - self.mu) / self.sd
        parts.append(Zs if (self.mode == "add" and not self.synthetic) else self.pca_transform(Z))
        return np.column_stack(parts)

    def pca_transform(self, Z):
        X = (Z - self.mu) / self.sd
        if self.synthetic: return X[:, : self.k]
        return ((X - self.m) @ self.V) / self.psd

    def fit(self, rows, Z, meta):
        from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
        self.mu, self.sd = Z.mean(0), Z.std(0) + 1e-9
        if not self.synthetic:
            X = (Z - self.mu) / self.sd; self.m = X.mean(0); U, S, Vt = np.linalg.svd(X - self.m, full_matrices=False)
            Vt = Vt * np.sign(Vt[:, :1]); self.V = Vt[: self.k].T; self.psd = ((X - self.m) @ self.V).std(0)
            self.dcols = list(pd.get_dummies(meta[self.cols].astype(str)).columns) if self.cols else []
        y = rows.y.to_numpy().astype(int)
        if self.kind == "gbm":
            self.clf = HistGradientBoostingClassifier(random_state=self.seed, early_stopping=False, **self.params)
        else:
            self.clf = RandomForestClassifier(n_estimators=500, random_state=self.seed, n_jobs=1, **self.params)
        self.clf.fit(self._X(rows, Z, meta), y); return self

    def interval_loglik(self, rows, Z, meta):
        p = np.clip(self.clf.predict_proba(self._X(rows, Z, meta))[:, 1], 1e-4, 1 - 1e-4); y = rows.y.to_numpy()
        return np.where(y == 1, np.log(p), np.log1p(-p))
