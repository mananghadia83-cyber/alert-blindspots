import json

import astropy.units as u
from astropy.coordinates import SkyCoord
from astropy.table import Table
from requests.exceptions import ConnectionError

from alert_blindspots.pinned_filter import PROJECT_ROOT

RECORDS_PATH = PROJECT_ROOT / "data" / "sdss_responses.json"
SAME_POSITION = 0.1 * u.arcsec


class UnrecordedPosition(RuntimeError):
    pass


class UnreachableSdss:
    def query_region(self, *args, **kwargs):
        raise ConnectionError("Pretending SDSS is down")


class RecordedSdss:
    def __init__(self, records):
        self.records = records

    @classmethod
    def from_file(cls):
        return cls(json.loads(RECORDS_PATH.read_text())["responses"])

    def query_region(self, position, fields, radius):
        for record in self.records:
            recorded = SkyCoord(record["ra"], record["dec"], unit="deg")
            same_query = fields == ["type"] and radius == record["radius_arcsec"] * u.arcsec
            if same_query and position.separation(recorded) < SAME_POSITION:
                types = record["types"]
                return Table({"type": types}) if types else None
        raise UnrecordedPosition(f"No saved SDSS response for {position.to_string()}")
