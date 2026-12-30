"""Exploratory check (2026-12-30), NOT part of the registered plan: Nadeau-Bengio corrected resampled t-test on the saved
Stage B grouped-CV fits (25 folds), circuits vs the matched linear and trigonometric heads. No model is refitted.
Same variance correction as the Stage D/G tests: var * (1/25 + n_test/n_train), n_test/n_train = 1/4, df = 24.
Writes runs/recovery_v2/stageB/exploratory_corrected_t.csv.
"""
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats

R = Path(__file__).resolve().parents[2] / "runs/recovery_v2/stageB"
C = ["q1", "q2_L1", "q3_noreup", "q4_none", "q4_chain", "q_zz", "q_frozen"]
f = pd.read_csv(R / "stageB_fits.csv"); f = f[f.protocol == "grouped_cv"]; out = []
for mode in ("add", "replace"):
    P = f[f["mode"] == mode].pivot(index="fold", columns="config", values="test_ll_per_leaf")
    for b in ("lin", "trig"):
        r = []
        for a in C + (["trig", "mlp", "tanh"] if b == "lin" else []):
            d = (P[a] - P[b]).to_numpy(); assert len(d) == 25 and np.isfinite(d).all()
            t = d.mean() / np.sqrt(d.var(ddof=1) * (1 / 25 + 1 / 4))
            r.append(dict(mode=mode, A=a, B=b, delta_fold_mean=d.mean(), t=t, p=2 * stats.t.sf(abs(t), 24)))
        r = pd.DataFrame(r); k = r.A.isin(C); p = r.p[k].sort_values(); m = len(p)
        r.loc[p.index, "p_holm_7"] = np.minimum(1, np.maximum.accumulate(p.to_numpy() * np.arange(m, 0, -1))); out.append(r)
out = pd.concat(out); out.to_csv(R / "exploratory_corrected_t.csv", index=False); print(out.round(4).to_string(index=False))
