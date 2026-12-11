"""Phase 5 Part 5 Experiments (P5-QML-01, P5-QML-02): Quantum vs Classical Critical Ablations."""

from __future__ import annotations

import time
import tracemalloc
from pathlib import Path
from typing import List

import numpy as np
import pandas as pd
import pennylane as qml
import torch
from torch.utils.data import DataLoader, TensorDataset

from src.data.config import PROJECT_ROOT
from src.data.metadata_features import MetadataEncoder
from src.data.resnet_cache import extract_or_load_resnet18_features
from src.data.weather_loader import TrainOnlyScaler, load_weather_sequence_tensor
from src.evaluation.metrics import compute_binary_metrics, paired_cluster_bootstrap_test, select_validation_threshold
from src.models.deep_models import MultimodalTokenAttentionNet
from src.models.quantum_layers import VariationalQuantumTransform, count_trainable_params
from src.training.run_deep_and_quantum import _build_sequence_tensors, _train_binary_model, set_seed
from src.training.run_tabular_baselines import _prepare_protocol_masks

PHASE5_RESULTS_DIR = PROJECT_ROOT / "data/processed/phase5/results"


def run_quantum_ablations(base: Path = PROJECT_ROOT) -> pd.DataFrame:
    torch.set_num_threads(min(8, torch.get_num_threads()))
    PHASE5_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(
        base / "data/processed/phase5/phase5_cohort_manifest.csv",
        dtype={"label_H3": "Int64", "label_H5": "Int64", "label_H7": "Int64"},
    )
    w14_raw = load_weather_sequence_tensor(df["weather_14d_path"].tolist(), base=base, expected_rows=336)
    rgb_emb = extract_or_load_resnet18_features(df, base=base, suppress_marks=True)
    rgb_seq, dt_seq, mask_seq = _build_sequence_tensors(df, rgb_emb, max_frames=4)

    tr_b, va_b, te_b = _prepare_protocol_masks(df, "primary_plot_grouped")
    w_sc = TrainOnlyScaler.fit(w14_raw[tr_b]).transform(w14_raw)
    r_sc = TrainOnlyScaler.fit(rgb_emb[tr_b]).transform(rgb_seq)
    m_enc = MetadataEncoder.fit(df[tr_b])
    m_mat = m_enc.transform(df)
    md = m_mat.shape[1]

    # Define systematic ablations (3 seeds for core Qubits/Reupload/Wide-Classical, 2 seeds for Depth/Entanglement)
    ablation_configs = [
        ("P5-QML-01", "E5_cattn_4d", False, 4, 2, True, "ring", (42, 1337, 2026)),
        ("P5-QML-01", "E6_qattn_4q_L2_ring_reup", True, 4, 2, True, "ring", (42, 1337, 2026)),
        ("P5-QML-01", "E5_cattn_6d", False, 6, 2, True, "ring", (42, 1337, 2026)),
        ("P5-QML-01", "E6_qattn_6q_L2_ring_reup", True, 6, 2, True, "ring", (42, 1337, 2026)),
        ("P5-QML-01", "E6_qattn_4q_noreupload", True, 4, 2, False, "ring", (42, 1337, 2026)),
        ("P5-QML-02", "E6_qattn_4q_L1", True, 4, 1, True, "ring", (42, 1337)),
        ("P5-QML-02", "E6_qattn_4q_L3", True, 4, 3, True, "ring", (42, 1337)),
        ("P5-QML-02", "E6_qattn_4q_noent", True, 4, 2, True, "none", (42, 1337)),
        ("P5-QML-02", "E6_qattn_4q_linear", True, 4, 2, True, "linear", (42, 1337)),
        ("P5-QML-02", "E5_wide_cattn_16d", False, 16, 2, True, "ring", (42, 1337, 2026)),
        ("P5-QML-02", "E5_wide_cattn_32d", False, 32, 2, True, "ring", (42, 1337, 2026)),
    ]

    # Pre-measure circuit specs & peak memory per configuration
    spec_map = {}
    for _, tag, use_q, d_b, n_l, reup, ent, _ in ablation_configs:
        if use_q:
            vqc = VariationalQuantumTransform(n_qubits=d_b, n_layers=n_l, reupload=reup, entanglement=ent)
            sp = qml.specs(vqc._qnode)(torch.zeros(d_b), vqc.theta)
            res = sp.resources if hasattr(sp, "resources") else sp["resources"]
            depth, ngates = int(res.depth), int(res.num_gates)
        else:
            depth, ngates = 0, 0
        tracemalloc.start()
        mod_tmp = MultimodalTokenAttentionNet(11, 512, md, 48, d_b, n_l, use_q, reup, dropout=0.25, entanglement=ent)
        l_tmp, _ = mod_tmp(torch.randn(64, 336, 11), torch.randn(64, 4, 512), torch.zeros(64, 4), torch.ones(64, 4), torch.randn(64, md))
        l_tmp.sum().backward()
        _, pk = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        spec_map[tag] = {"depth": depth, "gates": ngates, "peak_py_mb": round(pk / 1e6, 2), "n_params": count_trainable_params(mod_tmp)}

    rows: List[dict] = []
    comp_rows: List[dict] = []

    for hor in ("H3", "H5"):
        y_ser = df[f"label_{hor}"]
        valid = y_ser.notna().to_numpy()
        y_all = y_ser.fillna(-1).to_numpy(dtype=np.int64)
        m_tr, m_va, m_te = tr_b & valid, va_b & valid, te_b & valid
        y_tr, y_va, y_te = y_all[m_tr], y_all[m_va], y_all[m_te]
        te_df = df[m_te].reset_index(drop=True)
        clusters = te_df["plot_UID"].to_numpy()

        dl_tr = DataLoader(
            TensorDataset(
                torch.from_numpy(w_sc[m_tr]), torch.from_numpy(r_sc[m_tr]),
                torch.from_numpy(dt_seq[m_tr]), torch.from_numpy(mask_seq[m_tr]),
                torch.from_numpy(m_mat[m_tr]), torch.from_numpy(y_tr),
            ),
            batch_size=64, shuffle=True,
        )
        va_t = (torch.from_numpy(w_sc[m_va]), torch.from_numpy(r_sc[m_va]), torch.from_numpy(dt_seq[m_va]), torch.from_numpy(mask_seq[m_va]), torch.from_numpy(m_mat[m_va]))
        te_t = (torch.from_numpy(w_sc[m_te]), torch.from_numpy(r_sc[m_te]), torch.from_numpy(dt_seq[m_te]), torch.from_numpy(mask_seq[m_te]), torch.from_numpy(m_mat[m_te]))

        preds_by_cfg = {}
        for p5_id, tag, use_q, d_b, n_l, reup, ent, seeds in ablation_configs:
            preds_seeds = []
            for sd in seeds:
                set_seed(sd)
                mod = MultimodalTokenAttentionNet(11, 512, md, 48, d_b, n_l, use_q, reup, dropout=0.25, entanglement=ent)
                out = _train_binary_model(
                    mod, dl_tr, va_t, te_t, y_tr, y_va,
                    lambda m, xs: m(xs[0], xs[1], xs[2], xs[3], xs[4])[0],
                    epochs=26, patience=7, lr=1e-3,
                    shuffle_seed=sd,
                )
                preds_seeds.append(out["p_test"])
                th = select_validation_threshold(y_va, out["p_val"])
                for cohort_lbl, c_col in (("Cohort_A", "cohort_A"), ("Cohort_B", "cohort_B")):
                    cm = te_df[c_col].to_numpy(dtype=bool)
                    met = compute_binary_metrics(y_te[cm], out["p_test"][cm], threshold=th)
                    sp = spec_map[tag]
                    # VQC executes 2 QNodes (q + v) x 4 tokens per forward pass
                    qnode_calls = int(out["epochs_run"] * len(y_tr) * 8) if use_q else 0
                    rows.append({
                        "p5_id": p5_id, "horizon": hor, "config": tag, "seed": sd, "cohort": cohort_lbl,
                        "use_quantum": use_q, "d_bot": d_b, "n_layers": n_l, "reupload": reup, "entanglement": ent,
                        "circuit_depth": sp["depth"], "num_gates": sp["gates"], "n_params": sp["n_params"],
                        "peak_py_mb": sp["peak_py_mb"], "qnode_token_evals": qnode_calls,
                        "train_secs": out["train_secs"], "inf_ms_per_sample": out["inf_ms_per_sample"],
                        "epochs_run": out["epochs_run"], **met,
                    })
            preds_by_cfg[tag] = np.mean(preds_seeds, axis=0)
            pd.DataFrame(rows).to_csv(PHASE5_RESULTS_DIR / "p5_qml_ablations.csv", index=False)
            print(f"[Part5 QML] {hor} {tag} ({len(seeds)}s) done", flush=True)

        # Paired tests on Cohort_A S0
        pairs = [
            ("E6_qattn_4q_L2_ring_reup", "E5_cattn_4d"),
            ("E6_qattn_6q_L2_ring_reup", "E5_cattn_6d"),
            ("E6_qattn_4q_L2_ring_reup", "E6_qattn_4q_noreupload"),
            ("E6_qattn_4q_L2_ring_reup", "E6_qattn_4q_noent"),
            ("E6_qattn_4q_L2_ring_reup", "E5_wide_cattn_16d"),
            ("E6_qattn_4q_L2_ring_reup", "E5_wide_cattn_32d"),
        ]
        for a, b in pairs:
            tst = paired_cluster_bootstrap_test(y_te, preds_by_cfg[a], preds_by_cfg[b], clusters=clusters, n_boot=600, seed=42)
            comp_rows.append({"horizon": hor, "model_A": a, "model_B": b, **tst})
        pd.DataFrame(comp_rows).to_csv(PHASE5_RESULTS_DIR / "p5_qml_paired_comparisons.csv", index=False)

    return pd.DataFrame(rows)


if __name__ == "__main__":
    run_quantum_ablations()
