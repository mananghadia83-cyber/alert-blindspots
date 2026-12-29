import json

import pytest

from alert_blindspots import search_report
from alert_blindspots.damage import remove_reading
from alert_blindspots.event import which_events_are_caught
from alert_blindspots.kilonova_simulation import (
    DECLINATION,
    RIGHT_ASCENSION,
    Schedule,
    assemble_kilonova,
    observe,
    simulate_kilonova,
)
from alert_blindspots.known_events import main_schedule
from alert_blindspots.pinned_filter import PROJECT_ROOT
from alert_blindspots.sdss_records import RecordedSdss
from alert_blindspots.search import (
    RemovalSearch,
    SdssWithOneObject,
    boundary,
    move_away,
    smallest_removal_by_brute_force,
)

SDSS = RecordedSdss.from_file()


@pytest.mark.parametrize(
    ("schedule", "fainter_by"),
    [(Schedule(0.6, 2), 0), (Schedule(1.6, 2), 0), (Schedule(0.6, 3), 0), (Schedule(0.6, 1), 1.5)],
)
def test_search_finds_the_same_size_as_brute_force(schedule, fainter_by):
    observations = observe(schedule, fainter_by=fainter_by)
    found = RemovalSearch(observations, SDSS).smallest_removal()
    every_smallest = smallest_removal_by_brute_force(observations, SDSS)
    assert found in every_smallest


def test_control_nightly_event_survives_any_single_lost_reading():
    observations = observe(Schedule(0.6, 1))
    damaged = [
        assemble_kilonova(remove_reading(observations, position))
        for position in range(len(observations))
    ]
    assert all(which_events_are_caught(damaged, SDSS))
    assert RemovalSearch(observations, SDSS).smallest_removal(largest=3) is None


@pytest.mark.parametrize(
    ("object_type", "arcsec", "caught"),
    [(3, 4.9, False), (3, 5.1, True), (6, 4.9, False), (2, 0.0, True), (0, 0.0, True)],
)
def test_only_rejected_types_within_five_arcsec_flip_the_event(object_type, arcsec, caught):
    sdss = SdssWithOneObject(RIGHT_ASCENSION, DECLINATION, object_type)
    event = move_away(simulate_kilonova(main_schedule()), arcsec)
    assert which_events_are_caught([event], sdss) == [caught]


def test_boundary_finds_a_known_threshold_and_reports_none_without_one():
    assert boundary(lambda x: x < 3, 10, 0, 0.001) == pytest.approx(3, abs=0.001)
    assert boundary(lambda x: False, 10, 0, 0.001) is None


def test_real_offsets_match_the_published_sample():
    overlap = search_report.estimate_merger_overlap()
    assert overlap["bursts"] == 83
    assert overlap["median_offset_kpc"] == 7.92


def test_real_transients_keep_their_labels():
    saved = json.loads((PROJECT_ROOT / "data" / "fast_transients.json").read_text())
    assert saved["origin"] == "real"
    assert len(saved["transients"]) == 13


def test_committed_result_is_reproduced():
    committed = json.loads((PROJECT_ROOT / "results" / "search.json").read_text())
    assert json.loads(json.dumps(search_report.summarise_search())) == committed
