"""recovery_v2 Stage 6b: complete multimodal comparison on identical folds, both survival models, with log-likelihood,
plus image feature-group ablations and segmentation-derived pre-lesion damage covariates.

Every B1/A1 model already contains the smooth calendar baseline, so 'R' below means calendar + RGB.
Sets (codes: D design, R handcrafted RGB, E ResNet-18 16 PCs (fold-fitted PCA), W weather, S segmentation damage at t0):
  required : D, R, E, DR, DE, RW, DRW, W
  ablations (B1 only): D + one RGB group (colour, greenness, yellowing, texture, geometry, deltas)
  segmentation (B1 only): DS, DSR   S = la_damaged_f, la_insect, placl, n_pycn>0, log la_tot at t0 (n_lesion is 0 at every origin)
Folds: identical to Stage 5/6 (plot-grouped 5x5, seeds 20261211+rep; LOYO both directions). Fold map saved for reuse.
"""
from pathlib import Path
import sys, json
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from sklearn.decomposition import PCA
from sklearn.model_selection import GroupKFold
from src.recovery.r1 import SEED
from src.recovery_v2.survival import leaf_intervals, interval_rows, Design, TVModel, frac_doy

OUT = ROOT / "runs/recovery_v2/stage6"; OUT.mkdir(parents=True, exist_ok=True)
obs = pd.read_csv(ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv")
S = pd.read_csv(ROOT / "runs/recovery_v2/recovery_v2_samples_full_cohort.csv")
z = np.load(ROOT / "runs/recovery_v2/feature_cache/rgb_handcrafted_supp_full_cohort.npz", allow_pickle=True)
RG, RN = z["X"].astype(float), [str(n) for n in z["names"]]
EM = np.load(ROOT / "runs/recovery_v2/feature_cache/resnet18_supp_96x384.npy").astype(float)
WX = np.load(ROOT / "runs/recovery_v2/stage4/weather_summary_14d_full_cohort.npz", allow_pickle=True)["X"].astype(float)
seg = S[["file_id"]].merge(obs[["file_id", "la_damaged_f", "la_insect", "placl", "n_pycn", "la_tot"]], on="file_id", how="left")
assert len(seg) == len(S) and seg.notna().all().all()
SG = np.column_stack([seg.la_damaged_f, np.log1p(seg.la_insect), seg.placl, (seg.n_pycn > 0).astype(float), np.log(seg.la_tot)])
GROUPS = {"colour": ["r_mean", "g_mean", "b_mean"], "greenness": ["exg_mean", "exg_p10", "vari_mean", "ngrdi_mean"],
          "yellowing": ["yellow_mean", "yellow_p90"], "texture": ["r_std", "g_std", "b_std", "exg_std"], "geometry": ["fg_canvas_frac"]}
gcols = {g: [i for i, n in enumerate(RN) if n.startswith("rgb_rgb_") and n.replace("rgb_rgb_", "") in v] for g, v in GROUPS.items()}
gcols["deltas"] = [i for i, n in enumerate(RN) if n.startswith("rgbd_")] + [RN.index("rgb_has_hist")]
S["t0f"] = frac_doy(S.t0); S["key"] = S.leaf_UID + "|" + S.t0f.round(7).astype(str)
meta = S.groupby("leaf_UID")[["plot_UID", "year", "trt", "genotype_name"]].first().reset_index()
IR = interval_rows(leaf_intervals(obs, set(meta.leaf_UID))).merge(meta, on="leaf_UID")
IR["origin_row"] = (IR.leaf_UID + "|" + IR.ta.round(7).astype(str)).map(pd.Series(np.arange(len(S)), index=S.key)).astype(int)

REQ = {"D": "D", "R": "R", "E": "E", "DR": "DR", "DE": "DE", "EXPL_RW": "RW", "EXPL_DRW": "DRW", "EXPL_W": "W", "cal": ""}
B1_ONLY = {**{f"D+{g}": f"D|{g}" for g in gcols}, "DS": "DS", "DSR": "DSR"}

fold_map = []
def folds():
    plots = meta.plot_UID.unique()
    for rep in range(5):
        perm = {p: i for i, p in enumerate(np.random.default_rng(SEED + rep).permutation(plots))}
        for f, (a, b) in enumerate(GroupKFold(5).split(meta, groups=meta.plot_UID.map(perm))):
            fold_map.extend(dict(repeat=rep, fold=f, leaf_UID=u, role="test") for u in meta.leaf_UID.iloc[b])
            yield "grouped_cv", f"r{rep}f{f}", set(meta.leaf_UID.iloc[a]), set(meta.leaf_UID.iloc[b])
    yield "loyo_2324", "fixed", set(meta[meta.year == 2023].leaf_UID), set(meta[meta.year == 2024].leaf_UID)
    yield "loyo_2423", "fixed", set(meta[meta.year == 2024].leaf_UID), set(meta[meta.year == 2023].leaf_UID)

preds, lls = [], []
for prot, fold, trL, teL in folds():
    tr, te = IR[IR.leaf_UID.isin(trL)].reset_index(drop=True), IR[IR.leaf_UID.isin(teL)].reset_index(drop=True)
    oi = np.flatnonzero(S.leaf_UID.isin(teL)); so = S.iloc[oi]; som = so[["leaf_UID"]].merge(meta, on="leaf_UID")
    EP = PCA(16, random_state=SEED).fit(EM[np.flatnonzero(S.leaf_UID.isin(trL))]).transform(EM)
    def Z(rows, code):
        if "|" in code: return RG[rows][:, gcols[code.split("|")[1]]]
        parts = [{"R": RG, "E": EP, "W": WX, "S": SG}[c][rows] for c in code if c in "REWS"]
        return np.hstack(parts) if parts else np.zeros((len(rows), 0))
    todo = [(k, n, c) for k in ("B1_tv", "A1_tv") for n, c in REQ.items()] + [("B1_tv", n, c) for n, c in B1_ONLY.items()]
    for kind, name, code in todo:
        cats = (["year", "trt", "genotype_name"] if prot == "grouped_cv" else ["trt", "genotype_name"]) if code.startswith("D") else []
        m = TVModel(kind, Design(cats)).fit(tr, Z(tr.origin_row.values, code), tr)
        ll = m.interval_loglik(te, Z(te.origin_row.values, code), te)
        lls.append(pd.DataFrame(dict(protocol=prot, fold=fold, model=kind, covset=name, leaf_UID=te.leaf_UID.values, ll=ll))
                   .groupby(["protocol", "fold", "model", "covset", "leaf_UID"], as_index=False).ll.sum())
        Zo = Z(oi, code)
        for k in (3, 5, 7):
            preds.append(pd.DataFrame(dict(protocol=prot, fold=fold, model=kind, covset=name, horizon=k, sample_id=so.sample_id.values,
                leaf_UID=so.leaf_UID.values, plot_UID=so.plot_UID.values, year=so.year.values, doy=so.doy.values, trt=so.trt.values,
                y=so[f"label_H{k}"].values, interval=so[f"interval_H{k}"].values, risk=m.risk(so.t0f.values, k, Zo, som))))
    print(prot, fold, flush=True)

pd.concat(preds).to_csv(OUT / "stage6b_predictions.csv.gz", index=False)
pd.concat(lls).to_csv(OUT / "stage6b_leaf_loglik.csv", index=False)
pd.DataFrame(fold_map).to_csv(OUT / "stage6b_grouped_cv_fold_map.csv", index=False)
json.dump({"seed": SEED, "repeats": 5, "folds": 5, "pca": 16, "n_origins": len(S), "n_interval_rows": len(IR),
           "rgb_groups": {g: [RN[i] for i in v] for g, v in gcols.items()},
           "segmentation_covariates": ["la_damaged_f", "log1p(la_insect)", "placl", "n_pycn>0", "log(la_tot)"]},
          open(OUT / "stage6b_meta.json", "w"), indent=1)
print("ok")
