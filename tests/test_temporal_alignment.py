from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parent.parent


def test_weather_windows_strictly_causal():
    samples = pd.read_csv(BASE / "data/processed/metadata/samples.csv")
    align = pd.read_csv(BASE / "data/processed/metadata/weather_alignment.csv")
    assert len(samples) == len(align) > 0
    assert (align["rows_7d"] == 168).all()
    assert (align["rows_14d"] == 336).all()
    assert (align["missing_eth_14d"] == 0).all()

    for _, row in samples.iterrows():
        t0_utc = pd.to_datetime(row["t0_utc"])
        w7 = pd.read_csv(BASE / row["weather_7d_path"])
        w14 = pd.read_csv(BASE / row["weather_14d_path"])
        assert len(w7) == 168
        assert len(w14) == 336
        assert (w7["hours_before_t0"] < 0).all()
        assert (w14["hours_before_t0"] < 0).all()
        max_ts = pd.to_datetime(w14["timestamp_utc"]).dt.tz_localize(None).max()
        assert max_ts < t0_utc.floor("h")


def test_origins_precede_first_lesion():
    samples = pd.read_csv(BASE / "data/processed/metadata/samples.csv")
    t0 = pd.to_datetime(samples["t0"])
    first_les = pd.to_datetime(samples["first_lesion_timestamp"], errors="coerce")
    has_les = samples["has_future_lesion"].astype(bool)
    assert ((t0 < first_les) | (~has_les)).all()
    assert (samples["n_lesion_at_t0"] == 0).all()
