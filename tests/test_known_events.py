import json

import numpy as np
import pytest
from synthetic_alerts import make_synthetic_alert

from alert_blindspots.diagnosis import SDSS_REJECTED, diagnose
from alert_blindspots.event import run_event
from alert_blindspots.kilonova_simulation import (
    DECLINATION,
    RIGHT_ASCENSION,
    Schedule,
    load_photometry,
    median_light_curve,
    published_magnitude,
    signal_to_noise,
    simulate_kilonova,
)
from alert_blindspots.known_events import main_schedule, summarise_known_events
from alert_blindspots.pinned_filter import PROJECT_ROOT
from alert_blindspots.real_event import load_afterglow, load_afterglow_rows
from alert_blindspots.sdss_records import RecordedSdss, UnreachableSdss, UnrecordedPosition

RECORDED = RecordedSdss.from_file()


def recorded_galaxy():
    return next(r for r in RECORDED.records if r["label"].startswith("spectroscopically"))


def test_real_afterglow_light_curve_qualifies_but_sdss_step_rejects_it():
    outcome = run_event(load_afterglow(), RECORDED)
    assert not outcome.caught
    assert outcome.diagnoses[-1].rate > 0.3
    assert outcome.diagnoses[-1].reasons == (SDSS_REJECTED,)


def test_real_afterglow_is_caught_only_when_sdss_is_unreachable():
    assert run_event(load_afterglow(), UnreachableSdss()).caught


def test_simulated_kilonova_is_caught():
    outcome = run_event(simulate_kilonova(main_schedule()), RECORDED)
    assert outcome.caught
    assert {str(alert["origin"]) for alert in outcome.event.alerts} == {"simulated"}


def test_same_synthetic_event_is_rejected_on_a_confirmed_galaxy_and_kept_on_empty_sky():
    galaxy = recorded_galaxy()
    assert set(galaxy["types"]) == {3}
    on_galaxy = make_synthetic_alert(ra=galaxy["ra"], dec=galaxy["dec"])
    on_empty_sky = make_synthetic_alert(ra=RIGHT_ASCENSION, dec=DECLINATION)
    assert diagnose(on_galaxy, RECORDED).reasons == (SDSS_REJECTED,)
    assert diagnose(on_empty_sky, RECORDED).passed


def test_unrecorded_positions_are_an_error():
    with pytest.raises(UnrecordedPosition):
        diagnose(make_synthetic_alert(ra=150.0, dec=30.0), RECORDED)


def test_photometry_excludes_limits_and_flagged_rows():
    photometry = load_photometry()
    assert set(photometry["note"]) == {"*"}
    assert photometry["magnitude"].between(16, 24).all()


def test_simulation_never_extrapolates():
    with pytest.raises(ValueError):
        published_magnitude(median_light_curve("g")[0][0] - 0.01, "g")


def test_simulated_history_counts_match_the_detections_so_far():
    for alert in simulate_kilonova(Schedule(0.6, 1)).alerts:
        detected = ~np.isnan(alert["cmagpsfc"])
        assert alert["ndethist"] == detected.sum()
        assert alert["jdstarthist"] == alert["cjdc"][detected][0]


def test_error_model_is_close_to_the_real_event():
    for row in load_afterglow_rows():
        if row["tag"] != "valid":
            continue
        strength = 5 * 10 ** (0.4 * (row["diffmaglim"] - row["magpsf"]))
        assert 1.0857 / strength == pytest.approx(row["sigmapsf"], rel=0.3)


def test_signal_is_five_sigma_at_the_published_limit():
    assert signal_to_noise(20.8, "g") == pytest.approx(5)


def test_band_separation_matches_the_real_event_schedule():
    rows = load_afterglow_rows()
    separations = [
        later["jd"] - earlier["jd"]
        for earlier, later in zip(rows, rows[1:])
        if earlier["fid"] != later["fid"] and later["jd"] - earlier["jd"] < 0.5
    ]
    assert Schedule(1, 1).band_separation_days == pytest.approx(np.median(separations), abs=5e-4)


def test_committed_result_is_reproduced():
    committed = json.loads((PROJECT_ROOT / "results" / "known_events.json").read_text())
    assert summarise_known_events() == committed
