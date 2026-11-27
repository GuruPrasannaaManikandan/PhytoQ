from pathlib import Path
import pandas as pd
from PIL import Image

BASE = Path(__file__).resolve().parent.parent


def test_no_duplicates_and_valid_files():
    samples = pd.read_csv(BASE / "data/processed/metadata/samples.csv")
    assert samples["sample_id"].duplicated().sum() == 0
    assert (samples["eligibility_status"] == "eligible_pre_lesion").all()

    for _, r in samples.iterrows():
        img_p = BASE / r["image_path"]
        msk_p = BASE / r["mask_path"]
        w7_p = BASE / r["weather_7d_path"]
        w14_p = BASE / r["weather_14d_path"]
        assert img_p.exists(), f"Missing {img_p}"
        assert msk_p.exists(), f"Missing {msk_p}"
        assert w7_p.exists(), f"Missing {w7_p}"
        assert w14_p.exists(), f"Missing {w14_p}"

    # Verify image/mask readability across splits (and sample sizes)
    for _, r in samples.iloc[::5].iterrows():
        with Image.open(BASE / r["image_path"]) as im, Image.open(BASE / r["mask_path"]) as mk:
            assert im.mode == "RGB"
            assert im.size == mk.size
