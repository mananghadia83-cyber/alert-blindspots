import csv
import json
import re
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

import astropy.units as u
import requests
from astropy.coordinates import SkyCoord
from astroquery.sdss import SDSS

DATA = Path(__file__).resolve().parents[1] / "data"
FINK_URL = "https://api.ztf.fink-portal.org/api/v1/objects"
PAPER_URL = "https://arxiv.org/pdf/1710.11576v2"
SDSS_SQL_URL = "https://skyserver.sdss.org/dr17/SkyServerWS/SearchTools/SqlSearch"
NUMBERS = [
    "jd", "fid", "magpsf", "sigmapsf", "diffmaglim", "magnr", "sigmagnr", "drb", "classtar",
    "jdstarthist", "ndethist", "ra", "dec", "ssdistnr",
]
TABLE_ROW = re.compile(
    r"^\s*(?P<mjd>5[78]\d{3}\.\d+)\s+(?P<phase>[\d.]+)\s+(?P<source>.+?)\s{2,}(?P<band>[gr])\s+"
    r"(?P<magnitude>>?[\d.]+)\s+(?P<error>[\d.]+|-)\s+(?P<shift>-?[\d.]+)\s+"
    r"(?P<reference>\S+ et al\.)\s+(?P<note>\S+)\s*$"
)
CLEAN_GALAXY_QUERY = """
select top 1 p.ra, p.dec from PhotoObj p join SpecObj s on s.bestobjid = p.objid
where s.class = 'GALAXY' and p.type = 3 and s.zWarning = 0 and s.z between 0.02 and 0.05
and p.petroR90_r between 5 and 10 and p.ra between 180 and 181 and p.dec between 20 and 30
order by p.objid
"""


def write_json(name, content):
    (DATA / name).write_text(json.dumps(content, indent=1) + "\n")


def fetch_afterglow():
    query = {"objectId": "ZTF21aagwbjr", "output-format": "json", "withupperlim": "True"}
    response = requests.get(FINK_URL, params=query, timeout=60)
    response.raise_for_status()
    rows = []
    for raw in sorted(response.json(), key=lambda row: row["i:jd"]):
        row = {"tag": raw["d:tag"], "candid": raw["i:candid"], "cdsxmatch": raw["d:cdsxmatch"]}
        row["isdiffpos"] = raw["i:isdiffpos"]
        for name in NUMBERS:
            value = raw[f"i:{name}"]
            row[name] = None if value is None else float(value)
        rows.append(row)
    source = {"origin": "real", "object": "ZTF21aagwbjr", "url": FINK_URL, "query": query}
    write_json("ztf21aagwbjr.json", {**source, "fetched": str(date.today()), "rows": rows})
    return rows


def fetch_kilonova_table():
    response = requests.get(PAPER_URL, timeout=120)
    response.raise_for_status()
    with tempfile.TemporaryDirectory() as folder:
        paper = Path(folder) / "paper.pdf"
        paper.write_bytes(response.content)
        text = subprocess.run(
            ["pdftotext", "-layout", str(paper), "-"], capture_output=True, text=True, check=True
        ).stdout
    matches = [match for line in text.splitlines() if (match := TABLE_ROW.match(line))]
    with (DATA / "at2017gfo_villar2017_gr.csv").open("w", newline="") as handle:
        handle.write("# Table 3 of Villar et al. 2017, ApJL 851 L21, arXiv:1710.11576v2, g and r rows\n")
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["mjd", "phase_days", "band", "magnitude", "error", "measured_by", "note"])
        for match in matches:
            writer.writerow(match.group("mjd", "phase", "band", "magnitude", "error", "reference", "note"))
    return len(matches)


def find_clean_galaxy():
    query = {"cmd": " ".join(CLEAN_GALAXY_QUERY.split()), "format": "csv"}
    response = requests.get(SDSS_SQL_URL, params=query, timeout=60)
    response.raise_for_status()
    return tuple(float(value) for value in response.text.strip().splitlines()[-1].split(","))


def ask_sdss(label, ra, dec):
    table = SDSS.query_region(SkyCoord(ra, dec, unit="deg"), fields=["type"], radius=5 * u.arcsec)
    types = [] if table is None else [int(value) for value in table["type"]]
    return {"label": label, "ra": ra, "dec": dec, "radius_arcsec": 5, "types": types}


def fetch_sdss(afterglow_rows):
    positions = [
        (f"ZTF21aagwbjr alert {row['candid']}", row["ra"], row["dec"])
        for row in afterglow_rows
        if row["tag"] == "valid"
    ]
    positions.append(("AT2017gfo", 197.450354, -23.381484))
    positions.append(("spectroscopically confirmed SDSS galaxy", *find_clean_galaxy()))
    responses = [ask_sdss(*position) for position in positions]
    write_json(
        "sdss_responses.json",
        {"queried_with": "astroquery SDSS.query_region", "fetched": str(date.today()), "responses": responses},
    )
    return responses


def main():
    DATA.mkdir(exist_ok=True)
    rows = fetch_afterglow()
    print(f"{len(rows)} Fink rows, {fetch_kilonova_table()} AT2017gfo rows")
    print(*fetch_sdss(rows), sep="\n")


if __name__ == "__main__":
    sys.exit(main())
