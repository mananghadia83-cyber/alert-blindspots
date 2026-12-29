import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from alert_blindspots.damage_report import DISTANCES, PROCESSES
from alert_blindspots.event import which_events_are_caught
from alert_blindspots.kilonova_simulation import (
    DECLINATION,
    RIGHT_ASCENSION,
    assemble_kilonova,
    observe,
    simulate_kilonova,
)
from alert_blindspots.known_events import (
    CADENCES_DAYS,
    equal_reference,
    main_schedule,
    schedules_with_shifted_starts,
)
from alert_blindspots.pinned_filter import PINNED_COMMIT, PROJECT_ROOT
from alert_blindspots.sdss_records import RecordedSdss
from alert_blindspots.search import (
    RemovalSearch,
    SdssWithOneObject,
    boundary,
    move_away,
    smallest_removal_by_brute_force,
)

FAINT_NEIGHBOUR = 23.0
BRIGHT_NEIGHBOUR = 12.0
MAGNITUDE_TOLERANCE = 0.05
NEIGHBOUR_GRID_STEP = 0.25
SEPARATION_TOLERANCE_ARCSEC = 0.01
FARTHEST_SEPARATION_ARCSEC = 10.0
BRUTE_FORCE_LIMIT = 10
LOST_READINGS = (0, 1, 2)
GALAXY, STAR, GALAXY_IN_FILTER_COMMENT = 3, 6, 2
REJECTED_TYPES = {1, 3, 4, 6}
SEARCH_RADIUS_ARCSEC = 5
ARCSEC_PER_RADIAN = 206265
DISTANCES_MPC = (40, 100, 200, 300)


def faintest_flipping_neighbour(schedule, fainter_by, lost_readings, sdss):
    def flips(magnitude):
        observations = observe(schedule, equal_reference(magnitude), fainter_by)
        return RemovalSearch(observations, sdss).smallest_removal(lost_readings) is not None

    return boundary(flips, FAINT_NEIGHBOUR, BRIGHT_NEIGHBOUR, MAGNITUDE_TOLERANCE)


def grid_agrees(limit, schedule, fainter_by, sdss):
    magnitudes = np.arange(BRIGHT_NEIGHBOUR, FAINT_NEIGHBOUR + 0.1, NEIGHBOUR_GRID_STEP)
    events = [simulate_kilonova(schedule, equal_reference(m), fainter_by) for m in magnitudes]
    caught = np.array(which_events_are_caught(events, sdss))
    close_to_limit = np.abs(magnitudes - limit) <= MAGNITUDE_TOLERANCE
    return bool(((caught == (magnitudes > limit)) | close_to_limit).all())


def search_one_event(schedule, fainter_by):
    sdss = RecordedSdss.from_file()
    observations = observe(schedule, fainter_by=fainter_by)
    if not which_events_are_caught([assemble_kilonova(observations)], sdss)[0]:
        return None
    removal = RemovalSearch(observations, sdss).smallest_removal()
    detections = int(observations["magpsf"].notna().sum())
    agrees = None
    if detections <= BRUTE_FORCE_LIMIT:
        agrees = removal in smallest_removal_by_brute_force(observations, sdss)
    limits = {
        lost: faintest_flipping_neighbour(schedule, fainter_by, lost, sdss)
        for lost in LOST_READINGS
    }
    return {
        "brightest_magnitude": float(observations["magpsf"].min()),
        "fewest_lost_readings": len(removal),
        "agrees_with_brute_force": agrees,
        "faintest_neighbour": limits,
        "neighbour_grid_agrees": grid_agrees(limits[0], schedule, fainter_by, sdss),
    }


def summarise_neighbours(results, lost):
    limits = [r["faintest_neighbour"][lost] for r in results]
    found = [limit for limit in limits if limit is not None]
    return {
        "already_missed_with_faintest_neighbour": len(limits) - len(found),
        "median": round(float(np.median(found)), 2) if found else None,
        "range": [round(min(found), 2), round(max(found), 2)] if found else None,
    }


