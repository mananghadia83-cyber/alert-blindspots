from dataclasses import dataclass

from alert_blindspots.diagnosis import diagnose
from alert_blindspots.origin import Origin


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


def run_event(event, sdss):
    return EventOutcome(event, tuple(diagnose(alert, sdss) for alert in event.alerts))
