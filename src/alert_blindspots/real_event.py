import json

import numpy as np
import pandas as pd

from alert_blindspots.event import Event
from alert_blindspots.fink_test_data import CURRENT_FIELDS, HISTORY_FIELDS
from alert_blindspots.origin import Origin
from alert_blindspots.pinned_filter import PROJECT_ROOT
from alert_blindspots.visit_history import palomar_night

AFTERGLOW_PATH = PROJECT_ROOT / "data" / "ztf21aagwbjr.json"
HISTORY_WINDOW_DAYS = 30


def load_afterglow_rows():
    return json.loads(AFTERGLOW_PATH.read_text())["rows"]


def observe_afterglow():
    rows = pd.DataFrame(load_afterglow_rows())
    return rows.assign(
        night=palomar_night(rows["jd"]),
        sends_alert=rows["tag"] == "valid",
        original_ndethist=rows["ndethist"],
    )


def rebuild_alert(observations, index, removed, history_delay_days):
    current = observations.iloc[index]
    earlier = observations.iloc[:index]
    age = current["jd"] - earlier["jd"]
    history = earlier[(age <= HISTORY_WINDOW_DAYS) & (age >= history_delay_days)]
    history = pd.concat([history, observations.iloc[[index]]])
    removed_detections = removed[removed["sends_alert"] & (removed["jd"] < current["jd"])]
    alert = {
        "origin": Origin.REAL,
        "objectId": "ZTF21aagwbjr",
        "candid": int(current["candid"]),
        "cdsxmatch": current["cdsxmatch"],
    }
    alert.update({field: current[field] for field in CURRENT_FIELDS})
    alert["ndethist"] = current["original_ndethist"] - len(removed_detections)
    alert.update(
        {
            f"c{field}c": history[field].to_numpy(dtype=object if field == "isdiffpos" else float)
            for field in HISTORY_FIELDS
        }
    )
    return alert


def assemble_afterglow(observations, history_delay_days=0.0):
    complete = observe_afterglow()
    removed = complete[~complete["jd"].isin(observations["jd"])]
    alerts = [
        rebuild_alert(observations, index, removed, history_delay_days)
        for index in np.flatnonzero(observations["sends_alert"])
    ]
    return Event("ZTF21aagwbjr", Origin.REAL, tuple(alerts))


def load_afterglow():
    return assemble_afterglow(observe_afterglow())
