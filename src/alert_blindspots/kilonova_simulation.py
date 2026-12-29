from dataclasses import dataclass, field
from functools import cache

import numpy as np
import pandas as pd

from alert_blindspots.event import Event
from alert_blindspots.origin import Origin
from alert_blindspots.pinned_filter import PROJECT_ROOT

EVENT_NAME = "simulated-AT2017gfo"
PHOTOMETRY_PATH = PROJECT_ROOT / "data" / "at2017gfo_villar2017_gr.csv"
RIGHT_ASCENSION = 197.450354
DECLINATION = -23.381484
MERGER_JD = 2457983.0285
BAND_CODES = {"g": 1.0, "r": 2.0}
LIMITING_MAGNITUDES = {"g": 20.8, "r": 20.6}
SAME_NIGHT_GAP_DAYS = 0.1
ALERT_SIGNAL_TO_NOISE = 5.0
HISTORY_SIGNAL_TO_NOISE = 3.0
MAGNITUDE_ERROR_FACTOR = 1.0857


@dataclass(frozen=True)
class ReferenceSource:
    magnitudes: dict = field(default_factory=lambda: {"g": 22.819, "r": 21.835})
    errors: dict = field(default_factory=lambda: {"g": 0.358, "r": 0.111})


@dataclass(frozen=True)
class Schedule:
    first_visit_day: float
    cadence_days: float
    last_day: float = 7.0
    band_separation_days: float = 0.0386

    def visits(self):
        nights = np.arange(self.first_visit_day, self.last_day, self.cadence_days)
        return [
            (index, night + offset, band)
            for index, night in enumerate(nights)
            for band, offset in (("g", 0.0), ("r", self.band_separation_days))
        ]


def load_photometry():
    table = pd.read_csv(PHOTOMETRY_PATH, comment="#")
    is_detection = ~table["magnitude"].str.startswith(">")
    return table[is_detection & (table["note"] == "*")].astype({"magnitude": float})


@cache
def median_light_curve(band):
    measurements = load_photometry().query("band == @band").sort_values("phase_days")
    new_group = measurements["phase_days"].diff() > SAME_NIGHT_GAP_DAYS
    grouped = measurements.groupby(new_group.cumsum())
    return grouped[["phase_days", "magnitude"]].median().to_numpy().T


def earliest_simulated_day():
    return max(median_light_curve(band)[0][0] for band in BAND_CODES)


def published_magnitude(day, band):
    days, magnitudes = median_light_curve(band)
    if not days[0] <= day <= days[-1]:
        raise ValueError(f"No published {band} data around day {day}")
    return float(np.interp(day, days, magnitudes))


def signal_to_noise(magnitude, band):
    return ALERT_SIGNAL_TO_NOISE * 10 ** (0.4 * (LIMITING_MAGNITUDES[band] - magnitude))


def observe(schedule, reference=ReferenceSource(), fainter_by=0.0):
    observations = []
    for night, day, band in schedule.visits():
        magnitude = published_magnitude(day, band) + fainter_by
        strength = signal_to_noise(magnitude, band)
        detected = strength >= HISTORY_SIGNAL_TO_NOISE
        observations.append(
            {
                "night": night,
                "jd": MERGER_JD + day,
                "fid": BAND_CODES[band],
                "magpsf": magnitude if detected else np.nan,
                "sigmapsf": MAGNITUDE_ERROR_FACTOR / strength if detected else np.nan,
                "magnr": reference.magnitudes[band] if detected else np.nan,
                "sigmagnr": reference.errors[band] if detected else np.nan,
                "isdiffpos": "t" if detected else None,
                "sends_alert": strength >= ALERT_SIGNAL_TO_NOISE,
            }
        )
    return pd.DataFrame(observations)


def build_alert(name, history):
    detections = history[history["magpsf"].notna()]
    alert = {
        "origin": Origin.SIMULATED,
        "objectId": name,
        "drb": 0.99,
        "classtar": 0.9,
        "jdstarthist": detections["jd"].iloc[0],
        "ndethist": len(detections),
        "cdsxmatch": "Unknown",
        "ra": RIGHT_ASCENSION,
        "dec": DECLINATION,
        "ssdistnr": -999.0,
    }
    columns = ["jd", "fid", "magpsf", "sigmapsf", "magnr", "sigmagnr", "isdiffpos"]
    return {**alert, **{f"c{column}c": history[column].to_numpy() for column in columns}}


def assemble_kilonova(observations, history_delay_days=0.0):
    alerts = []
    for index in np.flatnonzero(observations["sends_alert"]):
        current = observations.iloc[[index]]
        earlier = observations.iloc[:index]
        arrived = earlier["jd"] <= current["jd"].iloc[0] - history_delay_days
        alerts.append(build_alert(EVENT_NAME, pd.concat([earlier[arrived], current])))
    return Event(EVENT_NAME, Origin.SIMULATED, tuple(alerts))


def simulate_kilonova(schedule, reference=ReferenceSource(), fainter_by=0.0):
    return assemble_kilonova(observe(schedule, reference, fainter_by))
