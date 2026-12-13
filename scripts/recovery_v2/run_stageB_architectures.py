"""recovery_v2 Stage B (B2-B5): pre-registered comparison of simulated quantum architectures and matched classical controls
(doc 09 Part A). Every head: B1_tv survival model, design + [linear RGB if mode=add] + head(k fold-fitted RGB PCs).
lambda per outer fold by nested inner GroupKFold(5) on plots of outer-train leaves (grid {1,3,10,30,100,300} after deviation D1, ties -> larger), 1 seed
inner; outer refit at the selected lambda with 3 seeds (trainable heads), lowest training objective kept.

Resumable: one pickle per task in runs/recovery_v2/stageB/tasks/. Final tables are assembled by --assemble (or at the end).
"""
from pathlib import Path
import sys, json, os, time, pickle, argparse
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from joblib import Parallel, delayed
from sklearn.model_selection import GroupKFold
from src.recovery.r1 import SEED
from src.recovery_v2.survival import leaf_intervals, interval_rows, Design, frac_doy

OUT = ROOT / "runs/recovery_v2/stageB"; TASKS_DIR = OUT / "tasks"; TASKS_DIR.mkdir(parents=True, exist_ok=True)
REF = ROOT / "runs/recovery_v2/reference"
LAMBDAS = [1.0, 3.0, 10.0, 30.0, 100.0, 300.0]  # deviation D1 (doc 09 Part B): pre-registered {1,3,10,30} extended after smoke test hit the upper bound
SEEDS_OUTER = [SEED, SEED + 1, SEED + 2]

CONFIGS = {  # name: (head_kind, spec, k, fold_set, role)
    "q1": ("q", {}, 4, "all", "quantum"), "q2_L1": ("q", {"L": 1}, 4, "all", "quantum"),
    "q3_noreup": ("q", {"reupload": False}, 4, "all", "quantum"), "q3_dense8": ("q", {"encoding": "dense"}, 8, "all", "quantum"),
    "q4_none": ("q", {"ent": "none"}, 4, "all", "quantum"), "q4_chain": ("q", {"ent": "chain"}, 4, "all", "quantum"),
    "q_zz": ("q", {"obs": "zz"}, 4, "all", "quantum"), "q_frozen": ("q_frozen", {}, 4, "all", "quantum"),
    "fx_iqp": ("fx_iqp", {}, 4, "all", "quantum"), "fx_frozen_wide": ("fx_frozen_reupload_wide", {}, 4, "all", "quantum"),
    "lin": ("lin", {}, 4, "all", "classical"), "tanh": ("tanh", {}, 4, "all", "classical"), "mlp": ("mlp", {}, 4, "all", "classical"),
    "trig": ("trig", {}, 4, "all", "classical"), "fx_rff": ("fx_rff", {}, 4, "all", "classical"), "fx_poly2": ("fx_poly2", {}, 4, "all", "classical"),
    "lin8": ("lin", {}, 8, "all", "classical"), "trig8": ("trig", {}, 8, "all", "classical"),
    "q1_s025": ("q", {"fixed_scale": 0.25}, 4, "r0loyo", "diagnostic"), "q1_s05": ("q", {"fixed_scale": 0.5}, 4, "r0loyo", "diagnostic"),
    "q1_s2": ("q", {"fixed_scale": 2.0}, 4, "r0loyo", "diagnostic"),
}
MODES = ("add", "replace")

obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
assert S.sample_id.tolist() == pd.read_csv(REF / "reference_eligible_origins.csv").sample_id.tolist()
RG = np.load(ROOT / "runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz", allow_pickle=True)["X"].astype(float)
S["t0f"] = frac_doy(S.t0); S["key"] = S.leaf_UID + "|" + S.t0f.round(7).astype(str)
meta = S.groupby("leaf_UID")[["plot_UID", "year", "trt", "genotype_name"]].first().reset_index()
IR = interval_rows(leaf_intervals(obs, set(meta.leaf_UID))).merge(meta, on="leaf_UID")
IR["origin_row"] = (IR.leaf_UID + "|" + IR.ta.round(7).astype(str)).map(pd.Series(np.arange(len(S)), index=S.key)).astype(int)


def folds():
    plots = meta.plot_UID.unique(); fm = []
    for rep in range(5):
        perm = {p: i for i, p in enumerate(np.random.default_rng(SEED + rep).permutation(plots))}
        for f, (a, b) in enumerate(GroupKFold(5).split(meta, groups=meta.plot_UID.map(perm))):
            fm.extend(dict(repeat=rep, fold=f, leaf_UID=u) for u in meta.leaf_UID.iloc[b])
            yield "grouped_cv", f"r{rep}f{f}", set(meta.leaf_UID.iloc[a]), set(meta.leaf_UID.iloc[b])
    ref = pd.read_csv(REF / "reference_grouped_cv_fold_map.csv"); key = ["repeat", "fold", "leaf_UID"]
    assert pd.DataFrame(fm)[key].sort_values(key).reset_index(drop=True).equals(ref[key].sort_values(key).reset_index(drop=True))
    yield "loyo_2324", "fixed", set(meta[meta.year == 2023].leaf_UID), set(meta[meta.year == 2024].leaf_UID)
    yield "loyo_2423", "fixed", set(meta[meta.year == 2024].leaf_UID), set(meta[meta.year == 2023].leaf_UID)


