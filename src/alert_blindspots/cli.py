import argparse
import json
import logging
import warnings

from scipy.optimize import OptimizeWarning

from alert_blindspots.baseline import summarise_baseline
from alert_blindspots.cases import summarise_cases
from alert_blindspots.damage_report import summarise_damage
from alert_blindspots.figures import draw_all_figures
from alert_blindspots.known_events import summarise_known_events
from alert_blindspots.pinned_filter import PROJECT_ROOT
from alert_blindspots.population import summarise_population
from alert_blindspots.search_report import summarise_search

REPORTS = {
    "baseline": ("baseline.json", summarise_baseline),
    "known-events": ("known_events.json", summarise_known_events),
    "damage": ("damage.json", summarise_damage),
    "search": ("search.json", summarise_search),
    "population": ("population.json", summarise_population),
    "cases": ("cases.json", summarise_cases),
    "figures": (None, draw_all_figures),
}


def main():
    logging.getLogger("Kilonova filter").setLevel(logging.ERROR)
    warnings.filterwarnings("ignore", category=OptimizeWarning)
    parser = argparse.ArgumentParser(prog="alert-blindspots")
    parser.add_argument("report", choices=list(REPORTS))
    file_name, summarise = REPORTS[parser.parse_args().report]
    text = json.dumps(summarise(), indent=2) + "\n"
    if file_name is not None:
        (PROJECT_ROOT / "results" / file_name).write_text(text)
    print(text, end="")


if __name__ == "__main__":
    main()
