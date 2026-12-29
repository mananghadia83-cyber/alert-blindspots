from dataclasses import dataclass

import pandas as pd

from alert_blindspots.diagnosis import diagnose
from alert_blindspots.origin import Origin
from alert_blindspots.pinned_filter import run_filter_on_batch

ALERTS_PER_BATCH = 200


@dataclass(frozen=True)
class Event:
    name: str
    origin: Origin
    alerts: tuple


@dataclass(frozen=True)
class EventOutcome:
    event: Event
    diagnoses: tuple

    @property
    def caught(self):
        return any(item.passed for item in self.diagnoses)


def which_events_are_caught(events, sdss):
    caught = [False] * len(events)
    owners = [index for index, event in enumerate(events) for _ in event.alerts]
    alerts = [alert for event in events for alert in event.alerts]
    for start in range(0, len(alerts), ALERTS_PER_BATCH):
        batch = pd.DataFrame(alerts[start : start + ALERTS_PER_BATCH])
        passed = run_filter_on_batch(batch, sdss)["passed"]
        for owner, alert_passed in zip(owners[start : start + ALERTS_PER_BATCH], passed):
            caught[owner] |= bool(alert_passed)
    return caught


def run_event(event, sdss):
    return EventOutcome(event, tuple(diagnose(alert, sdss) for alert in event.alerts))