def summarise_group(results):
    caught = [result for result in results if result is not None]
    if not caught:
        return {"origin": "simulated", "events": len(results), "caught_undamaged": 0}
    checks = Counter(r["agrees_with_brute_force"] for r in caught)
    contrasts = [
        r["faintest_neighbour"][0] - r["brightest_magnitude"]
        for r in caught
        if r["faintest_neighbour"][0] is not None
    ]
    fewest = Counter(r["fewest_lost_readings"] for r in caught)
    return {
        "origin": "simulated",
        "events": len(results),
        "caught_undamaged": len(caught),
        "fewest_lost_readings_that_flip": {str(k): fewest[k] for k in sorted(fewest)},
        "brute_force": {
            "agrees": checks[True], "disagrees": checks[False], "too_large_to_check": checks[None]
        },
        "neighbour_limit_agrees_with_grid": sum(r["neighbour_grid_agrees"] for r in caught),
        "faintest_neighbour_that_flips_with_lost_readings": {
            str(lost): summarise_neighbours(caught, lost) for lost in LOST_READINGS
        },
        "median_neighbour_minus_peak_magnitude": round(float(np.median(contrasts)), 2),
    }


def search_neighbour_distance():
    event = simulate_kilonova(main_schedule())

    def flips_beside(object_type):
        sdss = SdssWithOneObject(RIGHT_ASCENSION, DECLINATION, object_type)
        return lambda arcsec: not which_events_are_caught([move_away(event, arcsec)], sdss)[0]

    grid = np.arange(0, FARTHEST_SEPARATION_ARCSEC + 0.05, 0.1)
    report = {"event_origin": "simulated", "neighbour_origin": "synthetic"}
    for name, object_type in {
        "galaxy_code_3": GALAXY,
        "star_code_6": STAR,
        "control_code_2": GALAXY_IN_FILTER_COMMENT,
    }.items():
        flips = flips_beside(object_type)
        limit = boundary(flips, FARTHEST_SEPARATION_ARCSEC, 0.0, SEPARATION_TOLERANCE_ARCSEC)
        flipping = [arcsec for arcsec in grid if flips(arcsec)]
        report[name] = {
            "largest_flipping_separation_arcsec": None if limit is None else round(limit, 1),
            "same_from_brute_force_grid": round(float(max(flipping)), 1) if flipping else None,
        }
    return report


def summarise_real_transients():
    saved = json.loads((PROJECT_ROOT / "data" / "fast_transients.json").read_text())
    extragalactic = [
        t for t in saved["transients"] if t["classification"] not in ("Nova", "Unknown")
    ]
    covered = [t for t in extragalactic if t["sdss_objects_within_1_arcmin"] > 0]
    rejected = [t for t in covered if REJECTED_TYPES & set(t["types"])]
    return {
        "origin": "real",
        "classified_extragalactic": len(extragalactic),
        "with_sdss_coverage": len(covered),
        "rejected_by_sdss_step": [t["name"] for t in rejected],
        "rejected_only_because_of_galaxy_code": [
            t["name"] for t in rejected if REJECTED_TYPES & set(t["types"]) == {GALAXY}
        ],
    }


def estimate_merger_overlap():
    offsets = pd.read_csv(PROJECT_ROOT / "data" / "short_burst_offsets.csv", comment="#")["kpc"]
    radius = {d: SEARCH_RADIUS_ARCSEC / ARCSEC_PER_RADIAN * d * 1000 for d in DISTANCES_MPC}
    return {
        "origin": "real short gamma-ray burst offsets",
        "bursts": len(offsets),
        "median_offset_kpc": round(float(offsets.median()), 2),
        "fraction_within_5_arcsec_of_galaxy_centre_at_mpc": {
            str(d): round(float((offsets < kpc).mean()), 2) for d, kpc in radius.items()
        },
    }


def summarise_search():
    with ProcessPoolExecutor(PROCESSES) as pool:
        jobs = {
            name: {
                f"every_{cadence}_nights": [
                    pool.submit(search_one_event, schedule, 5 * np.log10(factor))
                    for schedule in schedules_with_shifted_starts(cadence)
                ]
                for cadence in CADENCES_DAYS
            }
            for name, factor in DISTANCES.items()
        }
        groups = {
            name: {
                cadence: summarise_group([job.result() for job in pending])
                for cadence, pending in cadences.items()
            }
            for name, cadences in jobs.items()
        }
    return {
        "fink_filters_commit": PINNED_COMMIT,
        "simulated_kilonova": groups,
        "distance_to_a_listed_object": search_neighbour_distance(),
        "real_fast_transients": summarise_real_transients(),
        "merger_positions": estimate_merger_overlap(),
    }
