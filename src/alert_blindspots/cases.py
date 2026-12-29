from dataclasses import dataclass

import numpy as np
import pandas as pd
from fink_utils.photometry.conversion import dc_mag

from alert_blindspots import diagnosis
from alert_blindspots.damage import enlarge_errors, error_multiplier, remove_night, remove_reading
from alert_blindspots.diagnosis import diagnose
from alert_blindspots.kilonova_simulation import (
    DECLINATION,
    RIGHT_ASCENSION,
    Schedule,
    assemble_kilonova,
    observe,
)
from alert_blindspots.known_events import equal_reference
from alert_blindspots.pinned_filter import PINNED_COMMIT, run_filter_on_alert
from alert_blindspots.real_event import assemble_afterglow, observe_afterglow
from alert_blindspots.sdss_records import RecordedSdss, UnreachableSdss
from alert_blindspots.search import RemovalSearch, SdssWithOneObject
from alert_blindspots.visit_history import summarise_real_visits

EXAMPLE_SCHEDULE = Schedule(first_visit_day=1.5, cadence_days=2)
BRIGHT_NEIGHBOUR_MAGNITUDE = 17
CONDITIONS = {
    diagnosis.SDSS_REJECTED: "an SDSS object of a rejected type lies within 5 arcsec",
    diagnosis.FADE_TOO_SLOW: "the measured fade is not above 0.3 mag/day",
    diagnosis.FEWER_THAN_TWO_SAME_BAND: "no alert has two detections in its own band",
    diagnosis.FEWER_THAN_TWO_BRIGHT: "fewer than two same-band points are brighter than magnitude 21",
    diagnosis.BASELINE_TOO_SHORT: "the same-band points span 0.5 day or less",
}


@dataclass(frozen=True)
class Side:
    observations: pd.DataFrame
    event: object
    sdss: object

    def diagnoses(self):
        return [diagnose(alert, self.sdss) for alert in self.event.alerts]

    @property
    def caught(self):
        return any(item.passed for item in self.diagnoses())

    def closest_failure(self):
        order = list(CONDITIONS)
        reasons = [item.light_curve_failure for item in self.diagnoses()]
        return min((reason for reason in reasons if reason), key=order.index)

    def fitted_line(self):
        runs = [run_filter_on_alert(alert, self.sdss) for alert in self.event.alerts]
        fitted = [run for run in runs if "popt" in run.internals]
        if not fitted:
            return None
        chosen = next((run for run in fitted if run.passed), fitted[-1])
        slope, intercept = chosen.internals["popt"]
        days = chosen.internals["jd_hist"]
        return {
            "jd": days,
            "magnitude": slope * days + intercept,
            "slope": float(slope),
            "band": float(chosen.internals["fid"].iloc[0]),
        }


@dataclass(frozen=True)
class Case:
    name: str
    title: str
    before_label: str
    after_label: str
    before: Side
    after: Side

    @property
    def lost(self):
        kept = self.after.observations["jd"]
        return self.before.observations[~self.before.observations["jd"].isin(kept)]


def simulated_side(observations, sdss):
    return Side(observations, assemble_kilonova(observations), sdss)


def filter_brightness(observations):
    detections = observations[observations["magpsf"].notna()]
    columns = ["magpsf", "sigmapsf", "magnr", "sigmagnr", "isdiffpos"]
    combined = [dc_mag(*values) for values in detections[columns].itertuples(index=False)]
    magnitudes, errors = np.array(combined, dtype=float).T
    return detections.assign(filter_magnitude=magnitudes, filter_error=errors)


def real_afterglow_case():
    observations = observe_afterglow()
    event = assemble_afterglow(observations)
    return Case(
        "real_afterglow_near_galaxy",
        "Real afterglow ZTF21aagwbjr (not a kilonova), near a listed galaxy",
        "SDSS unreachable",
        "SDSS answers: galaxy 3.6 arcsec away",
        Side(observations, event, UnreachableSdss()),
        Side(observations, event, RecordedSdss.from_file()),
    )


def simulated_galaxy_case(sdss):
    observations = observe(EXAMPLE_SCHEDULE)
    galaxy = SdssWithOneObject(RIGHT_ASCENSION, DECLINATION + 3 / 3600, 3)
    return Case(
        "simulated_near_galaxy",
        "Simulated kilonova, near a synthetic galaxy",
        "No listed object nearby",
        "Galaxy 3 arcsec away",
        simulated_side(observations, sdss),
        simulated_side(observations, galaxy),
    )


def neighbour_case(sdss):
    bright = observe(EXAMPLE_SCHEDULE, equal_reference(BRIGHT_NEIGHBOUR_MAGNITUDE))
    return Case(
        "simulated_bright_neighbour",
        "Simulated kilonova, beside a synthetic bright neighbour",
        "Faint neighbour (magnitude 22 to 23)",
        f"Neighbour of magnitude {BRIGHT_NEIGHBOUR_MAGNITUDE}",
        simulated_side(observe(EXAMPLE_SCHEDULE), sdss),
        simulated_side(bright, sdss),
    )


def lost_night_case(sdss):
    observations = observe(EXAMPLE_SCHEDULE)
    return Case(
        "simulated_lost_night",
        "Simulated kilonova, one night lost to weather",
        "All nights observed",
        "Second night lost",
        simulated_side(observations, sdss),
        simulated_side(remove_night(observations, 1), sdss),
    )


def lost_reading_case(sdss):
    observations = observe(EXAMPLE_SCHEDULE)
    (position,) = RemovalSearch(observations, sdss).smallest_removal(largest=1)
    return Case(
        "simulated_lost_reading",
        "Simulated kilonova, one reading lost in a camera gap",
        "All readings kept",
        "One reading lost",
        simulated_side(observations, sdss),
        simulated_side(remove_reading(observations, position), sdss),
    )


def larger_errors_case(sdss):
    shallower = summarise_real_visits()["magnitudes_shallower_than_median"]["25th_percentile"]
    observations = observe(Schedule(first_visit_day=1.2, cadence_days=1), fainter_by=1.5)
    for seed in range(100):
        noisy = enlarge_errors(
            observations, error_multiplier(shallower), np.random.default_rng(seed)
        )
        case = Case(
            "simulated_larger_errors",
            "Simulated kilonova twice as far away, with poor-night errors",
            "No random errors",
            f"Errors 2 times larger (random draw {seed})",
            simulated_side(observations, sdss),
            simulated_side(noisy, sdss),
        )
        if not case.after.caught:
            return case
    raise RuntimeError("No random draw flipped the event")


def build_cases():
    sdss = RecordedSdss.from_file()
    cases = [
        real_afterglow_case(),
        simulated_galaxy_case(sdss),
        neighbour_case(sdss),
        lost_reading_case(sdss),
        lost_night_case(sdss),
        larger_errors_case(sdss),
    ]
    for case in cases:
        if not case.before.caught or case.after.caught:
            raise RuntimeError(f"{case.name} does not go from caught to missed")
    return cases


def describe_side(side):
    line = side.fitted_line()
    return {
        "caught": side.caught,
        "fade_rate": None if line is None else round(line["slope"], 3),
        "alert_reasons": [list(item.reasons) for item in side.diagnoses()],
    }


def summarise_cases():
    return {
        "fink_filters_commit": PINNED_COMMIT,
        "cases": [
            {
                "name": case.name,
                "origin": str(case.before.event.origin),
                "change": case.after_label,
                "exact_condition_that_failed": CONDITIONS[case.after.closest_failure()],
                "before": describe_side(case.before),
                "after": describe_side(case.after),
            }
            for case in build_cases()
        ],
    }
