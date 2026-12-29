import numpy as np
import pytest
from astropy.table import Table
from requests.exceptions import ConnectionError
from synthetic_alerts import make_synthetic_alert

from alert_blindspots import diagnosis
from alert_blindspots.diagnosis import diagnose
from alert_blindspots.pinned_filter import ForbiddenSdss, UnexpectedSdssQuery


class SdssReturning:
    def __init__(self, types):
        self.types = types

    def query_region(self, *args, **kwargs):
        return None if self.types is None else Table({"type": self.types})


class UnreachableSdss:
    def query_region(self, *args, **kwargs):
        raise ConnectionError("SDSS is down")


NOTHING_NEARBY = SdssReturning(None)


def test_fading_synthetic_event_passes():
    result = diagnose(make_synthetic_alert(), NOTHING_NEARBY)
    assert result.passed
    assert result.reasons == ()
    assert result.rate > 0.3


def test_passing_event_cannot_skip_sdss_silently():
    with pytest.raises(UnexpectedSdssQuery):
        diagnose(make_synthetic_alert(), ForbiddenSdss())


def test_filter_lets_event_through_when_sdss_is_unreachable():
    assert diagnose(make_synthetic_alert(), UnreachableSdss()).passed


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"drb": 0.9}, "real_bogus_score_too_low"),
        ({"classtar": 0.4}, "not_star_shaped"),
        ({"ndethist": 20}, "20_or_more_prior_detections"),
        ({"cdsxmatch": "Star"}, "catalogue_match_not_allowed"),
        ({"cisdiffposc": np.array(["t", "t", "f"], dtype=object)}, "dimmer_than_reference"),
        ({"ssdistnr": 5.0}, "near_known_asteroid"),
        ({"ra": 266.4, "dec": -28.9}, "near_galactic_plane"),
        ({"jdstarthist": 2458997.0}, "first_detection_5_or_more_days_ago"),
    ],
)
def test_each_basic_cut_is_named(overrides, expected):
    result = diagnose(make_synthetic_alert(**overrides), ForbiddenSdss())
    assert not result.passed
    assert result.reasons == (expected,)


@pytest.mark.parametrize(
    ("days", "magnitudes", "bands", "expected"),
    [
        ((0, 1), (18, 19), [1, 2], diagnosis.FEWER_THAN_TWO_SAME_BAND),
        ((0, 1), (20, 22.5), [1, 1], diagnosis.FEWER_THAN_TWO_BRIGHT),
        ((0, 0.5), (18, 19), [1, 1], diagnosis.BASELINE_TOO_SHORT),
        ((0, 1), (15, 15.29), [1, 1], diagnosis.FADE_TOO_SLOW),
    ],
)
def test_each_light_curve_failure_is_named(days, magnitudes, bands, expected):
    alert = make_synthetic_alert(days, magnitudes, bands, cmagnrc=np.full(2, 23.0))
    result = diagnose(alert, ForbiddenSdss())
    assert result.reasons == (expected,)


@pytest.mark.parametrize(
    ("days", "magnitudes"),
    [((0, 0.51), (18, 19)), ((0, 1), (15, 15.31)), ((0, 2, 4.99), (17, 18, 19.5))],
)
def test_just_inside_the_limits_passes(days, magnitudes):
    assert diagnose(make_synthetic_alert(days, magnitudes), NOTHING_NEARBY).passed


@pytest.mark.parametrize("object_type", [1, 3, 4, 6])
def test_rejected_sdss_types_are_named(object_type):
    result = diagnose(make_synthetic_alert(), SdssReturning([object_type]))
    assert result.reasons == (diagnosis.SDSS_REJECTED,)
