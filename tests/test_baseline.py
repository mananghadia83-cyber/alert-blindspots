import json

import pytest

from alert_blindspots.baseline import summarise_baseline
from alert_blindspots.pinned_filter import PROJECT_ROOT


@pytest.fixture(scope="module")
def summary():
    return summarise_baseline()


def test_no_fink_test_alert_passes(summary):
    assert summary["alerts"] == 329
    assert summary["passed"] == 0


def test_every_fink_test_alert_is_labelled_real(summary):
    assert summary["origin_counts"] == {"real": 329}


def test_committed_result_is_reproduced(summary):
    committed = json.loads((PROJECT_ROOT / "results" / "baseline.json").read_text())
    assert summary == committed
