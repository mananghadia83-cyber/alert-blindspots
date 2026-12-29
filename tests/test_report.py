import json
import re

import pytest

from alert_blindspots.cases import build_cases, summarise_cases
from alert_blindspots.figures import DAMAGE_NAMES
from alert_blindspots.pinned_filter import PROJECT_ROOT

REPORT = PROJECT_ROOT / "docs" / "REPORT.md"
CASES = build_cases()


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_every_case_goes_from_caught_to_missed_and_states_its_origin(case):
    assert case.before.caught
    assert not case.after.caught
    assert str(case.before.event.origin) in case.title.lower()


def test_committed_cases_are_reproduced():
    committed = json.loads((PROJECT_ROOT / "results" / "cases.json").read_text())
    assert json.loads(json.dumps(summarise_cases())) == committed


def test_report_shows_every_case_and_its_figure_exists():
    text = REPORT.read_text()
    figures = re.findall(r"\(figures/(\w+)\.png\)", text)
    assert {case.name for case in CASES} <= set(figures)
    assert all((PROJECT_ROOT / "docs" / "figures" / f"{name}.png").exists() for name in figures)


def test_report_table_matches_the_results():
    text = REPORT.read_text()
    results = json.loads((PROJECT_ROOT / "results" / "population.json").read_text())
    for name in [*DAMAGE_NAMES, "everything_together"]:
        cells = [
            "{missed} of {trials}".format(**results[f"every_{c}_nights"]["missed_after"][name])
            for c in (1, 2)
        ]
        assert f"| {cells[0]} | {cells[1]} |" in text
