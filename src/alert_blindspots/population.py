from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import numpy as np
import pandas as pd

from alert_blindspots.damage import (
    enlarge_errors,
    error_multiplier,
    remove_random_nights,
    remove_random_readings,
)
from alert_blindspots.damage_report import (
    BAD_WEATHER_FRACTION,
    CHIP_GAP_FRACTION,
    PROCESSES,
    explain_miss,
)
from alert_blindspots.event import which_events_are_caught
from alert_blindspots.kilonova_simulation import (
    Schedule,
    assemble_kilonova,
    earliest_simulated_day,
    observe,
)
from alert_blindspots.known_events import equal_reference
from alert_blindspots.pinned_filter import PINNED_COMMIT, PROJECT_ROOT
from alert_blindspots.sdss_records import RecordedSdss
from alert_blindspots.search_report import ARCSEC_PER_RADIAN, SEARCH_RADIUS_ARCSEC
from alert_blindspots.visit_history import summarise_real_visits

SEED = 5
EVENTS_PER_CADENCE = 4000
CADENCES_DAYS = (1, 2)
NEAREST_MPC, FARTHEST_MPC = 20.0, 200.0
AT2017GFO_MPC = 40.0
NEIGHBOUR_MAGNITUDES = range(15, 24)
DISTANCE_EDGES_MPC = (20, 60, 100, 140, 200)


@dataclass(frozen=True)
class RandomEvent:
    distance_mpc: float
    first_visit_day: float
    cadence_days: int
    galaxy_offset_kpc: float

    @property
    def galaxy_separation_arcsec(self):
        return self.galaxy_offset_kpc / (self.distance_mpc * 1000) * ARCSEC_PER_RADIAN

    def observe(self, **reference):
        schedule = Schedule(self.first_visit_day, self.cadence_days)
        fainter_by = 5 * np.log10(self.distance_mpc / AT2017GFO_MPC)
        return observe(schedule, fainter_by=fainter_by, **reference)


def draw_events(cadence_days):
    random = np.random.default_rng([SEED, cadence_days])
    offsets = pd.read_csv(PROJECT_ROOT / "data" / "short_burst_offsets.csv", comment="#")["kpc"]
    cubes = random.uniform(NEAREST_MPC**3, FARTHEST_MPC**3, EVENTS_PER_CADENCE)
    starts = earliest_simulated_day() + random.uniform(0, cadence_days, EVENTS_PER_CADENCE)
    kpc = random.choice(offsets, EVENTS_PER_CADENCE)
    return [
        RandomEvent(float(cube ** (1 / 3)), float(start), cadence_days, float(offset))
        for cube, start, offset in zip(cubes, starts, kpc)
    ]


def are_caught(observations, sdss):
    return np.array(which_events_are_caught([assemble_kilonova(o) for o in observations], sdss))


def wilson_interval(count, total):
    z = 1.96
    centre = (count + z**2 / 2) / (total + z**2)
    half = z / (total + z**2) * np.sqrt(count * (total - count) / total + z**2 / 4)
    low, high = max(0.0, float(centre - half)), min(1.0, float(centre + half))
    return [round(low, 3), round(high, 3)]


def summarise_misses(missed, observations=None):
    count, total = int(np.sum(missed)), len(missed)
    summary = {
        "missed": count,
        "trials": total,
        "fraction": round(count / total, 3),
        "sampling_range_95": wilson_interval(count, total),
    }
    if observations is not None:
        why = Counter(explain_miss(o) for o, lost in zip(observations, missed) if lost)
        summary["why"] = dict(sorted(why.items()))
    return summary


def caught_by_distance(events, caught):
    distances = np.array([event.distance_mpc for event in events])
    return {
        f"{low}-{high}_mpc": {
            "events": int(((distances >= low) & (distances < high)).sum()),
            "caught": int(caught[(distances >= low) & (distances < high)].sum()),
        }
        for low, high in zip(DISTANCE_EDGES_MPC, DISTANCE_EDGES_MPC[1:])
    }


def measure_cadence(cadence_days, poor_night):
    sdss = RecordedSdss.from_file()
    random = np.random.default_rng([SEED, cadence_days, 1])
    events = draw_events(cadence_days)
    observations = [event.observe() for event in events]
    caught = are_caught(observations, sdss)
    chosen = [event for event, ok in zip(events, caught) if ok]
    undamaged = [item for item, ok in zip(observations, caught) if ok]
    beside_galaxy = np.array(
        [event.galaxy_separation_arcsec <= SEARCH_RADIUS_ARCSEC for event in chosen]
    )
    damaged = {
        "nights_lost_to_weather": [
            remove_random_nights(o, BAD_WEATHER_FRACTION, random) for o in undamaged
        ],
        "readings_lost_to_camera_gaps": [
            remove_random_readings(o, CHIP_GAP_FRACTION, random) for o in undamaged
        ],
        "normal_brightness_errors": [enlarge_errors(o, 1, random) for o in undamaged],
        "errors_of_a_poor_night": [
            enlarge_errors(o, error_multiplier(poor_night), random) for o in undamaged
        ],
        "weather_gaps_and_normal_errors": [
            enlarge_errors(
                remove_random_readings(
                    remove_random_nights(o, BAD_WEATHER_FRACTION, random), CHIP_GAP_FRACTION, random
                ),
                1,
                random,
            )
            for o in undamaged
        ],
    }
    missed = {name: ~are_caught(items, sdss) for name, items in damaged.items()}
    everything = missed["weather_gaps_and_normal_errors"] | beside_galaxy
    return {
        "origin": "simulated",
        "events": len(events),
        "caught_undamaged": len(undamaged),
        "caught_undamaged_by_distance": caught_by_distance(events, caught),
        "missed_after": {
            **{name: summarise_misses(missed[name], damaged[name]) for name in damaged},
            "galaxy_within_5_arcsec_if_listed": summarise_misses(beside_galaxy),
            "everything_together": summarise_misses(everything),
        },
        "missed_beside_neighbour_of_magnitude": {
            str(m): summarise_misses(
                ~are_caught([e.observe(reference=equal_reference(m)) for e in chosen], sdss)
            )
            for m in NEIGHBOUR_MAGNITUDES
        },
    }


def summarise_population():
    poor_night = summarise_real_visits()["magnitudes_shallower_than_median"]["25th_percentile"]
    with ProcessPoolExecutor(PROCESSES) as pool:
        jobs = {c: pool.submit(measure_cadence, c, poor_night) for c in CADENCES_DAYS}
        return {
            "fink_filters_commit": PINNED_COMMIT,
            "seed": SEED,
            "distance_range_mpc": [NEAREST_MPC, FARTHEST_MPC],
            **{f"every_{c}_nights": job.result() for c, job in jobs.items()},
        }
