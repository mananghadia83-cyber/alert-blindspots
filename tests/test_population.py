import json

import numpy as np
import pytest

from alert_blindspots import population
from alert_blindspots.pinned_filter import PROJECT_ROOT


def test_random_events_stay_inside_the_chosen_ranges_and_repeat():
    events = population.draw_events(2)
    assert events == population.draw_events(2)
    distances = np.array([event.distance_mpc for event in events])
    assert distances.min() >= population.NEAREST_MPC
    assert distances.max() <= population.FARTHEST_MPC
    half_volume = ((20**3 + 200**3) / 2) ** (1 / 3)
    assert (distances < half_volume).mean() == pytest.approx(0.5, abs=0.03)


def test_galaxy_separation_shrinks_with_distance():
    near = population.RandomEvent(40.0, 1.0, 1, 5.0)
    far = population.RandomEvent(200.0, 1.0, 1, 5.0)
    assert near.galaxy_separation_arcsec == pytest.approx(25.8, abs=0.1)
    assert far.galaxy_separation_arcsec == pytest.approx(5.16, abs=0.02)


def test_sampling_range_contains_the_fraction_and_stays_valid():
    low, high = population.wilson_interval(0, 121)
    assert low == 0
    assert 0 < high < 0.05
    low, high = population.wilson_interval(50, 100)
    assert (low, high) == pytest.approx((0.404, 0.596), abs=0.001)


def test_committed_result_is_reproduced():
    committed = json.loads((PROJECT_ROOT / "results" / "population.json").read_text())
    assert json.loads(json.dumps(population.summarise_population())) == committed
