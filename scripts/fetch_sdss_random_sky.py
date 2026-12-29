import json
import time
from datetime import date
from pathlib import Path

import numpy as np
import requests

OUTPUT = Path(__file__).resolve().parents[1] / "data" / "sdss_random_sky.json"
URL = "https://skyserver.sdss.org/dr17/SkyServerWS/SearchTools/SqlSearch"
POSITIONS = 400
POSITIONS_PER_QUERY = 40
SECONDS_BETWEEN_QUERIES = 2
SEED = 0


def query_types(positions, first_number):
    values = ",".join(f"({first_number + i},{ra},{dec})" for i, (ra, dec) in enumerate(positions))
    sql = (
        f"select q.n, p.type from (values {values}) q(n, ra, dec) "
        "cross apply dbo.fGetNearbyObjAllEq(q.ra, q.dec, 5.0/60) o "
        "join PhotoObjAll p on p.objid = o.objid"
    )
    response = requests.get(URL, params={"cmd": sql, "format": "csv"}, timeout=60)
    response.raise_for_status()
    lines = response.text.strip().splitlines()
    if lines[:2] != ["#Table1", "n,type"]:
        raise RuntimeError(f"Unexpected SDSS answer: {response.text[:300]}")
    return [tuple(int(value) for value in line.split(",")) for line in lines[2:]]


def main():
    random = np.random.default_rng(SEED)
    ra = random.uniform(130, 230, POSITIONS)
    dec = np.degrees(np.arcsin(random.uniform(*np.sin(np.radians([5, 55])), POSITIONS)))
    positions = [(round(float(a), 5), round(float(d), 5)) for a, d in zip(ra, dec)]
    responses = [{"ra": a, "dec": d, "types": []} for a, d in positions]
    for start in range(0, POSITIONS, POSITIONS_PER_QUERY):
        for number, object_type in query_types(positions[start : start + POSITIONS_PER_QUERY], start):
            responses[number]["types"].append(object_type)
        time.sleep(SECONDS_BETWEEN_QUERIES)
    content = {"seed": SEED, "radius_arcsec": 5, "fetched": str(date.today()), "responses": responses}
    OUTPUT.write_text(json.dumps(content) + "\n")


if __name__ == "__main__":
    main()
