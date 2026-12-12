"""recovery_v2 Stage 7: simulated 4-qubit VQC inside the frozen classical survival reference (doc 05 section 7).

Identical to the reference: 2,023 origins / 2,018 intervals, fold map runs/recovery_v2/reference/reference_grouped_cv_fold_map.csv
(re-derived here and asserted equal), targets, metrics and seeds. Image covariates: the 29 hand-crafted RGB features.

Head inputs: first 4 principal components of the standardised RGB features, fitted on training rows of each fold.
Heads (src/recovery_v2/quantum_surv.py): lin, tanh, mlp (parameter-matched classical), trig (classical Fourier features of
the same per-qubit frequencies), vqc (trained circuit), vqc_frozen (random fixed circuit).
Modes: replace (design + head) and add (design + full linear RGB + head). Every head is fitted from 5 initialisation seeds
(SEED + s); the seed with the lowest penalised TRAINING loss is selected (no test information). All seeds' held-out
log-likelihoods are kept to measure initialisation sensitivity.
Pre-specified grid (no tuning on test folds): B1_tv lambda=1 all heads x modes; A1_tv lambda=1 heads lin/mlp/trig/vqc;
B1_tv lambda=10 heads lin/mlp/trig/vqc (regularisation sensitivity). References D and DR refitted with the same code.
Simulation only: exact noise-free state vector on CPU; no quantum hardware.
"""
from pathlib import Path
import sys, json, os, time
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from joblib import Parallel, delayed
from sklearn.model_selection import GroupKFold
from src.recovery.r1 import SEED
from src.recovery_v2.survival import leaf_intervals, interval_rows, Design, TVModel, frac_doy

OUT = ROOT / "runs/recovery_v2/stage7"; OUT.mkdir(parents=True, exist_ok=True)
REF = ROOT / "runs/recovery_v2/reference"
obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
assert S.sample_id.tolist() == pd.read_csv(REF / "reference_eligible_origins.csv").sample_id.tolist()
RG = np.load(ROOT / "runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz", allow_pickle=True)["X"].astype(float)
seg = S[["file_id"]].merge(obs[["file_id", "placl"]], on="file_id", how="left"); S["placl0"] = (seg.placl == 0).values
S["t0f"] = frac_doy(S.t0); S["key"] = S.leaf_UID + "|" + S.t0f.round(7).astype(str)
meta = S.groupby("leaf_UID")[["plot_UID", "year", "trt", "genotype_name"]].first().reset_index()
IR = interval_rows(leaf_intervals(obs, set(meta.leaf_UID))).merge(meta, on="leaf_UID")
IR["origin_row"] = (IR.leaf_UID + "|" + IR.ta.round(7).astype(str)).map(pd.Series(np.arange(len(S)), index=S.key)).astype(int)

HEADS = ["lin", "tanh", "mlp", "trig", "vqc", "vqc_frozen"]; CORE = ["lin", "mlp", "trig", "vqc"]
GRID = ([("B1_tv", h, m, 1.0) for h in HEADS for m in ("replace", "add")] + [("A1_tv", h, m, 1.0) for h in CORE for m in ("replace", "add")]
        + [("B1_tv", h, m, 10.0) for h in CORE for m in ("replace", "add")])
N_SEEDS = 5


def folds():
    plots = meta.plot_UID.unique(); fm = []
    for rep in range(5):
        perm = {p: i for i, p in enumerate(np.random.default_rng(SEED + rep).permutation(plots))}
        for f, (a, b) in enumerate(GroupKFold(5).split(meta, groups=meta.plot_UID.map(perm))):
            fm.extend(dict(repeat=rep, fold=f, leaf_UID=u, role="test") for u in meta.leaf_UID.iloc[b])
            yield "grouped_cv", f"r{rep}f{f}", set(meta.leaf_UID.iloc[a]), set(meta.leaf_UID.iloc[b])
    ref = pd.read_csv(REF / "reference_grouped_cv_fold_map.csv")
    key = ["repeat", "fold", "leaf_UID"]
    assert pd.DataFrame(fm)[key].sort_values(key).reset_index(drop=True).equals(ref[key].sort_values(key).reset_index(drop=True)), "fold map differs from reference"
    yield "loyo_2324", "fixed", set(meta[meta.year == 2023].leaf_UID), set(meta[meta.year == 2024].leaf_UID)
    yield "loyo_2423", "fixed", set(meta[meta.year == 2024].leaf_UID), set(meta[meta.year == 2023].leaf_UID)


