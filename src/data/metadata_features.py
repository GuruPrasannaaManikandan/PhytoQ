"""Strict observable-only metadata feature builder for E3 control & multimodal fusion."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import numpy as np
import pandas as pd

from src.data.config import FORBIDDEN_FEATURE_COLS


@dataclass
class MetadataEncoder:
    """Fits one-hot categories and numeric stats strictly on the training split."""

    trt_levels: List[str]
    genotype_levels: List[str]
    num_means: np.ndarray
    num_stds: np.ndarray
    feature_names: List[str]

    @staticmethod
    def _extract_raw_numeric(df: pd.DataFrame) -> np.ndarray:
        t0 = pd.to_datetime(df["t0"])
        doy = t0.dt.day_of_year.to_numpy(dtype=np.float32)
        hod = (t0.dt.hour + t0.dt.minute / 60.0).to_numpy(dtype=np.float32)
        obs_idx = df["obs_index_in_seq"].to_numpy(dtype=np.float32)
        fg_pct = df["leaf_foreground_pct"].to_numpy(dtype=np.float32)
        return np.stack([
            np.sin(2.0 * np.pi * doy / 365.25),
            np.cos(2.0 * np.pi * doy / 365.25),
            np.sin(2.0 * np.pi * hod / 24.0),
            np.cos(2.0 * np.pi * hod / 24.0),
            obs_idx,
            fg_pct,
        ], axis=1).astype(np.float32)

    @classmethod
    def fit(cls, train_df: pd.DataFrame) -> "MetadataEncoder":
        for col in ("trt", "genotype_name", "t0", "obs_index_in_seq", "leaf_foreground_pct"):
            if col not in train_df.columns:
                raise KeyError(f"Missing required metadata column: {col}")

        trt_levels = sorted(train_df["trt"].fillna("UNK").astype(str).unique().tolist())
        genotype_levels = sorted(train_df["genotype_name"].fillna("UNK").astype(str).unique().tolist())
        num = cls._extract_raw_numeric(train_df)
        means = num.mean(axis=0).astype(np.float32)
        stds = np.where(num.std(axis=0) < 1e-6, 1.0, num.std(axis=0)).astype(np.float32)

        names = (
            [
                "meta_doy_sin",
                "meta_doy_cos",
                "meta_hod_sin",
                "meta_hod_cos",
                "meta_obs_index_in_seq",
                "meta_leaf_fg_pct",
            ]
            + [f"meta_trt__{t}" for t in trt_levels]
            + [f"meta_genotype__{g}" for g in genotype_levels]
        )
        assert not (set(names) & FORBIDDEN_FEATURE_COLS)
        return cls(
            trt_levels=trt_levels,
            genotype_levels=genotype_levels,
            num_means=means,
            num_stds=stds,
            feature_names=names,
        )

    def transform(self, df: pd.DataFrame) -> np.ndarray:
        num = (self._extract_raw_numeric(df) - self.num_means[None, :]) / self.num_stds[None, :]
        trt_vals = df["trt"].fillna("UNK").astype(str).tolist()
        gen_vals = df["genotype_name"].fillna("UNK").astype(str).tolist()

        trt_oh = np.zeros((len(df), len(self.trt_levels)), dtype=np.float32)
        trt_map = {k: i for i, k in enumerate(self.trt_levels)}
        for row_i, v in enumerate(trt_vals):
            if v in trt_map:
                trt_oh[row_i, trt_map[v]] = 1.0

        gen_oh = np.zeros((len(df), len(self.genotype_levels)), dtype=np.float32)
        gen_map = {k: i for i, k in enumerate(self.genotype_levels)}
        for row_i, v in enumerate(gen_vals):
            if v in gen_map:
                gen_oh[row_i, gen_map[v]] = 1.0

        return np.concatenate([num, trt_oh, gen_oh], axis=1).astype(np.float32)

    def to_dict(self) -> Dict[str, object]:
        return {
            "trt_levels": self.trt_levels,
            "genotype_levels": self.genotype_levels,
            "num_means": self.num_means.tolist(),
            "num_stds": self.num_stds.tolist(),
            "feature_names": self.feature_names,
        }

    @classmethod
    def from_dict(cls, payload: Dict[str, object]) -> "MetadataEncoder":
        return cls(
            trt_levels=[str(x) for x in payload["trt_levels"]],
            genotype_levels=[str(x) for x in payload["genotype_levels"]],
            num_means=np.asarray(payload["num_means"], dtype=np.float32),
            num_stds=np.asarray(payload["num_stds"], dtype=np.float32),
            feature_names=[str(x) for x in payload["feature_names"]],
        )
