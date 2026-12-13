"""recovery_v2 Stage D verification: independent recomputation of the D6 sensitivity deltas and the D4 fold-level
(Nadeau-Bengio) intervals from the raw fit / task pickles, by code separate from run_stageD.analyse. Exit 1 on mismatch."""
from pathlib import Path
import sys, json, pickle
import numpy as np, pandas as pd
from scipy import stats
ROOT = Path(__file__).resolve().parents[2]
D, Cdir = ROOT / "runs/recovery_v2/stageD", ROOT / "runs/recovery_v2/stageC"
fails = []
# D6: per-leaf mean over folds of R minus cal, per sensitivity x protocol
recs = [pickle.load(open(f, "rb")) for f in sorted((D / "fits").glob("sens__*.pkl"))]
rows = []
for r in recs:
    fam, sid, code, prot, fold = r["job"]
    for u, v in zip(r["lls"].leaf_UID, r["lls"].ll): rows.append((sid, prot, code, u, v))
X = pd.DataFrame(rows, columns=["sid", "prot", "code", "leaf", "ll"]).groupby(["sid", "prot", "code", "leaf"]).ll.mean().unstack("code")
mine = (X["R"] - X["cal"]).groupby(level=[0, 1]).mean()
SE = pd.read_csv(D / "D6_sensitivity.csv").set_index(["sens", "protocol"])
dev6 = float((mine.loc[SE.index] - SE.delta_R_cal).abs().max())
if dev6 > 1e-4: fails.append(f"D6 delta deviation {dev6}")  # D6 table is rounded to 4 dp
# D4: fold-level corrected t from Stage C pickles (B1 main R vs cal etc. as listed in the comparisons table)
C = pd.read_csv(Cdir / "stageC_comparisons.csv"); prim = C[C.family == "primary"]
L = pd.read_csv(Cdir / "stageC_leaf_loglik.csv.gz"); L = L[L.protocol == "grouped_cv"]
s8 = pd.read_csv(ROOT / "runs/recovery_v2/stage8/stage8_leaf_loglik.csv.gz"); s8 = s8[(s8.fit == "tuned") & (s8.protocol == "grouped_cv")]
D4 = pd.read_csv(D / "D4_bootstrap_unit.csv").set_index("contrast"); dev4 = 0.0
for r in prim.itertuples():
    def get(k):
        p = k.split("|")
        x = s8[(s8.model == p[1]) & (s8.covset == p[2])] if p[0] == "stage8" else L[(L.family == p[0]) & (L.model == p[1]) & (L.covset == p[2]) & (L.timescale == p[3])]
        return x[["fold", "leaf_UID", "ll"]]
    m = get(r.A_key).merge(get(r.B_key), on=["fold", "leaf_UID"])
    fd = m.assign(d=m.ll_x - m.ll_y).groupby("fold").d.mean(); nte = m.groupby("fold").size().mean()
    se = np.sqrt(fd.var(ddof=1) * (1 / len(fd) + nte / (460 - nte))); lo = fd.mean() - stats.t.ppf(0.975, len(fd) - 1) * se
    dev4 = max(dev4, abs(lo - D4.loc[r.contrast, "nb_ci_lo"]))
if dev4 > 1e-4: fails.append(f"D4 deviation {dev4}")
res = dict(d6_rows=len(SE), d6_max_dev=dev6, d4_rows=len(prim), d4_max_dev=dev4, failures=fails)
json.dump(res, open(D / "verify_stageD.json", "w"), indent=1); print(res); sys.exit(1 if fails else 0)
