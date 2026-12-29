import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from alert_blindspots.damage import (
    enlarge_errors,
    error_multiplier,
    nights_with_alerts,
    remove_night,
    remove_random_nights,
    remove_random_readings,
    remove_reading,
)
from alert_blindspots.diagnosis import BASELINE_TOO_SHORT, FEWER_THAN_TWO_SAME_BAND
from alert_blindspots.event import run_event, which_events_are_caught
from alert_blindspots.kilonova_simulation import assemble_kilonova, observe
from alert_blindspots.known_events import CADENCES_DAYS, schedules_with_shifted_starts
from alert_blindspots.pinned_filter import PINNED_COMMIT, PROJECT_ROOT
from alert_blindspots.real_event import assemble_afterglow, observe_afterglow
from alert_blindspots.sdss_records import RecordedSdss, UnreachableSdss
from alert_blindspots.visit_history import summarise_real_visits

SEED = 20261229
RANDOM_DRAWS = 20
PROCESSES = 4
BAD_WEATHER_FRACTION = round(1 - 260 / 365, 3)
CHIP_GAP_FRACTION = 0.133
DELAYS_DAYS = {
    "8.5_minutes": 8.5 / 1440,
    "12.6_minutes": 12.6 / 1440,
    "1_hour": 1 / 24,
    "1_day": 1.0,
    "2_days": 2.0,
}
DISTANCES = {"as_observed": 1, "twice_as_far": 2}
BASELINE_DAYS = 0.5
FILTER_REJECTED_USABLE_DATA = "filter_rejected_usable_same_band_data"
ONLY_ACROSS_BANDS = "only_different_bands_available"
LATER_POINT_TOO_FAINT = "later_detection_too_faint_to_send_an_alert"
TOO_LITTLE_DATA = "too_little_data"
EXPLANATIONS_BY_PRIORITY = [FILTER_REJECTED_USABLE_DATA, ONLY_ACROSS_BANDS, LATER_POINT_TOO_FAINT]


def simulated_observations(distance_factor, cadence_days):
    fainter_by = 5 * np.log10(distance_factor)
    schedules = schedules_with_shifted_starts(cadence_days)
    return [observe(schedule, fainter_by=fainter_by) for schedule in schedules]


def explain_miss(observations):
    detections = observations[observations["magpsf"].notna()]
    found = set()
    for later in detections.itertuples():
        earlier = detections[later.jd - detections["jd"] > BASELINE_DAYS]
        if earlier.empty:
            continue
        if not later.sends_alert:
            found.add(LATER_POINT_TOO_FAINT)
        elif (earlier["fid"] == later.fid).any():
            found.add(FILTER_REJECTED_USABLE_DATA)
        else:
            found.add(ONLY_ACROSS_BANDS)
    return next((reason for reason in EXPLANATIONS_BY_PRIORITY if reason in found), TOO_LITTLE_DATA)


def filter_reasons(event, sdss):
    outcome = run_event(event, sdss)
    return {item.light_curve_failure for item in outcome.diagnoses if item.light_curve_failure} - {
        FEWER_THAN_TWO_SAME_BAND,
        BASELINE_TOO_SHORT,
    }


def group_identical(damaged_observations):
    groups = {}
    for item in damaged_observations:
        key = (item["jd"].to_numpy().tobytes(), item["magpsf"].to_numpy(dtype=float).tobytes())
        first, count = groups.get(key, (item, 0))
        groups[key] = (first, count + 1)
    return list(groups.values())


def measure_damage(damaged_observations, assemble, sdss):
    groups = group_identical(damaged_observations)
    events = [assemble(item) for item, _ in groups]
    caught = which_events_are_caught(events, sdss)
    explanations, reasons = Counter(), Counter()
    for (item, count), event, was_caught in zip(groups, events, caught):
        if was_caught:
            continue
        explanation = explain_miss(item)
        explanations[explanation] += count
        if explanation == FILTER_REJECTED_USABLE_DATA:
            for reason in sorted(filter_reasons(event, sdss)):
                reasons[reason] += count
    return {
        "trials": len(damaged_observations),
        "missed": sum(explanations.values()),
        "why": dict(sorted(explanations.items())),
        "filter_reasons_for_usable_data": dict(sorted(reasons.items())),
    }


