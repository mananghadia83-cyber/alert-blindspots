import csv
import json
import re
import subprocess
import tempfile
from datetime import date
from pathlib import Path

import requests
from astropy.coordinates import SkyCoord

DATA = Path(__file__).resolve().parents[1] / "data"
SDSS_URL = "https://skyserver.sdss.org/dr17/SkyServerWS/SearchTools/SqlSearch"
FAST_TRANSIENT_PAPER = "https://arxiv.org/pdf/2104.06352"
SHORT_BURST_PAPER = "https://arxiv.org/pdf/2206.01763"
TRANSIENT_ROW = re.compile(
    r"^\s*(?P<name>ZTF\d\d[a-z]{7})\s+(?P<tns>\S+)\s+(?P<ra>\d\d:\d\d:[\d.]+)\s+"
    r"(?P<dec>[+–-]\d\d:\d\d:[\d.]+)\s+(?P<latitude>[–-]?[\d.]+)\s{1,}(?P<rest>.*)$"
)
CLASSIFICATIONS = ("GRB", "Nova", "Shock cooling", "SN II", "Unknown")
OFFSET_ROW = re.compile(
    r"^\s*(?P<burst>\d{6}[A-Z]?)\s+(?P<redshift>[\d.]+|···)\s+(?P<arcsec>[\d.]+)\s+"
    r"(?P<arcsec_error>[\d.]+)\s+(?P<kpc>[\d.]+)\s+(?P<kpc_error>[\d.]+)\s"
)


def paper_text(url):
    response = requests.get(url, timeout=120)
    response.raise_for_status()
    with tempfile.TemporaryDirectory() as folder:
        paper = Path(folder) / "paper.pdf"
        paper.write_bytes(response.content)
        command = ["pdftotext", "-layout", str(paper), "-"]
        return subprocess.run(command, capture_output=True, text=True, check=True).stdout


def classify(rest):
    found = [name for name in CLASSIFICATIONS if rest.startswith(name)]
    return found[0].replace("GRB", "Afterglow") if found else "Afterglow"


def read_transients():
    rows = [m for line in paper_text(FAST_TRANSIENT_PAPER).splitlines() if (m := TRANSIENT_ROW.match(line))]
    transients = []
    for row in rows:
        position = SkyCoord(row["ra"], row["dec"].replace("–", "-"), unit=("hourangle", "deg"))
        transients.append(
            {
                "name": row["name"],
                "classification": classify(row["rest"]),
                "ra": round(position.ra.deg, 6),
                "dec": round(position.dec.deg, 6),
            }
        )
    return transients


def query_sdss(transients, radius_arcmin, columns, ending=""):
    values = ",".join(f"({i},{t['ra']},{t['dec']})" for i, t in enumerate(transients))
    sql = (
        f"select {columns} from (values {values}) q(n, ra, dec) cross apply "
        f"dbo.fGetNearbyObjAllEq(q.ra, q.dec, {radius_arcmin}) o "
        f"join PhotoObjAll p on p.objid = o.objid {ending}"
    )
    response = requests.get(SDSS_URL, params={"cmd": sql, "format": "csv"}, timeout=60)
    response.raise_for_status()
    lines = response.text.strip().splitlines()
    if lines[0] != "#Table1":
        raise RuntimeError(f"Unexpected SDSS answer: {response.text[:300]}")
    return [tuple(int(value) for value in line.split(",")) for line in lines[2:]]


def fetch_transients():
    transients = [{**t, "types": [], "sdss_objects_within_1_arcmin": 0} for t in read_transients()]
    for number, object_type in query_sdss(transients, "5.0/60", "q.n, p.type"):
        transients[number]["types"].append(object_type)
    for number, count in query_sdss(transients, "1.0", "q.n, count(*)", "group by q.n"):
        transients[number]["sdss_objects_within_1_arcmin"] = count
    content = {
        "origin": "real",
        "source": "Table 2 of Andreoni et al. 2021, ApJ 918 63, arXiv:2104.06352",
        "sdss_radius_arcsec": 5,
        "fetched": str(date.today()),
        "transients": transients,
    }
    (DATA / "fast_transients.json").write_text(json.dumps(content, indent=1) + "\n")
    return transients


def fetch_offsets():
    text = paper_text(SHORT_BURST_PAPER)
    table = text[text.index("Table 4. Short GRB Angular") :]
    rows = {m["burst"]: m for line in table.splitlines() if (m := OFFSET_ROW.match(line))}
    with (DATA / "short_burst_offsets.csv").open("w", newline="") as handle:
        handle.write("# Table 4 of Fong et al. 2022, ApJ 940 56, arXiv:2206.01763, real short gamma-ray bursts\n")
        writer = csv.writer(handle, lineterminator="\n")
        fields = ["burst", "redshift", "arcsec", "arcsec_error", "kpc", "kpc_error"]
        writer.writerow(fields)
        for row in rows.values():
            writer.writerow([row[name].replace("···", "") for name in fields])
    return len(rows)


if __name__ == "__main__":
    print(*fetch_transients(), sep="\n")
    print(fetch_offsets(), "short burst offsets")
