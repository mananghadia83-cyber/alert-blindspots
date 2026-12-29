import json

import numpy as np
import pytest

from alert_blindspots import damage, damage_report
from alert_blindspots.event import run_event, which_events_are_caught
from alert_blindspots.kilonova_simulation import Schedule, assemble_kilonova, observe
from alert_blindspots.pinned_filter import PROJECT_ROOT, load_filter_module
from alert_blindspots.real_event import assemble_afterglow, observe_afterglow
from alert_blindspots.sdss_records import RecordedSdss, UnreachableSdss

NIGHTLY = observe(Schedule(first_visit_day=0.6, cadence_days=1))


def test_removing_the_first_night_moves_the_start_and_lowers_the_count():
    before = assemble_kilonova(NIGHTLY).alerts[-1]
    after = assemble_kilonova(damage.remove_night(NIGHTLY, 0)).alerts[-1]
    assert after["jdstarthist"] - before["jdstarthist"] == pytest.approx(1)
    assert after["ndethist"] == before["ndethist"] - 2
    assert len(after["cjdc"]) == len(before["cjdc"]) - 2


def test_removing_a_real_reading_lowers_the_count_but_keeps_the_unpublished_start():
    observations = observe_afterglow()
    first_public = int(np.flatnonzero(observations["sends_alert"])[0])
    before = assemble_afterglow(observations).alerts[-1]
    after = assemble_afterglow(damage.remove_reading(observations, first_public)).alerts[-1]
    assert after["ndethist"] == before["ndethist"] - 1
    assert after["jdstarthist"] == before["jdstarthist"] < observations["jd"][first_public]


def test_late_history_hides_recent_points_but_never_the_new_one():
    on_time = assemble_kilonova(NIGHTLY).alerts[-1]
    late = assemble_kilonova(NIGHTLY, history_delay_days=1.5).alerts[-1]
    assert late["cjdc"][-1] == on_time["cjdc"][-1]
    assert (late["cjdc"][:-1] <= on_time["cjdc"][-1] - 1.5).all()


def test_the_filter_decision_never_reads_the_clock():
    used_names = load_filter_module().perform_classification.__code__.co_names
    assert not {"datetime", "Time", "now", "utcnow"} & set(used_names)


def test_random_damage_is_repeatable_and_errors_scale():
    first, second = (
        damage.enlarge_errors(NIGHTLY, 2, np.random.default_rng(1)) for _ in range(2)
    )
    assert first.equals(second)
    np.testing.assert_allclose(first["sigmapsf"], 2 * NIGHTLY["sigmapsf"])


def test_batch_and_single_decisions_agree():
    events = [
        assemble_kilonova(damage.remove_reading(NIGHTLY, position))
        for position in range(len(NIGHTLY))
    ]
    sdss = RecordedSdss.from_file()
    assert which_events_are_caught(events, sdss) == [run_event(e, sdss).caught for e in events]


def test_real_event_is_missed_without_its_second_red_point():
    observations = observe_afterglow()
    assert run_event(assemble_afterglow(observations), UnreachableSdss()).caught
    without_last = damage.remove_reading(observations, len(observations) - 1)
    assert not run_event(assemble_afterglow(without_last), UnreachableSdss()).caught


@pytest.mark.parametrize(
    ("kept", "expected"),
    [
        ([], damage_report.TOO_LITTLE_DATA),
        ([0, 1], damage_report.TOO_LITTLE_DATA),
        ([0, 3], damage_report.ONLY_ACROSS_BANDS),
        ([0, 2], damage_report.FILTER_REJECTED_USABLE_DATA),
    ],
)
def test_misses_are_explained(kept, expected):
    assert damage_report.explain_miss(NIGHTLY.iloc[kept]) == expected


def test_a_later_point_that_sends_no_alert_is_explained():
    pair = NIGHTLY.iloc[[0, 2]].assign(sends_alert=[True, False])
    assert damage_report.explain_miss(pair) == damage_report.LATER_POINT_TOO_FAINT


def test_committed_result_is_reproduced():
    committed = json.loads((PROJECT_ROOT / "results" / "damage.json").read_text())
    assert damage_report.summarise_damage() == committed
