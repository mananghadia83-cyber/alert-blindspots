import numpy as np
import pandas as pd

from alert_blindspots.fink_test_data import REGULAR_TEST_DATA

LOCAL_NOON_AS_JD_FRACTION = 1 / 3
DEPTH_PERCENTILES = (25, 5)


def palomar_night(jd):
    return np.floor(jd - LOCAL_NOON_AS_JD_FRACTION)


def load_real_visits():
    columns = ["objectId", "candidate", "prv_candidates"]
    visits = []
    for path in sorted(REGULAR_TEST_DATA.glob("*.parquet")):
        for row in pd.read_parquet(path, columns=columns).itertuples():
            earlier = [] if row.prv_candidates is None else list(row.prv_candidates)
            visits += [
                (row.objectId, round(item["jd"], 5), item["fid"], item["diffmaglim"])
                for item in [*earlier, row.candidate]
            ]
    table = pd.DataFrame(visits, columns=["object", "jd", "fid", "depth"])
    table = table.drop_duplicates(["object", "jd", "fid"])
    return table.assign(night=palomar_night(table["jd"]))


def summarise_real_visits():
    visits = load_real_visits()
    bands = visits.groupby(["object", "night"])["fid"].nunique()
    gaps = bands.reset_index().groupby("object")["night"].diff().dropna()
    usable = visits[visits["depth"] > 0]
    shallower = {}
    for percentile in DEPTH_PERCENTILES:
        per_band = usable.groupby("fid")["depth"].agg(
            lambda depth: np.median(depth) - np.percentile(depth, percentile)
        )
        shallower[f"{percentile}th_percentile"] = round(float(per_band.mean()), 2)
    return {
        "origin": "real",
        "objects": int(visits["object"].nunique()),
        "object_nights": len(bands),
        "different_calendar_nights": int(visits["night"].nunique()),
        "fraction_of_nights_with_one_band": round(float((bands == 1).mean()), 3),
        "days_between_visited_nights": {
            name: float(gaps.quantile(q)) for name, q in (("median", 0.5), ("95th", 0.95), ("max", 1))
        },
        "magnitudes_shallower_than_median": shallower,
    }
