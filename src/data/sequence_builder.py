"""Causal longitudinal leaf-observation sequence index builder for Track A."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class CausalSequenceItem:
    """Represents a strictly causal longitudinal sequence ending at `t0`."""

    sample_id: str
    frame_sample_ids: List[str]
    frame_image_paths: List[str]
    dt_hours_before_t0: List[float]  # all <= 0.0, ending at 0.0
    n_observed_frames: int


def build_causal_sequence_index(
    manifest: pd.DataFrame,
    max_frames: int = 4,
) -> Dict[str, CausalSequenceItem]:
    """Construct strictly causal (`t <= t0`) frame sequences per `sample_id`.

    Every constituent frame comes from the same `leaf_UID`, same `split`, and satisfies
    `obs_index_in_seq <= target_obs_index` and `timestamp <= t0`.
    """
    df = manifest.copy()
    df["t0_dt"] = pd.to_datetime(df["t0"])
    df = df.sort_values(["leaf_UID", "obs_index_in_seq", "t0_dt"]).reset_index(drop=True)

    index: Dict[str, CausalSequenceItem] = {}
    for _, grp in df.groupby("leaf_UID", sort=False):
        splits = grp["split"].unique()
        if len(splits) != 1:
            raise ValueError(f"Leaf {grp['leaf_UID'].iloc[0]} spans multiple splits: {splits}")

        records = grp.to_dict("records")
        for pos, cur in enumerate(records):
            start = max(0, pos - max_frames + 1)
            window = records[start : pos + 1]
            cur_t0 = cur["t0_dt"]

            sids: List[str] = []
            img_paths: List[str] = []
            dts: List[float] = []
            for r in window:
                if r["t0_dt"] > cur_t0 or int(r["obs_index_in_seq"]) > int(cur["obs_index_in_seq"]):
                    raise ValueError(f"Causal sequence violation on {cur['sample_id']} <- {r['sample_id']}")
                sids.append(str(r["sample_id"]))
                img_paths.append(str(r["image_path"]))
                dt_h = float((r["t0_dt"] - cur_t0).total_seconds() / 3600.0)
                dts.append(dt_h)

            if dts[-1] != 0.0:
                raise ValueError(f"Final sequence delta must be 0.0 for {cur['sample_id']}, got {dts[-1]}")

            index[str(cur["sample_id"])] = CausalSequenceItem(
                sample_id=str(cur["sample_id"]),
                frame_sample_ids=sids,
                frame_image_paths=img_paths,
                dt_hours_before_t0=dts,
                n_observed_frames=len(window),
            )

    return index


def pad_sequence_metadata(
    item: CausalSequenceItem,
    max_frames: int = 4,
) -> tuple[List[str], np.ndarray, np.ndarray]:
    """Left-pad frame paths, relative dt_hours (in days), and valid mask to `max_frames`."""
    n = min(len(item.frame_image_paths), max_frames)
    paths = item.frame_image_paths[-n:]
    dts = item.dt_hours_before_t0[-n:]
    pad_len = max_frames - n

    padded_paths = [paths[0]] * pad_len + paths
    dt_days = np.zeros(max_frames, dtype=np.float32)
    valid_mask = np.zeros(max_frames, dtype=np.float32)
    dt_days[pad_len:] = np.asarray(dts, dtype=np.float32) / 24.0
    valid_mask[pad_len:] = 1.0
    return padded_paths, dt_days, valid_mask