def _split(trL, teL):
    return IR[IR.leaf_UID.isin(trL)].reset_index(drop=True), IR[IR.leaf_UID.isin(teL)].reset_index(drop=True)


def _diagnostics(m, Ptr_np, Pte_np, hk):
    """Effective dimension (Jacobian rank of head output wrt trainable head params) and Meyer-Wallach entanglement."""
    import torch
    from src.recovery_v2.quantum_surv_b import circuit, meyer_wallach
    out = {}
    params = [p for p in m.head.parameters() if p.requires_grad] + [m.w]
    idx = np.random.default_rng(SEED).choice(len(Ptr_np), min(400, len(Ptr_np)), replace=False)
    x = torch.tensor(Ptr_np[idx]); flat = torch.cat([p.detach().reshape(-1) for p in params]); sizes = [p.numel() for p in params]

    # functional jacobian with parameters swapped in place
    import torch.func as tf
    names = [n for n, p in m.head.named_parameters() if p.requires_grad]
    if hk.startswith("fx_"):  # convex readout: Jacobian wrt w is the fixed feature matrix
        J = m.head(x)
        sv = torch.linalg.svdvals(J).numpy()
        return dict(jac_rank=int((sv > 1e-8 * sv[0]).sum()), jac_n_params=int(J.shape[1]), jac_eff_dim_participation=float(sv.sum() ** 2 / (sv ** 2).sum()))

    def G(*vals):
        d = {n: v for n, v in zip(names, vals[:-1])}
        return tf.functional_call(m.head, d, (x,)) @ vals[-1]
    J = torch.cat([j.reshape(len(idx), -1) for j in torch.func.jacrev(G, argnums=tuple(range(len(params))))(*[p.detach() for p in params])], 1)
    sv = torch.linalg.svdvals(J).numpy(); out["jac_rank"] = int((sv > 1e-8 * sv[0]).sum()) if sv[0] > 0 else 0
    out["jac_n_params"] = int(flat.numel()); out["jac_eff_dim_participation"] = float(sv.sum() ** 2 / (sv ** 2).sum()) if sv[0] > 0 else 0.0
    if hk.startswith("q"):
        with torch.no_grad():
            xt = torch.tensor(Pte_np); a = np.pi * torch.tanh(xt * m.head.s + m.head.c)
            spec = {k: v for k, v in m.head.spec.items() if k not in ("fixed_scale", "obs")}
            out["meyer_wallach_mean"] = float(meyer_wallach(circuit(a, m.head.theta, return_state=True, **spec)).mean())
    return out


