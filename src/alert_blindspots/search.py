from itertools import combinations

import astropy.units as u
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.table import Table

from alert_blindspots.event import Event, which_events_are_caught
from alert_blindspots.kilonova_simulation import EVENT_NAME, assemble_kilonova, build_alert
from alert_blindspots.pinned_filter import run_filter_on_alert


class SdssWithOneObject:
    def __init__(self, ra, dec, object_type):
        self.position = SkyCoord(ra, dec, unit="deg")
        self.object_type = object_type

    def query_region(self, position, fields, radius):
        if position.separation(self.position) > radius:
            return None
        return Table({"type": [self.object_type]})


class RemovalSearch:
    def __init__(self, observations, sdss):
        self.observations = observations.reset_index(drop=True)
        self.sdss = sdss
        self.detections = tuple(np.flatnonzero(self.observations["magpsf"].notna()))
        self.known_decisions = {}

    def alert_passes(self, kept, index):
        history = [i for i in kept if i <= index]
        band = self.observations["fid"][index]
        same_band = tuple(i for i in history if self.observations["fid"][i] == band)
        key = (index, same_band, history[0], len(history))
        if key not in self.known_decisions:
            alert = build_alert(EVENT_NAME, self.observations.iloc[history])
            self.known_decisions[key] = run_filter_on_alert(alert, self.sdss).passed
        return self.known_decisions[key], same_band

    def smallest_passing_history(self, kept):
        histories = []
        for index in kept:
            if self.observations["sends_alert"][index]:
                passes, same_band = self.alert_passes(kept, index)
                if passes:
                    histories.append(same_band)
        return min(histories, key=len, default=None)

    def removal_within(self, kept, budget):
        must_break = self.smallest_passing_history(kept)
        if must_break is None:
            return ()
        if budget == 0:
            return None
        for candidate in must_break:
            rest = tuple(i for i in kept if i != candidate)
            removal = self.removal_within(rest, budget - 1)
            if removal is not None:
                return tuple(sorted((candidate, *removal)))
        return None

    def smallest_removal(self, largest=None):
        largest = len(self.detections) if largest is None else largest
        for budget in range(largest + 1):
            removal = self.removal_within(self.detections, budget)
            if removal is not None:
                return removal
        return None


def smallest_removal_by_brute_force(observations, sdss):
    observations = observations.reset_index(drop=True)
    detections = np.flatnonzero(observations["magpsf"].notna())
    for size in range(len(detections) + 1):
        removals = list(combinations(detections, size))
        events = [assemble_kilonova(observations.drop(index=list(item))) for item in removals]
        caught = which_events_are_caught(events, sdss)
        flipped = [item for item, was_caught in zip(removals, caught) if not was_caught]
        if flipped:
            return flipped
    return []


def boundary(flips, harmless, harmful, tolerance):
    if flips(harmless) or not flips(harmful):
        return None
    while abs(harmful - harmless) > tolerance:
        middle = (harmless + harmful) / 2
        if flips(middle):
            harmful = middle
        else:
            harmless = middle
    return harmful


def move_away(event, separation_arcsec):
    moved = []
    for alert in event.alerts:
        position = SkyCoord(alert["ra"], alert["dec"], unit="deg")
        shifted = position.directional_offset_by(0 * u.deg, separation_arcsec * u.arcsec)
        moved.append({**alert, "ra": shifted.ra.deg, "dec": shifted.dec.deg})
    return Event(event.name, event.origin, tuple(moved))
