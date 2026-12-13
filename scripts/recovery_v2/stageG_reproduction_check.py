"""Stage G G1 historical reproduction comparison (all 27 outer fits x {cal, D, R, DR, P}) against Stage C main B1_tv.

Compares: feature inputs (cache hashes, matrices), covariate construction (design columns, number of covariates),
fold assignments (train / test leaf sets), evaluation populations (test leaves with log-lik, test origins), event
definition (event intervals among test leaves vs independently rebuilt intervals from the raw observation table),
selected penalties, training objective, per-leaf held-out log-lik and per-origin H3/H5/H7 risks.
Writes runs/recovery_v2/stageG/g1/reproduction_check.json and reproduction_check_by_fit.csv.
"""
from pathlib import Path
import sys, json, hashlib
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts/recovery_v2"))
from src.recovery_v2.survival import leaf_intervals, interval_rows
import run_stageC_models as C
import run_stageG_models as M

G = ROOT / "runs/recovery_v2/stageG/g1"; SC = ROOT / "runs/recovery_v2/stageC"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
base = pd.read_csv(sorted((ROOT / "runs/recovery_v2/stageG/integrity").glob("baseline_sha256_*.tsv"))[0], sep="\t").set_index("path").sha256
rep = {}
cache = "runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz"
rep["feature_cache_unchanged_since_baseline"] = sha(ROOT / cache) == base[cache]
rep["R_block_equals_cache"] = bool(np.array_equal(M.BLOCKS["R"], np.load(ROOT / cache, allow_pickle=True)["X"].astype(float)))
rep["P_block_equals_placl"] = bool(np.array_equal(M.BLOCKS["P"][:, 0], C.SG[:, 2]))
obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
iv = interval_rows(leaf_intervals(obs, set(C.meta.leaf_UID)))
rep["event_definition_rebuilt_intervals_equal"] = bool(len(iv) == len(C.IR0) and np.allclose(iv.ta.values, C.IR0.ta.values) and np.array_equal(iv.y.values, C.IR0.y.values))

cf = pd.read_csv(SC / "stageC_fits.csv"); cf = cf[(cf.family == "main") & (cf.model == "B1_tv")].set_index(["covset", "protocol", "fold"])
cl = pd.read_csv(SC / "stageC_leaf_loglik.csv.gz"); cl = cl[(cl.family == "main") & (cl.model == "B1_tv")].set_index(["covset", "protocol", "fold", "leaf_UID"]).ll
cp = pd.read_csv(SC / "stageC_predictions.csv.gz"); cp = cp[(cp.family == "main") & (cp.model == "B1_tv")].set_index(["covset", "protocol", "fold", "sample_id"])
gf = pd.read_csv(G / "g1_fits.csv").set_index(["covset", "protocol", "fold"])
gl = pd.read_csv(G / "g1_leaf_loglik.csv.gz").set_index(["covset", "protocol", "fold", "leaf_UID"]).ll
gp = pd.read_csv(G / "g1_predictions.csv.gz").set_index(["covset", "protocol", "fold", "sample_id"])
gi = pd.read_csv(G / "g1_interval_loglik.csv.gz")
rows = []
for cs in ("cal", "D", "R", "DR", "P"):
    for (prot, fold), (trL, teL) in C.FOLDS["full"].items():
        a, c = gf.loc[(cs, prot, fold)], cf.loc[(cs, prot, fold)]
        la, lc = gl.loc[(cs, prot, fold)], cl.loc[(cs, prot, fold)]
        pa, pc = gp.loc[(cs, prot, fold)], cp.loc[(cs, prot, fold)]
        ev = gi[(gi.covset == cs) & (gi.protocol == prot) & (gi.fold == fold)]
        ref_ev = C.IR0[C.IR0.leaf_UID.isin(teL)]
        k = [f"risk_H{h}" for h in (3, 5, 7)]
        rows.append(dict(covset=cs, protocol=prot, fold=fold,
                         same_pair=bool(a.lam_cov == c.lam_cov and a.lam_spl == c.lam_spl),
                         same_cats=a.cats if isinstance(a.cats, str) else "", expected_cats="|".join(C.cats_for(cs, prot)),
                         n_cov_equal=bool(a.n_cov == c.n_cov), n_train_equal=bool(a.n_train_leaves == c.n_train_leaves),
                         n_test_equal=bool(a.n_test_leaves == c.n_test_leaves), test_leaf_set_equal=bool(set(la.index) == set(lc.index)),
                         n_test_origins_equal=bool(a.n_test_origins == c.n_test_origins), origin_set_equal=bool(set(pa.index) == set(pc.index)),
                         n_event_intervals_g=int(ev.y.sum()), n_event_intervals_ref=int(ref_ev.y.sum()), n_intervals_g=len(ev), n_intervals_ref=len(ref_ev),
                         train_nll_absdiff=float(abs(a.train_nll - c.train_nll)), leaf_ll_maxabs=float((la - lc.loc[la.index]).abs().max()),
                         risk_maxabs=float((pa[k] - pc.loc[pa.index, k]).abs().max().max())))
R = pd.DataFrame(rows)
R["cats_ok"] = R.same_cats.fillna("") == R.expected_cats
R["ok"] = (R.same_pair & R.cats_ok & R.n_cov_equal & R.n_train_equal & R.n_test_equal & R.test_leaf_set_equal & R.n_test_origins_equal & R.origin_set_equal
           & (R.n_event_intervals_g == R.n_event_intervals_ref) & (R.n_intervals_g == R.n_intervals_ref)
           & (R.train_nll_absdiff <= 1e-6) & (R.leaf_ll_maxabs <= 1e-6) & (R.risk_maxabs <= 1e-6))
R.to_csv(G / "reproduction_check_by_fit.csv", index=False)
rep.update(n_fits=len(R), n_ok=int(R.ok.sum()), failures=R[~R.ok][["covset", "protocol", "fold"]].to_dict("records"),
           max_train_nll_absdiff=float(R.train_nll_absdiff.max()), max_leaf_ll_absdiff=float(R.leaf_ll_maxabs.max()), max_risk_absdiff=float(R.risk_maxabs.max()))
rep["all_ok"] = bool(rep["n_ok"] == rep["n_fits"] and rep["feature_cache_unchanged_since_baseline"] and rep["R_block_equals_cache"]
                     and rep["P_block_equals_placl"] and rep["event_definition_rebuilt_intervals_equal"])
json.dump(rep, open(G / "reproduction_check.json", "w"), indent=1)
print(json.dumps(rep, indent=1))
