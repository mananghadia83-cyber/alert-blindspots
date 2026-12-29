# alert-blindspots

Telescopes such as ZTF send out an "alert" whenever something in the sky changes. Filters decide which alerts astronomers look at. This project looks for the smallest realistic data problem that makes a filter miss an event it would otherwise catch.

The first target is the rate-based kilonova filter from [fink-filters](https://github.com/astrolabsoftware/fink-filters) (Apache 2.0). We run Fink's original code at commit `c49a4b57798eee0e8daa8f18921cc67ab0206b31` and never edit it.

**Status:** all 5 milestones are done. Start with the **[report](docs/REPORT.md)**.

## Run it

You need [uv](https://docs.astral.sh/uv/) and git.

```bash
uv sync
```

```bash
./scripts/download_fink_filters.sh
```

```bash
uv run alert-blindspots baseline
```

```bash
uv run alert-blindspots known-events
```

```bash
uv run alert-blindspots damage
```

```bash
uv run alert-blindspots search
```

```bash
uv run alert-blindspots population
```

```bash
uv run alert-blindspots cases
```

```bash
uv run alert-blindspots figures
```

```bash
uv run pytest
```

The damage, search and population reports each take a minute or two, and so do the tests that repeat them.

Two tests use Spark and need Java 17. With another Java version they are skipped and pytest says so. On a Mac with Homebrew:

```bash
brew install openjdk@17
```

```bash
JAVA_HOME="$(brew --prefix openjdk@17)" uv run pytest
```

The environment is locked for Apple Silicon Macs and x86-64 Linux. So far it has only been run on Linux.

## Results so far

### Milestone 1: Fink's test data

Data: the 329 **real** ZTF alerts (213 objects) that Fink ships in `datatest/regular`.

- **0 of 329 pass**, the same as the count in Fink's own test, which we also run.
- 323 fail at least one basic cut. The most common are: first detected 5 or more days ago (315), 20 or more prior detections (295), and a catalogue match that is not allowed (291). One alert can fail several.
- 6 reach the light-curve check. 5 have fewer than two same-band detections. 1 has two, but they span 0.5 days or less.

Because nothing passes, this data cannot show that the filter works on a real event. Full numbers: [results/baseline.json](results/baseline.json).

### Milestone 2: known events

| Event | Label | SDSS answer | Result |
|---|---|---|---|
| ZTF21aagwbjr, a confirmed gamma-ray burst afterglow (not a kilonova) | real | saved real answer: galaxies within 5 arcsec | **missed** at the SDSS step |
| Same event | real | pretend SDSS is down | caught on its third alert, fading 0.54 mag/day |
| AT2017gfo resampled to a two-night ZTF-like schedule | simulated | saved real answer: nothing there | **caught** |

**The SDSS step rejects galaxies.** The filter's comment reads SDSS code 2 as "galaxy" and removes codes 1, 3, 4 and 6. SDSS returned code 3, which its photometric catalogue defines as galaxy. A synthetic fading event passes on empty sky and is rejected when placed on a confirmed SDSS galaxy. This looks unintended, but Fink has not confirmed that, and we have not measured how many real events it affects.

**The visit schedule matters.** With 20 different start times each, the simulated kilonova is caught 20/20 times when visited every night, 20/20 every two nights and 8/20 every three nights.

**A bright neighbour hides the fade.** The filter adds the light of the nearest reference source. On the two-night schedule the simulated kilonova is caught 20/20 times with a magnitude 20 neighbour, 15/20 at 19, 9/20 at 18, and 0/20 at 17 or brighter. This may be a deliberate choice.

Full numbers: [results/known_events.json](results/known_events.json). Limits of the simulation: [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md).

### Milestone 3: damage, one type at a time

Simulated kilonova events, all start times and schedules that were caught before damage:

| Damage | Missed |
|---|---|
| One night removed | 88 of 178 |
| One reading removed | 54 of 402 |
| History arriving up to 1 day late | 0 of 264 |
| Errors about 2 times larger | 5 of 1,320 |
| Errors about 6 times larger (extreme) | 131 of 1,320 |

These totals depend on the mix of schedules we chose, so they are not real-world rates.

When a night is lost, the filter is not at fault: in every miss the remaining data was missing or too faint to send an alert. When a single reading is lost, half of the misses (27 of 54) still had two alerts more than 0.5 day apart, but in different bands.

**Galaxies are common.** Of 400 random positions in the SDSS area, 38 (9.5%) have a listed galaxy within 5 arcsec, which is enough for the filter to reject an event there.

Full numbers: [results/damage.json](results/damage.json). What we make of them: [docs/GO_NO_GO.md](docs/GO_NO_GO.md).

### Milestone 4: the smallest change that flips an event

66 **simulated** kilonova events that the filter catches when undamaged. Each row changes one thing.

| Change | Smallest amount that flips caught to missed |
|---|---|
| A listed galaxy or star nearby | Within 5 arcsec. No other change needed |
| Brighter neighbour | Median magnitude 16.7 to 18.2 depending on schedule and distance |
| Lost readings | 1 reading for 27 events, 2 for 17, 3 or more for 22 |

Lost readings were checked against brute force: the same size in 65 of 65 events small enough to check (1 was too large). The neighbour limits agree with a full grid in 66 of 66.

Controls that should not flip, and did not: a neighbour with SDSS code 2, a galaxy just beyond 5 arcsec, and a nightly-visited event losing any one, two or three readings.

**How often do real events hit the galaxy problem?** The evidence is small:

- Of 9 classified extragalactic fast transients in the ZTFReST paper (**real**), 7 have SDSS coverage. The SDSS step rejects 2. One of those also has a listed star nearby, so only 1 (ZTF21aagwbjr) is lost purely to the galaxy code.
- Short gamma-ray bursts come from the same kind of merger as kilonovae. Using the **real** offsets of 83 bursts, 7% would fall within 5 arcsec of their galaxy's centre at 40 Mpc, 22% at 100 Mpc and 36% at 200 Mpc.

Full numbers: [results/search.json](results/search.json).

### Milestone 5: how often

8,000 **simulated** events, 20 to 200 Mpc away. The filter catches 588 of 4,000 with nightly visits and 121 of 4,000 with visits every two nights. We then damaged the caught ones:

| Problem | Every night: missed | Every two nights: missed |
|---|---|---|
| Nights lost to weather | 243 of 588 | 50 of 121 |
| Galaxy within 5 arcsec, if listed | 107 of 588 | 14 of 121 |
| Readings lost in camera gaps | 89 of 588 | 22 of 121 |
| Errors of a poor night | 13 of 588 | 0 of 121 |

![A real afterglow, caught only when SDSS is unreachable](docs/figures/real_afterglow_near_galaxy.png)

More light curves, failed conditions and limitations: [docs/REPORT.md](docs/REPORT.md). Numbers: [results/population.json](results/population.json), [results/cases.json](results/cases.json).

## Data sources

- AT2017gfo: Table 3 of Villar et al. 2017, ApJL 851, L21 ([arXiv:1710.11576](https://arxiv.org/abs/1710.11576)). The authors ask users to cite the original papers too; each row names its source.
- ZTF21aagwbjr alerts: Fink API. Its classification: Andreoni et al. 2021, ApJ 918, 63 ([arXiv:2104.06352](https://arxiv.org/abs/2104.06352)).
- ZTF depth and camera gaps: Bellm et al. 2019 ([arXiv:1902.01932](https://arxiv.org/abs/1902.01932)).
- Good-weather nights and alert delays: Masci et al. 2019 ([arXiv:1902.01872](https://arxiv.org/abs/1902.01872)).
- Merger offsets: Table 4 of Fong et al. 2022, ApJ 940, 56 ([arXiv:2206.01763](https://arxiv.org/abs/2206.01763)).
- Nearby objects: SDSS DR17.

The small saved copies are in `data/`. The `scripts/fetch_*.py` files fetch them again with `uv run python`; they need `pdftotext` (on a Mac: `brew install poppler`).

## Read more

- [docs/REPORT.md](docs/REPORT.md): the final report
- [docs/LEARN.md](docs/LEARN.md): the astronomy and code ideas in plain language
- [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md): design choices and why
- [PROGRESS.md](PROGRESS.md): log of what was done, found and failed
