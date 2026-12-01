"""Formal biological ground-truth state machine and interval-censored infection model.

Keeps exposure, molecular detection, confirmed infection, latent infection, visible onset,
lesion-threshold emergence, severity, censored, and unknown states strictly distinct.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence


class DiseaseProgressionState(str, Enum):
    EXPOSURE = "EXPOSURE"
    MOLECULAR_DETECTION = "MOLECULAR_DETECTION"
    CONFIRMED_INFECTION = "CONFIRMED_INFECTION"
    LATENT_INFECTION = "LATENT_INFECTION"
    FIRST_VISIBLE_SYMPTOMS = "FIRST_VISIBLE_SYMPTOMS"
    LESION_THRESHOLD_EMERGENCE = "LESION_THRESHOLD_EMERGENCE"
    DISEASE_SEVERITY = "DISEASE_SEVERITY"
    CENSORED = "CENSORED"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class InfectionInterval:
    plot_id: str
    t_last_neg_utc: Optional[str]
    t_first_pos_utc: Optional[str]
    state: DiseaseProgressionState
    n_valid_samples: int
    confidence: str
    note: str


def evaluate_qpcr_sample(replicates: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate technical qPCR replicates for ONE biological sample without treating them as independent plots."""
    if not replicates:
        return {"status": "UNKNOWN", "mean_ct": None, "n_tech_reps": 0, "valid_controls": False}

    valid_reps = [
        r for r in replicates
        if r.get("ntc_passed") and r.get("positive_ctrl_passed") and (r.get("internal_ctrl_ct") is not None and float(r["internal_ctrl_ct"]) <= 32.0)
    ]
    if not valid_reps:
        return {"status": "FAILED_QC", "mean_ct": None, "n_tech_reps": len(replicates), "valid_controls": False}

    pos_cts = [float(r["ct_value"]) for r in valid_reps if str(r["detection_status"]).upper() == "POSITIVE" and r.get("ct_value") is not None]
    n_pos = sum(1 for r in valid_reps if str(r["detection_status"]).upper() == "POSITIVE")
    n_neg = sum(1 for r in valid_reps if str(r["detection_status"]).upper() == "NEGATIVE")

    if n_pos >= 2 or (len(valid_reps) == 1 and n_pos == 1):
        status = "POSITIVE"
    elif n_neg == len(valid_reps):
        status = "NEGATIVE_SINGLE_SAMPLE"  # Never claims absence of plot infection alone
    else:
        status = "INDETERMINATE"

    return {
        "status": status,
        "mean_ct": (sum(pos_cts) / len(pos_cts)) if pos_cts else None,
        "n_tech_reps": len(replicates),
        "n_valid_reps": len(valid_reps),
        "valid_controls": True,
    }


def classify_biological_state(
    surface_sterilized: bool,
    qpcr_status: str,
    visual_mask85_px: int = 0,
    n_lesion: int = 0,
    placl_pct: float = 0.0,
    ct_drop_vs_baseline: float = 0.0,
    exposed: bool = False,
) -> DiseaseProgressionState:
    """Classify an observation without conflating surface DNA with established latent infection."""
    if placl_pct >= 5.0:
        return DiseaseProgressionState.DISEASE_SEVERITY
    if n_lesion > 0:
        return DiseaseProgressionState.LESION_THRESHOLD_EMERGENCE
    if visual_mask85_px >= 50:
        return DiseaseProgressionState.FIRST_VISIBLE_SYMPTOMS

    if qpcr_status == "POSITIVE":
        confirmed = surface_sterilized or (ct_drop_vs_baseline >= 2.0)
        if confirmed:
            return DiseaseProgressionState.LATENT_INFECTION
        return DiseaseProgressionState.MOLECULAR_DETECTION

    if exposed:
        return DiseaseProgressionState.EXPOSURE
    return DiseaseProgressionState.UNKNOWN


def compute_infection_interval(
    ordered_samples: Sequence[Dict[str, Any]],
    plot_id: str,
) -> InfectionInterval:
    """Compute bounded infection-time interval [t_last_neg_utc, t_first_pos_utc] for a plot.

    Each item in `ordered_samples` must contain:
      sampling_timestamp_utc, surface_sterilized, replicates (list)
    """
    last_neg: Optional[str] = None
    first_pos: Optional[str] = None
    first_pos_confirmed = False
    n_valid = 0

    for smp in sorted(ordered_samples, key=lambda x: x["sampling_timestamp_utc"]):
        agg = evaluate_qpcr_sample(smp.get("replicates", []))
        if not agg["valid_controls"]:
            continue
        n_valid += 1
        ts = smp["sampling_timestamp_utc"]
        if agg["status"] == "POSITIVE" and first_pos is None:
            first_pos = ts
            first_pos_confirmed = bool(smp.get("surface_sterilized", False))
        elif agg["status"] == "NEGATIVE_SINGLE_SAMPLE" and first_pos is None:
            last_neg = ts

    if first_pos is not None:
        state = DiseaseProgressionState.CONFIRMED_INFECTION if first_pos_confirmed else DiseaseProgressionState.MOLECULAR_DETECTION
        conf = "HIGH" if (first_pos_confirmed and last_neg is not None) else "MODERATE"
        note = "Bounded interval from valid control-passing qPCR samples."
    elif last_neg is not None:
        state = DiseaseProgressionState.CENSORED
        conf = "LOW_RIGHT_CENSORED"
        note = "No positive qPCR observed; single/multiple negatives do not prove absence of infection outside sampled leaves."
    else:
        state = DiseaseProgressionState.UNKNOWN
        conf = "NONE"
        note = "Insufficient valid qPCR observations."

    return InfectionInterval(
        plot_id=plot_id,
        t_last_neg_utc=last_neg,
        t_first_pos_utc=first_pos,
        state=state,
        n_valid_samples=n_valid,
        confidence=conf,
        note=note,
    )