def run_task(prot, fold, trL, teL, name, mode):
    import torch; torch.set_num_threads(1); torch.set_default_dtype(torch.float64)
    from src.recovery_v2.quantum_surv_b import HeadSurv
    fn = TASKS_DIR / f"{name}__{mode}__{prot}__{fold}.pkl"
    if fn.exists():
        return str(fn)
    hk, spec, k, _, role = CONFIGS[name]
    cats = ["year", "trt", "genotype_name"] if prot == "grouped_cv" else ["trt", "genotype_name"]
    t_start = time.time()
    trm = meta[meta.leaf_UID.isin(trL)].reset_index(drop=True); plots = trm.plot_UID.unique()
    perm = {p: i for i, p in enumerate(np.random.default_rng(SEED + 1000).permutation(plots))}
    inner = list(GroupKFold(5).split(trm, groups=trm.plot_UID.map(perm)))
    scores = []
    for lam in LAMBDAS:
        tot, n = 0.0, 0
        for a, b in inner:
            tr_i, te_i = _split(set(trm.leaf_UID.iloc[a]), set(trm.leaf_UID.iloc[b]))
            m = HeadSurv("B1_tv", Design(cats), hk, spec, mode=mode, k=k, l2=lam, seed=SEED).fit(tr_i, RG[tr_i.origin_row.values], tr_i)
            tot += m.interval_loglik(te_i, RG[te_i.origin_row.values], te_i).sum(); n += te_i.leaf_UID.nunique()
        scores.append(tot / n)
    sc = np.array(scores); lam_sel = LAMBDAS[max(i for i in range(len(LAMBDAS)) if sc[i] >= sc.max() - 1e-9)]
    tr, te = _split(trL, teL); Ztr, Zte = RG[tr.origin_row.values], RG[te.origin_row.values]
    seeds = SEEDS_OUTER if not hk.startswith("fx_") else [SEED]
    fits = []
    for sd in seeds:
        t1 = time.time(); m = HeadSurv("B1_tv", Design(cats), hk, spec, mode=mode, k=k, l2=lam_sel, seed=sd).fit(tr, Ztr, tr)
        ll = m.interval_loglik(te, Zte, te)
        fits.append((float(m.train_obj), sd, m, ll, time.time() - t1))
    fits.sort(key=lambda f: f[0]); obj, sd, m, ll, tfit = fits[0]
    lls = pd.DataFrame(dict(leaf_UID=te.leaf_UID.values, ll=ll)).groupby("leaf_UID", as_index=False).ll.sum()
    lls_all_seeds = {f[1]: float(f[3].sum() / te.leaf_UID.nunique()) for f in fits}
    so = S[S.leaf_UID.isin(teL)]; oi = so.index.values; som = so[["leaf_UID"]].merge(meta, on="leaf_UID")
    preds = pd.concat([pd.DataFrame(dict(horizon=h, sample_id=so.sample_id.values, risk=m.risk(so.t0f.values, h, RG[oi], som))) for h in (3, 7)])
    row = dict(config=name, mode=mode, protocol=prot, fold=fold, role=role, head_kind=hk, spec=json.dumps(spec), k=k, lam_selected=lam_sel,
               **{f"inner_ll_l{l:g}": s for l, s in zip(LAMBDAS, scores)}, seed_selected=sd, train_obj=obj,
               train_nll_per_leaf=m.train_nll_per_leaf, test_ll_per_leaf=float(ll.sum() / te.leaf_UID.nunique()),
               seed_test_ll_sd=float(np.std(list(lls_all_seeds.values()), ddof=1)) if len(seeds) > 1 else 0.0,
               n_effective=m.head.n_effective(), pca_evr=m.pca.evr, sec_per_outer_fit=tfit, sec_task=time.time() - t_start)
    if prot == "grouped_cv" and fold.startswith("r0"):
        Ptr = m.pca.transform(Ztr); Pte = m.pca.transform(RG[oi])
        try:
            row.update(_diagnostics(m, Ptr, Pte, hk))
        except Exception as e:  # diagnostics must never block the primary result
            row["diag_error"] = repr(e)
    pickle.dump(dict(row=row, lls=lls, preds=preds), open(fn, "wb"))
    return str(fn)


def assemble():
    rows, lls, preds = [], [], []
    for f in sorted(TASKS_DIR.glob("*.pkl")):
        d = pickle.load(open(f, "rb")); r = d["row"]; rows.append(r)
        key = dict(config=r["config"], mode=r["mode"], protocol=r["protocol"], fold=r["fold"])
        lls.append(d["lls"].assign(**key)); preds.append(d["preds"].assign(**key))
    pd.DataFrame(rows).to_csv(OUT / "stageB_fits.csv", index=False)
    pd.concat(lls).to_csv(OUT / "stageB_leaf_loglik.csv.gz", index=False)
    pd.concat(preds).to_csv(OUT / "stageB_predictions.csv.gz", index=False)
    print("assembled", len(rows))


def all_jobs():
    J = []
    for (p, f, a, b) in folds():
        for name, (_, _, _, fs, _) in CONFIGS.items():
            if fs == "r0loyo" and p == "grouped_cv" and not f.startswith("r0"):
                continue
            for mode in MODES:
                J.append((p, f, a, b, name, mode))
    return J


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--assemble", action="store_true"); ap.add_argument("--jobs", type=int, default=20)
    args = ap.parse_args()
    if not args.assemble:
        t0 = time.time(); jobs = all_jobs()
        # heaviest (quantum) first for load balance
        jobs.sort(key=lambda j: (CONFIGS[j[4]][0] in ("lin", "tanh", "mlp", "trig") or CONFIGS[j[4]][0].startswith("fx_")))
        print("tasks", len(jobs), "pending", sum(not (TASKS_DIR / f"{j[4]}__{j[5]}__{j[0]}__{j[1]}.pkl").exists() for j in jobs), flush=True)
        Parallel(n_jobs=args.jobs, verbose=5, batch_size=1)(delayed(run_task)(*j) for j in jobs)
        json.dump({"lambdas": LAMBDAS, "seeds_outer": SEEDS_OUTER, "configs": {k: list(v) for k, v in CONFIGS.items()}, "modes": MODES,
                   "inner": "GroupKFold(5) on plots of outer-train leaves, perm rng(SEED+1000)", "ties": "larger lambda", "seed": SEED,
                   "seconds": time.time() - t0}, open(OUT / "stageB_meta.json", "w"), indent=1)
    assemble()
