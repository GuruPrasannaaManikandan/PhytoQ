"""R2.3: E5 (classical attention) vs E6 (quantum attention) with ablations, 10 seeds, plot split (+ year split, 5 seeds).

Ablations (applied at runtime; model source files unchanged):
  *_uniform : query/key projections zeroed and frozen -> attention is exactly uniform (tests whether attention matters)
  noVQC     : q/v transforms replaced by identity (no quantum, no matched classical transform)
The v2 circuit (final_rz=False) is not trained: it is provably function-identical (tests/recovery) and its dead
parameters receive zero gradient, so training it would only re-measure seed noise.

Outputs: runs/recovery_v1/recovery_v1_r2_deep_*.csv. Embedding cache: runs/recovery_v1/feature_cache/.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "runs/recovery_v1"

import src.data.resnet_cache as rc  # noqa: E402

rc.PHASE4_RESULTS_DIR = OUT  # never touch historical caches

from sklearn.metrics import average_precision_score, roc_auc_score  # noqa: E402

from src.data.metadata_features import MetadataEncoder  # noqa: E402
from src.data.weather_loader import TrainOnlyScaler, load_weather_sequence_tensor  # noqa: E402
from src.evaluation.metrics import paired_cluster_bootstrap_test  # noqa: E402
from src.models.deep_models import MultimodalTokenAttentionNet  # noqa: E402
from src.recovery.r1 import N_BOOT, SEED, holm  # noqa: E402
from src.training.run_deep_and_quantum import _build_sequence_tensors, _train_binary_model, set_seed  # noqa: E402
from src.training.run_tabular_baselines import _prepare_protocol_masks  # noqa: E402

SEEDS = (42, 1337, 2026, 7, 11, 101, 202, 303, 404, 505)
CONFIGS = ["E5", "E6", "E5_uniform", "E6_uniform", "noVQC"]


def build(cfg, meta_dim):
    use_q = cfg.startswith("E6")
    mod = MultimodalTokenAttentionNet(weather_channels=11, rgb_dim=512, meta_dim=meta_dim, enc_hidden=48, d_bot=4,
                                      n_layers=2, use_quantum=use_q, reupload=True, dropout=0.25)
    blocks = [m for m in mod.modules() if m.__class__.__name__ == "QuantumEnhancedAttentionBlock"]
    assert blocks, "attention block not found"
    for b in blocks:
        if cfg.endswith("uniform"):
            for lin in (b.query_proj, b.key_proj):
                nn.init.zeros_(lin.weight); nn.init.zeros_(lin.bias)
                lin.weight.requires_grad_(False); lin.bias.requires_grad_(False)
            for p in b.q_transform.parameters():
                p.requires_grad_(False)
        if cfg == "noVQC":
            b.q_transform = nn.Identity(); b.v_transform = nn.Identity()
    return mod


def main():
    torch.set_num_threads(min(8, torch.get_num_threads()))
    m = pd.read_csv(ROOT / "data/processed/phase4/phase4_sample_manifest.csv",
                    dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"})
    w14 = load_weather_sequence_tensor(m["weather_14d_path"].tolist(), base=ROOT, expected_rows=336)
    emb = rc.extract_or_load_resnet18_features(m, base=ROOT, suppress_marks=True)
    seq, dt, msk = _build_sequence_tensors(m, emb, max_frames=4)

    rows, preds = [], {}
    for protocol, seeds in (("primary_plot_grouped", SEEDS), ("year_generalization", SEEDS[:5])):
        trb, vab, teb = _prepare_protocol_masks(m, protocol)
        w = TrainOnlyScaler.fit(w14[trb]).transform(w14)
        r = TrainOnlyScaler.fit(emb[trb]).transform(seq)
        meta = MetadataEncoder.fit(m[trb]).transform(m)
        for h in ("H3", "H5", "H7"):
            y = m[f"label_{h}"]
            ok = y.notna().to_numpy()
            ya = y.fillna(-1).to_numpy(dtype=np.int64)
            mtr, mva, mte = trb & ok, vab & ok, teb & ok
            tup = lambda s: tuple(torch.from_numpy(a[s]) for a in (w, r, dt, msk, meta))  # noqa: E731
            ds = TensorDataset(*tup(mtr), torch.from_numpy(ya[mtr]))
            for seed in seeds:
                for cfg in CONFIGS:
                    set_seed(seed)
                    mod = build(cfg, meta.shape[1])
                    out = _train_binary_model(mod, DataLoader(ds, batch_size=64, shuffle=True), tup(mva), tup(mte),
                                              ya[mtr], ya[mva], lambda mm, xs: mm(*xs)[0],
                                              epochs=28, patience=7, lr=1e-3, shuffle_seed=seed)
                    p = out["p_test"]; yt = ya[mte]
                    preds[(protocol, h, cfg, seed)] = p
                    rows.append({"protocol": protocol, "horizon": h, "config": cfg, "seed": seed, "n": len(yt),
                                 "base_rate": yt.mean(), "pr_auc": average_precision_score(yt, p),
                                 "roc_auc": roc_auc_score(yt, p), "epochs": out["epochs_run"],
                                 "n_trainable": out["n_params"], "secs": out["train_secs"]})
                print(protocol, h, seed, flush=True)
                pd.DataFrame(rows).to_csv(OUT / "recovery_v1_r2_deep_seed_results.csv", index=False)

    # Seed-aware paired comparison: per seed, paired plot-cluster bootstrap; also report distribution of deltas.
    cmp = []
    df = pd.DataFrame(rows)
    for protocol in df.protocol.unique():
        teb = _prepare_protocol_masks(m, protocol)[2]
        for h in ("H3", "H5", "H7"):
            ok = m[f"label_{h}"].notna().to_numpy() & teb
            yt = m.loc[ok, f"label_{h}"].astype(int).to_numpy(); g = m.loc[ok, "plot_UID"].to_numpy()
            seeds = sorted(df[(df.protocol == protocol)].seed.unique())
            for a, b in (("E6", "E5"), ("E6", "E6_uniform"), ("E5", "E5_uniform"), ("E6", "noVQC"), ("E5", "noVQC")):
                d = [average_precision_score(yt, preds[(protocol, h, a, s)]) - average_precision_score(yt, preds[(protocol, h, b, s)]) for s in seeds]
                ens = paired_cluster_bootstrap_test(yt, np.mean([preds[(protocol, h, a, s)] for s in seeds], 0),
                                                    np.mean([preds[(protocol, h, b, s)] for s in seeds], 0),
                                                    clusters=g, n_boot=N_BOOT, seed=SEED)
                cmp.append({"protocol": protocol, "horizon": h, "A": a, "B": b, "n_seeds": len(seeds),
                            "seed_mean_delta_pr": np.mean(d), "seed_sd_delta_pr": np.std(d, ddof=1),
                            "frac_seeds_A_better": np.mean(np.array(d) > 0),
                            **{f"ens_{k}": v for k, v in ens.items()}})
    c = pd.DataFrame(cmp)
    c["ens_pr_p_holm"] = np.nan
    for _, idx in c.groupby("protocol").groups.items():
        c.loc[idx, "ens_pr_p_holm"] = holm(c.loc[idx, "ens_pr_p_value"].tolist())
    c.to_csv(OUT / "recovery_v1_r2_deep_comparisons.csv", index=False)
    print("done")


if __name__ == "__main__":
    main()
