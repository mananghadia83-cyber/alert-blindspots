import numpy as np

from alert_blindspots.origin import Origin

FIRST_NIGHT = 2459000.0


def make_synthetic_alert(days=(0, 1, 2), magnitudes=(18.0, 18.8, 19.6), bands=None, **overrides):
    count = len(days)
    alert = {
        "origin": Origin.SYNTHETIC,
        "objectId": "SYNTHETIC",
        "drb": 0.99,
        "classtar": 0.9,
        "jdstarthist": FIRST_NIGHT + days[0],
        "ndethist": count,
        "cdsxmatch": "Unknown",
        "ra": 180.0,
        "dec": 20.0,
        "ssdistnr": -999.0,
        "cjdc": FIRST_NIGHT + np.array(days, dtype=float),
        "cfidc": np.array(bands or [1] * count, dtype=float),
        "cmagpsfc": np.array(magnitudes, dtype=float),
        "csigmapsfc": np.full(count, 0.05),
        "cmagnrc": np.full(count, 22.0),
        "csigmagnrc": np.full(count, 0.1),
        "cisdiffposc": np.array(["t"] * count, dtype=object),
    }
    return {**alert, **overrides}
