"""recovery_v2 Stage 4b: realistic within-season forward-chaining deployment test.

For a cutoff day c in a season: train on origins whose k-day outcome was already observable before c
(t0 + k <= c, so no future labels), test on origins with t0 >= c in plots NOT used for training (plot-disjoint).
Models reuse the Stage 4 definitions. Single site, 2 seasons: this is a temporal stress test, not external validation.
"""
from pathlib import Path
import sys, importlib.util
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from sklearn.model_selection import GroupShuffleSplit
from src.recovery.r1 import score, SEED

spec = importlib.util.spec_from_file_location("s4", ROOT / "scripts/recovery_v2/run_stage4_leakage.py")
src = open(spec.origin).read().split("rows, comps, folds = [], [], []")[0]  # reuse setup + model defs only
g = {"__file__": spec.origin}; exec(compile(src, spec.origin, "exec"), g)
S, predict = g["S"], g["predict"]
MODELS = ["B0_base_rate", "D_date", "DT_date_design", "DT_plus_originidx", "DT_plus_dayssinceentry", "W_weather_only", "DTW_date_design_weather"]
rows = []
for year in (2023, 2024):
    Y = S[S.year == year]
    plots = Y.plot_UID.unique()
    gss = GroupShuffleSplit(n_splits=1, test_size=0.4, random_state=SEED)
    tr_p, te_p = next(gss.split(Y, groups=Y.plot_UID))
    trP, teP = set(Y.iloc[tr_p].plot_UID), set(Y.iloc[te_p].plot_UID)
    for cut in (154, 157, 160):
        for k in (3, 5, 7):
            y = f"label_H{k}"
            tr = Y[Y.plot_UID.isin(trP) & (Y.doy + k <= cut) & Y[y].notna()]
            te = Y[Y.plot_UID.isin(teP) & (Y.doy >= cut) & Y[y].notna()]
            if tr[y].nunique() < 2 or te[y].nunique() < 2 or len(te) < 30:
                rows.append(dict(year=year, cutoff_doy=cut, horizon=k, model="ALL", note="insufficient", n_train=len(tr), n_test=len(te))); continue
            for m in MODELS:
                p = predict(m, tr, te, y)
                rows.append(dict(year=year, cutoff_doy=cut, horizon=k, model=m, n_train=len(tr), n_test=len(te),
                                 **score(te[y].to_numpy(int), p, te.plot_UID.to_numpy())))
R = pd.DataFrame(rows); R.to_csv(ROOT / "runs/recovery_v2/stage4/recovery_v2_stage4b_forward_chaining.csv", index=False)
ok = R[R.model != "ALL"]
print(ok.pivot_table(index=["year", "cutoff_doy", "horizon"], columns="model", values="pr_auc").round(3).to_string())
print(R[R.model == "ALL"].to_string())
print(ok.groupby(["year","cutoff_doy","horizon"])[["n_train","n_test","base_rate"]].first().round(3).to_string())
