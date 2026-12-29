import numpy as np
import pandas as pd

from alert_blindspots.origin import Origin
from alert_blindspots.pinned_filter import FINK_CHECKOUT, verify_checkout

REGULAR_TEST_DATA = FINK_CHECKOUT / "datatest" / "regular"
CURRENT_FIELDS = ["drb", "classtar", "jdstarthist", "ndethist", "ra", "dec", "ssdistnr"]
HISTORY_FIELDS = ["jd", "fid", "magpsf", "sigmapsf", "magnr", "sigmagnr", "isdiffpos"]


def history_then_current(history, current, field):
    previous = [] if history is None else [detection[field] for detection in history]
    dtype = object if field == "isdiffpos" else float
    return np.array([*previous, current[field]], dtype=dtype)


def flatten_alert(row):
    flattened = {
        "origin": Origin.REAL,
        "candid": row.candid,
        "objectId": row.objectId,
        "cdsxmatch": row.cdsxmatch,
    }
    flattened.update({field: row.candidate[field] for field in CURRENT_FIELDS})
    flattened.update(
        {
            f"c{field}c": history_then_current(row.prv_candidates, row.candidate, field)
            for field in HISTORY_FIELDS
        }
    )
    return flattened


def load_regular_test_alerts():
    verify_checkout()
    columns = ["candid", "objectId", "cdsxmatch", "candidate", "prv_candidates"]
    parts = [
        pd.read_parquet(path, columns=columns)
        for path in sorted(REGULAR_TEST_DATA.glob("*.parquet"))
    ]
    raw = pd.concat(parts, ignore_index=True)
    return pd.DataFrame([flatten_alert(row) for row in raw.itertuples()])
