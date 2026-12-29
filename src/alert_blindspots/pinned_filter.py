import importlib
import inspect
import subprocess
import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FINK_CHECKOUT = PROJECT_ROOT / "external" / "fink-filters"
PINNED_COMMIT = (PROJECT_ROOT / "FINK_FILTERS_COMMIT").read_text().strip()
FILTER_MODULE = "fink_filters.ztf.livestream.filter_rate_based_kn_candidates.filter"


class PinnedSourceError(RuntimeError):
    pass


class UnexpectedSdssQuery(RuntimeError):
    pass


class ForbiddenSdss:
    def query_region(self, *args, **kwargs):
        raise UnexpectedSdssQuery("The filter tried to contact SDSS during an offline run")


@dataclass(frozen=True)
class FilterRun:
    passed: bool
    rate: float
    internals: dict


def git_in_checkout(*arguments):
    completed = subprocess.run(
        ["git", "-C", str(FINK_CHECKOUT), *arguments],
        capture_output=True,
        text=True,
        check=True,
    )
    return completed.stdout.strip()


def verify_checkout():
    if not (FINK_CHECKOUT / ".git").exists():
        raise PinnedSourceError("Run ./scripts/download_fink_filters.sh first")
    head = git_in_checkout("rev-parse", "HEAD")
    if head != PINNED_COMMIT:
        raise PinnedSourceError(f"Expected fink-filters at {PINNED_COMMIT}, found {head}")
    modified = git_in_checkout("status", "--porcelain", "--untracked-files=no")
    if modified:
        raise PinnedSourceError(f"The fink-filters checkout was modified:\n{modified}")


@cache
def load_filter_module():
    verify_checkout()
    if str(FINK_CHECKOUT) not in sys.path:
        sys.path.insert(0, str(FINK_CHECKOUT))
    module = importlib.import_module(FILTER_MODULE)
    if not Path(module.__file__).resolve().is_relative_to(FINK_CHECKOUT.resolve()):
        raise PinnedSourceError(f"Loaded the filter from {module.__file__}")
    return module


def call_and_capture_locals(function, arguments):
    captured = {}

    def remember_final_locals(frame, event, _):
        if event == "return" and frame.f_code is function.__code__:
            captured.update(frame.f_locals)

    previous_profiler = sys.getprofile()
    sys.setprofile(remember_final_locals)
    try:
        result = function(*arguments)
    finally:
        sys.setprofile(previous_profiler)
    return result, captured


def filter_inputs(alerts):
    module = load_filter_module()
    names = inspect.signature(module.perform_classification).parameters
    return [alerts[name] for name in names]


def run_filter(alerts, sdss):
    module = load_filter_module()
    original_sdss = module.SDSS
    module.SDSS = sdss
    try:
        return call_and_capture_locals(module.perform_classification, filter_inputs(alerts))
    finally:
        module.SDSS = original_sdss


def run_filter_on_batch(alerts, sdss):
    (passed, rate, *_), _ = run_filter(alerts.reset_index(drop=True), sdss)
    return pd.DataFrame({"passed": passed.to_numpy(), "rate": rate})


def run_filter_on_alert(alert, sdss):
    single = pd.DataFrame([alert]).reset_index(drop=True)
    (passed, rate, *_), internals = run_filter(single, sdss)
    return FilterRun(bool(passed.iloc[0]), float(rate[0]), internals)
