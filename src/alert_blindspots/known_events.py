import numpy as np

from alert_blindspots.event import run_event
from alert_blindspots.kilonova_simulation import (
    ReferenceSource,
    Schedule,
    earliest_simulated_day,
    simulate_kilonova,
)
from alert_blindspots.pinned_filter import PINNED_COMMIT
from alert_blindspots.real_event import load_afterglow
from alert_blindspots.sdss_records import RecordedSdss, UnreachableSdss

START_TIMES_PER_CADENCE = 20
CADENCES_DAYS = (1, 2, 3)
REFERENCE_MAGNITUDES = range(14, 24)
REFERENCE_ERROR = 0.02


def main_schedule():
    return Schedule(first_visit_day=earliest_simulated_day(), cadence_days=2)


def schedules_with_shifted_starts(cadence_days):
    shifts = np.arange(START_TIMES_PER_CADENCE) * cadence_days / START_TIMES_PER_CADENCE
    return [Schedule(earliest_simulated_day() + shift, cadence_days) for shift in shifts]


def describe(outcome):
    return {
        "name": outcome.event.name,
        "origin": str(outcome.event.origin),
        "caught": outcome.caught,
        "alerts": [
            {
                "days_since_first_detection": round(alert["cjdc"][-1] - alert["jdstarthist"], 2),
                "band": {1.0: "g", 2.0: "r"}[alert["cfidc"][-1]],
                "magnitude": round(float(alert["cmagpsfc"][-1]), 2),
                "passed": item.passed,
                "fade_rate": round(item.rate, 3),
                "reasons": list(item.reasons),
            }
            for alert, item in zip(outcome.event.alerts, outcome.diagnoses)
        ],
    }


def count_caught(cadence_days, reference, sdss):
    schedules = schedules_with_shifted_starts(cadence_days)
    return sum(run_event(simulate_kilonova(s, reference), sdss).caught for s in schedules)


def equal_reference(magnitude):
    bands = ("g", "r")
    return ReferenceSource(
        {band: float(magnitude) for band in bands}, {band: REFERENCE_ERROR for band in bands}
    )


def summarise_known_events():
    recorded = RecordedSdss.from_file()
    afterglow = load_afterglow()
    return {
        "fink_filters_commit": PINNED_COMMIT,
        "real_afterglow_with_recorded_sdss": describe(run_event(afterglow, recorded)),
        "real_afterglow_with_sdss_unreachable": describe(run_event(afterglow, UnreachableSdss())),
        "simulated_kilonova": describe(run_event(simulate_kilonova(main_schedule()), recorded)),
        "simulated_start_times_per_cadence": START_TIMES_PER_CADENCE,
        "simulated_caught_by_cadence_days": {
            str(cadence): count_caught(cadence, ReferenceSource(), recorded)
            for cadence in CADENCES_DAYS
        },
        "simulated_caught_by_reference_magnitude_two_day_cadence": {
            str(magnitude): count_caught(2, equal_reference(magnitude), recorded)
            for magnitude in REFERENCE_MAGNITUDES
        },
    }
