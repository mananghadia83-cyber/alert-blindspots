import json

import numpy as np

from alert_blindspots.event import Event
from alert_blindspots.fink_test_data import CURRENT_FIELDS, HISTORY_FIELDS
from alert_blindspots.origin import Origin
from alert_blindspots.pinned_filter import PROJECT_ROOT

AFTERGLOW_PATH = PROJECT_ROOT / "data" / "ztf21aagwbjr.json"
HISTORY_WINDOW_DAYS = 30


def load_afterglow_rows():
    return json.loads(AFTERGLOW_PATH.read_text())["rows"]


def history_array(rows, field):
    if field == "isdiffpos":
        return np.array([row[field] for row in rows], dtype=object)
    return np.array([np.nan if row[field] is None else row[field] for row in rows], dtype=float)


def rebuild_alert(rows, index):
    current = rows[index]
    history = [
        row for row in rows[: index + 1] if current["jd"] - row["jd"] <= HISTORY_WINDOW_DAYS
    ]
    alert = {
        "origin": Origin.REAL,
        "objectId": "ZTF21aagwbjr",
        "candid": current["candid"],
        "cdsxmatch": current["cdsxmatch"],
    }
    alert.update({field: current[field] for field in CURRENT_FIELDS})
    alert.update({f"c{field}c": history_array(history, field) for field in HISTORY_FIELDS})
    return alert


def load_afterglow():
    rows = load_afterglow_rows()
    alerts = [rebuild_alert(rows, i) for i, row in enumerate(rows) if row["tag"] == "valid"]
    return Event("ZTF21aagwbjr", Origin.REAL, tuple(alerts))