def every_single_night(undamaged):
    return [remove_night(item, night) for item in undamaged for night in nights_with_alerts(item)]


def every_single_reading(undamaged):
    return [
        remove_reading(item, position)
        for item in undamaged
        for position in np.flatnonzero(item["magpsf"].notna())
    ]


def repeat_randomly(undamaged, damage, amount):
    random = np.random.default_rng(SEED)
    return [damage(item, amount, random) for item in undamaged for _ in range(RANDOM_DRAWS)]


def measure_all_damage(undamaged, assemble, sdss, shallower):
    report = {
        "one_night_removed": measure_damage(every_single_night(undamaged), assemble, sdss),
        "nights_lost_at_random": measure_damage(
            repeat_randomly(undamaged, remove_random_nights, BAD_WEATHER_FRACTION), assemble, sdss
        ),
        "one_reading_removed": measure_damage(every_single_reading(undamaged), assemble, sdss),
        "readings_lost_at_random": measure_damage(
            repeat_randomly(undamaged, remove_random_readings, CHIP_GAP_FRACTION), assemble, sdss
        ),
        "errors": {
            name: {
                "error_multiplier": round(error_multiplier(amount), 2),
                **measure_damage(
                    repeat_randomly(undamaged, enlarge_errors, error_multiplier(amount)),
                    assemble,
                    sdss,
                ),
            }
            for name, amount in {"typical_depth": 0.0, **shallower}.items()
        },
        "history_arrives_late": {},
    }
    for name, delay in DELAYS_DAYS.items():
        events = [assemble(item, delay) for item in undamaged]
        caught = which_events_are_caught(events, sdss)
        report["history_arrives_late"][name] = {
            "trials": len(caught),
            "missed": len(caught) - sum(caught),
        }
    return report


def measure_simulated_population(distance_factor, cadence_days, shallower):
    sdss = RecordedSdss.from_file()
    everything = simulated_observations(distance_factor, cadence_days)
    caught = which_events_are_caught([assemble_kilonova(item) for item in everything], sdss)
    undamaged = [item for item, was_caught in zip(everything, caught) if was_caught]
    report = {"origin": "simulated", "events": len(everything), "caught_undamaged": len(undamaged)}
    if undamaged:
        report.update(measure_all_damage(undamaged, assemble_kilonova, sdss, shallower))
    return report


def summarise_sdss_random_sky():
    saved = json.loads((PROJECT_ROOT / "data" / "sdss_random_sky.json").read_text())
    types = [set(response["types"]) for response in saved["responses"]]
    return {
        "origin": "real",
        "random_positions": len(types),
        "with_galaxy_within_5_arcsec": sum(3 in found for found in types),
        "with_star_within_5_arcsec": sum(6 in found for found in types),
        "with_galaxy_but_no_star": sum(3 in found and 6 not in found for found in types),
    }


def measure_real_afterglow(shallower):
    report = measure_all_damage([observe_afterglow()], assemble_afterglow, UnreachableSdss(), shallower)
    return {"origin": "real", **report}


def summarise_damage():
    visits = summarise_real_visits()
    shallower = visits["magnitudes_shallower_than_median"]
    with ProcessPoolExecutor(PROCESSES) as pool:
        afterglow = pool.submit(measure_real_afterglow, shallower)
        kilonova = {
            name: {
                f"every_{cadence}_nights": pool.submit(
                    measure_simulated_population, factor, cadence, shallower
                )
                for cadence in CADENCES_DAYS
            }
            for name, factor in DISTANCES.items()
        }
        return {
            "fink_filters_commit": PINNED_COMMIT,
            "seed": SEED,
            "random_draws_per_event": RANDOM_DRAWS,
            "bad_weather_fraction": BAD_WEATHER_FRACTION,
            "chip_gap_fraction": CHIP_GAP_FRACTION,
            "real_visit_histories": visits,
            "real_afterglow_pretending_sdss_is_unreachable": afterglow.result(),
            "simulated_kilonova": {
                name: {cadence: job.result() for cadence, job in jobs.items()}
                for name, jobs in kilonova.items()
            },
            "sdss_random_sky": summarise_sdss_random_sky(),
        }
