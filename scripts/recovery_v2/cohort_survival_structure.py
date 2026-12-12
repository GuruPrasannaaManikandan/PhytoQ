"""recovery_v2: describe the time-to-event structure of the ETH 739194 cohort.

This is a descriptive analysis only. It reads the tracked, normalised observation table and fits no models.
Event = first observation with automated-segmentation n_lesion > 0 (same rule as scripts/select_sequences.py).
Outputs go to runs/recovery_v2/data_quality/.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OBS = ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv"
SEL = ROOT / "data/processed/metadata/samples_labeled.csv"
OUT = ROOT / "runs/recovery_v2/data_quality"
OUT.mkdir(parents=True, exist_ok=True)


def leaf_table(o: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for leaf, d in o.groupby("leaf_UID", sort=False):
        d = d.sort_values("timestamp")
        les = (d.n_lesion > 0).to_numpy()
        t = d.timestamp
        first = t.iloc[0]
        ev_idx = int(np.argmax(les)) if les.any() else None
        rec = dict(
            leaf_UID=leaf, plot_UID=d.plot_UID.iloc[0], year=int(d.year.iloc[0]), trt=d.trt.iloc[0],
            genotype=d.genotype_name.iloc[0], n_obs=len(d), entry=first, exit=t.iloc[-1],
            lesion_at_entry=bool(les[0]), event=bool(les.any()),
        )
        if ev_idx is not None:
            rec["event_time"] = t.iloc[ev_idx]
            rec["last_lesion_free"] = t.iloc[ev_idx - 1] if ev_idx > 0 else pd.NaT
        rows.append(rec)
    L = pd.DataFrame(rows)
    L["followup_days"] = (L.exit - L.entry).dt.total_seconds() / 86400
    L["onset_days_from_entry"] = (L.event_time - L.entry).dt.total_seconds() / 86400
    L["onset_interval_width_days"] = (L.event_time - L.last_lesion_free).dt.total_seconds() / 86400
    L["onset_doy"] = L.event_time.dt.dayofyear
    L["entry_doy"] = L.entry.dt.dayofyear
    return L


def main():
    o = pd.read_csv(OBS, parse_dates=["timestamp"])
    sel = set(pd.read_csv(SEL).leaf_UID)
    L = leaf_table(o)
    L["selected_v1"] = L.leaf_UID.isin(sel)
    # at-risk cohort: lesion-free at first image (left-truncated entry)
    L["at_risk_cohort"] = ~L.lesion_at_entry
    L.to_csv(OUT / "leaf_event_table.csv", index=False)

    R = L[L.at_risk_cohort]
    summ = {
        "n_leaves_all": int(len(L)), "n_plots_all": int(L.plot_UID.nunique()),
        "n_lesion_at_entry": int(L.lesion_at_entry.sum()),
        "n_at_risk": int(len(R)), "n_at_risk_events": int(R.event.sum()),
        "n_at_risk_right_censored": int((~R.event).sum()),
        "n_selected_v1": int(L.selected_v1.sum()),
        "n_selected_v1_in_at_risk": int((L.selected_v1 & L.at_risk_cohort).sum()),
        "onset_days_from_entry_quantiles": R.onset_days_from_entry.quantile([.1, .25, .5, .75, .9]).round(2).to_dict(),
        "onset_interval_width_quantiles": R.onset_interval_width_days.quantile([.5, .9, .99]).round(2).to_dict(),
        "share_interval_gt_1_5_days": float((R.onset_interval_width_days > 1.5).mean().round(3)),
        "onset_doy_range_by_year": R.groupby("year").onset_doy.agg(["min", "median", "max"]).to_dict("index"),
        "entry_doy_range_by_year": R.groupby("year").entry_doy.agg(["min", "median", "max"]).to_dict("index"),
        "event_share_by_trt_at_risk": R.groupby("trt").event.agg(["size", "mean"]).round(3).to_dict("index"),
    }
    # empirical discrete daily hazard on calendar day-of-year (left truncation handled by risk set)
    haz = []
    for (yr), g in R.groupby("year"):
        end = g.onset_doy.fillna(g.exit.dt.dayofyear)
        for day in range(int(g.entry_doy.min()), int(end.max()) + 1):
            at_risk = ((g.entry_doy <= day) & (end >= day)).sum()
            events = (g.event & (g.onset_doy == day)).sum()
            haz.append(dict(year=yr, doy=day, at_risk=int(at_risk), events=int(events),
                            hazard=events / at_risk if at_risk else np.nan))
    pd.DataFrame(haz).to_csv(OUT / "empirical_daily_hazard_by_doy.csv", index=False)
    (OUT / "cohort_survival_summary.json").write_text(json.dumps(summ, indent=2, default=str))
    print(json.dumps(summ, indent=2, default=str))


if __name__ == "__main__":
    main()