def run_fold(prot, fold, trL, teL):
    import torch; torch.set_num_threads(1)
    from src.recovery_v2.quantum_surv import HeadTVModel
    tr, te = IR[IR.leaf_UID.isin(trL)].reset_index(drop=True), IR[IR.leaf_UID.isin(teL)].reset_index(drop=True)
    oi = np.flatnonzero(S.leaf_UID.isin(teL)); so = S.iloc[oi]; som = so[["leaf_UID"]].merge(meta, on="leaf_UID")
    cats = ["year", "trt", "genotype_name"] if prot == "grouped_cv" else ["trt", "genotype_name"]
    Ztr, Zte, Zo = RG[tr.origin_row.values], RG[te.origin_row.values], RG[oi]
    preds, lls, diag = [], [], []

    def record(name, kind, m, seed, selected):
        ll = m.interval_loglik(te, Zte, te)
        lls.append(pd.DataFrame(dict(protocol=prot, fold=fold, model=kind, covset=name, seed=seed, selected=selected,
                                     leaf_UID=te.leaf_UID.values, ll=ll)).groupby(
            ["protocol", "fold", "model", "covset", "seed", "selected", "leaf_UID"], as_index=False).ll.sum())
        if selected:
            for k in (3, 5, 7):
                preds.append(pd.DataFrame(dict(protocol=prot, fold=fold, model=kind, covset=name, horizon=k, sample_id=so.sample_id.values,
                    leaf_UID=so.leaf_UID.values, plot_UID=so.plot_UID.values, year=so.year.values, doy=so.doy.values, trt=so.trt.values,
                    placl0=so.placl0.values, y=so[f"label_H{k}"].values, interval=so[f"interval_H{k}"].values,
                    risk=m.risk(so.t0f.values, k, Zo, som))))

    for kind in ("B1_tv", "A1_tv"):
        for name in ("D", "DR"):
            m = TVModel(kind, Design(cats)).fit(tr, Ztr if name == "DR" else np.zeros((len(tr), 0)), tr)
            ll = m.interval_loglik(te, Zte if name == "DR" else np.zeros((len(te), 0)), te)
            lls.append(pd.DataFrame(dict(protocol=prot, fold=fold, model=kind, covset=name, seed=-1, selected=True,
                                         leaf_UID=te.leaf_UID.values, ll=ll)).groupby(
                ["protocol", "fold", "model", "covset", "seed", "selected", "leaf_UID"], as_index=False).ll.sum())
            for k in (3, 5, 7):
                preds.append(pd.DataFrame(dict(protocol=prot, fold=fold, model=kind, covset=name, horizon=k, sample_id=so.sample_id.values,
                    leaf_UID=so.leaf_UID.values, plot_UID=so.plot_UID.values, year=so.year.values, doy=so.doy.values, trt=so.trt.values,
                    placl0=so.placl0.values, y=so[f"label_H{k}"].values, interval=so[f"interval_H{k}"].values,
                    risk=m.risk(so.t0f.values, k, Zo if name == "DR" else np.zeros((len(so), 0)), som))))
    for kind, head, mode, lam in GRID:
        name = f"{head}|{mode}|l{lam:g}"; fits = []
        for s in range(N_SEEDS):
            t = time.time(); m = HeadTVModel(kind, Design(cats), head, mode, l2=lam, seed=SEED + s).fit(tr, Ztr, tr)
            fits.append(m)
            diag.append(dict(protocol=prot, fold=fold, model=kind, covset=name, seed=SEED + s, train_obj=m.train_nll, seconds=time.time() - t,
                             pc_evr=m.pc_evr, n_head_params=m.head.n_params(), n_readout=m.head.out_dim,
                             theta_change=getattr(m, "theta_change", np.nan), theta_change_effective=getattr(m, "theta_change_effective", np.nan),
                             **{f"g_init_{k}": v for k, v in m.grad_init.items()}, **{f"g_final_{k}": v for k, v in m.grad_final.items()}))
        best = int(np.argmin([f.train_nll for f in fits]))
        for s, m in enumerate(fits):
            record(name, kind, m, SEED + s, s == best)
    return pd.concat(preds), pd.concat(lls), pd.DataFrame(diag)


if __name__ == "__main__":
    t0 = time.time()
    res = Parallel(n_jobs=min(20, os.cpu_count() - 2), verbose=5)(delayed(run_fold)(*f) for f in list(folds()))
    pd.concat([r[0] for r in res]).to_csv(OUT / "stage7_predictions.csv.gz", index=False)
    pd.concat([r[1] for r in res]).to_csv(OUT / "stage7_leaf_loglik.csv.gz", index=False)
    pd.concat([r[2] for r in res]).to_csv(OUT / "stage7_fit_diagnostics.csv", index=False)
    json.dump({"seed": SEED, "n_init_seeds": N_SEEDS, "init_seeds": [SEED + s for s in range(N_SEEDS)], "selection": "min penalised training loss",
               "grid": GRID, "head_inputs": "4 PCs of standardised 29 RGB features, fitted on training rows per fold",
               "circuit": "4 qubits, 2 layers, RX re-upload, RY+RZ (no last-layer RZ), CNOT ring, <Z> readout; exact state vector (torch), "
                          "verified equal to PennyLane default.qubit to 6e-16", "hardware": "none (classical simulation)",
               "seconds": time.time() - t0}, open(OUT / "stage7_meta.json", "w"), indent=1)
    print("ok", round(time.time() - t0))
